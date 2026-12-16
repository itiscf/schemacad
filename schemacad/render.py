"""Primitive di disegno indipendenti dalla risoluzione (schermo, stampa, PDF).

Unità: 1 unità di scena = 1 mm.
Il testo è disegnato come percorso vettoriale, così ha la stessa dimensione
sullo schermo, in stampa e nel PDF.
"""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QFontMetricsF, QPainter,
                           QPainterPath, QPen, QTransform)

LINE_W = 0.35
THIN_W = 0.25
WIRE_W = 0.35

INK = QColor(20, 20, 20)
SEL = QColor(21, 101, 192)
TERM_FREE = QColor(200, 40, 40)
GHOST = QColor(21, 101, 192, 150)


KIDS_WIRE_W = 0.8      # fili più spessi nel livello Scuola elementare
KIDS_CURRENT_W = 1.5


class RenderFlags:
    """Stato globale di rendering (es. stampa: niente griglia né marcatori)."""
    printing = False
    simulating = False
    kids = False        # livello Scuola elementare
    anim_t = 0.0        # tempo delle animazioni (s), avanza solo durante la prova


_TEXT_CACHE = {}
_BASE_PX = 100.0


def _font(bold):
    f = QFont("Arial")
    f.setPixelSize(int(_BASE_PX))
    f.setBold(bold)
    return f


def text_path(s, size, bold=False):
    """Restituisce (path, larghezza, altezza_maiuscole) per un testo alto `size` mm."""
    key = (s, round(size, 3), bold)
    hit = _TEXT_CACHE.get(key)
    if hit:
        return hit
    f = _font(bold)
    fm = QFontMetricsF(f)
    k = size / fm.capHeight()
    path = QPainterPath()
    path.addText(0, 0, f, s)
    path = QTransform.fromScale(k, k).map(path)
    res = (path, fm.horizontalAdvance(s) * k, fm.capHeight() * k)
    if len(_TEXT_CACHE) > 5000:
        _TEXT_CACHE.clear()
    _TEXT_CACHE[key] = res
    return res


def text_size(s, size, bold=False):
    _, w, h = text_path(s, size, bold)
    return w, h


def draw_text(p: QPainter, x, y, s, size=2.5, h="l", v="m", bold=False, color=INK):
    """Disegna testo con allineamento orizzontale h (l/c/r) e verticale v (t/m/b)."""
    if not s:
        return
    if hasattr(p, "record_text"):      # esportazione (export.Recorder): testo vero, non contorni
        p.record_text(x, y, s, size, h, v, bold)
        return
    lines = str(s).split("\n")
    lh = size * 1.6
    total = lh * (len(lines) - 1)
    if v == "m":
        y0 = y - total / 2
    elif v == "b":
        y0 = y - total
    else:
        y0 = y
    for i, line in enumerate(lines):
        path, w, cap = text_path(line, size, bold)
        dx = 0 if h == "l" else (-w / 2 if h == "c" else -w)
        dy = cap / 2 if v == "m" else (cap if v == "t" else 0)
        p.save()
        p.translate(x + dx, y0 + i * lh + dy)
        p.fillPath(path, color)
        p.restore()


def align_for(dx, dy):
    """Allineamento del testo per un verso (dx,dy) già trasformato."""
    if dx > 0.5:
        return "l", "m"
    if dx < -0.5:
        return "r", "m"
    if dy > 0.5:
        return "c", "t"
    if dy < -0.5:
        return "c", "b"
    return "c", "m"


def symbol_transform(rot, mirror):
    t = QTransform()
    if mirror:
        t = QTransform.fromScale(-1, 1)
    return t * QTransform().rotate(90 * (rot % 4))


class SymPainter:
    """Disegna in coordinate locali del simbolo applicando rotazione/specchiatura.

    La geometria segue la trasformazione; i testi restano sempre diritti.
    """

    def __init__(self, painter: QPainter, T: QTransform, color=INK, wscale=1.0):
        self.p = painter
        self.wscale = wscale
        self.T = T
        self.color = color
        self.base = painter.transform()
        self.geo = T * self.base

    # -- stile ---------------------------------------------------------------
    def _pen(self, w=None, dash=False, color=None):
        pen = QPen(color or self.color, (w or LINE_W) * self.wscale)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        if dash:
            pen.setStyle(Qt.CustomDashLine)
            pen.setDashPattern([4, 3])
        return pen

    def _geo(self, w=None, dash=False, fill=None, color=None):
        self.p.setTransform(self.geo)
        self.p.setPen(self._pen(w, dash, color) if w != 0 else Qt.NoPen)
        if fill is None:
            self.p.setBrush(Qt.NoBrush)
        elif isinstance(fill, QBrush):
            self.p.setBrush(fill)
        else:
            self.p.setBrush(QBrush(QColor(fill)))

    # -- geometria -------------------------------------------------------------
    def line(self, x1, y1, x2, y2, w=None, dash=False, color=None):
        self._geo(w, dash, color=color)
        self.p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def poly(self, pts, closed=False, fill=None, w=None, dash=False):
        self._geo(w, dash, fill)
        qp = [QPointF(x, y) for x, y in pts]
        if closed:
            self.p.drawPolygon(qp)
        else:
            self.p.drawPolyline(qp)

    def rect(self, x, y, w, h, fill=None, dash=False, lw=None):
        self._geo(lw, dash, fill)
        self.p.drawRect(QRectF(x, y, w, h))

    def circle(self, cx, cy, r, fill=None, lw=None):
        self._geo(lw, False, fill)
        self.p.drawEllipse(QPointF(cx, cy), r, r)

    def arc(self, x, y, w, h, start, span, lw=None):
        self._geo(lw)
        self.p.drawArc(QRectF(x, y, w, h), int(start * 16), int(span * 16))

    def rrect(self, x, y, w, h, r, fill=None, lw=None, color=None):
        """Rettangolo arrotondato (w=0 come lw: senza contorno)."""
        self._geo(lw, False, fill, color)
        self.p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    def ellipse(self, cx, cy, rx, ry, fill=None, lw=None, angle=0.0, color=None):
        self._geo(lw, False, fill, color)
        if angle:
            self.p.setTransform(QTransform().translate(cx, cy).rotate(angle) * self.geo)
            self.p.drawEllipse(QPointF(0, 0), rx, ry)
        else:
            self.p.drawEllipse(QPointF(cx, cy), rx, ry)

    def path(self, path, fill=None, lw=None, color=None):
        self._geo(lw, False, fill, color)
        self.p.drawPath(path)

    def cross(self, x, y, s, lw=None):
        self.line(x - s, y - s, x + s, y + s, lw)
        self.line(x - s, y + s, x + s, y - s, lw)

    # -- testo -----------------------------------------------------------------
    def text(self, x, y, s, size=2.5, d=(0, 0), bold=False, color=None, upright=True):
        """Testo ancorato al punto locale (x,y), che si estende nel verso locale d."""
        if upright:
            pt = self.T.map(QPointF(x, y))
            o = self.T.map(QPointF(0, 0))
            dv = self.T.map(QPointF(d[0], d[1])) - o
            h, v = align_for(dv.x(), dv.y())
            self.p.setTransform(self.base)
            draw_text(self.p, pt.x(), pt.y(), s, size, h, v, bold, color or self.color)
        else:
            self.p.setTransform(self.geo)
            h, v = align_for(d[0], d[1])
            draw_text(self.p, x, y, s, size, h, v, bold, color or self.color)

    def finish(self):
        self.p.setTransform(self.base)
