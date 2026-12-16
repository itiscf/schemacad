"""Simboli cartoon del livello Scuola elementare (SPEC §5.3).

Disegni colorati, con linee spesse, riconoscibili come gli oggetti reali (non IEC 60617).
Ogni simbolo ha due morsetti su multipli di 5 mm, quindi sulla griglia in ogni rotazione.
Stato di simulazione usato dai disegni:
  - "on"  : carico alimentato (lampadina accesa, ventilatore che gira, cicalino che suona,
            luce rotante che lampeggia);
  - "dir" : verso di rotazione del ventilatore (+1 / −1);
  - "act" : pulsante premuto / interruttore chiuso.
"""
import math

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPolygonF, QRadialGradient

from .render import RenderFlags
from .symbols import SymbolDef, Term, reg

W = 0.5            # spessore dei contorni cartoon
LEAD_W = 0.6       # spessore dei terminali
GOLD = "#ffca28"


def _dot(sp, x, y):
    """Morsetto ben visibile (pallino dorato)."""
    sp.circle(x, y, 1.1, fill=GOLD, lw=0.3)


def _phase():
    return RenderFlags.anim_t


# ---------------------------------------------------------------------------
# Batteria
# ---------------------------------------------------------------------------

def d_battery(sp, pr, st):
    sp.line(0, -15, 0, -12.5, w=LEAD_W)
    sp.line(0, 11, 0, 15, w=LEAD_W)
    sp.rrect(-2.5, -12.8, 5, 3, 0.8, fill="#cfd8dc", lw=W)          # polo positivo
    sp.rrect(-6.5, -10, 13, 21, 2.2, fill="#37474f", lw=W)          # corpo
    band = QPainterPath()
    band.addRoundedRect(QRectF(-6.5, -10, 13, 8), 2.2, 2.2)
    sq = QPainterPath()
    sq.addRect(QRectF(-6.5, -6, 13, 4))
    sp.path(band.united(sq), fill="#ffb300", lw=W)                   # fascia colorata
    sp.line(-4.6, -7.5, -4.6, 8, w=0.5, color=QColor(255, 255, 255, 90))   # riflesso
    white = QColor("#ffffff")
    sp.text(0, -6, "+", 5.0, (0, 0), bold=True, color=QColor("#3e2723"))
    sp.text(0, 7.4, "−", 5.0, (0, 0), bold=True, color=white)
    # faccina
    for ex in (-2.2, 2.2):
        sp.circle(ex, 0.6, 1.1, fill=white, lw=0)
        sp.circle(ex + 0.2, 0.8, 0.5, fill="#000000", lw=0)
    sp.arc(-2, 1.0, 4, 2.6, 200, 140, lw=0.35)
    _dot(sp, 0, -15)
    _dot(sp, 0, 15)


# ---------------------------------------------------------------------------
# Comandi
# ---------------------------------------------------------------------------

def d_button(sp, pr, st):
    pressed = bool(st.get("act"))
    sp.line(-15, 0, -9, 0, w=LEAD_W)
    sp.line(9, 0, 15, 0, w=LEAD_W)
    sp.rrect(-11, 0.6, 22, 5, 1.5, fill="#78909c", lw=W)            # base
    by = -1.7 if pressed else -6.0                                    # barretta di contatto
    # molla tra base e barretta
    y0, y1 = 0.6, by + 1.0
    n = 5
    pts = [(0, y0)]
    for i in range(1, n * 2):
        pts.append((1.4 if i % 2 else -1.4, y0 + (y1 - y0) * i / (n * 2)))
    pts.append((0, y1))
    sp.poly(pts, w=0.3)
    for x in (-8, 8):
        sp.rrect(x - 1.6, -0.8, 3.2, 1.6, 0.5, fill=GOLD, lw=0.3)    # contatti
    sp.rrect(-10, by - 1.0, 20, 2.0, 0.8, fill="#cfd8dc", lw=W)
    sp.line(0, by - 1.0, 0, by - 3.6, w=1.2)
    sp.rrect(-5.5, by - 8.6, 11, 5.2, 2.5, fill="#e53935", lw=W)    # pulsante rosso
    sp.line(-3.6, by - 7.4, -1.0, by - 7.4, w=0.5, color=QColor(255, 255, 255, 150))
    _dot(sp, -15, 0)
    _dot(sp, 15, 0)


def d_switch(sp, pr, st):
    closed = bool(st.get("act"))
    sp.line(-15, 0, -9, 0, w=LEAD_W)
    sp.line(9, 0, 15, 0, w=LEAD_W)
    sp.rrect(-12, 0.8, 24, 4.6, 1.5, fill="#a1887f", lw=W)          # base di legno
    sp.rrect(-11, -2.6, 4, 3.6, 0.6, fill=GOLD, lw=0.35)             # cerniera
    sp.rrect(4.4, -3.2, 1.1, 4.2, 0.4, fill=GOLD, lw=0.3)            # morsetto a pinza
    sp.rrect(7.0, -3.2, 1.1, 4.2, 0.4, fill=GOLD, lw=0.3)
    px, py = -9.0, -1.2
    a = 0.0 if closed else math.radians(-40)
    L = 16.0
    ex, ey = px + L * math.cos(a), py + L * math.sin(a)
    sp.line(px, py, ex, ey, w=1.9)                                    # lama (contorno)
    sp.line(px, py, ex, ey, w=1.1, color=QColor("#cfd8dc"))
    kx, ky = px + (L + 2.6) * math.cos(a), py + (L + 2.6) * math.sin(a)
    sp.ellipse(kx, ky, 2.6, 1.8, fill="#e53935", lw=W, angle=math.degrees(a))   # manopola
    sp.circle(px, py, 0.8, fill="#455a64", lw=0)
    _dot(sp, -15, 0)
    _dot(sp, 15, 0)


# ---------------------------------------------------------------------------
# Carichi
# ---------------------------------------------------------------------------

def _two_leads(sp, y_top, x_top=3.0):
    sp.poly([(-x_top, y_top), (-5, y_top + 1.6), (-5, 15)], w=LEAD_W)
    sp.poly([(x_top, y_top), (5, y_top + 1.6), (5, 15)], w=LEAD_W)
    _dot(sp, -5, 15)
    _dot(sp, 5, 15)


def d_bulb(sp, pr, st):
    on = bool(st.get("on"))
    cy = -4.0
    if on:
        g = QRadialGradient(QPointF(0, cy), 15)
        g.setColorAt(0.0, QColor(255, 235, 59, 200))
        g.setColorAt(0.55, QColor(255, 235, 59, 90))
        g.setColorAt(1.0, QColor(255, 235, 59, 0))
        sp.circle(0, cy, 15, fill=QBrush(g), lw=0)
        for i in range(8):
            ang = math.radians(i * 45 + 22.5)
            c, s = math.cos(ang), math.sin(ang)
            if s > 0.6:
                continue  # niente raggi verso lo zoccolo
            sp.line(10.5 * c, cy + 10.5 * s, 13.5 * c, cy + 13.5 * s, w=0.7,
                    color=QColor("#ff8f00"))
    glass = QPainterPath()
    glass.addEllipse(QPointF(0, cy), 8, 8)
    neck = QPainterPath()
    neck.addPolygon(QPolygonF([QPointF(-4.5, 1.5), QPointF(4.5, 1.5), QPointF(3.6, 5.5),
                                QPointF(-3.6, 5.5)]))
    sp.path(glass.united(neck), fill="#fff176" if on else "#e3f2fd", lw=W)
    if not on:
        sp.arc(-6, cy - 6, 6, 6, 100, 70, lw=0.6)   # riflesso sul vetro
    fil = QColor("#ff6f00") if on else QColor("#757575")
    sp.line(-2, 5, -2, -2, w=0.35, color=fil)
    sp.line(2, 5, 2, -2, w=0.35, color=fil)
    zig = [(-2, -2)] + [(-2 + 4 * i / 6, -2 - (1.2 if i % 2 else 0)) for i in range(1, 6)] + [(2, -2)]
    sp.poly(zig, w=0.45 if on else 0.35)
    sp.rrect(-4.2, 5.4, 8.4, 6, 1.0, fill="#9e9e9e", lw=W)          # zoccolo a vite
    for y in (7.4, 9.4):
        sp.line(-4.2, y, 4.2, y, w=0.3)
    _two_leads(sp, 11.4)


def d_fan(sp, pr, st):
    on = bool(st.get("on"))
    cy = -3.0
    sp.rrect(-8, 10, 16, 3.6, 1.5, fill="#1e88e5", lw=W)            # base
    sp.rrect(-1.2, 6.5, 2.4, 3.8, 0.6, fill="#90a4ae", lw=0.35)      # asta
    sp.circle(0, cy, 10.8, fill="#e1f5fe", lw=W)                      # griglia di protezione
    a0 = 0.0
    if on:
        a0 = (_phase() * 720.0 * (st.get("dir") or 1)) % 360.0     # 2 giri al secondo
    for k in range(3):
        ang = a0 + 120 * k + 90
        r = math.radians(ang)
        sp.ellipse(5.0 * math.cos(r), cy + 5.0 * math.sin(r), 5.2, 2.4, fill="#4dd0e1",
                   lw=0.4, angle=ang)
    sp.circle(0, cy, 2.0, fill="#546e7a", lw=0.4)
    if on:
        for rr, span in ((12.6, 50), (14.2, 35)):
            sp.arc(-rr, cy - rr, 2 * rr, 2 * rr, 20, span, lw=0.45)
            sp.arc(-rr, cy - rr, 2 * rr, 2 * rr, 200, span, lw=0.45)
    sp.line(-5, 13.6, -5, 15, w=LEAD_W)
    sp.line(5, 13.6, 5, 15, w=LEAD_W)
    _dot(sp, -5, 15)
    _dot(sp, 5, 15)


def d_buzzer(sp, pr, st):
    on = bool(st.get("on"))
    sp.circle(0, 0, 8, fill="#212121", lw=W)
    sp.circle(0, 0, 5.4, fill="#424242", lw=0.3)
    sp.circle(0, 0, 1.5, fill="#000000", lw=0)
    sp.arc(-6.6, -6.6, 13.2, 13.2, 110, 60, lw=0.5)   # riflesso (con il colore del contorno)
    if on:
        red = QColor("#e53935")
        n = int(_phase() * 6) % 3 + 1                   # onde che si allargano
        for i in range(n):
            rr = 10 + 2.6 * i
            for start in (-35, 145):
                sp._geo(0.6, color=red)
                sp.p.drawArc(QRectF(-rr, -rr, 2 * rr, 2 * rr), int(start * 16), int(70 * 16))
        sp.text(0, -11.5, "bzz!", 3.0, (0, 0), bold=True, color=red)
    _two_leads(sp, 7.0, 3.2)


def d_beacon(sp, pr, st):
    """Luce rotante lampeggiante arancione: il riflettore gira 1,5 volte al secondo."""
    on = bool(st.get("on"))
    cy = -2.0
    a = math.radians(_phase() * 540.0) if on else 0.0
    sa, ca = math.sin(a), math.cos(a)
    if on:
        # fascio di luce verso il lato in cui guarda il riflettore
        if abs(sa) > 0.15:
            reach = 20.0 * sa
            beam = QPainterPath()
            beam.addPolygon(QPolygonF([QPointF(0, cy - 1.2), QPointF(0, cy + 1.2),
                                       QPointF(reach, cy + 5.5), QPointF(reach, cy - 7.5)]))
            sp.path(beam, fill=QColor(255, 167, 38, int(40 + 90 * abs(sa))), lw=0)
        # lampo quando il riflettore guarda verso di noi
        if ca > 0.3:
            g = QRadialGradient(QPointF(0, cy), 14)
            g.setColorAt(0.0, QColor(255, 183, 77, int(230 * ca)))
            g.setColorAt(0.5, QColor(255, 152, 0, int(110 * ca)))
            g.setColorAt(1.0, QColor(255, 152, 0, 0))
            sp.circle(0, cy, 14, fill=QBrush(g), lw=0)
    dome = QPainterPath()
    dome.addEllipse(QPointF(0, cy), 6, 7)
    low = QPainterPath()
    low.addRect(QRectF(-6, cy, 12, 9))
    flash = on and ca > 0.3
    sp.path(dome.united(low), fill="#ffb300" if flash else ("#fb8c00" if on else "#ffcc80"),
            lw=W)
    if on and ca > -0.2:
        # riflettore che gira dentro la cupola
        x = 4.0 * sa
        sp.rrect(x - 1.4, cy - 4.5, 2.8, 9, 1.2, fill="#fff59d", lw=0)
    sp.line(-3.8, cy - 3.0, -3.8, cy + 4.0, w=0.6, color=QColor(255, 255, 255, 140))  # riflesso
    sp.rrect(-8, 7, 16, 5, 1.5, fill="#424242", lw=W)                # base
    sp.line(-6, 9.5, 6, 9.5, w=0.3, color=QColor("#9e9e9e"))
    sp.line(-5, 12, -5, 15, w=LEAD_W)
    sp.line(5, 12, 5, 15, w=LEAD_W)
    _dot(sp, -5, 15)
    _dot(sp, 5, 15)


# ---------------------------------------------------------------------------
# Registrazione
# ---------------------------------------------------------------------------

def _kreg(sd, animated=False, auto_key=False):
    sd.kids = True
    sd.animated = animated
    sd.auto_key = auto_key
    return reg(sd)


_V = [Term("1", -15, 0, ""), Term("2", 15, 0, "")]       # comandi: morsetti a sinistra e a destra
_B = [Term("1", -5, 15, ""), Term("2", 5, 15, "")]       # carichi: due morsetti in basso

_kreg(SymbolDef("k_battery", "Batteria", "Battery", "B", d_battery,
                [Term("+", 0, -15, ""), Term("-", 0, 15, "")], (-7, -15, 14, 30),
                label_at=(8.5, 0)))
_kreg(SymbolDef("k_button", "Pulsante", "Push button", "S", d_button, _V, (-15, -15, 30, 21),
                label_at=(0, 7.5), label_dir=(0, 1)), auto_key=True)
_kreg(SymbolDef("k_switch", "Interruttore", "Switch", "S", d_switch, _V, (-15, -16, 30, 22),
                label_at=(0, 7.5), label_dir=(0, 1)), auto_key=True)
_kreg(SymbolDef("k_bulb", "Lampadina", "Light bulb", "H", d_bulb, _B, (-9, -12.5, 18, 27.5),
                label_at=(10, -4)))
_kreg(SymbolDef("k_fan", "Ventilatore", "Fan", "M", d_fan, _B, (-11.5, -14.5, 23, 29.5),
                label_at=(12.5, -3)), animated=True)
_kreg(SymbolDef("k_buzzer", "Cicalino", "Buzzer", "HA", d_buzzer, _B, (-9, -9, 18, 24),
                label_at=(13.5, 0)), animated=True)
_kreg(SymbolDef("k_beacon", "Luce rotante", "Rotating beacon", "H", d_beacon, _B,
                (-8, -9, 16, 24), label_at=(10, 0)), animated=True)

# (chiave categoria, simbolo icona, [(id simbolo, preset props, nome it, nome en)])
KIDS_CATEGORIES = [
    ("cat_k_battery", ("k_battery", {}), [
        ("k_battery", {}, None, None),
    ]),
    ("cat_k_commands", ("k_button", {}), [
        ("k_button", {}, None, None),
        ("k_switch", {}, None, None),
    ]),
    ("cat_k_loads", ("k_bulb", {}), [
        ("k_bulb", {}, None, None),
        ("k_fan", {}, None, None),
        ("k_buzzer", {}, None, None),
        ("k_beacon", {}, None, None),
    ]),
]
