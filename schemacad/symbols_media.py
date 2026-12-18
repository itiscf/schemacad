"""Simboli del livello Scuola media (SPEC §6.2).

Aspetto tecnico ma non professionale: disegni al tratto come nei libri di tecnologia, con
pochi colori (corpo delle pile, colore del LED, bande della resistenza) e morsetti a pallino.
Tutti i morsetti sono su multipli di 5 mm.

Stato di simulazione usato dai disegni:
  - "act"  : pulsante premuto;
  - "pos"  : posizione dei comandi a più posizioni (indice);
  - "on", "lvl" (0..1), "dir" (+1/−1) : carichi alimentati;
  - "burnt": LED bruciato;
  - "hg", "remain", "flip", "out" : temporizzatori (sabbia scesa 0..1, secondi che mancano,
    capovolgimento della clessidra, uscita attivata).
"""
import math

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPolygonF, QRadialGradient

from . import i18n
from .render import RenderFlags
from .symbols import PropDef, SymbolDef, Term, hourglass, reg

LW = 0.35          # tratto normale
BW = 0.5           # lame dei contatti
WHITE = "#ffffff"


def _num(x):
    """Numero con la virgola in italiano (6 → "6", 1.5 → "1,5")."""
    s = ("%.1f" % x).rstrip("0").rstrip(".")
    return s.replace(".", ",") if i18n.language() == "it" else s


def _tdot(sp, x, y):
    """Punto di contatto (pallino aperto)."""
    sp.circle(x, y, 0.8, fill=WHITE, lw=0.3)


# ---------------------------------------------------------------------------
# Alimentazione
# ---------------------------------------------------------------------------

def _energy(sp, st, bolt, out_lead, in_lead):
    """Sorgente che eroga corrente: fulmine che pulsa e pallini che escono dal + e
    rientrano dal − (verso convenzionale della corrente)."""
    if not st.get("on"):
        return
    t = RenderFlags.anim_t
    pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.5)
    bx, by = bolt
    k = 0.85 + 0.25 * pulse
    pts = [(0.6, -3.6), (-1.6, 0.4), (-0.1, 0.4), (-0.8, 3.6), (1.7, -0.7), (0.2, -0.7),
           (1.4, -3.6)]
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(bx + k * x, by + k * y) for x, y in pts]))
    path.closeSubpath()
    sp.path(path, fill=QColor(255, 214, 0, int(150 + 105 * pulse)), lw=0.25,
            color=QColor("#e65100"))
    rev = st.get("dir", 1) < 0
    for (x0, y0), (x1, y1) in (out_lead, in_lead):
        if rev:
            (x0, y0), (x1, y1) = (x1, y1), (x0, y0)
        for i in range(3):
            f = (t * 1.2 + i / 3.0) % 1.0
            sp.circle(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, 0.55, fill="#ff9800", lw=0)


PSU_VOLTS = [("5", "5 V", "5 V"), ("9", "9 V", "9 V"), ("12", "12 V", "12 V")]


def d_psu(sp, pr, st):
    v = pr.get("v", "12")
    sp.rrect(-10, -10, 20, 20, 1.5, fill="#eceff1", lw=LW)
    # cavo e spina verso la rete
    sp.line(-10, 0, -13.5, 0)
    sp.rect(-16.5, -1.6, 3, 3.2, fill="#616161", lw=0.25)
    sp.line(-16.5, -0.8, -18, -0.8, w=0.4)
    sp.line(-16.5, 0.8, -18, 0.8, w=0.4)
    sp.text(0, -6.3, "230 V~", 2.0, (0, 0))
    sp.line(-6, -4, 6, -4, w=0.2)
    sp.text(-1, 0.6, "%s V" % v, 3.4, (0, 0), bold=True)
    sp.line(-4.5, 5.2, 2.5, 5.2, w=0.3)                       # simbolo della continua
    sp.line(-4.5, 6.6, -2.6, 6.6, w=0.3)
    sp.line(-1.5, 6.6, 0.4, 6.6, w=0.3)
    sp.line(1.5, 6.6, 2.5, 6.6, w=0.3)
    sp.text(7.6, -5, "+", 2.6, (0, 0), bold=True, color=QColor("#c62828"))
    sp.text(7.6, 5, "−", 2.6, (0, 0), bold=True, color=QColor("#1565c0"))
    sp.line(10, -5, 15, -5)
    sp.line(10, 5, 15, 5)
    _energy(sp, st, (13.5, -10.5), ((10, -5), (15, -5)), ((15, 5), (10, 5)))


def _cell(sp, y, w_long=8.0):
    """Elemento di pila: lineetta lunga (+) sopra, corta e spessa (−) sotto."""
    sp.line(-w_long / 2, y, w_long / 2, y, w=0.35)
    sp.line(-2, y + 1.8, 2, y + 1.8, w=0.9)


def _pack(sp, pr, fill, kind):
    n = int(pr.get("n", 1))
    sp.rrect(-6, -11, 12, 22, 1.5, fill=fill, lw=LW)
    if n == 1:
        ys = [-1.0]
    elif n == 2:
        ys = [-4.0, 1.5]
    else:
        ys = [-6.5, 2.5]
    sp.line(0, -15, 0, ys[0])
    for i, y in enumerate(ys):
        _cell(sp, y)
        if i + 1 < len(ys):
            nxt = ys[i + 1]
            sp.line(0, y + 1.8, 0, nxt, dash=n > 2, w=0.3)
    sp.line(0, ys[-1] + 1.8, 0, 15)
    sp.text(3.6, -13, "+", 2.3, (0, 0), bold=True, color=QColor("#c62828"))
    sp.text(3.6, 13.2, "−", 2.3, (0, 0), bold=True, color=QColor("#1565c0"))
    sp.text(0, 8.6, kind, 1.7, (0, 0))
    return ys


def _pack_anim(sp, st, ys):
    _energy(sp, st, (-9.5, -11.5), ((0, -11), (0, -15)), ((0, 15), (0, 11)))


def _pack_extra(cell_v):
    def f(pr, lang):
        n = int(pr.get("n", 1))
        if n == 1:
            return "%s V" % _num(cell_v)
        return "%d × %s V = %s V" % (n, _num(cell_v), _num(n * cell_v))
    return f


def d_aa(sp, pr, st):
    _pack_anim(sp, st, _pack(sp, pr, "#fff3e0", "AA"))


def d_li(sp, pr, st):
    _pack_anim(sp, st, _pack(sp, pr, "#e3f2fd", "Li"))


def d_gel(sp, pr, st):
    sp.rrect(-9, -10, 18, 20, 1.2, fill="#cfd8dc", lw=LW)
    sp.rect(-9, -10, 18, 4, fill="#90a4ae", lw=LW)
    for x in (-5, 5):
        sp.rect(x - 1.5, -12, 3, 2, fill="#bdbdbd", lw=0.3)   # poli
        sp.line(x, -12, x, -15)
    sp.text(-5, -8, "+", 2.4, (0, 0), bold=True, color=QColor("#c62828"))
    sp.text(5, -8, "−", 2.4, (0, 0), bold=True, color=QColor("#1565c0"))
    sp.text(0, 0.5, "12 V", 3.2, (0, 0), bold=True)
    sp.text(0, 5.6, "GEL", 2.0, (0, 0))
    _energy(sp, st, (12.5, -12), ((-5, -12), (-5, -15)), ((5, -15), (5, -12)))


# ---------------------------------------------------------------------------
# Interruttori
# ---------------------------------------------------------------------------

def _leads2(sp):
    """Morsetti a sinistra e a destra, punti di contatto a ±7."""
    sp.line(-15, 0, -7.8, 0)
    sp.line(7.8, 0, 15, 0)


def _leads3(sp):
    """Comune a sinistra, uscite 1 (in alto) e 2 (in basso) a destra."""
    sp.line(-15, 0, -7.8, 0)
    sp.line(7.8, -5, 15, -5)
    sp.line(7.8, 5, 15, 5)


def _blade(sp, x0, y0, x1, y1, closed, open_deg=-28.0):
    """Lama da (x0,y0) verso (x1,y1); aperta: ruotata di open_deg e un po' più corta."""
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    a = math.atan2(dy, dx)
    if not closed:
        a += math.radians(open_deg)
        L *= 0.92
    ex, ey = x0 + L * math.cos(a), y0 + L * math.sin(a)
    sp.line(x0, y0, ex, ey, w=BW)
    return ex, ey


def d_button(sp, pr, st):
    pressed = bool(st.get("act"))
    _leads2(sp)
    yb = -0.9 if pressed else -4.0
    sp.line(-7, yb, 7, yb, w=BW)
    sp.line(0, yb, 0, yb - 3.5, w=0.3)
    sp.rrect(-3.5, yb - 5.2, 7, 1.8, 0.6, fill="#ef5350", lw=0.3)
    _tdot(sp, -7, 0)
    _tdot(sp, 7, 0)


def d_switch(sp, pr, st):
    closed = bool(st.get("pos", 0))
    _leads2(sp)
    _blade(sp, -7, 0, 7, 0, closed)
    _tdot(sp, -7, 0)
    _tdot(sp, 7, 0)


def d_dev(sp, pr, st):
    pos = int(st.get("pos", 0))
    _leads3(sp)
    _blade(sp, -7, 0, 7, -5 if pos == 0 else 5, True)
    for x, y in ((-7, 0), (7, -5), (7, 5)):
        _tdot(sp, x, y)


COMM_POS = ["0", "1", "1+2", "2"]


def d_comm(sp, pr, st):
    pos = int(st.get("pos", 0))
    _leads3(sp)
    c1 = pos in (1, 2)
    c2 = pos in (2, 3)
    e1 = _blade(sp, -7, 0, 7, -5, c1, -16)
    e2 = _blade(sp, -7, 0, 7, 5, c2, 16)
    # leva unica che muove le due lame
    sp.line((e1[0] - 7) / 2 - 2, (e1[1]) / 2, (e2[0] - 7) / 2 - 2, (e2[1]) / 2, dash=True, w=0.25)
    for x, y in ((-7, 0), (7, -5), (7, 5)):
        _tdot(sp, x, y)
    if st:
        sp.text(-7, -4.2, COMM_POS[pos], 2.0, (0, 0), bold=True, color=QColor("#1565c0"))


def d_inv(sp, pr, st):
    crossed = bool(st.get("pos", 0))
    sp.line(-15, -5, -7.8, -5)
    sp.line(-15, 5, -7.8, 5)
    sp.line(7.8, -5, 15, -5)
    sp.line(7.8, 5, 15, 5)
    if crossed:
        sp.line(-7, -5, 7, 5, w=BW)
        sp.line(-7, 5, 7, -5, w=BW)
    else:
        sp.line(-7, -5, 7, -5, w=BW)
        sp.line(-7, 5, 7, 5, w=BW)
        sp.line(0, -5, 0, 5, dash=True, w=0.25)   # comando unico
    for x in (-7, 7):
        for y in (-5, 5):
            _tdot(sp, x, y)


def _knob(sp, cx, cy, idx, marks, angles):
    """Manopola del selettore con indice e scritte delle posizioni."""
    for m, a in zip(marks, angles):
        r = math.radians(a - 90)
        sp.text(cx + 5.4 * math.cos(r), cy + 5.4 * math.sin(r), m, 1.8, (0, 0))
    sp.circle(cx, cy, 3.0, fill="#eeeeee", lw=LW)
    r = math.radians(angles[idx] - 90)
    sp.line(cx, cy, cx + 2.6 * math.cos(r), cy + 2.6 * math.sin(r), w=0.7)


def d_sel01(sp, pr, st):
    pos = int(st.get("pos", 0))
    _leads2(sp)
    ex, ey = _blade(sp, -7, 0, 7, 0, pos == 1)
    _knob(sp, 0, -10, pos, ["0", "1"], [-45, 45])
    sp.line(0, -7, 0, (ey) / 2 - 0.5, dash=True, w=0.25)
    _tdot(sp, -7, 0)
    _tdot(sp, 7, 0)


SEL_POS = {"m_sel102": ["1", "0", "2"], "m_sel012": ["0", "1", "2"], "m_lever": ["SX", "0", "DX"]}


def _three_blade(sp, out):
    """Lama del comando a 3 posizioni: verso l'uscita 1, l'uscita 2 o al centro (aperto)."""
    if out == 1:
        return _blade(sp, -7, 0, 7, -5, True)
    if out == 2:
        return _blade(sp, -7, 0, 7, 5, True)
    return _blade(sp, -7, 0, 3.0, 0, True)


def _sel_out(sid, idx):
    m = SEL_POS[sid][idx]
    return 1 if m in ("1", "SX") else (2 if m in ("2", "DX") else 0)


def _d_sel3(sid):
    def d(sp, pr, st):
        idx = int(st.get("pos", 0 if sid == "m_sel012" else 1))
        _leads3(sp)
        ex, ey = _three_blade(sp, _sel_out(sid, idx))
        _knob(sp, 0, -11.5, idx, SEL_POS[sid], [-45, 0, 45])
        sp.line(0, -8.5, 0, ey / 2 - 0.8, dash=True, w=0.25)
        for x, y in ((-7, 0), (7, -5), (7, 5)):
            _tdot(sp, x, y)
    return d


def d_lever(sp, pr, st):
    idx = int(st.get("pos", 1))
    _leads3(sp)
    ex, ey = _three_blade(sp, _sel_out("m_lever", idx))
    # leva a 3 posizioni
    sp.rrect(-4.5, -9.5, 9, 2.2, 0.6, fill="#b0bec5", lw=0.3)
    a = math.radians([-35, 0, 35][idx] - 90)
    lx, ly = 7.0 * math.cos(a), -8.4 + 7.0 * math.sin(a)
    sp.line(0, -8.4, lx, ly, w=0.9)
    sp.circle(lx, ly, 1.0, fill="#424242", lw=0.25)
    sp.text(-7.5, -12.5, "SX", 1.7, (0, 0))
    sp.text(0, -17.3, "0", 1.7, (0, 0))
    sp.text(7.5, -12.5, "DX", 1.7, (0, 0))
    sp.line(0, -7.3, 0, ey / 2 - 0.8, dash=True, w=0.25)
    for x, y in ((-7, 0), (7, -5), (7, 5)):
        _tdot(sp, x, y)


# ---------------------------------------------------------------------------
# Carichi
# ---------------------------------------------------------------------------

R_VALUES = [10, 22, 33, 47, 68, 100, 150, 220, 330, 470, 680, 1000, 1500, 2200, 3300, 4700,
            6800, 10000, 22000, 47000, 100000]
BAND = ["#000000", "#795548", "#e53935", "#fb8c00", "#fdd835", "#43a047", "#1e88e5",
        "#8e24aa", "#9e9e9e", "#ffffff"]


def ohm_text(r):
    r = float(r)
    if r >= 1000:
        return "%s kΩ" % _num(r / 1000.0)
    return "%s Ω" % _num(r)


R_OPTIONS = [(str(v), ohm_text(v).replace(".", ","), ohm_text(v).replace(",", "."))
             for v in R_VALUES]


def bands(r):
    """Prime due cifre e moltiplicatore del codice dei colori."""
    r = int(round(float(r)))
    e = len(str(r)) - 2
    if e < 0:
        e = 0
    d = r // (10 ** e)
    return [d // 10, d % 10, e]


def d_res(sp, pr, st):
    sp.line(-10, 0, -6, 0)
    sp.line(6, 0, 10, 0)
    sp.rrect(-6, -2.2, 12, 4.4, 1.2, fill="#e6cfa1", lw=LW)
    for x, b in zip((-4.0, -2.3, -0.6), bands(pr.get("r", "330"))):
        sp.rect(x - 0.55, -2.2, 1.1, 4.4, fill=BAND[b], lw=0)
    sp.rect(3.3, -2.2, 1.1, 4.4, fill="#c9a227", lw=0)          # tolleranza 5% (oro)
    sp.rrect(-6, -2.2, 12, 4.4, 1.2, fill=None, lw=LW)


def _res_extra(pr, lang):
    return ohm_text(pr.get("r", "330"))


LED_COLORS = [("R", "Rosso", "Red"), ("Y", "Giallo", "Yellow"), ("G", "Verde", "Green"),
              ("B", "Blu", "Blue"), ("W", "Bianco", "White")]
LED_RGB = {"R": "#f44336", "Y": "#ffeb3b", "G": "#4caf50", "B": "#2196f3", "W": "#fafafa"}
LED_VF = {"R": 1.8, "Y": 2.0, "G": 2.2, "B": 3.0, "W": 3.0}


def d_led(sp, pr, st):
    col = QColor(LED_RGB.get(pr.get("color", "R"), "#f44336"))
    on = bool(st.get("on"))
    burnt = bool(st.get("burnt"))
    lvl = max(0.0, min(1.0, float(st.get("lvl", 0.0))))
    if on and not burnt and lvl > 0:
        g = QRadialGradient(QPointF(0, 0), 10)
        c0 = QColor(col)
        c0.setAlpha(int(60 + 170 * lvl))
        c1 = QColor(col)
        c1.setAlpha(0)
        g.setColorAt(0.0, c0)
        g.setColorAt(1.0, c1)
        sp.circle(0, 0, 10, fill=QBrush(g), lw=0)
    if burnt:
        fill = QColor("#212121")
    elif on:
        fill = col
    else:
        fill = QColor(col)
        fill.setAlpha(70)
    sp.line(-10, 0, -3, 0)
    sp.line(2.5, 0, 10, 0)
    sp.circle(0, 0, 5, fill=fill, lw=LW)
    sp.poly([(-3, -3), (-3, 3), (2.2, 0)], closed=True, fill=None, w=0.35)
    sp.line(2.5, -3, 2.5, 3, w=0.45)
    for ox in (0.0, 2.4):                                   # frecce della luce
        x0, y0 = -0.5 + ox, -4.6
        x1, y1 = x0 + 2.6, y0 - 2.6
        sp.line(x0, y0, x1, y1, w=0.25)
        sp.poly([(x1, y1), (x1 - 1.1, y1 + 0.25), (x1 - 0.25, y1 + 1.1)], closed=True,
                fill=QColor(20, 20, 20), w=0.15)


VN_OPTIONS = [(v, "%s V" % v, "%s V" % v.replace(",", "."))
              for v in ("1,5", "3", "4,5", "6", "9", "12")]


def vn(pr):
    return float(str(pr.get("vn", "12")).replace(",", "."))


def _vn_extra(pr, lang):
    return "%s V" % pr.get("vn", "12") if lang == "it" else \
        "%s V" % str(pr.get("vn", "12")).replace(",", ".")


def d_lamp(sp, pr, st):
    on = bool(st.get("on"))
    lvl = max(0.0, min(1.0, float(st.get("lvl", 0.0))))
    sp.line(-10, 0, -5, 0)
    sp.line(5, 0, 10, 0)
    if on:
        g = QRadialGradient(QPointF(0, 0), 10)
        flick = 0.9 + 0.1 * math.sin(RenderFlags.anim_t * 2 * math.pi * 3)
        g.setColorAt(0.0, QColor(255, 235, 59, int((90 + 140 * lvl) * flick)))
        g.setColorAt(1.0, QColor(255, 235, 59, 0))
        sp.circle(0, 0, 10, fill=QBrush(g), lw=0)
    sp.circle(0, 0, 5, fill="#fff59d" if on else WHITE, lw=LW)
    d = 5 / math.sqrt(2)
    sp.line(-d, -d, d, d, w=0.3)
    sp.line(-d, d, d, -d, w=0.3)
    if on:
        t = RenderFlags.anim_t
        rot = t * 40.0                                          # i raggi girano piano
        for i in range(8):
            a = math.radians(i * 45 + 22.5 + rot)
            # ogni raggio si allunga e si accorcia, sfasato rispetto agli altri
            L = 2 * lvl * (0.75 + 0.35 * math.sin(t * 2 * math.pi * 1.6 + i * 0.8))
            sp.line(6.2 * math.cos(a), 6.2 * math.sin(a), (6.2 + L) * math.cos(a),
                    (6.2 + L) * math.sin(a), w=0.35, color=QColor("#ff8f00"))


def d_motor(sp, pr, st):
    on = bool(st.get("on"))
    lvl = float(st.get("lvl", 0.0))
    sp.line(-10, 0, -5.5, 0)
    sp.line(5.5, 0, 10, 0)
    sp.circle(0, 0, 5.5, fill="#e3f2fd", lw=LW)
    sp.text(0, 0.2, "M", 3.6, (0, 0), bold=True)
    sp.line(0, -5.5, 0, -8.5, w=0.5)                         # albero
    a0 = 0.0
    if on:
        a0 = (RenderFlags.anim_t * 720.0 * max(0.3, min(1.5, lvl)) * (st.get("dir") or 1)) % 360
    cy = -11.0
    for k in range(3):
        ang = math.radians(a0 + 120 * k)
        # pala vista dall'alto, schiacciata in prospettiva sull'asse orizzontale
        sp.ellipse(3.0 * math.cos(ang), cy + 0.9 * math.sin(ang), 2.8, 0.9, fill="#4dd0e1",
                   lw=0.25)
    sp.circle(0, cy, 0.9, fill="#546e7a", lw=0.2)


def d_buzzer(sp, pr, st):
    on = bool(st.get("on"))
    sp.line(-10, 0, -5, 0)
    sp.line(5, 0, 10, 0)
    dx = 0.0
    if on:   # vibra: piccolo spostamento a destra e a sinistra
        dx = 0.3 if int(RenderFlags.anim_t * 30) % 2 else -0.3
    sp.circle(dx, 0, 5, fill="#424242", lw=LW)
    sp.circle(dx, 0, 3.0, fill="#616161", lw=0.25)
    sp.circle(dx, 0, 0.9, fill="#000000", lw=0)
    if on:
        big = int(RenderFlags.anim_t * 4) % 2
        sp.text(0, -12.5, "bzz", 2.4 if big else 2.0, (0, 0), bold=True,
                color=QColor("#e53935"))
        red = QColor("#e53935")
        n = int(RenderFlags.anim_t * 6) % 3 + 1
        for i in range(n):
            rr = 6.5 + 1.8 * i
            for start in (50, 110):
                sp._geo(0.35, color=red)
                sp.p.drawArc(QRectF(-rr, -rr, 2 * rr, 2 * rr), int(start * 16), int(20 * 16))


def _note(sp, x, y, color):
    """Notina musicale disegnata (non dipende dai caratteri installati)."""
    sp.ellipse(x, y, 0.9, 0.65, fill=color, lw=0, angle=-20)
    sp.line(x + 0.8, y - 0.2, x + 0.8, y - 3.2, w=0.3, color=color)
    sp.line(x + 0.8, y - 3.2, x + 1.9, y - 2.4, w=0.3, color=color)


def d_chime(sp, pr, st):
    """Campanello din-don: un pistoncino colpisce la barra acuta (din) quando arriva la
    corrente e quella grave (don) quando la corrente manca."""
    on = bool(st.get("on"))
    t0 = st.get("t0")
    dt = (RenderFlags.anim_t - t0) if t0 is not None else 99.0
    sp.line(-10, 0, -8, 0)
    sp.line(8, 0, 10, 0)
    sp.rrect(-8, -6, 16, 12, 1.5, fill="#eceff1", lw=LW)
    sp.rrect(-6, -4.8, 1.6, 9.6, 0.6, fill="#ffca28", lw=0.25)     # barra din (acuta)
    sp.rrect(4.4, -3.8, 1.6, 7.6, 0.6, fill="#ffb300", lw=0.25)    # barra don (grave)
    # pistoncino: a riposo al centro; con corrente a sinistra; colpo verso la barra
    # (x = ±2.6: il pistoncino tocca la barra)
    if on:
        if dt < 0.12:
            x = -2.6 * dt / 0.12                      # corre verso la barra din
        elif dt < 0.25:
            x = -2.6 + 0.4 * (dt - 0.12) / 0.13       # rimbalza un poco
        else:
            x = -2.2                                  # resta attratto dalla bobina
    else:
        if dt < 0.12:
            x = -2.2 + 4.8 * dt / 0.12                # la molla lo lancia verso la barra don
        elif dt < 0.5:
            x = 2.6 - 2.6 * (dt - 0.12) / 0.38        # torna al centro
        else:
            x = 0.0
    hit = dt < 0.25
    sp.rect(x - 1.8, -0.7, 3.6, 1.4, fill="#78909c", lw=0.25)
    sp.rect(-1.4, -2.2, 2.8, 4.4, fill=None, lw=0.25)              # bobina
    if dt < 1.6:
        col = QColor(21, 101, 192, int(255 * max(0.0, 1 - dt / 1.6)))
        up = dt * 4.0
        if on:
            _note(sp, -7.5, -7 - up, col)
            sp.text(-4.5, -8.5 - up, "din", 2.0, (1, 0), bold=True, color=col)
        else:
            _note(sp, 6.5, -7 - up, col)
            sp.text(9.0, -8.5 - up, "don", 2.0, (1, 0), bold=True, color=col)
        if hit:
            bx = -5.2 if on else 5.2
            for a in (-40, 0, 40):
                r = math.radians(a + (180 if on else 0))
                sp.line(bx + 1.6 * math.cos(r), 1.6 * math.sin(r), bx + 2.8 * math.cos(r),
                        2.8 * math.sin(r), w=0.3, color=QColor("#e65100"))


FLUO_FLICKER = [1, 0, 0, 1, 0, 1, 1, 0, 0, 0, 1, 0, 1, 1, 0, 1]   # accensione con lo starter
FLUO_START = 1.3                                                   # secondi di sfarfallio


def d_fluo(sp, pr, st):
    """Tubo fluorescente: sfarfalla per poco più di un secondo, poi luce fissa."""
    on = bool(st.get("on"))
    t0 = st.get("t0")
    dt = (RenderFlags.anim_t - t0) if (on and t0 is not None) else 99.0
    lit = on and (dt >= FLUO_START or FLUO_FLICKER[int(dt * 12) % len(FLUO_FLICKER)])
    starting = on and dt < FLUO_START
    sp.line(-20, 0, -17.5, 0)
    sp.line(17.5, 0, 20, 0)
    if lit:
        shimmer = 0.85 + 0.15 * math.sin(RenderFlags.anim_t * 2 * math.pi * 0.7)
        for grow, a in ((3.2, 35), (2.0, 60), (1.0, 90)):
            sp.rrect(-16 - grow, -2.5 - grow, 32 + 2 * grow, 5 + 2 * grow, 2.5 + grow,
                     fill=QColor(178, 235, 242, int(a * shimmer)), lw=0)
    sp.rrect(-16, -2.5, 32, 5, 2.5, fill="#f5fdff" if lit else "#eceff1", lw=LW)
    for x in (-17.5, 15.5):                                          # attacchi
        sp.rect(x, -3, 2, 6, fill="#9e9e9e", lw=0.25)
    if starting:                                                     # filamenti incandescenti
        for x in (-14.6, 14.6):
            sp.circle(x, 0, 0.9, fill="#ff7043", lw=0)


# ---------------------------------------------------------------------------
# Temporizzatori: modulo con bobina (A1-A2) e contatto di uscita in scambio 15-16-18
# ---------------------------------------------------------------------------

TIMER_KIND = {"m_ton": "TON", "m_toff": "TOFF", "m_tpl": "P-L"}


def _timer_drawer(sid):
    def d(sp, pr, st):
        sp.rrect(-15, -10, 32, 20, 1.5, fill="#fffde7", lw=LW)
        # bobina tra A1 e A2
        on = bool(st.get("on"))
        sp.line(-10, -15, -10, -3)
        sp.line(-10, 3, -10, 15)
        sp.rect(-12.5, -3, 5, 6, fill="#ffcc80" if on else WHITE, lw=LW)
        # clessidra: in simulazione si anima, fuori dalla simulazione è piena sopra
        hourglass(sp, 0, -3.2, 8.0, st.get("hg", 0.0),
                  st.get("remain") is not None and "flip" not in st, st.get("flip", 0))
        r = st.get("remain")
        if r is not None:
            txt = ("%.1f s" % r).replace(".", "," if i18n.language() == "it" else ".")
            sp.text(0, 6.2, txt, 2.2, (0, 0), bold=True, color=QColor("#d32f2f"))
        else:
            sp.text(0, 6.2, TIMER_KIND[sid], 2.2, (0, 0), bold=True)
        # contatto di scambio: comune 15 in basso, 18 (NA) e 16 (NC) in alto
        out = bool(st.get("out"))
        sp.line(10, 15, 10, 4)
        sp.line(5, -15, 5, -4.5)
        sp.line(15, -15, 15, -4.5)
        sp.line(5, -4.5, 7.2, -4.5, w=0.3)
        sp.line(12.8, -4.5, 15, -4.5, w=0.3)
        _blade(sp, 10, 4, 7.2 if out else 12.8, -4.5, True)
        sp.circle(10, 4, 0.6, fill=INK_HEX, lw=0)
        sp.line(-7.5, 0, 6.0, 0, dash=True, w=0.2)          # la bobina comanda il contatto
    return d


INK_HEX = "#000000"


def _timer_extra(pr, lang):
    def n(t):
        return ("%g" % float(t)).replace(".", "," if lang == "it" else ".")
    if "pause" in pr or "work" in pr:
        return ("pausa %s s, lavoro %s s" if lang == "it" else "pause %s s, work %s s") % (
            n(pr.get("pause", 2)), n(pr.get("work", 2)))
    return "t = %s s" % n(pr.get("time", 3))


def d_beacon(sp, pr, st):
    on = bool(st.get("on"))
    cy = -5.0
    a = math.radians(RenderFlags.anim_t * 540.0) if on else 0.0
    sa, ca = math.sin(a), math.cos(a)
    if on:
        if abs(sa) > 0.15:
            reach = 15.0 * sa
            beam = QPainterPath()
            beam.addPolygon(QPolygonF([QPointF(0, cy - 0.8), QPointF(0, cy + 0.8),
                                       QPointF(reach, cy + 3.5), QPointF(reach, cy - 5.0)]))
            sp.path(beam, fill=QColor(255, 167, 38, int(40 + 90 * abs(sa))), lw=0)
        if ca > 0.3:
            g = QRadialGradient(QPointF(0, cy), 10)
            g.setColorAt(0.0, QColor(255, 183, 77, int(220 * ca)))
            g.setColorAt(1.0, QColor(255, 152, 0, 0))
            sp.circle(0, cy, 10, fill=QBrush(g), lw=0)
    dome = QPainterPath()
    dome.addEllipse(QPointF(0, cy), 4.2, 4.8)
    low = QPainterPath()
    low.addRect(QRectF(-4.2, cy, 8.4, 3.5))
    flash = on and ca > 0.3
    sp.path(dome.united(low), fill="#ffb300" if flash else ("#fb8c00" if on else "#ffe0b2"),
            lw=LW)
    if on and ca > -0.2:
        x = 2.8 * sa
        sp.rect(x - 0.8, cy - 3.0, 1.6, 6, fill="#fff59d", lw=0)
    sp.rect(-6, -1.5, 12, 3, fill="#616161", lw=LW)
    sp.line(-10, 0, -6, 0)
    sp.line(6, 0, 10, 0)


# ---------------------------------------------------------------------------
# Registrazione
# ---------------------------------------------------------------------------

def _mreg(sd, animated=False, auto_key=False):
    sd.media = True
    sd.animated = animated
    sd.auto_key = auto_key
    return reg(sd)


def _t(id, x, y, label="", lx=None, ly=None):
    return Term(id, x, y, label, lx, ly)


_PM_V = [_t("+", 0, -15), _t("-", 0, 15)]                   # portabatterie: + sopra, − sotto
_H2 = [_t("1", -15, 0), _t("2", 15, 0)]                      # comandi a 2 morsetti
_H3 = [_t("C", -15, 0), _t("1", 15, -5, "1", 12, -6.8), _t("2", 15, 5, "2", 12, 3.2)]
_HL = [_t("C", -15, 0), _t("1", 15, -5, "SX", 11.5, -6.8), _t("2", 15, 5, "DX", 11.5, 3.2)]
_HC = [_t("C", -15, 0, "L", -13, -1.8), _t("1", 15, -5, "1", 12, -6.8),
       _t("2", 15, 5, "2", 12, 3.2)]
_INV = [_t("A", -15, -5, "A", -13.5, -6.8), _t("B", -15, 5, "B", -13.5, 3.2),
        _t("C", 15, -5, "C", 12, -6.8), _t("D", 15, 5, "D", 12, 3.2)]
_LOAD = [_t("1", -10, 0), _t("2", 10, 0)]
_LOADP = [_t("+", -10, 0, "+", -9, -1.8), _t("-", 10, 0, "−", 8, -1.8)]
CMD_LABEL = dict(label_at=(0, 3.5), label_dir=(0, 1))

_mreg(SymbolDef("m_psu", "Alimentatore 230 V", "Power supply 230 V", "G", d_psu,
                [_t("+", 15, -5), _t("-", 15, 5)], (-18, -10, 33, 20),
                props=[PropDef("v", "choice", "12", "p_vout", PSU_VOLTS)],
                label_at=(0, -11.5), label_dir=(0, -1)), animated=True)
_mreg(SymbolDef("m_aa", "Portabatterie stilo AA 1,5 V", "AA battery holder 1.5 V", "G", d_aa,
                _PM_V, (-6, -15, 12, 30),
                props=[PropDef("n", "int", 4, "p_cells", minimum=1, maximum=10)],
                label_at=(8, 0), extra=_pack_extra(1.5)), animated=True)
_mreg(SymbolDef("m_li", "Batteria al litio 3,6 V", "Lithium battery 3.6 V", "G", d_li,
                _PM_V, (-6, -15, 12, 30),
                props=[PropDef("n", "int", 2, "p_cells_li", minimum=1, maximum=5)],
                label_at=(8, 0), extra=_pack_extra(3.6)), animated=True)
_mreg(SymbolDef("m_gel", "Batteria al gel 12 V", "Gel battery 12 V", "G", d_gel,
                [_t("+", -5, -15), _t("-", 5, -15)], (-9, -15, 18, 25), label_at=(11, 0)),
      animated=True)

_mreg(SymbolDef("m_button", "Pulsante", "Push button", "S", d_button, _H2, (-15, -10, 30, 11),
                operable=True, **CMD_LABEL), auto_key=True)
_mreg(SymbolDef("m_switch", "Interruttore", "Switch", "S", d_switch, _H2, (-15, -8, 30, 9),
                operable=True, **CMD_LABEL), auto_key=True)
_mreg(SymbolDef("m_dev", "Deviatore", "Two-way switch", "S", d_dev, _H3, (-15, -7, 30, 13),
                operable=True, label_at=(0, 7.5), label_dir=(0, 1)), auto_key=True)
_mreg(SymbolDef("m_comm", "Commutatore", "Multi-way switch", "S", d_comm, _HC, (-15, -8, 30, 14),
                operable=True, label_at=(0, 7.5), label_dir=(0, 1)), auto_key=True)
_mreg(SymbolDef("m_inv", "Invertitore", "Intermediate switch", "S", d_inv, _INV,
                (-15, -7, 30, 14), operable=True, label_at=(0, 7.5), label_dir=(0, 1)),
      auto_key=True)
_mreg(SymbolDef("m_sel01", "Selettore 0-1", "Selector 0-1", "S", d_sel01, _H2, (-15, -16, 30, 17),
                operable=True, **CMD_LABEL), auto_key=True)
_mreg(SymbolDef("m_sel102", "Selettore 1-0-2", "Selector 1-0-2", "S", _d_sel3("m_sel102"), _H3,
                (-15, -18, 30, 24), operable=True, label_at=(0, 7.5), label_dir=(0, 1)),
      auto_key=True)
_mreg(SymbolDef("m_sel012", "Selettore 0-1-2", "Selector 0-1-2", "S", _d_sel3("m_sel012"), _H3,
                (-15, -18, 30, 24), operable=True, label_at=(0, 7.5), label_dir=(0, 1)),
      auto_key=True)
_mreg(SymbolDef("m_lever", "Interruttore a leva SX-0-DX", "Toggle switch L-0-R", "S", d_lever,
                _HL, (-15, -18.5, 30, 24.5), operable=True, label_at=(0, 7.5), label_dir=(0, 1)),
      auto_key=True)

_mreg(SymbolDef("m_led", "LED", "LED", "D", d_led, _LOADP, (-10, -8.5, 20, 14),
                props=[PropDef("color", "choice", "R", "p_led_color", LED_COLORS)],
                label_at=(0, 6), label_dir=(0, 1)))
_mreg(SymbolDef("m_res", "Resistenza", "Resistor", "R", d_res, _LOAD, (-10, -2.5, 20, 5),
                props=[PropDef("r", "choice", "330", "p_res", R_OPTIONS)],
                label_at=(0, -3.5), label_dir=(0, -1), extra=_res_extra))
_mreg(SymbolDef("m_lamp", "Lampadina", "Light bulb", "H", d_lamp, _LOAD, (-10, -5.5, 20, 11),
                props=[PropDef("vn", "choice", "12", "p_vn", VN_OPTIONS)],
                label_at=(0, 6.5), label_dir=(0, 1), extra=_vn_extra), animated=True)
_mreg(SymbolDef("m_motor", "Motorino con ventola", "Small motor with fan", "M", d_motor, _LOADP,
                (-10, -12.5, 20, 18), props=[PropDef("vn", "choice", "12", "p_vn", VN_OPTIONS)],
                label_at=(0, 6.5), label_dir=(0, 1), extra=_vn_extra), animated=True)
_mreg(SymbolDef("m_buzzer", "Cicalino", "Buzzer", "HA", d_buzzer, _LOADP, (-10, -5.5, 20, 11),
                props=[PropDef("vn", "choice", "12", "p_vn", VN_OPTIONS)],
                label_at=(0, 6.5), label_dir=(0, 1), extra=_vn_extra), animated=True)
_mreg(SymbolDef("m_beacon", "Luce rotante", "Rotating beacon", "H", d_beacon, _LOAD,
                (-10, -10.5, 20, 12.5), props=[PropDef("vn", "choice", "12", "p_vn", VN_OPTIONS)],
                label_at=(0, 3), label_dir=(0, 1), extra=_vn_extra), animated=True)

_mreg(SymbolDef("m_chime", "Campanello din-don", "Ding-dong doorbell", "HA", d_chime, _LOAD,
                (-10, -6, 20, 12), props=[PropDef("vn", "choice", "12", "p_vn", VN_OPTIONS)],
                label_at=(0, 7), label_dir=(0, 1), extra=_vn_extra), animated=True)
_mreg(SymbolDef("m_fluo", "Tubo fluorescente", "Fluorescent tube", "H", d_fluo,
                [_t("1", -20, 0), _t("2", 20, 0)], (-20, -3, 40, 6),
                props=[PropDef("vn", "choice", "12", "p_vn", VN_OPTIONS)],
                label_at=(0, 4.5), label_dir=(0, 1), extra=_vn_extra), animated=True)

_TIMER_TERMS = [_t("A1", -10, -15, "A1", -12.5, -12.5), _t("A2", -10, 15, "A2", -12.5, 12.5),
                _t("18", 5, -15, "18", 2.5, -12.5), _t("16", 15, -15, "16", 17.5, -12.5),
                _t("15", 10, 15, "15", 12.5, 12.5)]
_MT_TIME = PropDef("time", "float", 3.0, "p_time", minimum=0.5, maximum=60)
_MT_VN = PropDef("vn", "choice", "12", "p_vn", VN_OPTIONS)
_MT_ARGS = dict(label_at=(0, 11.5), label_dir=(0, 1), extra=_timer_extra)
_mreg(SymbolDef("m_ton", "Temporizzatore TON (ritardo all'accensione)",
                "TON timer (on delay)", "KT", _timer_drawer("m_ton"), _TIMER_TERMS,
                (-15, -15, 32, 30), props=[_MT_TIME, _MT_VN], **_MT_ARGS), animated=True)
_mreg(SymbolDef("m_toff", "Temporizzatore TOFF (ritardo allo spegnimento)",
                "TOFF timer (off delay)", "KT", _timer_drawer("m_toff"), _TIMER_TERMS,
                (-15, -15, 32, 30), props=[_MT_TIME, _MT_VN], **_MT_ARGS), animated=True)
_mreg(SymbolDef("m_tpl", "Temporizzatore pausa-lavoro", "Pause-work timer", "KT",
                _timer_drawer("m_tpl"), _TIMER_TERMS, (-15, -15, 32, 30),
                props=[PropDef("pause", "float", 2.0, "p_pause", minimum=0.5, maximum=60),
                       PropDef("work", "float", 2.0, "p_work", minimum=0.5, maximum=60), _MT_VN],
                **_MT_ARGS), animated=True)

# (chiave categoria, simbolo icona, [(id simbolo, preset props, nome it, nome en)])
MEDIA_CATEGORIES = [
    ("cat_m_supply", ("m_aa", {}), [
        ("m_psu", {"v": "5"}, "Alimentatore 230 V → 5 V", "Power supply 230 V → 5 V"),
        ("m_psu", {"v": "9"}, "Alimentatore 230 V → 9 V", "Power supply 230 V → 9 V"),
        ("m_psu", {"v": "12"}, "Alimentatore 230 V → 12 V", "Power supply 230 V → 12 V"),
        None,
        ("m_aa", {}, None, None),
        ("m_li", {}, None, None),
        ("m_gel", {}, None, None),
    ]),
    ("cat_m_switches", ("m_dev", {}), [
        ("m_button", {}, None, None),
        ("m_switch", {}, None, None),
        ("m_dev", {}, None, None),
        ("m_comm", {}, None, None),
        ("m_inv", {}, None, None),
        None,
        ("m_sel01", {}, None, None),
        ("m_sel102", {}, None, None),
        ("m_sel012", {}, None, None),
        ("m_lever", {}, None, None),
    ]),
    ("cat_m_loads", ("m_led", {}), [
        ("m_led", {"color": "R"}, None, None),
        ("m_res", {}, None, None),
        None,
        ("m_lamp", {}, None, None),
        ("m_motor", {}, None, None),
        ("m_buzzer", {}, None, None),
        ("m_chime", {}, None, None),
        ("m_beacon", {}, None, None),
        ("m_fluo", {}, None, None),
    ]),
    ("cat_m_timers", ("m_ton", {}), [
        ("m_ton", {}, None, None),
        ("m_toff", {}, None, None),
        ("m_tpl", {}, None, None),
    ]),
]
