"""Foglio di disegno (scena), cornice con cartiglio e progetto multi-foglio."""
import re

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import QGraphicsScene

from . import i18n, levels
from .i18n import tr
from .items import ComponentItem, JunctionItem, WireItem, item_from_dict
from .render import INK, RenderFlags, draw_text
from .settings import APP_NAME, settings

PAPER = {"A4": (297.0, 210.0), "A3": (420.0, 297.0)}
FRAME_M = 7.0  # margine esterno della cornice (mm)
TB_W, TB_H = 170.0, 24.0  # cartiglio


def paper_size(fmt, orient):
    w, h = PAPER.get(fmt, PAPER["A4"])
    if orient == "P":
        w, h = h, w
    return w, h


class SheetScene(QGraphicsScene):
    def __init__(self, project, name="Foglio 1", fmt="A4", orient="L"):
        super().__init__()
        self.project = project
        self.name = name
        self.fmt = fmt
        self.orient = orient
        self.by_uid = {}
        self._deg = None
        self._free = None
        self.apply_format()

    # -- formato ---------------------------------------------------------------
    def size_mm(self):
        return paper_size(self.fmt, self.orient)

    def paper_rect(self):
        w, h = self.size_mm()
        return QRectF(0, 0, w, h)

    def apply_format(self):
        w, h = self.size_mm()
        self.setSceneRect(QRectF(-60, -60, w + 120, h + 120))
        self.update()

    def drawing_rect(self):
        w, h = self.size_mm()
        return QRectF(FRAME_M, FRAME_M, w - 2 * FRAME_M, h - 2 * FRAME_M)

    # -- registro elementi -----------------------------------------------------
    def add(self, item):
        self.addItem(item)
        self.by_uid[item.uid] = item
        self.invalidate_conn()
        return item

    def remove(self, item):
        self.by_uid.pop(item.uid, None)
        if item.scene() is self:
            self.removeItem(item)
        self.invalidate_conn()

    def components(self):
        return [i for i in self.by_uid.values() if isinstance(i, ComponentItem)]

    def wires(self):
        return [i for i in self.by_uid.values() if isinstance(i, WireItem)]

    def junctions(self):
        return [i for i in self.by_uid.values() if isinstance(i, JunctionItem)]

    # -- connessioni -----------------------------------------------------------
    def invalidate_conn(self):
        self._deg = None
        self._free = None

    def _calc_conn(self):
        deg = {}
        used = set()
        for w in self.wires():
            for r in (w.a, w.b):
                if not r:
                    continue
                if r[0] == "j":
                    deg[r[1]] = deg.get(r[1], 0) + 1
                else:
                    used.add((r[1], r[2]))
        self._deg = deg
        self._used = used

    def junction_degree(self, uid):
        if self._deg is None:
            self._calc_conn()
        return self._deg.get(uid, 0)

    def free_terminals(self, comp):
        if self._deg is None:
            self._calc_conn()
        return {t.id for t in comp.sym.terms(comp.props) if (comp.uid, t.id) not in self._used}

    def anchor_pos(self, ref):
        if not ref:
            return None
        it = self.by_uid.get(ref[1])
        if it is None:
            return None
        if ref[0] == "c":
            return it.term_pos(ref[2]) if isinstance(it, ComponentItem) else None
        return it.pos()

    def wires_on(self, uids):
        uids = set(uids)
        return [w for w in self.wires()
                if (w.a and w.a[1] in uids) or (w.b and w.b[1] in uids)]

    def refresh_wire(self, w):
        pts = list(w.pts)
        changed = False
        for end, ref in ((0, w.a), (-1, w.b)):
            p = self.anchor_pos(ref)
            if ref and p is None:
                w.set_ref(0 if end == 0 else 1, None)
                continue
            if p is not None and (pts[end] - p).manhattanLength() > 1e-6:
                pts[end] = p
                changed = True
        if changed:
            w.set_points(pts)

    def refresh_wires_for(self, uids):
        for w in self.wires_on(uids):
            self.refresh_wire(w)

    def cleanup_junctions(self):
        """Elimina i nodi automatici rimasti senza fili."""
        self.invalidate_conn()
        for j in list(self.junctions()):
            if not j.manual and self.junction_degree(j.uid) == 0:
                self.remove(j)
        self.invalidate_conn()

    # -- sfondo: carta, griglia, cornice, cartiglio -----------------------------
    def drawBackground(self, p, rect):
        w, h = self.size_mm()
        paper = QRectF(0, 0, w, h)
        if not RenderFlags.printing:
            p.fillRect(rect, QColor(150, 155, 162))
            p.fillRect(paper.translated(1.2, 1.2), QColor(110, 110, 115))
        p.fillRect(paper, QColor(255, 255, 255))
        st = settings()
        if st.show_grid and not RenderFlags.printing:
            self._draw_grid(p, rect.intersected(paper), st.grid)
        if not levels.is_kids(self.project.level):   # elementare: senza cornice né cartiglio
            draw_frame(p, self)

    def _draw_grid(self, p, r, g):
        views = self.views()
        scale = views[0].transform().m11() if views else 3.0
        step = g
        while step * scale < 6:
            step *= 2
        x0 = (int(r.left() / step) + 1) * step
        y0 = (int(r.top() / step) + 1) * step
        pts = []
        y = y0
        while y < r.bottom():
            x = x0
            while x < r.right():
                pts.append(QPointF(x, y))
                x += step
            y += step
        pen = QPen(QColor(120, 130, 150), 0)
        pen.setCosmetic(True)
        pen.setWidthF(1.6 if scale > 4 else 1.2)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.drawPoints(pts)

    # -- serializzazione -------------------------------------------------------
    def to_dict(self):
        order = {"comp": 0, "junc": 1, "wire": 2, "text": 3, "shape": 4}
        items = sorted((i.to_dict() for i in self.by_uid.values()), key=lambda d: order[d["type"]])
        return {"name": self.name, "format": self.fmt, "orient": self.orient, "items": items}

    def load_items(self, items):
        for d in items:
            try:
                self.add(item_from_dict(d))
            except KeyError:
                continue
        for w in self.wires():
            self.refresh_wire(w)


def draw_frame(p, sheet):
    """Cornice con riferimenti di zona e cartiglio."""
    w, h = sheet.size_mm()
    m = FRAME_M
    inner = QRectF(m, m, w - 2 * m, h - 2 * m)
    pen = QPen(INK, 0.5)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawRect(inner)
    thin = QPen(INK, 0.18)
    p.setPen(thin)
    p.drawRect(QRectF(m / 2, m / 2, w - m, h - m))
    # zone: colonne numerate, righe con lettere
    ncol = max(4, int(round(inner.width() / 50)))
    nrow = max(3, int(round(inner.height() / 50)))
    cw = inner.width() / ncol
    rh = inner.height() / nrow
    for i in range(ncol):
        x = inner.left() + i * cw
        if i:
            p.setPen(thin)
            p.drawLine(QPointF(x, m / 2), QPointF(x, m))
            p.drawLine(QPointF(x, h - m), QPointF(x, h - m / 2))
        draw_text(p, x + cw / 2, m * 0.75, str(i + 1), 2.0, "c", "m")
        draw_text(p, x + cw / 2, h - m * 0.75, str(i + 1), 2.0, "c", "m")
    for j in range(nrow):
        y = inner.top() + j * rh
        if j:
            p.setPen(thin)
            p.drawLine(QPointF(m / 2, y), QPointF(m, y))
            p.drawLine(QPointF(w - m, y), QPointF(w - m / 2, y))
        letter = chr(ord("A") + j)
        draw_text(p, m * 0.75, y + rh / 2, letter, 2.0, "c", "m")
        draw_text(p, w - m * 0.75, y + rh / 2, letter, 2.0, "c", "m")

    # cartiglio
    info = sheet.project.info
    x0 = w - m - TB_W
    y0 = h - m - TB_H
    tb = QRectF(x0, y0, TB_W, TB_H)
    p.setBrush(QBrush(QColor(255, 255, 255)))
    p.setPen(pen)
    p.drawRect(tb)
    p.setPen(thin)
    c1, c2, c3 = 55.0, 80.0, 35.0
    rhh = TB_H / 2
    # linee interne
    p.drawLine(QPointF(x0 + c1, y0), QPointF(x0 + c1, y0 + TB_H))
    p.drawLine(QPointF(x0 + c1 + c2, y0), QPointF(x0 + c1 + c2, y0 + TB_H))
    p.drawLine(QPointF(x0, y0 + rhh), QPointF(x0 + c1, y0 + rhh))
    p.drawLine(QPointF(x0 + c1, y0 + rhh + 2), QPointF(x0 + c1 + c2, y0 + rhh + 2))
    p.drawLine(QPointF(x0 + c1 + c2 / 2, y0 + rhh + 2), QPointF(x0 + c1 + c2 / 2, y0 + TB_H))
    p.drawLine(QPointF(x0 + c1 + c2, y0 + rhh), QPointF(x0 + TB_W, y0 + rhh))

    def cell(x, y, label, value, size=2.6, bold=False):
        draw_text(p, x + 1.2, y + 1.2, label, 1.4, "l", "t", color=QColor(90, 90, 90))
        draw_text(p, x + 1.5, y + 4.2, value, size, "l", "t", bold)

    cell(x0, y0, tr("tb_school"), info.get("school", ""), 2.4)
    cell(x0, y0 + rhh, tr("tb_class"), info.get("class", ""))
    cell(x0 + c1, y0, tr("tb_title"), info.get("title", ""), 3.4, True)
    draw_text(p, x0 + c1 + 1.5, y0 + 9.4, sheet.name, 1.8, "l", "t")
    cell(x0 + c1, y0 + rhh + 2, tr("tb_author"), info.get("author", ""), 2.2)
    cell(x0 + c1 + c2 / 2, y0 + rhh + 2, tr("tb_date"), info.get("date", ""), 2.2)
    sheets = sheet.project.sheets
    idx = sheets.index(sheet) + 1 if sheet in sheets else 1
    cell(x0 + c1 + c2, y0, tr("tb_sheet"), "%d / %d" % (idx, len(sheets)), 2.8, True)
    cell(x0 + c1 + c2, y0 + rhh, tr("tb_drawing"), info.get("number", ""), 2.4)
    draw_text(p, x0 + TB_W - 1, y0 + TB_H - 1, APP_NAME, 1.2, "r", "b",
              color=QColor(140, 140, 140))


# ---------------------------------------------------------------------------
# Progetto
# ---------------------------------------------------------------------------

class Project:
    FORMAT = "schemacad"
    VERSION = 1

    def __init__(self):
        self.info = {"title": "", "author": "", "school": "", "class": "", "date": "", "number": ""}
        self.sheets = []
        self.path = None
        self.last_master = {}
        self.level = levels.level()   # livello di utilizzo per cui è fatto il progetto

    @staticmethod
    def new(level=None):
        pr = Project()
        pr.level = levels.valid(level or levels.level())
        pr.sheets.append(SheetScene(pr, tr("sheet_default", n=1)))
        return pr

    def to_dict(self):
        return {"format": self.FORMAT, "version": self.VERSION, "level": self.level,
                "info": dict(self.info), "sheets": [s.to_dict() for s in self.sheets]}

    @staticmethod
    def file_level(d):
        """Livello salvato in un progetto (i file della v1.1 sono del livello superiore)."""
        return levels.valid(d.get("level", levels.SUPERIORE))

    @staticmethod
    def from_dict(d):
        if d.get("format") != Project.FORMAT:
            raise ValueError("format")
        pr = Project()
        pr.level = Project.file_level(d)
        pr.info.update(d.get("info", {}))
        for sd in d.get("sheets", []):
            sc = SheetScene(pr, sd.get("name", "1"), sd.get("format", "A4"), sd.get("orient", "L"))
            sc.load_items(sd.get("items", []))
            pr.sheets.append(sc)
        if not pr.sheets:
            pr.sheets.append(SheetScene(pr, tr("sheet_default", n=1)))
        return pr

    # -- nomi dei dispositivi -------------------------------------------------
    def all_components(self):
        for s in self.sheets:
            yield from s.components()

    def next_name(self, prefix):
        if not prefix:
            return ""
        rx = re.compile(r"^%s(\d+)$" % re.escape(prefix))
        mx = 0
        for c in self.all_components():
            if c.sym.role == "slave":
                continue  # i contatti riprendono il nome della bobina: non contano
            m = rx.match(c.name or "")
            if m:
                mx = max(mx, int(m.group(1)))
        return "%s%d" % (prefix, mx + 1)

    def masters(self, group):
        names = []
        for c in self.all_components():
            if c.sym.role == "master" and c.sym.group == group and c.name and c.name not in names:
                names.append(c.name)
        return sorted(names, key=_natural)

    def default_name(self, sym):
        if sym.id == "offpage":
            used = {c.name for c in self.all_components() if c.sym.id == "offpage"}
            for i in range(26 * 4):
                n = chr(ord("A") + i % 26) + ("" if i < 26 else str(i // 26))
                if n not in used:
                    return n
            return "A"
        if sym.role == "none":
            return ""
        if sym.role == "slave":
            last = self.last_master.get(sym.group)
            ms = self.masters(sym.group)
            if last and last in ms:
                return last
            if ms:
                return ms[-1]
            return sym.prefix + "1"
        return self.next_name(sym.prefix)

    def note_master(self, comp):
        if comp.sym.role == "master" and comp.name:
            self.last_master[comp.sym.group] = comp.name


def _natural(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]
