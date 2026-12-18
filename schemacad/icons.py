"""Icone disegnate al volo (nessun file esterno)."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

from .items import paint_symbol
from .render import draw_text
from .symbols import LIB

_cache = {}
DARK = QColor(40, 44, 52)
BLUE = QColor(21, 101, 192)


def symbol_icon(sid, preset=None, size=48):
    key = ("sym", sid, tuple(sorted((preset or {}).items())), size)
    if key in _cache:
        return _cache[key]
    sym = LIB[sid]
    props = sym.default_props()
    props.update(preset or {})
    bb = sym.bbox(props)
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    m = 3
    k = min((size - 2 * m) / max(bb.width(), 1), (size - 2 * m) / max(bb.height(), 1))
    k = min(k, 2.6)
    p.translate(size / 2, size / 2)
    p.scale(k, k)
    p.translate(-bb.center())
    # linee un po' più spesse nelle icone piccole
    paint_symbol(p, sym, props, "", 0, False, None, DARK, show_labels=False,
                 wscale=max(1.0, 1.5 / (0.35 * k)))
    p.end()
    ic = QIcon(pm)
    _cache[key] = ic
    return ic


def _canvas(size=32):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    return pm, p


def _pen(w=2.0, c=DARK):
    pen = QPen(c, w)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def _speaker(muted):
    """Altoparlante: con le onde (suoni attivi) o con la X rossa (suoni spenti)."""
    pm, p = _canvas(32)
    p.setPen(_pen(1.6))
    p.setBrush(QBrush(QColor(84, 110, 122)))
    p.drawPolygon(QPolygonF([QPointF(4, 12), QPointF(10, 12), QPointF(17, 5), QPointF(17, 27),
                             QPointF(10, 20), QPointF(4, 20)]))
    if muted:
        p.setPen(_pen(3.0, QColor(211, 47, 47)))
        p.drawLine(QPointF(21, 11), QPointF(29, 21))
        p.drawLine(QPointF(29, 11), QPointF(21, 21))
    else:
        p.setPen(_pen(2.2, QColor(46, 125, 50)))
        p.setBrush(Qt.NoBrush)
        for r in (5.0, 9.5):
            p.drawArc(QRectF(17 - r, 16 - r, 2 * r, 2 * r), -50 * 16, 100 * 16)
    p.end()
    return pm


def tool_icon(name):
    if name in _cache:
        return _cache[name]
    if name == "sound":
        # pulsante a due stati: onde quando i suoni sono attivi, X rossa quando sono spenti
        ic = QIcon()
        ic.addPixmap(_speaker(False), QIcon.Normal, QIcon.On)
        ic.addPixmap(_speaker(True), QIcon.Normal, QIcon.Off)
        _cache[name] = ic
        return ic
    pm, p = _canvas(32)
    p.setPen(_pen())
    p.setBrush(Qt.NoBrush)
    if name == "select":
        poly = QPolygonF([QPointF(9, 4), QPointF(9, 26), QPointF(14, 21), QPointF(18, 29),
                          QPointF(21, 27.5), QPointF(17, 20), QPointF(24, 20)])
        p.setBrush(QBrush(QColor(255, 255, 255)))
        p.drawPolygon(poly)
    elif name == "wire":
        p.setPen(_pen(2.4, BLUE))
        p.drawPolyline([QPointF(5, 27), QPointF(5, 14), QPointF(27, 14), QPointF(27, 5)])
        p.setBrush(QBrush(DARK))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(5, 27), 3, 3)
        p.drawEllipse(QPointF(27, 5), 3, 3)
    elif name == "junction":
        p.drawLine(4, 16, 28, 16)
        p.drawLine(16, 16, 16, 28)
        p.setBrush(QBrush(DARK))
        p.drawEllipse(QPointF(16, 16), 3.5, 3.5)
    elif name == "text":
        draw_text(p, 16, 17, "A", 17, "c", "m", True, DARK)
    elif name == "line":
        p.drawLine(5, 27, 27, 5)
    elif name == "rect":
        p.drawRect(QRectF(5, 8, 22, 16))
    elif name == "ellipse":
        p.drawEllipse(QRectF(4, 8, 24, 16))
    elif name == "rotate":
        p.drawArc(QRectF(6, 6, 20, 20), 90 * 16, 270 * 16)
        p.setBrush(QBrush(DARK))
        p.drawPolygon(QPolygonF([QPointF(16, 2), QPointF(22, 6), QPointF(16, 10)]))
    elif name == "mirror":
        p.setPen(_pen(1.4))
        p.drawLine(16, 3, 16, 29)
        p.setPen(_pen(2))
        p.setBrush(QBrush(DARK))
        p.drawPolygon(QPolygonF([QPointF(13, 8), QPointF(13, 24), QPointF(4, 24)]))
        p.setBrush(Qt.NoBrush)
        p.drawPolygon(QPolygonF([QPointF(19, 8), QPointF(19, 24), QPointF(28, 24)]))
    elif name == "delete":
        p.setPen(_pen(3, QColor(198, 40, 40)))
        p.drawLine(8, 8, 24, 24)
        p.drawLine(8, 24, 24, 8)
    elif name == "grid":
        p.setPen(_pen(3))
        for x in (7, 16, 25):
            for y in (7, 16, 25):
                p.drawPoint(x, y)
    elif name == "snap":
        p.setPen(_pen(1.2, QColor(120, 120, 120)))
        for x in (6, 16, 26):
            p.drawLine(x, 4, x, 28)
            p.drawLine(4, x, 28, x)
        p.setPen(_pen(2.4, QColor(0, 150, 60)))
        p.drawRect(QRectF(12, 12, 8, 8))
    elif name in ("zoom_in", "zoom_out", "zoom_fit"):
        p.drawEllipse(QRectF(4, 4, 18, 18))
        p.setPen(_pen(3.2))
        p.drawLine(19, 19, 28, 28)
        p.setPen(_pen(2))
        if name == "zoom_fit":
            p.drawRect(QRectF(9, 9, 8, 8))
        else:
            p.drawLine(9, 13, 17, 13)
            if name == "zoom_in":
                p.drawLine(13, 9, 13, 17)
    elif name == "new":
        _page(p)
    elif name == "open":
        p.setBrush(QBrush(QColor(255, 213, 79)))
        path = QPainterPath()
        path.moveTo(3, 8)
        path.lineTo(12, 8)
        path.lineTo(14, 11)
        path.lineTo(29, 11)
        path.lineTo(29, 26)
        path.lineTo(3, 26)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "save":
        p.setBrush(QBrush(QColor(66, 133, 244)))
        p.drawRoundedRect(QRectF(4, 4, 24, 24), 2, 2)
        p.setBrush(QBrush(QColor(255, 255, 255)))
        p.drawRect(QRectF(9, 4, 14, 9))
        p.drawRect(QRectF(8, 18, 16, 10))
    elif name == "print":
        p.setBrush(QBrush(QColor(255, 255, 255)))
        p.drawRect(QRectF(9, 3, 14, 9))
        p.setBrush(QBrush(QColor(144, 164, 174)))
        p.drawRoundedRect(QRectF(3, 12, 26, 11), 2, 2)
        p.setBrush(QBrush(QColor(255, 255, 255)))
        p.drawRect(QRectF(9, 19, 14, 10))
    elif name == "pdf":
        _page(p)
        draw_text(p, 16, 21, "PDF", 5.5, "c", "m", True, QColor(198, 40, 40))
    elif name == "undo" or name == "redo":
        if name == "redo":
            p.translate(32, 0)
            p.scale(-1, 1)
        p.drawArc(QRectF(8, 8, 18, 16), 90 * 16, -200 * 16)
        p.setBrush(QBrush(DARK))
        p.drawPolygon(QPolygonF([QPointF(4, 8), QPointF(12, 3), QPointF(12, 13)]))
    elif name == "sheet_add":
        _page(p)
        p.setPen(_pen(3, QColor(0, 150, 60)))
        p.drawLine(16, 13, 16, 25)
        p.drawLine(10, 19, 22, 19)
    elif name == "sim_start":
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor(46, 160, 67)))
        p.drawPolygon(QPolygonF([QPointF(8, 4), QPointF(28, 16), QPointF(8, 28)]))
    elif name == "sim_pause":
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor(245, 166, 35)))
        p.drawRect(QRectF(7, 5, 6, 22))
        p.drawRect(QRectF(19, 5, 6, 22))
    elif name == "sim_stop":
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor(211, 47, 47)))
        p.drawRect(QRectF(6, 6, 20, 20))
    elif name == "props":
        p.drawRect(QRectF(5, 5, 22, 22))
        for y in (11, 16, 21):
            p.drawLine(9, y, 23, y)
    p.end()
    ic = QIcon(pm)
    _cache[name] = ic
    return ic


def _page(p):
    p.setBrush(QBrush(QColor(255, 255, 255)))
    path = QPainterPath()
    path.moveTo(7, 3)
    path.lineTo(20, 3)
    path.lineTo(26, 9)
    path.lineTo(26, 29)
    path.lineTo(7, 29)
    path.closeSubpath()
    p.drawPath(path)
    p.drawLine(20, 3, 20, 9)
    p.drawLine(20, 9, 26, 9)


def app_icon_pixmap(size=256):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 64.0
    p.scale(s, s)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(QColor(21, 101, 192)))
    p.drawRoundedRect(QRectF(2, 2, 60, 60), 12, 12)
    pen = QPen(QColor(255, 255, 255), 3.2)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    # contatto NA + bobina stilizzati
    p.drawLine(QPointF(20, 10), QPointF(20, 22))
    p.drawLine(QPointF(20, 34), QPointF(20, 54))
    p.drawLine(QPointF(20, 34), QPointF(12, 20))
    p.drawLine(QPointF(20, 54), QPointF(44, 54))
    p.drawLine(QPointF(44, 54), QPointF(44, 42))
    p.drawRect(QRectF(36, 26, 16, 16))
    p.drawLine(QPointF(44, 26), QPointF(44, 10))
    p.setBrush(QBrush(QColor(255, 213, 79)))
    p.setPen(Qt.NoPen)
    p.drawEllipse(QPointF(20, 54), 3.2, 3.2)
    p.end()
    return pm


def app_icon():
    ic = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(app_icon_pixmap(s))
    return ic
