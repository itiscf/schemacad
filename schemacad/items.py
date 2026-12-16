"""Elementi grafici dello schema: componenti, fili, nodi, testi, forme."""
import uuid

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPainterPathStroker, QPen
from PySide6.QtWidgets import QGraphicsItem

from . import i18n
from .render import (INK, KIDS_WIRE_W, LINE_W, SEL, TERM_FREE, WIRE_W, RenderFlags, SymPainter,
                     draw_text, symbol_transform, text_size)
from .symbols import LIB, comp_key


def new_uid():
    return uuid.uuid4().hex[:10]


def pt(p):
    return [round(p.x(), 4), round(p.y(), 4)]


def qpt(a):
    return QPointF(float(a[0]), float(a[1]))


# ---------------------------------------------------------------------------
# Disegno di un simbolo (usato da componenti, anteprima e icone)
# ---------------------------------------------------------------------------

def paint_symbol(p, sym, props, name="", rot=0, mirror=False, state=None, color=INK,
                 tlabels=None, free_terms=None, show_labels=True, wscale=1.0):
    state = state or {}
    T = symbol_transform(rot, mirror)
    sp = SymPainter(p, T, color, wscale)
    full = dict(props)
    full["name"] = name
    sym.draw(sp, full, state)
    if show_labels:
        lang = i18n.language()
        # numeri dei morsetti
        for t in sym.terms(props):
            lab = (tlabels or {}).get(t.id, t.label)
            if lab:
                sp.text(t.lx, t.ly, lab, 1.7, t.ld)
        # nome del dispositivo ed eventuale riga aggiuntiva
        if sym.show_name and name:
            label = sym.label_fmt(name, props) if sym.label_fmt else name
            if sym.kids and props.get("label"):
                label = props["label"]          # elementare: etichetta scelta dall'alunno
            extra = sym.extra(props, lang) if sym.extra else None
            desc = props.get("desc", "")
            key = comp_key(sym, props, name)
            keytxt = "[%s]" % key if key and not RenderFlags.printing else None
            lines = [label] + [x for x in (extra, desc, keytxt) if x]
            lx, ly = sym.label_pos(props)
            sp.text(lx, ly, "\n".join(lines) if len(lines) > 1 else label,
                    3.2 if sym.kids else 2.5, sym.label_dir, bold=sym.kids)
    # morsetti liberi (non stampati)
    if free_terms and not RenderFlags.printing and not RenderFlags.simulating:
        for t in sym.terms(props):
            if t.id in free_terms:
                pen = QPen(TERM_FREE, 0.15)
                p.setTransform(sp.geo)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(t.x, t.y), 0.7, 0.7)
    sp.finish()


# ---------------------------------------------------------------------------
# Componente
# ---------------------------------------------------------------------------

class ComponentItem(QGraphicsItem):
    kind = "comp"

    def __init__(self, sym_id, props=None, name="", uid=None, rot=0, mirror=False, tlabels=None):
        super().__init__()
        self.uid = uid or new_uid()
        self.sym = LIB[sym_id]
        self.props = self.sym.default_props()
        if props:
            self.props.update(props)
        self.name = name
        self.rot = rot % 4
        self.mirror = bool(mirror)
        self.tlabels = dict(tlabels or {})
        self.state = {}
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setZValue(10)
        self._update_geom()

    # -- geometria -------------------------------------------------------------
    def T(self):
        return symbol_transform(self.rot, self.mirror)

    def _update_geom(self):
        self.prepareGeometryChange()
        self._body = self.T().mapRect(self.sym.bbox(self.props))
        m = 26 + 2.3 * len(self.props.get("label", ""))   # spazio per un'etichetta lunga
        self._brect = self._body.adjusted(-m, -12, m, 12)

    def geometry_changed(self):
        self._update_geom()
        self.update()

    def boundingRect(self):
        return self._brect

    def body_rect_scene(self):
        return self.mapRectToScene(self._body)

    def shape(self):
        path = QPainterPath()
        path.addRect(self._body.adjusted(-0.8, -0.8, 0.8, 0.8))
        return path

    def terminals(self):
        T = self.T()
        out = []
        for t in self.sym.terms(self.props):
            out.append((t, self.mapToScene(T.map(QPointF(t.x, t.y)))))
        return out

    def term_pos(self, tid):
        T = self.T()
        for t in self.sym.terms(self.props):
            if t.id == tid:
                return self.mapToScene(T.map(QPointF(t.x, t.y)))
        return None

    def term_label(self, tid):
        for t in self.sym.terms(self.props):
            if t.id == tid:
                return self.tlabels.get(t.id, t.label)
        return tid

    # -- disegno ---------------------------------------------------------------
    def paint(self, p, option, widget=None):
        sc = self.scene()
        free = sc.free_terminals(self) if sc is not None and hasattr(sc, "free_terminals") else None
        color = SEL if self.isSelected() and not RenderFlags.printing else INK
        paint_symbol(p, self.sym, self.props, self.name, self.rot, self.mirror, self.state,
                     color, self.tlabels, free)

    # -- serializzazione -------------------------------------------------------
    def to_dict(self):
        return {"type": "comp", "uid": self.uid, "sym": self.sym.id, "name": self.name,
                "pos": pt(self.pos()), "rot": self.rot, "mirror": self.mirror,
                "props": dict(self.props), "tlabels": dict(self.tlabels)}

    @staticmethod
    def from_dict(d):
        it = ComponentItem(d["sym"], d.get("props"), d.get("name", ""), d.get("uid"),
                           d.get("rot", 0), d.get("mirror", False), d.get("tlabels"))
        it.setPos(qpt(d["pos"]))
        return it


# ---------------------------------------------------------------------------
# Filo
# ---------------------------------------------------------------------------

class WireItem(QGraphicsItem):
    """Filo: polilinea in coordinate di scena.

    a/b: riferimenti degli estremi: ("c", uid_componente, id_morsetto), ("j", uid_nodo) o None.
    """
    kind = "wire"

    def __init__(self, points, a=None, b=None, uid=None):
        super().__init__()
        self.uid = uid or new_uid()
        self.a = tuple(a) if a else None
        self.b = tuple(b) if b else None
        self.color = None  # colore impostato dalla simulazione
        self.width = None
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setZValue(5)
        self.pts = []
        self.set_points(points)

    def set_points(self, pts):
        self.prepareGeometryChange()
        self.pts = [QPointF(p) for p in pts]
        path = QPainterPath()
        if self.pts:
            path.moveTo(self.pts[0])
            for q in self.pts[1:]:
                path.lineTo(q)
        self._path = path
        st = QPainterPathStroker()
        st.setWidth(1.4)
        self._shape = st.createStroke(path)
        self._brect = path.boundingRect().adjusted(-2, -2, 2, 2)
        self.update()

    def boundingRect(self):
        return self._brect

    def shape(self):
        return self._shape

    def segments(self):
        return [(self.pts[i], self.pts[i + 1]) for i in range(len(self.pts) - 1)]

    def ref(self, end):
        return self.a if end == 0 else self.b

    def set_ref(self, end, ref):
        if end == 0:
            self.a = tuple(ref) if ref else None
        else:
            self.b = tuple(ref) if ref else None

    def paint(self, p, option, widget=None):
        sel = self.isSelected() and not RenderFlags.printing
        col = SEL if sel else (self.color or INK)
        pen = QPen(col, self.width or (KIDS_WIRE_W if RenderFlags.kids else WIRE_W))
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(self._path)
        if RenderFlags.printing or RenderFlags.simulating:
            return
        if sel:
            p.setBrush(QBrush(QColor(255, 255, 255)))
            p.setPen(QPen(SEL, 0.15))
            for q in self.pts:
                p.drawRect(QRectF(q.x() - 0.6, q.y() - 0.6, 1.2, 1.2))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(TERM_FREE, 0.2))
        if self.a is None and self.pts:
            p.drawEllipse(self.pts[0], 0.8, 0.8)
        if self.b is None and self.pts:
            p.drawEllipse(self.pts[-1], 0.8, 0.8)

    def to_dict(self):
        return {"type": "wire", "uid": self.uid, "pts": [pt(q) for q in self.pts],
                "a": list(self.a) if self.a else None, "b": list(self.b) if self.b else None}

    @staticmethod
    def from_dict(d):
        return WireItem([qpt(a) for a in d["pts"]], d.get("a"), d.get("b"), d.get("uid"))


# ---------------------------------------------------------------------------
# Nodo di giunzione
# ---------------------------------------------------------------------------

class JunctionItem(QGraphicsItem):
    kind = "junc"

    def __init__(self, uid=None, manual=False):
        super().__init__()
        self.uid = uid or new_uid()
        self.manual = manual
        self.color = None
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setZValue(20)

    def boundingRect(self):
        return QRectF(-1.6, -1.6, 3.2, 3.2)

    def shape(self):
        path = QPainterPath()
        path.addEllipse(QPointF(0, 0), 1.3, 1.3)
        return path

    def paint(self, p, option, widget=None):
        sc = self.scene()
        deg = sc.junction_degree(self.uid) if sc is not None and hasattr(sc, "junction_degree") else 0
        sel = self.isSelected() and not RenderFlags.printing
        col = SEL if sel else (self.color or INK)
        if deg >= 3:
            r = 1.4 if RenderFlags.kids else 0.85
            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(col))
            p.drawEllipse(QPointF(0, 0), r, r)
        elif not RenderFlags.printing and (sel or deg == 0):
            p.setPen(QPen(col, 0.15))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(0, 0), 0.85, 0.85)

    def to_dict(self):
        return {"type": "junc", "uid": self.uid, "pos": pt(self.pos()), "manual": self.manual}

    @staticmethod
    def from_dict(d):
        it = JunctionItem(d.get("uid"), d.get("manual", False))
        it.setPos(qpt(d["pos"]))
        return it


# ---------------------------------------------------------------------------
# Annotazioni: testo e forme
# ---------------------------------------------------------------------------

class TextItem(QGraphicsItem):
    kind = "text"

    def __init__(self, text="", size=3.0, uid=None, bold=False):
        super().__init__()
        self.uid = uid or new_uid()
        self.text = text
        self.size = size
        self.bold = bold
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setZValue(15)
        self._calc()

    def _calc(self):
        self.prepareGeometryChange()
        w, h = 0.0, 0.0
        lines = self.text.split("\n") or [""]
        for line in lines:
            lw, _ = text_size(line or " ", self.size, self.bold)
            w = max(w, lw)
        h = self.size + (len(lines) - 1) * self.size * 1.6 + self.size * 0.35
        self._rect = QRectF(-0.5, -0.5, max(w, 2) + 1, h + 1)

    def set_text(self, text, size=None, bold=None):
        self.text = text
        if size is not None:
            self.size = size
        if bold is not None:
            self.bold = bold
        self._calc()
        self.update()

    def boundingRect(self):
        return self._rect

    def paint(self, p, option, widget=None):
        sel = self.isSelected() and not RenderFlags.printing
        draw_text(p, 0, 0, self.text, self.size, "l", "t", self.bold, SEL if sel else INK)
        if sel:
            p.setPen(QPen(SEL, 0.1, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(self._rect)

    def to_dict(self):
        return {"type": "text", "uid": self.uid, "pos": pt(self.pos()), "text": self.text,
                "size": self.size, "bold": self.bold}

    @staticmethod
    def from_dict(d):
        it = TextItem(d.get("text", ""), d.get("size", 3.0), d.get("uid"), d.get("bold", False))
        it.setPos(qpt(d["pos"]))
        return it


class ShapeItem(QGraphicsItem):
    """Linea, rettangolo o cerchio/ellisse da p1 (=pos) a p1+vec."""
    kind = "shape"

    def __init__(self, shape="line", vec=QPointF(10, 0), uid=None, width=LINE_W, dashed=False):
        super().__init__()
        self.uid = uid or new_uid()
        self.shape_kind = shape
        self.vec = QPointF(vec)
        self.lw = width
        self.dashed = dashed
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setZValue(4)

    def _r(self):
        return QRectF(QPointF(0, 0), self.vec).normalized()

    def boundingRect(self):
        return self._r().adjusted(-1.5, -1.5, 1.5, 1.5)

    def shape(self):
        path = QPainterPath()
        if self.shape_kind == "line":
            path.moveTo(0, 0)
            path.lineTo(self.vec)
        elif self.shape_kind == "rect":
            path.addRect(self._r())
        else:
            path.addEllipse(self._r())
        st = QPainterPathStroker()
        st.setWidth(1.4)
        return st.createStroke(path)

    def paint(self, p, option, widget=None):
        sel = self.isSelected() and not RenderFlags.printing
        pen = QPen(SEL if sel else INK, self.lw)
        if self.dashed:
            pen.setStyle(Qt.DashLine)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        if self.shape_kind == "line":
            p.drawLine(QPointF(0, 0), self.vec)
        elif self.shape_kind == "rect":
            p.drawRect(self._r())
        else:
            p.drawEllipse(self._r())

    def to_dict(self):
        return {"type": "shape", "uid": self.uid, "shape": self.shape_kind, "pos": pt(self.pos()),
                "vec": pt(self.vec), "width": self.lw, "dashed": self.dashed}

    @staticmethod
    def from_dict(d):
        it = ShapeItem(d.get("shape", "line"), qpt(d.get("vec", [10, 0])), d.get("uid"),
                       d.get("width", LINE_W), d.get("dashed", False))
        it.setPos(qpt(d["pos"]))
        return it


# ---------------------------------------------------------------------------
# Nuvoletta del cortocircuito (livello Scuola elementare, solo durante la prova)
# ---------------------------------------------------------------------------

class ShortCloudItem(QGraphicsItem):
    """Nuvoletta di fumo in stile cartoon con la scritta "Cortocircuito!".

    Non fa parte dello schema: non è selezionabile e non viene salvata.
    pos() = punto in basso al centro della nuvoletta (sopra la batteria).
    """
    W_, H_ = 56.0, 26.0

    def __init__(self, text):
        super().__init__()
        self.text = text
        self.setZValue(100)

    def boundingRect(self):
        return QRectF(-self.W_ / 2 - 6, -self.H_ - 8, self.W_ + 12, self.H_ + 14)

    def _cloud(self):
        w, h = self.W_, self.H_
        path = QPainterPath()
        path.addRoundedRect(QRectF(-w / 2 + 4, -h + 7, w - 8, h - 10), 8, 8)
        for cx, cy, r in ((-w / 2 + 8, -h / 2 + 1, 8), (-w / 4, -h + 9, 9.5), (0, -h + 7, 10),
                          (w / 4, -h + 9, 9), (w / 2 - 8, -h / 2 + 1, 8), (-w / 6, -5, 6.5),
                          (w / 6, -5, 6.5)):
            c = QPainterPath()
            c.addEllipse(QPointF(cx, cy), r, r)
            path = path.united(c)
        return path

    def paint(self, p, option, widget=None):
        p.setPen(QPen(QColor("#37474f"), 0.6))
        p.setBrush(QBrush(QColor("#eceff1")))
        p.drawPath(self._cloud())
        # sbuffi di fumo verso la batteria
        for cx, cy, r in ((-2, 2.5, 2.4), (2.5, 5.5, 1.5)):
            p.drawEllipse(QPointF(cx, cy), r, r)
        # scintille
        p.setPen(QPen(QColor("#e65100"), 0.4))
        p.setBrush(QBrush(QColor("#ffd600")))
        for ox, oy, s in ((-self.W_ / 2 - 1, -self.H_ + 2, 1.0), (self.W_ / 2 + 1, -self.H_ + 4, 0.8)):
            bolt = [QPointF(ox + s * x, oy + s * y) for x, y in
                    ((0, 0), (4, 0), (1.5, 4), (4.5, 4), (-1.5, 11), (0.5, 5.5), (-2.5, 5.5))]
            p.drawPolygon(bolt)
        draw_text(p, 0, -self.H_ / 2 + 1, self.text, 5.0, "c", "m", True, QColor("#c62828"))


FACTORY = {"comp": ComponentItem.from_dict, "wire": WireItem.from_dict,
           "junc": JunctionItem.from_dict, "text": TextItem.from_dict, "shape": ShapeItem.from_dict}


def item_from_dict(d):
    return FACTORY[d["type"]](d)
