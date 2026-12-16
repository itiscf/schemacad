"""Esportazione dei fogli in formati aperti (SPEC §3.8): DXF, SVG e schema KiCad.

Il disegno passa da un "registratore" che si comporta come un QPainter: simboli, fili,
cornice e testi vengono disegnati con lo stesso codice dello schermo e della stampa, ma
invece di pixel si raccolgono linee, cerchi, archi, poligoni e testi in mm (coordinate del
foglio, y verso il basso). Ogni formato traduce poi queste primitive.
"""
import datetime
import math
import os
import uuid

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen, QPolygonF, QTransform

from . import render
from .i18n import tr
from .items import ComponentItem, JunctionItem, ShapeItem, TextItem, WireItem, paint_symbol
from .render import RenderFlags
from .settings import APP_NAME, APP_VERSION

ARC_STEPS = 32


# ======================================================================== registratore

class Recorder:
    """Finto QPainter che raccoglie primitive geometriche in coordinate del foglio."""

    def __init__(self):
        self.items = []          # (tipo, dati..., stile)
        self._t = QTransform()
        self._pen = None         # (larghezza, tratteggio) oppure None
        self._fill = False
        self._stack = []
        self.layer = "0"

    # -- stato --------------------------------------------------------------
    def transform(self):
        return QTransform(self._t)

    def setTransform(self, t, combine=False):
        self._t = (t * self._t) if combine else QTransform(t)

    def translate(self, x, y=None):
        if y is None:
            x, y = x.x(), x.y()
        self._t = QTransform.fromTranslate(x, y) * self._t

    def save(self):
        self._stack.append((QTransform(self._t), self._pen, self._fill))

    def restore(self):
        if self._stack:
            self._t, self._pen, self._fill = self._stack.pop()

    def setPen(self, pen):
        if isinstance(pen, QPen) and pen.style() != Qt.NoPen:
            self._pen = (pen.widthF(), pen.style() not in (Qt.SolidLine,))
        elif isinstance(pen, (QColor, Qt.GlobalColor)):
            self._pen = (0.25, False)
        else:
            self._pen = None

    def setBrush(self, brush):
        # pieno solo se il colore è scuro: i riempimenti bianchi (pallini aperti, cartiglio)
        # servono solo a coprire lo sfondo
        if isinstance(brush, QBrush) and brush.style() != Qt.NoBrush:
            self._fill = brush.color().lightnessF() < 0.5 and brush.color().alpha() > 128
        elif isinstance(brush, QColor):
            self._fill = brush.lightnessF() < 0.5
        else:
            self._fill = False

    def setRenderHint(self, *a):
        pass

    def setFont(self, *a):
        pass

    def fillRect(self, *a):
        pass

    def fillPath(self, *a):
        pass

    # -- primitive ------------------------------------------------------------
    def _style(self):
        w, dash = self._pen if self._pen else (0.0, False)
        return {"w": w, "dash": dash, "fill": self._fill, "stroke": self._pen is not None,
                "layer": self.layer}

    def _map(self, x, y):
        q = self._t.map(QPointF(x, y))
        return (q.x(), q.y())

    def _add_poly(self, pts, closed):
        st = self._style()
        if not st["stroke"] and not st["fill"]:
            return
        self.items.append(("poly", [self._map(x, y) for x, y in pts], closed, st))

    def drawLine(self, a, b=None, *rest):
        if b is None:                     # QLineF
            a, b = a.p1(), a.p2()
        elif rest:                        # x1, y1, x2, y2
            a, b = QPointF(a, b), QPointF(*rest)
        if self._pen is None:
            return
        self.items.append(("poly", [self._map(a.x(), a.y()), self._map(b.x(), b.y())], False,
                           self._style()))

    def drawPolyline(self, pts, *_):
        self._add_poly([(q.x(), q.y()) for q in pts], False)

    def drawPolygon(self, pts, *_):
        self._add_poly([(q.x(), q.y()) for q in pts], True)

    def drawRect(self, r, *rest):
        if rest:
            r = QRectF(r, *rest)
        self._add_poly([(r.left(), r.top()), (r.right(), r.top()), (r.right(), r.bottom()),
                        (r.left(), r.bottom())], True)

    def drawRoundedRect(self, r, rx, ry, *_):
        path = QPainterPath()
        path.addRoundedRect(r, rx, ry)
        self.drawPath(path)

    def drawPath(self, path):
        for poly in path.toSubpathPolygons():
            pts = [(q.x(), q.y()) for q in poly]
            closed = len(pts) > 2 and abs(pts[0][0] - pts[-1][0]) < 1e-6 and \
                abs(pts[0][1] - pts[-1][1]) < 1e-6
            if closed:
                pts = pts[:-1]
            self._add_poly(pts, closed)

    def drawEllipse(self, c, rx=None, ry=None):
        if isinstance(c, QRectF):
            r = c
            c, rx, ry = r.center(), r.width() / 2, r.height() / 2
        self._ellipse_arc(c.x(), c.y(), rx, ry, 0.0, 360.0)

    def drawArc(self, r, a16, s16):
        self._ellipse_arc(r.center().x(), r.center().y(), r.width() / 2, r.height() / 2,
                          a16 / 16.0, s16 / 16.0)

    def _ellipse_arc(self, cx, cy, rx, ry, start, span):
        """Cerchi e archi di cerchio restano tali se la trasformazione non deforma;
        il resto diventa una spezzata."""
        st = self._style()
        if not st["stroke"] and not st["fill"]:
            return
        t = self._t
        sx = math.hypot(t.m11(), t.m12())
        sy = math.hypot(t.m21(), t.m22())
        similar = abs(sx - sy) < 1e-6 and abs(t.m11() * t.m21() + t.m12() * t.m22()) < 1e-6
        if abs(rx - ry) < 1e-9 and similar:
            c = self._map(cx, cy)
            r = rx * sx
            if abs(span) >= 360 - 1e-6:
                self.items.append(("circle", c, r, st))
                return

            def at(deg):   # angoli Qt: in senso antiorario sullo schermo (y verso il basso)
                a = math.radians(deg)
                return self._map(cx + rx * math.cos(a), cy - ry * math.sin(a))
            self.items.append(("arc", c, r, at(start), at(start + span / 2), at(start + span), st))
            return
        n = max(8, int(ARC_STEPS * abs(span) / 360))
        pts = []
        for i in range(n + 1):
            a = math.radians(start + span * i / n)
            pts.append((cx + rx * math.cos(a), cy - ry * math.sin(a)))
        full = abs(span) >= 360 - 1e-6
        self._add_poly(pts[:-1] if full else pts, full)

    # -- testi (chiamato da render.draw_text) -----------------------------------
    def record_text(self, x, y, s, size, h, v, bold):
        lines = str(s).split("\n")
        lh = size * 1.6
        total = lh * (len(lines) - 1)
        y0 = y - total / 2 if v == "m" else (y - total if v == "b" else y)
        for i, line in enumerate(lines):
            if line:
                px, py = self._map(x, y0 + i * lh)
                self.items.append(("text", (px, py), line, size, h, v, bold,
                                   {"layer": self.layer}))


# ======================================================================== lettura del foglio

LAYERS = {"comp": "SIMBOLI", "wire": "FILI", "junc": "NODI", "text": "TESTI", "shape": "FORME",
          "frame": "CORNICE"}


def record_sheet(sheet, frame=True):
    """Primitive del foglio intero (cornice, cartiglio e oggetti)."""
    from .scene import draw_frame
    rec = Recorder()
    old = RenderFlags.printing
    RenderFlags.printing = True
    try:
        if frame:
            rec.layer = LAYERS["frame"]
            rec.setTransform(QTransform())
            draw_frame(rec, sheet)
        for it in sorted(sheet.items(), key=lambda i: i.zValue()):
            kind = getattr(it, "kind", None)
            if kind not in LAYERS:
                continue
            rec.layer = LAYERS[kind]
            rec.setTransform(QTransform.fromTranslate(it.pos().x(), it.pos().y()))
            rec.setPen(QPen(Qt.black, 0.25))
            rec.setBrush(Qt.NoBrush)
            it.paint(rec, None, None)
    finally:
        RenderFlags.printing = old
    return rec.items


def _bounds(items):
    xs, ys = [], []
    for it in items:
        if it[0] == "poly":
            xs += [p[0] for p in it[1]]
            ys += [p[1] for p in it[1]]
        elif it[0] in ("circle", "arc"):
            (cx, cy), r = it[1], it[2]
            xs += [cx - r, cx + r]
            ys += [cy - r, cy + r]
        elif it[0] == "text":
            xs.append(it[1][0])
            ys.append(it[1][1])
    if not xs:
        return 0.0, 0.0, 1.0, 1.0
    return min(xs), min(ys), max(xs), max(ys)


def sheet_paths(path, sheets, ext):
    """Un file per foglio: nome.ext, oppure nome_1.ext, nome_2.ext… con più fogli."""
    base = os.path.splitext(path)[0]
    if len(sheets) == 1:
        return [base + ext]
    return ["%s_%d%s" % (base, i + 1, ext) for i in range(len(sheets))]


# ======================================================================== DXF (AutoCAD)

DXF_COLORS = {"CORNICE": 8, "SIMBOLI": 7, "FILI": 5, "NODI": 5, "TESTI": 7, "FORME": 8}


def _dxf_str(s):
    """Testo per DXF R12 (codepage ANSI_1252): i caratteri fuori codepage come \\U+XXXX."""
    out = []
    for ch in s:
        try:
            ch.encode("cp1252")
            out.append(ch)
        except UnicodeEncodeError:
            out.append("\\U+%04X" % ord(ch))
    return "".join(out)


def _ccw_arc(c, p0, pm, p1):
    """Angoli (inizio, fine) in senso antiorario per l'arco che passa per pm (y verso l'alto)."""
    ang = lambda p: math.degrees(math.atan2(p[1] - c[1], p[0] - c[0])) % 360
    a0, am, a1 = ang(p0), ang(pm), ang(p1)
    if (am - a0) % 360 <= (a1 - a0) % 360:
        return a0, a1
    return a1, a0


def to_dxf(items, height):
    """File DXF R12 (AC1009): il formato di scambio più compatibile (AutoCAD, KiCad, LibreCAD).
    Unità: mm. L'origine è l'angolo in basso a sinistra del foglio."""
    L = []

    def g(code, val):
        if isinstance(val, float):
            val = ("%.4f" % val).rstrip("0").rstrip(".") or "0"
        L.append("%d\n%s" % (code, val))

    fy = lambda y: height - y
    x0, y0, x1, y1 = _bounds(items)
    g(0, "SECTION"); g(2, "HEADER")
    g(9, "$ACADVER"); g(1, "AC1009")
    g(9, "$DWGCODEPAGE"); g(3, "ANSI_1252")
    g(9, "$INSBASE"); g(10, 0.0); g(20, 0.0); g(30, 0.0)
    g(9, "$EXTMIN"); g(10, float(x0)); g(20, float(fy(y1))); g(30, 0.0)
    g(9, "$EXTMAX"); g(10, float(x1)); g(20, float(fy(y0))); g(30, 0.0)
    g(9, "$LIMMIN"); g(10, 0.0); g(20, 0.0)
    g(9, "$LIMMAX"); g(10, float(x1)); g(20, float(height))
    g(0, "ENDSEC")
    g(0, "SECTION"); g(2, "TABLES")
    g(0, "TABLE"); g(2, "LTYPE"); g(70, 2)
    g(0, "LTYPE"); g(2, "CONTINUOUS"); g(70, 0); g(3, "Solid line"); g(72, 65); g(73, 0)
    g(40, 0.0)
    g(0, "LTYPE"); g(2, "DASHED"); g(70, 0); g(3, "__ __ __"); g(72, 65); g(73, 2)
    g(40, 3.0); g(49, 2.0); g(49, -1.0)
    g(0, "ENDTAB")
    g(0, "TABLE"); g(2, "LAYER"); g(70, len(DXF_COLORS) + 1)
    for name, col in [("0", 7)] + list(DXF_COLORS.items()):
        g(0, "LAYER"); g(2, name); g(70, 0); g(62, col); g(6, "CONTINUOUS")
    g(0, "ENDTAB")
    g(0, "TABLE"); g(2, "STYLE"); g(70, 1)
    g(0, "STYLE"); g(2, "STANDARD"); g(70, 0); g(40, 0.0); g(41, 1.0); g(50, 0.0); g(71, 0)
    g(42, 2.5); g(3, "txt"); g(4, "")
    g(0, "ENDTAB")
    g(0, "ENDSEC")
    g(0, "SECTION"); g(2, "ENTITIES")

    def common(st):
        g(8, st["layer"])
        if st.get("dash"):
            g(6, "DASHED")

    for it in items:
        kind = it[0]
        if kind == "poly":
            pts, closed, st = it[1], it[2], it[3]
            if len(pts) < 2:
                continue
            if st["fill"] and closed and len(pts) in (3, 4):
                # SOLID: vertici nell'ordine 1, 2, 4, 3
                q = pts + [pts[-1]] if len(pts) == 3 else [pts[0], pts[1], pts[3], pts[2]]
                g(0, "SOLID"); common(st)
                for i, (x, y) in enumerate(q):
                    g(10 + i, float(x)); g(20 + i, float(fy(y))); g(30 + i, 0.0)
                continue
            if len(pts) == 2 and not closed:
                (ax, ay), (bx, by) = pts
                g(0, "LINE"); common(st)
                g(10, float(ax)); g(20, float(fy(ay))); g(30, 0.0)
                g(11, float(bx)); g(21, float(fy(by))); g(31, 0.0)
                continue
            g(0, "POLYLINE"); common(st); g(66, 1); g(10, 0.0); g(20, 0.0); g(30, 0.0)
            g(70, 1 if closed else 0)
            for x, y in pts:
                g(0, "VERTEX"); g(8, st["layer"]); g(10, float(x)); g(20, float(fy(y)))
                g(30, 0.0)
            g(0, "SEQEND"); g(8, st["layer"])
        elif kind == "circle":
            (cx, cy), r, st = it[1], it[2], it[3]
            if st["fill"]:
                # cerchio pieno: polilinea chiusa di due semicerchi con spessore = raggio
                g(0, "POLYLINE"); common(st); g(66, 1); g(10, 0.0); g(20, 0.0); g(30, 0.0)
                g(70, 1); g(40, float(r)); g(41, float(r))
                for x, y in ((cx - r / 2, cy), (cx + r / 2, cy)):
                    g(0, "VERTEX"); g(8, st["layer"]); g(10, float(x)); g(20, float(fy(y)))
                    g(30, 0.0); g(42, 1.0)
                g(0, "SEQEND"); g(8, st["layer"])
            else:
                g(0, "CIRCLE"); common(st)
                g(10, float(cx)); g(20, float(fy(cy))); g(30, 0.0); g(40, float(r))
        elif kind == "arc":
            c, r, p0, pm, p1, st = it[1:]
            up = lambda p: (p[0], fy(p[1]))
            a0, a1 = _ccw_arc(up(c), up(p0), up(pm), up(p1))
            g(0, "ARC"); common(st)
            g(10, float(c[0])); g(20, float(fy(c[1]))); g(30, 0.0); g(40, float(r))
            g(50, float(a0)); g(51, float(a1))
        elif kind == "text":
            (x, y), s, size, h, v, bold, st = it[1:]
            hj = {"l": 0, "c": 1, "r": 2}[h]
            vj = {"b": 1, "m": 2, "t": 3}[v]
            g(0, "TEXT"); g(8, st["layer"])
            g(10, float(x)); g(20, float(fy(y))); g(30, 0.0)
            g(40, float(size)); g(1, _dxf_str(s))
            if hj or vj:
                g(72, hj); g(73, vj)
                g(11, float(x)); g(21, float(fy(y))); g(31, 0.0)
    g(0, "ENDSEC")
    g(0, "EOF")
    return "\n".join(L) + "\n"


def export_dxf(sheets, path):
    """Scrive un DXF per foglio. Restituisce i percorsi scritti."""
    out = []
    for sh, p in zip(sheets, sheet_paths(path, sheets, ".dxf")):
        _, h = sh.size_mm()
        with open(p, "w", encoding="cp1252", newline="\r\n") as f:
            f.write(to_dxf(record_sheet(sh), h))
        out.append(p)
    return out


# ======================================================================== SVG

def export_svg(sheets, path):
    """Scrive un SVG per foglio, in scala 1:1 (mm), con lo stesso aspetto della stampa."""
    from PySide6.QtSvg import QSvgGenerator
    out = []
    for sh, p in zip(sheets, sheet_paths(path, sheets, ".svg")):
        w, h = sh.size_mm()
        gen = QSvgGenerator()
        gen.setFileName(p)
        gen.setTitle(sh.name)
        gen.setDescription("%s %s" % (APP_NAME, APP_VERSION))
        gen.setResolution(254)                       # 10 punti per mm
        gen.setSize(QSize(int(w * 10), int(h * 10)))
        gen.setViewBox(QRectF(0, 0, w * 10, h * 10))
        painter = QPainter()
        if not painter.begin(gen):
            raise OSError(p)
        old = RenderFlags.printing
        RenderFlags.printing = True
        sel = sh.selectedItems()
        for it in sel:
            it.setSelected(False)
        try:
            sh.render(painter, QRectF(0, 0, w * 10, h * 10), sh.paper_rect(), Qt.KeepAspectRatio)
        finally:
            RenderFlags.printing = old
            painter.end()
            for it in sel:
                it.setSelected(True)
        out.append(p)
    return out


# ======================================================================== KiCad (.kicad_sch)

KICAD_VERSION = "20231120"       # formato di KiCad 8, letto anche da KiCad 9 e 10
PAPER = {"A4": "A4", "A3": "A3"}


def _q(s):
    return '"%s"' % str(s).replace("\\", "\\\\").replace('"', '\\"')


def _n(v):
    s = "%.4f" % v
    s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _uid():
    return str(uuid.uuid4())


def _stroke(st, w=None):
    return "(stroke (width %s) (type %s))" % (_n(w if w is not None else st.get("w", 0.25)),
                                               "dash" if st.get("dash") else "default")


def _fill(st):
    return "(fill (type %s))" % ("outline" if st.get("fill") else "none")


def _kicad_justify(h, v):
    j = []
    if h == "l":
        j.append("left")
    elif h == "r":
        j.append("right")
    if v == "t":
        j.append("top")
    elif v == "b":
        j.append("bottom")
    return (" (justify %s)" % " ".join(j)) if j else ""


def _graphics(items, flip):
    """Grafica KiCad dalle primitive; flip: y verso l'alto (libreria dei simboli)."""
    Y = (lambda y: -y) if flip else (lambda y: y)
    out = []
    for it in items:
        kind = it[0]
        if kind == "poly":
            pts, closed, st = it[1], it[2], it[3]
            if closed:
                pts = pts + [pts[0]]
            xy = " ".join("(xy %s %s)" % (_n(x), _n(Y(y))) for x, y in pts)
            out.append("(polyline (pts %s) %s %s)" % (xy, _stroke(st), _fill(st)))
        elif kind == "circle":
            (cx, cy), r, st = it[1], it[2], it[3]
            out.append("(circle (center %s %s) (radius %s) %s %s)" % (
                _n(cx), _n(Y(cy)), _n(r), _stroke(st), _fill(st)))
        elif kind == "arc":
            c, r, p0, pm, p1, st = it[1:]
            out.append("(arc (start %s %s) (mid %s %s) (end %s %s) %s %s)" % (
                _n(p0[0]), _n(Y(p0[1])), _n(pm[0]), _n(Y(pm[1])), _n(p1[0]), _n(Y(p1[1])),
                _stroke(st), _fill({"fill": False})))
        elif kind == "text":
            (x, y), s, size, h, v, bold, st = it[1:]
            out.append("(text %s (at %s %s 0) (effects (font (size %s %s)%s)%s))" % (
                _q(s), _n(x), _n(Y(y)), _n(size), _n(size), " (bold yes)" if bold else "",
                _kicad_justify(h, v)))
    return out


def _record_symbol(c):
    """Grafica di un componente nelle sue coordinate (rotazione e specchiatura comprese),
    con i numeri dei morsetti ma senza il nome (diventa la proprietà Reference)."""
    rec = Recorder()
    old = RenderFlags.printing
    RenderFlags.printing = True
    try:
        rec.setPen(QPen(Qt.black, 0.35))
        paint_symbol(rec, c.sym, c.props, "", c.rot, c.mirror, None, tlabels=c.tlabels)
    finally:
        RenderFlags.printing = old
    return rec.items


def to_kicad_sch(sheet, project_name="schemacad"):
    from .symbols import LIB  # noqa: F401  (registro dei simboli già caricato)
    w, h = sheet.size_mm()
    root = _uid()
    info = sheet.project.info
    libs = {}            # nome simbolo di libreria -> testo
    body = []
    comps = [it for it in sheet.items() if isinstance(it, ComponentItem)]
    for c in sorted(comps, key=lambda i: (i.pos().y(), i.pos().x())):
        T = c.T()
        if c.sym.id == "offpage":
            # rimando ad altro foglio = etichetta globale con lo stesso nome
            p = c.term_pos("1")
            body.append('(global_label %s (shape passive) (at %s %s 0) (fields_autoplaced yes) '
                        '(effects (font (size 1.27 1.27)) (justify left)) (uuid %s))' % (
                            _q(c.name or "?"), _n(p.x()), _n(p.y()), _uid()))
            continue
        items = _record_symbol(c)
        key = "%s_%08x" % (c.sym.id, abs(hash(repr(items))) & 0xffffffff)
        lib_name = "SchemaCAD:" + key
        pins = []
        for t in c.sym.terms(c.props):
            q = T.map(QPointF(t.x, t.y))
            pins.append((t.id, q.x(), q.y()))
        if lib_name not in libs:
            g = "\n      ".join(_graphics(items, flip=True))
            pin_txt = "\n      ".join(
                '(pin passive line (at %s %s 0) (length 0) (name "~" (effects (font (size 1.27 '
                '1.27)))) (number %s (effects (font (size 1.27 1.27)))))' % (
                    _n(x), _n(-y), _q(tid)) for tid, x, y in pins)
            libs[lib_name] = (
                '(symbol %s (pin_numbers hide) (pin_names (offset 0) hide) (exclude_from_sim no) '
                '(in_bom yes) (on_board yes)\n'
                '    (property "Reference" "X" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
                '    (property "Value" %s (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
                '    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
                '    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n'
                '    (symbol %s\n      %s)\n    (symbol %s\n      %s))' % (
                    _q(lib_name), _q(c.sym.id), _q(key + "_0_1"), g, _q(key + "_1_1"), pin_txt))
        x, y = c.pos().x(), c.pos().y()
        named = c.sym.role != "none" and c.sym.show_name and c.name
        ref = c.name if named else "#X%s" % (len(body) + 1)
        lx, ly = c.sym.label_pos(c.props)
        lp = T.map(QPointF(lx, ly))
        ld = T.map(QPointF(*c.sym.label_dir)) - T.map(QPointF(0, 0))
        hj, vj = render.align_for(ld.x(), ld.y())
        value = c.props.get("desc") or c.sym.name("it")
        props = [
            '(property "Reference" %s (at %s %s 0) (effects (font (size 2.5 2.5))%s%s))' % (
                _q(ref), _n(x + lp.x()), _n(y + lp.y()), _kicad_justify(hj, vj),
                "" if named else " hide"),
            '(property "Value" %s (at %s %s 0) (effects (font (size 1.8 1.8)) hide))' % (
                _q(value), _n(x), _n(y)),
            '(property "Footprint" "" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (
                _n(x), _n(y)),
            '(property "Datasheet" "" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (
                _n(x), _n(y)),
        ]
        pin_uuids = " ".join("(pin %s (uuid %s))" % (_q(tid), _uid()) for tid, _, _ in pins)
        body.append(
            '(symbol (lib_id %s) (at %s %s 0) (unit 1) (exclude_from_sim no) (in_bom yes) '
            '(on_board yes) (dnp no) (uuid %s)\n    %s\n    %s\n    (instances (project %s '
            '(path "/%s" (reference %s) (unit 1)))))' % (
                _q(lib_name), _n(x), _n(y), _uid(), "\n    ".join(props), pin_uuids,
                _q(project_name), root, _q(ref)))
        # linee di alimentazione: etichetta di rete con il potenziale (L1, N, +…)
        if c.sym.id == "line":
            p = c.term_pos("1")
            body.append('(label %s (at %s %s 0) (fields_autoplaced yes) (effects (font (size 1.5 '
                        '1.5)) (justify left bottom)) (uuid %s))' % (
                            _q(c.props.get("pot", "L1")), _n(p.x()), _n(p.y()), _uid()))
    for wi in (it for it in sheet.items() if isinstance(it, WireItem)):
        for a, b in wi.segments():
            if abs(a.x() - b.x()) < 1e-9 and abs(a.y() - b.y()) < 1e-9:
                continue
            body.append('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) '
                        '(uuid %s))' % (_n(a.x()), _n(a.y()), _n(b.x()), _n(b.y()), _uid()))
    for j in (it for it in sheet.items() if isinstance(it, JunctionItem)):
        if sheet.junction_degree(j.uid) >= 3:
            body.append('(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid %s))' % (
                _n(j.pos().x()), _n(j.pos().y()), _uid()))
    for t in (it for it in sheet.items() if isinstance(it, TextItem)):
        rec = Recorder()
        rec.setTransform(QTransform.fromTranslate(t.pos().x(), t.pos().y()))
        render.draw_text(rec, 0, 0, t.text, t.size, "l", "t", t.bold)
        for it in rec.items:
            (tx, ty), s, size, hh, vv, bold, _ = it[1:]
            body.append('(text %s (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s)%s)'
                        '%s) (uuid %s))' % (_q(s), _n(tx), _n(ty), _n(size), _n(size),
                                            " (bold yes)" if bold else "",
                                            _kicad_justify(hh, vv), _uid()))
    for s in (it for it in sheet.items() if isinstance(it, ShapeItem)):
        rec = Recorder()
        rec.setTransform(QTransform.fromTranslate(s.pos().x(), s.pos().y()))
        s.paint(rec, None, None)
        for g in _graphics(rec.items, flip=False):
            body.append(g[:-1] + " (uuid %s))" % _uid())
    date = info.get("date", "") or datetime.date.today().isoformat()
    tb = ['(title %s)' % _q(info.get("title", "") or sheet.name), '(date %s)' % _q(date)]
    if info.get("number"):
        tb.append('(rev %s)' % _q(info["number"]))
    if info.get("school"):
        tb.append('(company %s)' % _q(info["school"]))
    comments = [("%s: %s" % (tr("tb_class"), info["class"])) if info.get("class") else "",
                ("%s: %s" % (tr("tb_author"), info["author"])) if info.get("author") else "",
                sheet.name]
    for i, ctext in enumerate(comments):
        if ctext:
            tb.append('(comment %d %s)' % (i + 1, _q(ctext)))
    paper = PAPER.get(sheet.fmt, "A4")
    out = ['(kicad_sch (version %s) (generator "schemacad") (generator_version %s)' % (
        KICAD_VERSION, _q(APP_VERSION)),
        '  (uuid %s)' % root,
        '  (paper %s%s)' % (_q(paper), "" if sheet.orient == "L" else " portrait"),
        '  (title_block %s)' % " ".join(tb),
        '  (lib_symbols\n    %s)' % "\n    ".join(libs.values())]
    out += ["  " + b for b in body]
    out.append('  (sheet_instances (path "/" (page "1"))))')
    return "\n".join(out) + "\n"


def export_kicad(sheets, path):
    """Scrive uno schema KiCad per foglio. Restituisce i percorsi scritti."""
    out = []
    paths = sheet_paths(path, sheets, ".kicad_sch")
    for sh, p in zip(sheets, paths):
        name = os.path.splitext(os.path.basename(p))[0]
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(to_kicad_sch(sh, name))
        out.append(p)
    return out
