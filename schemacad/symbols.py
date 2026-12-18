"""Libreria dei simboli (IEC 60617 / CEI EN 60617).

Coordinate locali in mm. Tutti i morsetti hanno coordinate multiple di 5 mm,
quindi cadono sempre sui punti della griglia (passo 2,5 o 5 mm) in ogni rotazione.

Ogni simbolo definisce:
  - terms(props) -> lista di Term (id interno, posizione, etichetta predefinita)
  - draw(sp, props, st) -> disegno; `st` è lo stato di simulazione (vuoto nell'editor)
  - bbox(props) -> QRectF locale
  - role: 'master' (bobina, relè termico), 'slave' (contatti collegati per nome),
          'standalone' (dispositivo autonomo), 'none' (senza nome)
"""
import math
import re
from collections import OrderedDict

from PySide6.QtCore import QRectF

from .render import THIN_W

# ---------------------------------------------------------------------------
# Strutture
# ---------------------------------------------------------------------------


class Term:
    __slots__ = ("id", "x", "y", "label", "lx", "ly", "ld")

    def __init__(self, id, x, y, label=None, lx=None, ly=None, ld=(1, 0)):
        self.id = id
        self.x = x
        self.y = y
        self.label = id if label is None else label
        # posizione dell'etichetta del morsetto (locale) e verso del testo
        if lx is None:
            lx = x + 1.0
            ly = y + 2.6 if y < 0 else (y - 2.6 if y > 0 else y - 1.8)
        self.lx, self.ly, self.ld = lx, ly, ld


class PropDef:
    """kind: str, text, float, int, choice, key."""

    def __init__(self, key, kind, default, label, options=None, minimum=None, maximum=None):
        self.key = key
        self.kind = kind
        self.default = default
        self.label = label          # chiave di traduzione
        self.options = options or []  # lista di (valore, it, en)
        self.minimum = minimum
        self.maximum = maximum


class SymbolDef:
    kids = False        # simbolo cartoon del livello Scuola elementare
    media = False       # simbolo del livello Scuola media
    animated = False    # si ridisegna nel tempo quando è alimentato (es. ventilatore)
    auto_key = False    # tasto della prova ricavato dal nome (S1 → 1)

    def __init__(self, id, it, en, prefix, draw, terms, bbox, role="standalone",
                 group=None, props=(), label_at=(7, 0), label_dir=(1, 0),
                 show_name=True, operable=False, has_init=False, extra=None, label_fmt=None):
        self.id = id
        self.it = it
        self.en = en
        self.prefix = prefix
        self._draw = draw
        self._terms = terms
        self._bbox = bbox
        self.role = role
        self.group = group
        self.props = list(props)
        self.label_at = label_at
        self.label_dir = label_dir
        self.show_name = show_name
        self.operable = operable
        self.has_init = has_init
        self.extra = extra  # funzione(props, lang) -> testo aggiuntivo sotto il nome
        self.label_fmt = label_fmt  # funzione(nome, props) -> testo dell'etichetta
        if operable:
            self.props.append(PropDef("key", "key", "", "p_key"))
        if has_init:
            self.props.append(PropDef("init", "choice", "open", "p_init",
                                      [("open", "Aperto", "Open"), ("closed", "Chiuso", "Closed")]))

    def name(self, lang):
        return self.it if lang == "it" else self.en

    def terms(self, props):
        return self._terms(props) if callable(self._terms) else self._terms

    def label_pos(self, props):
        return self.label_at(props) if callable(self.label_at) else self.label_at

    def bbox(self, props):
        b = self._bbox(props) if callable(self._bbox) else self._bbox
        return QRectF(*b)

    def draw(self, sp, props, st):
        self._draw(sp, props, st)

    def default_props(self):
        d = {p.key: p.default for p in self.props}
        return d


LIB = OrderedDict()


def reg(sd):
    LIB[sd.id] = sd
    return sd


# ---------------------------------------------------------------------------
# Elementi grafici ricorrenti
# ---------------------------------------------------------------------------

def _no(sp, x=0, y=0, closed=False):
    """Contatto NA verticale tra (x,y-10) e (x,y+10). Ritorna il punto medio della lama."""
    sp.line(x, y - 10, x, y - 5)
    sp.line(x, y + 5, x, y + 10)
    if closed:
        sp.line(x, y + 5, x - 0.9, y - 5.3)
        return (x - 0.45, y)
    sp.line(x, y + 5, x - 4, y - 6)
    return (x - 2.0, y - 0.5)


def _nc(sp, x=0, y=0, opened=False):
    """Contatto NC verticale. Ritorna il punto medio della lama."""
    sp.line(x, y - 10, x, y - 5)
    sp.line(x, y - 5, x + 3.2, y - 5)
    sp.line(x, y + 5, x, y + 10)
    if opened:
        sp.line(x, y + 5, x - 2.2, y - 5.6)
        return (x - 1.1, y - 0.3)
    sp.line(x, y + 5, x + 4.2, y - 6)
    return (x + 2.1, y - 0.5)


def _dash(sp, x1, y, x2):
    sp.line(x1, y, x2, y, w=THIN_W, dash=True)


def op_push(sp, bx, by, xe=-8):
    _dash(sp, bx, by, xe)
    sp.line(xe, by - 2.5, xe, by + 2.5)
    sp.line(xe, by - 2.5, xe - 1.5, by - 2.5)
    sp.line(xe, by + 2.5, xe - 1.5, by + 2.5)


def op_turn(sp, bx, by, xe=-8):
    _dash(sp, bx, by, xe)
    sp.line(xe, by - 2.5, xe, by + 2.5)
    sp.line(xe, by - 2.5, xe - 1.5, by - 2.5)
    sp.line(xe, by + 2.5, xe + 1.5, by + 2.5)


def op_mushroom(sp, bx, by, xe=-8):
    _dash(sp, bx, by, xe)
    sp.line(xe, by - 3, xe, by + 3)
    sp.arc(xe - 3, by - 3, 6, 6, 90, 180)
    # dispositivo di ritenuta (aggancio)
    sp.line(xe + 1.2, by - 1.2, xe + 2.4, by)


def op_roller(sp, bx, by, xe=-7):
    _dash(sp, bx, by, xe)
    sp.line(xe, by, xe - 2, by - 1.6)
    sp.circle(xe - 3.1, by - 2.4, 1.2)


def op_thermal(sp, bx, by, xe=-6):
    _dash(sp, bx, by, xe)
    sp.poly([(xe, by), (xe, by - 1.8), (xe - 2, by - 1.8), (xe - 2, by + 1.8),
             (xe - 4, by + 1.8), (xe - 4, by)])


def op_box(sp, bx, by, txt, xe=-7):
    _dash(sp, bx, by, xe)
    sp.rect(xe - 5, by - 2.5, 5, 5)
    sp.text(xe - 2.5, by, txt, 2.2, (0, 0), upright=False)


def op_float(sp, bx, by, xe=-6):
    _dash(sp, bx, by, xe)
    sp.line(xe, by, xe - 2, by)
    sp.circle(xe - 4, by, 2)


def op_timer(sp, bx, by, on_delay, xe=-6):
    sp.line(bx, by - 0.7, xe, by - 0.7, w=THIN_W)
    sp.line(bx, by + 0.7, xe, by + 0.7, w=THIN_W)
    if on_delay:
        sp.arc(xe - 2.5, by - 2.5, 5, 5, 90, 180)
    else:
        sp.arc(xe - 5, by - 2.5, 5, 5, -90, 180)


def hourglass(sp, cx, cy, h, frac, running, flip=0.0):
    """Clessidra alta h centrata in (cx, cy).

    frac: parte di sabbia già scesa (0 = tutta sopra, 1 = tutta sotto); running: la sabbia
    scorre (filo che cade); flip: rotazione in gradi (si capovolge a ogni nuovo ciclo).
    """
    from PySide6.QtGui import QColor, QTransform
    from .render import RenderFlags
    frac = max(0.0, min(1.0, frac))
    old = sp.geo
    sp.geo = QTransform().translate(cx, cy).rotate(flip).scale(h / 10.0, h / 10.0) * old
    try:
        sand = QColor("#f9a825")
        # vetro: due bulbi a punta che si toccano al collo
        sp.poly([(-3.2, -4.2), (3.2, -4.2), (0.45, 0), (3.2, 4.2), (-3.2, 4.2), (-0.45, 0)],
                closed=True, fill="#e1f5fe", w=0.35)
        # sabbia sopra: triangolo verso il collo che si abbassa
        k = math.sqrt(1 - frac)
        if k > 0.02:
            y = -4.0 * k
            sp.poly([(-2.95 * k, y), (2.95 * k, y), (0.35, -0.3), (-0.35, -0.3)], closed=True,
                    fill=sand, w=0)
        # sabbia sotto: mucchietto che cresce
        k = math.sqrt(frac)
        if k > 0.02:
            top = 4.0 - 3.6 * k
            sp.poly([(-3.0, 4.0), (3.0, 4.0), (3.0 - 2.2 * k, top + 0.6 * k),
                     (0, top), (-3.0 + 2.2 * k, top + 0.6 * k)], closed=True, fill=sand, w=0)
        if running and frac < 1:
            top = 4.0 - 3.6 * math.sqrt(frac)
            ph = (RenderFlags.anim_t * 6) % 1.0
            sp.line(0, 0, 0, top, w=0.3, color=sand)
            for i in range(3):    # granelli che cadono
                gy = (ph + i / 3.0) * top
                sp.circle(0.25 if i % 2 else -0.25, gy, 0.18, fill=sand, lw=0)
        # cornice di legno
        for y in (-4.9, 4.2):
            sp.rect(-3.9, y, 7.8, 0.7, fill="#8d6e63", lw=0.2)
        for x in (-3.6, 3.6):
            sp.line(x, -4.2, x, 4.2, w=0.35, color=QColor("#6d4c41"))
    finally:
        sp.geo = old


def hourglass_state(st):
    """Disegna la clessidra di un temporizzatore? (solo in simulazione)."""
    return st.get("hg") is not None


def _pole_xs(n):
    """Posizioni x dei poli (passo 10 mm) centrate sullo zero."""
    start = -10 * ((n - 1) // 2)
    return [start + 10 * i for i in range(n)]


def _poles(props):
    return int(props.get("poles", 3))


POLES_PROP = lambda d: PropDef("poles", "choice", d, "p_poles",
                               [("1", "1", "1"), ("2", "2", "2"), ("3", "3", "3"), ("4", "4", "4")])


def _pole_terms(props, base=1):
    ts = []
    for i, x in enumerate(_pole_xs(_poles(props))):
        a, b = base + 2 * i, base + 2 * i + 1
        ts.append(Term(str(a), x, -10))
        ts.append(Term(str(b), x, 10))
    return ts


def _pole_bbox(props, left=-12):
    xs = _pole_xs(_poles(props))
    return (xs[0] + left, -10, xs[-1] - xs[0] - left + 4, 20)


def _pole_label(dx=5):
    return lambda pr: (_pole_xs(_poles(pr))[-1] + dx, 0)


def _active(st):
    return bool(st.get("act"))


# ---------------------------------------------------------------------------
# Alimentazioni
# ---------------------------------------------------------------------------

POT_OPTIONS = [("L1", "L1", "L1"), ("L2", "L2", "L2"), ("L3", "L3", "L3"), ("N", "N", "N"),
               ("PE", "PE", "PE"), ("L", "L", "L"), ("+", "+", "+"), ("-", "−", "−")]
POT_COLORS = {"L1": "#7b4a12", "L2": "#111111", "L3": "#777777", "N": "#1565c0",
              "PE": "#2e7d32", "L": "#7b4a12", "+": "#c62828", "-": "#1565c0"}


def d_line(sp, pr, st):
    pot = pr.get("pot", "L1")
    sp.line(0, 0, 0, 5)
    sp.line(-3, 0, 3, 0, w=0.6)
    lab = "−" if pot == "-" else pot
    sp.text(0, -1.6, lab, 2.6, (0, -1), bold=True, color=_qc(POT_COLORS.get(pot)))


def _qc(c):
    from PySide6.QtGui import QColor
    return QColor(c) if c else None


reg(SymbolDef("line", "Linea di alimentazione", "Supply line", "", d_line,
              [Term("1", 0, 5, "")], (-4, -5, 8, 10), role="none",
              props=[PropDef("pot", "choice", "L1", "p_pot", POT_OPTIONS)], show_name=False))


def _supply_box(sp, labels, txt):
    n = len(labels)
    w = 10 * n
    sp.rect(-5, -9, w, 9)
    for i in range(n):
        sp.line(10 * i, 0, 10 * i, 5)
    sp.text(w / 2 - 5, -4.5, txt, 2.2, (0, 0), upright=False)


def _sup_terms(labels):
    return [Term(lab, 10 * i, 5, lab, lx=10 * i + 1, ly=2.4) for i, lab in enumerate(labels)]


def d_sup3(sp, pr, st):
    _supply_box(sp, ["L1", "L2", "L3", "N", "PE"], "3/N/PE ~ 50 Hz  " + pr.get("voltage", "400/230 V"))


def d_sup1(sp, pr, st):
    _supply_box(sp, ["L", "N", "PE"], "1/N/PE ~ " + pr.get("voltage", "230 V"))


def d_supdc(sp, pr, st):
    _supply_box(sp, ["+", "-"], "DC " + pr.get("voltage", "24 V"))


reg(SymbolDef("sup3", "Alimentazione trifase 3/N/PE", "Three-phase supply 3/N/PE", "", d_sup3,
              _sup_terms(["L1", "L2", "L3", "N", "PE"]), (-5, -9, 50, 14), role="none",
              props=[PropDef("voltage", "str", "400/230 V", "p_voltage")], show_name=False))
reg(SymbolDef("sup1", "Alimentazione monofase 1/N/PE", "Single-phase supply 1/N/PE", "", d_sup1,
              _sup_terms(["L", "N", "PE"]), (-5, -9, 30, 14), role="none",
              props=[PropDef("voltage", "str", "230 V", "p_voltage")], show_name=False))
reg(SymbolDef("supdc", "Alimentazione in continua", "DC supply", "", d_supdc,
              [Term("+", 0, 5, "+", lx=1, ly=2.4), Term("-", 10, 5, "−", lx=11, ly=2.4)],
              (-5, -9, 20, 14), role="none",
              props=[PropDef("voltage", "str", "24 V", "p_voltage")], show_name=False))

# ---------------------------------------------------------------------------
# Protezione e sezionamento
# ---------------------------------------------------------------------------


def d_fuse(sp, pr, st):
    for x in _pole_xs(_poles(pr)):
        sp.line(x, -10, x, 10)
        sp.rect(x - 1.5, -4.5, 3, 9)


def _breaker_poles(sp, pr, st, kind):
    xs = _pole_xs(_poles(pr))
    closed = bool(st.get("closed"))
    mids = []
    for x in xs:
        m = _no(sp, x, 0, closed)
        mids.append(m)
        if kind in ("mt", "mpcb"):
            sp.cross(x, -5, 1.0)
        elif kind == "disc":
            sp.line(x - 1.5, -5, x + 1.5, -5)
    bx, by = mids[0]
    if len(mids) > 1:
        _dash(sp, mids[0][0], by, mids[-1][0])
    return xs, bx, by


def d_mt(sp, pr, st):
    xs, bx, by = _breaker_poles(sp, pr, st, "mt")
    xe = xs[0] - 6
    _dash(sp, bx, by, xe)
    # sganciatore termico e magnetico
    sp.poly([(xe, by - 3.5), (xe - 1.8, by - 3.5), (xe - 1.8, by - 1.5), (xe - 3.6, by - 1.5)])
    sp.rect(xe - 3.6, by + 0.5, 3.6, 3)
    sp.line(xe, by - 3.5, xe, by + 3.5)


def d_mpcb(sp, pr, st):
    d_mt(sp, pr, st)
    xs = _pole_xs(_poles(pr))
    sp.text(xs[0] - 8, -7.5, "I>", 1.8, (0, 0), upright=False)


def d_disc(sp, pr, st):
    xs, bx, by = _breaker_poles(sp, pr, st, "disc")
    op_turn(sp, bx, by, xs[0] - 7)


def d_thermal(sp, pr, st):
    xs = _pole_xs(3)
    for x in xs:
        sp.line(x, -10, x, -3)
        sp.poly([(x, -3), (x - 2, -3), (x - 2, 3), (x, 3)])
        sp.line(x, 3, x, 10)
    sp.rect(xs[0] - 4, -5, xs[-1] - xs[0] + 6, 10, dash=True, lw=THIN_W)
    if st.get("tripped"):
        sp.text(xs[-1] + 3, -6.5, "!", 2.5, (1, 0), bold=True)


def d_th_nc(sp, pr, st):
    bx, by = _nc(sp, 0, 0, bool(st.get("act")))
    op_thermal(sp, bx, by)


def d_th_no(sp, pr, st):
    bx, by = _no(sp, 0, 0, bool(st.get("act")))
    op_thermal(sp, bx, by)


reg(SymbolDef("fuse", "Fusibile", "Fuse", "F", d_fuse, _pole_terms,
              lambda pr: _pole_bbox(pr, -3), props=[POLES_PROP("1")], label_at=_pole_label(4)))
reg(SymbolDef("mt", "Interruttore magnetotermico", "Miniature circuit breaker", "Q", d_mt,
              _pole_terms, lambda pr: _pole_bbox(pr, -12), props=[POLES_PROP("1")],
              operable=True, has_init=True, label_at=_pole_label(5)))
reg(SymbolDef("disc", "Sezionatore", "Disconnector", "Q", d_disc, _pole_terms,
              lambda pr: _pole_bbox(pr, -10), props=[POLES_PROP("3")],
              operable=True, has_init=True, label_at=_pole_label(5)))
reg(SymbolDef("mpcb", "Salvamotore", "Motor protection breaker", "Q", d_mpcb,
              lambda pr: _pole_terms({"poles": 3}), lambda pr: _pole_bbox({"poles": 3}, -12),
              operable=True, has_init=True, label_at=_pole_label(5)))
reg(SymbolDef("thermal", "Relè termico (potenza)", "Thermal overload relay (power)", "F", d_thermal,
              lambda pr: _pole_terms({"poles": 3}), (-15, -10, 30, 20), role="master", group="F",
              operable=True, label_at=(15, 0)))
reg(SymbolDef("th_nc", "Contatto relè termico NC 95-96", "Overload relay contact NC 95-96", "F",
              d_th_nc, [Term("95", 0, -10), Term("96", 0, 10)], (-11, -10, 16, 20),
              role="slave", group="F"))
reg(SymbolDef("th_no", "Contatto relè termico NA 97-98", "Overload relay contact NO 97-98", "F",
              d_th_no, [Term("97", 0, -10), Term("98", 0, 10)], (-11, -10, 16, 20),
              role="slave", group="F"))

# ---------------------------------------------------------------------------
# Comando
# ---------------------------------------------------------------------------

T_NO = [Term("13", 0, -10), Term("14", 0, 10)]
T_NC = [Term("11", 0, -10), Term("12", 0, 10)]


def d_pb_no(sp, pr, st):
    op_push(sp, *_no(sp, 0, 0, _active(st)))


def d_pb_nc(sp, pr, st):
    op_push(sp, *_nc(sp, 0, 0, _active(st)))


def d_sel_no(sp, pr, st):
    op_turn(sp, *_no(sp, 0, 0, _active(st)))


def d_sel_nc(sp, pr, st):
    op_turn(sp, *_nc(sp, 0, 0, _active(st)))


def d_estop(sp, pr, st):
    op_mushroom(sp, *_nc(sp, 0, 0, _active(st)))


def d_ls_no(sp, pr, st):
    op_roller(sp, *_no(sp, 0, 0, _active(st)))


def d_ls_nc(sp, pr, st):
    op_roller(sp, *_nc(sp, 0, 0, _active(st)))


def d_sel3(sp, pr, st):
    pos = int(st.get("pos", 0))
    sp.line(-5, -10, -5, -5)
    sp.line(5, -10, 5, -5)
    sp.line(0, 10, 0, 5)
    if pos == 1:
        sp.line(0, 5, -5, -5)
    elif pos == 2:
        sp.line(0, 5, 5, -5)
    else:
        sp.line(0, 5, 0, -4)
    op_turn(sp, -1.0 if pos != 2 else 1.0, 1.0, -10)


reg(SymbolDef("pb_no", "Pulsante NA", "Pushbutton NO", "S", d_pb_no, T_NO, (-11, -10, 16, 20),
              operable=True))
reg(SymbolDef("pb_nc", "Pulsante NC", "Pushbutton NC", "S", d_pb_nc, T_NC, (-11, -10, 16, 20),
              operable=True))
reg(SymbolDef("sel_no", "Selettore NA", "Selector switch NO", "S", d_sel_no, T_NO,
              (-11, -10, 16, 20), operable=True))
reg(SymbolDef("sel_nc", "Selettore NC", "Selector switch NC", "S", d_sel_nc, T_NC,
              (-11, -10, 16, 20), operable=True))
reg(SymbolDef("sel3", "Selettore 3 posizioni (1-0-2)", "3-position selector (1-0-2)", "S", d_sel3,
              [Term("2", -5, -10), Term("4", 5, -10), Term("1", 0, 10)], (-13, -10, 21, 20),
              operable=True, label_at=(8, 0)))
reg(SymbolDef("estop", "Fungo di emergenza", "Emergency stop", "S", d_estop, T_NC,
              (-12, -10, 17, 20), operable=True))
reg(SymbolDef("ls_no", "Finecorsa NA", "Limit switch NO", "SQ", d_ls_no, T_NO, (-11, -10, 16, 20),
              operable=True))
reg(SymbolDef("ls_nc", "Finecorsa NC", "Limit switch NC", "SQ", d_ls_nc, T_NC, (-11, -10, 16, 20),
              operable=True))

# ---------------------------------------------------------------------------
# Contattori e relè
# ---------------------------------------------------------------------------

VOLT_COIL = [("24 V AC", "24 V AC", "24 V AC"), ("24 V DC", "24 V DC", "24 V DC"),
             ("110 V AC", "110 V AC", "110 V AC"), ("230 V AC", "230 V AC", "230 V AC"),
             ("400 V AC", "400 V AC", "400 V AC")]


def _coil_body(sp, st):
    fill = "#ffcdd2" if st.get("on") else None
    sp.line(0, -10, 0, -2.5)
    sp.line(0, 2.5, 0, 10)
    sp.rect(-5, -2.5, 10, 5, fill=fill)


def d_coil(sp, pr, st):
    _coil_body(sp, st)


def _countdown(sp, st):
    x = -10.5
    if hourglass_state(st):   # clessidra animata dentro la bobina (solo in simulazione)
        hourglass(sp, 0, 0.1, 4.4, st["hg"], st.get("remain") is not None and "flip" not in st,
                  st.get("flip", 0))
    r = st.get("remain")
    if r is not None:
        from .i18n import language
        txt = ("%.1f s" % r).replace(".", "," if language() == "it" else ".")
        sp.text(x, 0, txt, 2.4, (-1, 0), bold=True, color=_qc("#d32f2f"))


def d_coil_ton(sp, pr, st):
    _coil_body(sp, st)
    sp.rect(-9, -2.5, 4, 5)
    sp.line(-9, -2.5, -5, 2.5)
    sp.line(-9, 2.5, -5, -2.5)
    _countdown(sp, st)


def d_coil_toff(sp, pr, st):
    _coil_body(sp, st)
    sp.rect(-9, -2.5, 4, 5, fill="#141414")
    _countdown(sp, st)


def _wave(sp, x0, y0, w, h, lw=0.25):
    """Onda quadra (simbolo del lampeggiatore / pausa-lavoro)."""
    s = w / 4.0
    sp.poly([(x0, y0 + h / 2), (x0 + s, y0 + h / 2), (x0 + s, y0 - h / 2), (x0 + 2 * s, y0 - h / 2),
             (x0 + 2 * s, y0 + h / 2), (x0 + 3 * s, y0 + h / 2), (x0 + 3 * s, y0 - h / 2),
             (x0 + 4 * s, y0 - h / 2)], w=lw)


def d_coil_tpl(sp, pr, st):
    _coil_body(sp, st)
    sp.rect(-9, -2.5, 4, 5)
    _wave(sp, -8.5, 0, 3, 2.6)
    _countdown(sp, st)


def _num_s(t, lang):
    try:
        return ("%g" % float(t)).replace(".", "," if lang == "it" else ".")
    except (TypeError, ValueError):
        return str(t)


def _tpl_extra(pr, lang):
    return "%s %s s / %s %s s" % ("P" if lang == "it" else "P", _num_s(pr.get("pause", 2), lang),
                                  "L" if lang == "it" else "W", _num_s(pr.get("work", 2), lang))


def _time_extra(pr, lang):
    t = pr.get("time", 5)
    try:
        t = float(t)
        ts = ("%g" % t).replace(".", "," if lang == "it" else ".")
    except (TypeError, ValueError):
        ts = str(t)
    return "t = %s s" % ts


T_COIL = [Term("A1", 0, -10), Term("A2", 0, 10)]
reg(SymbolDef("coil", "Bobina contattore / relè", "Contactor / relay coil", "KM", d_coil, T_COIL,
              (-6, -10, 12, 20), role="master", group="K",
              props=[PropDef("voltage", "choice", "230 V AC", "p_coil_voltage", VOLT_COIL)]))


def d_aux_no(sp, pr, st):
    _no(sp, 0, 0, _active(st))


def d_aux_nc(sp, pr, st):
    _nc(sp, 0, 0, _active(st))


def d_main(sp, pr, st):
    xs = _pole_xs(_poles(pr))
    mids = []
    for x in xs:
        mids.append(_no(sp, x, 0, _active(st)))
        sp.arc(x - 1.25, -6.25, 2.5, 2.5, 180, 180)
    if len(xs) > 1:
        _dash(sp, mids[0][0], mids[0][1], mids[-1][0])


reg(SymbolDef("aux_no", "Contatto ausiliario NA", "Auxiliary contact NO", "KM", d_aux_no,
              [Term("13", 0, -10), Term("14", 0, 10)], (-5, -10, 10, 20), role="slave", group="K",
              label_at=(5, 0)))
reg(SymbolDef("aux_nc", "Contatto ausiliario NC", "Auxiliary contact NC", "KM", d_aux_nc,
              [Term("21", 0, -10), Term("22", 0, 10)], (-5, -10, 10, 20), role="slave", group="K",
              label_at=(6, 0)))
reg(SymbolDef("main", "Contatti principali", "Main contacts", "KM", d_main, _pole_terms,
              lambda pr: _pole_bbox(pr, -5), role="slave", group="K",
              props=[POLES_PROP("3")], label_at=_pole_label(5)))

# ---------------------------------------------------------------------------
# Temporizzatori
# ---------------------------------------------------------------------------

TIME_PROP = PropDef("time", "float", 5.0, "p_time", minimum=0.1, maximum=3600)
reg(SymbolDef("coil_ton", "Bobina ritardata all'eccitazione", "On-delay timer coil", "KT",
              d_coil_ton, T_COIL, (-10, -10, 16, 20), role="master", group="KT",
              props=[TIME_PROP, PropDef("voltage", "choice", "230 V AC", "p_coil_voltage", VOLT_COIL)],
              extra=_time_extra))
reg(SymbolDef("coil_toff", "Bobina ritardata alla diseccitazione", "Off-delay timer coil", "KT",
              d_coil_toff, T_COIL, (-10, -10, 16, 20), role="master", group="KT",
              props=[TIME_PROP, PropDef("voltage", "choice", "230 V AC", "p_coil_voltage", VOLT_COIL)],
              extra=_time_extra))


reg(SymbolDef("coil_tpl", "Bobina temporizzata pausa-lavoro", "Pause-work (interval) timer coil",
              "KT", d_coil_tpl, T_COIL, (-10, -10, 16, 20), role="master", group="KT",
              props=[PropDef("pause", "float", 2.0, "p_pause", minimum=0.1, maximum=3600),
                     PropDef("work", "float", 2.0, "p_work", minimum=0.1, maximum=3600),
                     PropDef("voltage", "choice", "230 V AC", "p_coil_voltage", VOLT_COIL)],
              extra=_tpl_extra))


def _mk_cyc(no):
    def d(sp, pr, st):
        m = _no(sp, 0, 0, _active(st)) if no else _nc(sp, 0, 0, _active(st))
        _dash(sp, m[0], m[1], -6)
        sp.rect(-10, m[1] - 2, 4, 4)
        _wave(sp, -9.6, m[1], 3.2, 2.2)
    return d


def _mk_timed(no, on):
    def d(sp, pr, st):
        m = _no(sp, 0, 0, _active(st)) if no else _nc(sp, 0, 0, _active(st))
        op_timer(sp, m[0], m[1], on)
    return d


T_TNO = [Term("67", 0, -10), Term("68", 0, 10)]
T_TNC = [Term("55", 0, -10), Term("56", 0, 10)]
reg(SymbolDef("t_no_on", "Contatto NA ritardato all'eccitazione", "On-delay contact NO", "KT",
              _mk_timed(True, True), T_TNO, (-11, -10, 16, 20), role="slave", group="KT"))
reg(SymbolDef("t_nc_on", "Contatto NC ritardato all'eccitazione", "On-delay contact NC", "KT",
              _mk_timed(False, True), T_TNC, (-11, -10, 16, 20), role="slave", group="KT"))
reg(SymbolDef("t_no_off", "Contatto NA ritardato alla diseccitazione", "Off-delay contact NO", "KT",
              _mk_timed(True, False), T_TNO, (-11, -10, 16, 20), role="slave", group="KT"))
reg(SymbolDef("t_nc_off", "Contatto NC ritardato alla diseccitazione", "Off-delay contact NC", "KT",
              _mk_timed(False, False), T_TNC, (-11, -10, 16, 20), role="slave", group="KT"))
reg(SymbolDef("t_no_cyc", "Contatto NA pausa-lavoro", "Pause-work contact NO", "KT",
              _mk_cyc(True), T_TNO, (-11, -10, 16, 20), role="slave", group="KT"))
reg(SymbolDef("t_nc_cyc", "Contatto NC pausa-lavoro", "Pause-work contact NC", "KT",
              _mk_cyc(False), T_TNC, (-11, -10, 16, 20), role="slave", group="KT"))

# ---------------------------------------------------------------------------
# Utilizzatori e segnalazione
# ---------------------------------------------------------------------------

LAMP_COLORS = [("RD", "Rosso", "Red"), ("GN", "Verde", "Green"), ("YE", "Giallo", "Yellow"),
               ("BU", "Blu", "Blue"), ("WH", "Bianco", "White"), ("OG", "Arancione", "Orange")]
LAMP_FILL = {"RD": "#ef5350", "GN": "#66bb6a", "YE": "#ffee58", "BU": "#42a5f5",
             "WH": "#fafafa", "OG": "#ffa726"}


def d_lamp(sp, pr, st):
    c = pr.get("color", "RD")
    sp.line(0, -10, 0, -4)
    sp.line(0, 4, 0, 10)
    sp.circle(0, 0, 4, fill=LAMP_FILL.get(c) if st.get("on") else None)
    k = 4 * 0.7071
    sp.line(-k, -k, k, k)
    sp.line(-k, k, k, -k)
    sp.text(-5, 3.5, c, 1.6, (-1, 0))


def d_buzzer(sp, pr, st):
    sp.line(0, -10, 0, -4)
    sp.arc(-4, -4, 8, 8, 0, 180)
    sp.line(-4, 0, 4, 0)
    sp.line(0, 0, 0, 10)
    _sound(sp, st)


def _sound(sp, st):
    if st.get("on"):
        red = _qc("#d32f2f")
        for r in (5.5, 7.5):
            sp.p.setPen(sp._pen(0.3, color=red))
            sp.p.setTransform(sp.geo)
            from PySide6.QtCore import QRectF as _R
            sp.p.drawArc(_R(-r, -r - 1, 2 * r, 2 * r), int(-35 * 16), int(70 * 16))


def d_siren(sp, pr, st):
    sp.line(0, -10, 0, -3)
    sp.poly([(-1.8, -3), (1.8, -3), (4.5, 3), (-4.5, 3)], closed=True,
            fill="#ffcdd2" if st.get("on") else None)
    sp.line(0, 3, 0, 10)
    _sound(sp, st)


def _motor_circle(sp, cy, r, terms_top, terms_bot, txt1, txt2, on, direction=0):
    sp.circle(0, cy, r, fill="#fff3c4" if on else None)
    for x in terms_top:
        y = cy - math.sqrt(max(r * r - x * x, 0))
        sp.line(x, -10, x, y)
    for x, yb in terms_bot:
        y = cy + math.sqrt(max(r * r - x * x, 0))
        sp.line(x, y, x, yb)
    sp.text(0, cy - 1.6, txt1, 3.2, (0, 0), bold=True)
    sp.text(0, cy + 2.6, txt2, 2.0, (0, 0))
    if on and direction:
        a0 = 30 if direction > 0 else 150
        sp.arc(-r - 1.5, cy - r - 1.5, 2 * r + 3, 2 * r + 3, a0, 60 if direction > 0 else -60)


def d_motor3(sp, pr, st):
    _motor_circle(sp, 3, 7, [-5, 0, 5], [], "M", "3~", st.get("on"), st.get("dir", 0))


def d_motor6(sp, pr, st):
    _motor_circle(sp, 2.5, 7, [-5, 0, 5], [(-5, 15), (0, 15), (5, 15)], "M", "3~",
                  st.get("on"), st.get("dir", 0))


def d_motor1(sp, pr, st):
    _motor_circle(sp, 3, 7, [-5, 5], [], "M", "1~", st.get("on"), st.get("dir", 0))


def d_motordc(sp, pr, st):
    _motor_circle(sp, 3, 7, [-5, 5], [], "M", "", st.get("on"), st.get("dir", 0))
    sp.line(-2.2, 5.2, 2.2, 5.2)
    for x in (-2.2, -0.7, 0.8):
        sp.line(x, 6.4, x + 0.9, 6.4)


def d_resistor(sp, pr, st):
    sp.line(0, -10, 0, -5)
    sp.line(0, 5, 0, 10)
    sp.rect(-1.5, -5, 3, 10, fill="#ffccbc" if st.get("on") else None)


reg(SymbolDef("lamp", "Lampada di segnalazione", "Indicator lamp", "H", d_lamp,
              [Term("X1", 0, -10), Term("X2", 0, 10)], (-6, -10, 11, 20),
              props=[PropDef("color", "choice", "RD", "p_color", LAMP_COLORS)], label_at=(6, 0)))
reg(SymbolDef("buzzer", "Cicalino", "Buzzer", "HA", d_buzzer,
              [Term("1", 0, -10), Term("2", 0, 10)], (-5, -10, 10, 20), label_at=(6, 0)))
reg(SymbolDef("siren", "Sirena", "Siren", "HA", d_siren,
              [Term("1", 0, -10), Term("2", 0, 10)], (-5, -10, 10, 20), label_at=(6, 0)))
reg(SymbolDef("motor3", "Motore trifase", "Three-phase motor", "M", d_motor3,
              [Term("U", -5, -10, lx=-6, ly=-7.5, ld=(-1, 0)), Term("V", 0, -10, lx=1, ly=-7.5),
               Term("W", 5, -10, lx=6, ly=-7.5)], (-9, -10, 18, 21), label_at=(9, 5)))
reg(SymbolDef("motor6", "Motore trifase 6 morsetti (Y/Δ)", "Three-phase motor 6 terminals (Y/Δ)", "M",
              d_motor6,
              [Term("U1", -5, -10, lx=-6, ly=-7.5, ld=(-1, 0)), Term("V1", 0, -10, lx=1, ly=-7.5),
               Term("W1", 5, -10, lx=6, ly=-7.5),
               Term("W2", -5, 15, lx=-6, ly=12.5, ld=(-1, 0)), Term("U2", 0, 15, lx=1, ly=12.5),
               Term("V2", 5, 15, lx=6, ly=12.5)], (-9, -10, 18, 25), label_at=(9, 2.5)))
reg(SymbolDef("motor1", "Motore monofase", "Single-phase motor", "M", d_motor1,
              [Term("U1", -5, -10, lx=-6, ly=-7.5, ld=(-1, 0)), Term("U2", 5, -10, lx=6, ly=-7.5)],
              (-9, -10, 18, 21), label_at=(9, 5)))
reg(SymbolDef("motordc", "Motore in corrente continua", "DC motor", "M", d_motordc,
              [Term("A1", -5, -10, "A1 +", lx=-6, ly=-7.5, ld=(-1, 0)),
               Term("A2", 5, -10, "A2 −", lx=6, ly=-7.5)], (-9, -10, 18, 21), label_at=(9, 5)))
reg(SymbolDef("resistor", "Resistenza", "Resistor", "R", d_resistor,
              [Term("1", 0, -10), Term("2", 0, 10)], (-3, -10, 6, 20), label_at=(4, 0)))

# ---------------------------------------------------------------------------
# Sensori
# ---------------------------------------------------------------------------

SENSOR_TYPES = [("ind", "Induttivo", "Inductive"), ("cap", "Capacitivo", "Capacitive"),
                ("photo", "Fotoelettrico", "Photoelectric")]
CT_OPTIONS = [("no", "NA", "NO"), ("nc", "NC", "NC")]


def _sensor_box(sp, pr, st):
    sp.line(0, -10, 0, -6)
    sp.line(0, 6, 0, 10)
    sp.rect(-9, -6, 12, 12)
    sp.line(0, -6, 0, -3.5)
    sp.line(0, 3.5, 0, 6)
    if st.get("act"):
        sp.line(0, 3.5, -0.6, -3.8)
    else:
        sp.line(0, 3.5, -2.6, -3.8)
    # simbolo di prossimità (rombo) e tipo
    cx, cy, k = -5.8, 0, 2.2
    sp.poly([(cx, cy - k), (cx + k, cy), (cx, cy + k), (cx - k, cy)], closed=True, w=THIN_W)
    t = pr.get("stype", "ind")
    if t == "ind":
        sp.rect(cx - 0.8, cy - 0.6, 1.6, 1.2, lw=THIN_W)
    elif t == "cap":
        sp.line(cx - 0.5, cy - 0.9, cx - 0.5, cy + 0.9, w=THIN_W)
        sp.line(cx + 0.5, cy - 0.9, cx + 0.5, cy + 0.9, w=THIN_W)
    else:
        sp.line(cx - 1.0, cy + 0.8, cx + 0.6, cy - 0.6, w=THIN_W)
        sp.line(cx + 0.6, cy - 0.6, cx + 0.6, cy + 0.1, w=THIN_W)
        sp.line(cx + 0.6, cy - 0.6, cx - 0.1, cy - 0.6, w=THIN_W)
    _dash(sp, cx + k, 0, -1.4)


def d_prox2(sp, pr, st):
    _sensor_box(sp, pr, st)


def d_prox3(sp, pr, st):
    _sensor_box(sp, pr, st)
    sp.line(3, 3, 10, 3)
    sp.line(10, 3, 10, 10)
    sp.text(-8.4, -4.6, pr.get("out", "PNP"), 1.4, (1, 0), upright=False)


def _ct_terms(pr):
    if pr.get("ct", "no") == "nc":
        return [Term("11", 0, -10), Term("12", 0, 10)]
    return [Term("13", 0, -10), Term("14", 0, 10)]


def _mk_sw(op):
    def d(sp, pr, st):
        if pr.get("ct", "no") == "nc":
            m = _nc(sp, 0, 0, _active(st))
        else:
            m = _no(sp, 0, 0, _active(st))
        op(sp, m)
    return d


reg(SymbolDef("prox2", "Sensore di prossimità 2 fili", "2-wire proximity sensor", "B", d_prox2,
              [Term("BN", 0, -10), Term("BU", 0, 10)], (-10, -10, 14, 20),
              props=[PropDef("stype", "choice", "ind", "p_stype", SENSOR_TYPES)],
              operable=True, label_at=(5, -3)))
reg(SymbolDef("prox3", "Sensore di prossimità 3 fili", "3-wire proximity sensor", "B", d_prox3,
              [Term("BN", 0, -10), Term("BK", 0, 10), Term("BU", 10, 10, lx=11, ly=7.4)],
              (-10, -10, 21, 20),
              props=[PropDef("stype", "choice", "ind", "p_stype", SENSOR_TYPES),
                     PropDef("out", "choice", "PNP", "p_out",
                             [("PNP", "PNP", "PNP"), ("NPN", "NPN", "NPN")])],
              operable=True, label_at=(5, -3)))
reg(SymbolDef("pressure", "Pressostato", "Pressure switch", "BP",
              _mk_sw(lambda sp, m: op_box(sp, m[0], m[1], "p")), _ct_terms, (-13, -10, 18, 20),
              props=[PropDef("ct", "choice", "no", "p_ct", CT_OPTIONS)], operable=True))
reg(SymbolDef("thermostat", "Termostato", "Thermostat", "BT",
              _mk_sw(lambda sp, m: op_box(sp, m[0], m[1], "θ")), _ct_terms, (-13, -10, 18, 20),
              props=[PropDef("ct", "choice", "no", "p_ct", CT_OPTIONS)], operable=True))
reg(SymbolDef("float", "Interruttore a galleggiante", "Float switch", "BL",
              _mk_sw(lambda sp, m: op_float(sp, m[0], m[1])), _ct_terms, (-13, -10, 18, 20),
              props=[PropDef("ct", "choice", "no", "p_ct", CT_OPTIONS)], operable=True))

# ---------------------------------------------------------------------------
# PLC e attuatori
# ---------------------------------------------------------------------------

IO_COUNT = PropDef("n", "choice", "8", "p_io", [("4", "4", "4"), ("8", "8", "8")])


def _plc_in_terms(pr):
    n = int(pr.get("n", 8))
    ts = [Term("I0.%d" % i, 10 * i, -10, lx=10 * i, ly=-2.6, ld=(0, 0)) for i in range(n)]
    ts.append(Term("M", 0, 15, lx=0, ly=7.6, ld=(0, 0)))
    ts.append(Term("L+", 10, 15, lx=10, ly=7.6, ld=(0, 0)))
    return ts


def _plc_out_terms(pr):
    n = int(pr.get("n", 8))
    ts = [Term("1L", 0, -10, lx=0, ly=-2.6, ld=(0, 0))]
    ts += [Term("Q0.%d" % i, 10 * (i + 1), 15, lx=10 * (i + 1), ly=7.6, ld=(0, 0))
           for i in range(n)]
    return ts


def _plc_box(sp, pr, st, title, n_cols):
    w = 10 * (n_cols - 1) + 10
    sp.rect(-5, -5, w, 15)
    sp.text(w / 2 - 5, 2.5, title, 2.0, (0, 0), bold=True, upright=False)


def d_plc_in(sp, pr, st):
    n = int(pr.get("n", 8))
    _plc_box(sp, pr, st, "PLC  IN", n)
    lit = st.get("inputs", {})
    for i in range(n):
        sp.line(10 * i, -10, 10 * i, -5)
        if lit.get(i):
            sp.circle(10 * i, 0.3, 0.9, fill="#43a047", lw=THIN_W)
    sp.line(0, 10, 0, 15)
    sp.line(10, 10, 10, 15)


def d_plc_out(sp, pr, st):
    n = int(pr.get("n", 8))
    _plc_box(sp, pr, st, "PLC  OUT", n + 1)
    sp.line(0, -10, 0, -5)
    forced = st.get("outputs", {})
    for i in range(n):
        x = 10 * (i + 1)
        sp.line(x, 10, x, 15)
        if forced.get(i):
            sp.circle(x, 5.6, 0.9, fill="#e53935", lw=THIN_W)


def _plc_in_bbox(pr):
    n = int(pr.get("n", 8))
    return (-5, -10, 10 * n, 25)


def _plc_out_bbox(pr):
    n = int(pr.get("n", 8))
    return (-5, -10, 10 * (n + 1), 25)


def d_valve(sp, pr, st):
    sp.line(0, -10, 0, -2.5)
    sp.line(0, 2.5, 0, 10)
    sp.rect(-5, -2.5, 10, 5, fill="#ffcdd2" if st.get("on") else None)
    sp.line(-5, 2.5, 5, -2.5)


reg(SymbolDef("plc_in", "PLC - modulo ingressi", "PLC - input module", "A", d_plc_in,
              _plc_in_terms, _plc_in_bbox, props=[IO_COUNT], label_at=(-6, -7), label_dir=(-1, 0)))
reg(SymbolDef("plc_out", "PLC - modulo uscite", "PLC - output module", "A", d_plc_out,
              _plc_out_terms, _plc_out_bbox, props=[IO_COUNT], label_at=(-6, -7),
              label_dir=(-1, 0)))
reg(SymbolDef("valve", "Elettrovalvola", "Solenoid valve", "YV", d_valve,
              [Term("A1", 0, -10), Term("A2", 0, 10)], (-6, -10, 12, 20), label_at=(6, 0)))

# ---------------------------------------------------------------------------
# Collegamenti
# ---------------------------------------------------------------------------


def d_terminal(sp, pr, st):
    sp.line(0, -5, 0, -1.2)
    sp.line(0, 1.2, 0, 5)
    sp.circle(0, 0, 1.2)


def _tstrip_terms(pr):
    n = int(pr.get("count", 4))
    ts = []
    for i in range(n):
        ts.append(Term("%da" % (i + 1), 10 * i, -5, str(i + 1), lx=10 * i + 1.6, ly=0, ld=(1, 0)))
        ts.append(Term("%db" % (i + 1), 10 * i, 5, ""))
    return ts


def d_tstrip(sp, pr, st):
    n = int(pr.get("count", 4))
    sp.rect(-3, -2.5, 10 * (n - 1) + 6, 5, dash=True, lw=THIN_W)
    for i in range(n):
        x = 10 * i
        sp.line(x, -5, x, -1.2)
        sp.line(x, 1.2, x, 5)
        sp.circle(x, 0, 1.2)


def d_offpage(sp, pr, st):
    sp.poly([(0, 0), (3, -2.5), (17, -2.5), (17, 2.5), (3, 2.5)], closed=True)
    sp.text(10, 0, pr.get("name", ""), 2.2, (0, 0), bold=True)
    dest = pr.get("dest", "")
    if dest:
        sp.text(18.5, 0, "→ " + dest, 1.8, (1, 0))


reg(SymbolDef("terminal", "Morsetto", "Terminal", "X", d_terminal,
              [Term("a", 0, -5, ""), Term("b", 0, 5, "")], (-2, -5, 4, 10),
              props=[PropDef("num", "str", "1", "p_num")], label_at=(2.5, 0),
              label_fmt=lambda name, pr: "%s:%s" % (name, pr.get("num", "")) if pr.get("num") else name))
reg(SymbolDef("tstrip", "Morsettiera", "Terminal strip", "X", d_tstrip, _tstrip_terms,
              lambda pr: (-4, -5, 10 * (int(pr.get("count", 4)) - 1) + 8, 10),
              props=[PropDef("count", "int", 4, "p_count", minimum=2, maximum=24)],
              label_at=(-5, 0), label_dir=(-1, 0)))
reg(SymbolDef("offpage", "Rimando ad altro foglio", "Off-page connector", "", d_offpage,
              [Term("1", 0, 0, "")], (0, -3, 18, 6), role="none",
              props=[PropDef("dest", "str", "", "p_dest")], show_name=False))

# ---------------------------------------------------------------------------
# Categorie per la barra a categorie
# ---------------------------------------------------------------------------

# (chiave categoria, simbolo icona, [(id simbolo, preset props, nome it, nome en)])
CATEGORIES = [
    ("cat_supply", ("line", {"pot": "L1"}), [
        ("line", {"pot": "L1"}, "Linea L1", "Line L1"),
        ("line", {"pot": "L2"}, "Linea L2", "Line L2"),
        ("line", {"pot": "L3"}, "Linea L3", "Line L3"),
        ("line", {"pot": "N"}, "Neutro N", "Neutral N"),
        ("line", {"pot": "PE"}, "Protezione PE", "Protective earth PE"),
        ("line", {"pot": "L"}, "Fase L", "Phase L"),
        ("line", {"pot": "+"}, "Positivo +", "Positive +"),
        ("line", {"pot": "-"}, "Negativo −", "Negative −"),
        None,
        ("sup3", {}, None, None),
        ("sup1", {}, None, None),
        ("supdc", {}, None, None),
    ]),
    ("cat_protect", ("mt", {"poles": "1"}), [
        ("fuse", {"poles": "1"}, "Fusibile unipolare", "Fuse, 1-pole"),
        ("fuse", {"poles": "3"}, "Fusibili tripolari", "Fuses, 3-pole"),
        None,
        ("mt", {"poles": "1"}, "Magnetotermico unipolare", "MCB 1-pole"),
        ("mt", {"poles": "2"}, "Magnetotermico bipolare", "MCB 2-pole"),
        ("mt", {"poles": "3"}, "Magnetotermico tripolare", "MCB 3-pole"),
        ("disc", {"poles": "3"}, "Sezionatore tripolare", "Disconnector 3-pole"),
        ("mpcb", {}, None, None),
        None,
        ("thermal", {}, None, None),
        ("th_nc", {}, None, None),
        ("th_no", {}, None, None),
    ]),
    ("cat_command", ("pb_no", {}), [
        ("pb_no", {}, None, None),
        ("pb_nc", {}, None, None),
        ("sel_no", {}, None, None),
        ("sel_nc", {}, None, None),
        ("sel3", {}, None, None),
        ("estop", {}, None, None),
        ("ls_no", {}, None, None),
        ("ls_nc", {}, None, None),
    ]),
    ("cat_relay", ("coil", {}), [
        ("coil", {}, None, None),
        ("aux_no", {}, None, None),
        ("aux_nc", {}, None, None),
        ("main", {"poles": "3"}, None, None),
    ]),
    ("cat_timer", ("coil_ton", {}), [
        ("coil_ton", {}, None, None),
        ("coil_toff", {}, None, None),
        ("coil_tpl", {}, None, None),
        None,
        ("t_no_on", {}, None, None),
        ("t_nc_on", {}, None, None),
        ("t_no_off", {}, None, None),
        ("t_nc_off", {}, None, None),
        ("t_no_cyc", {}, None, None),
        ("t_nc_cyc", {}, None, None),
    ]),
    ("cat_loads", ("lamp", {}), [
        ("lamp", {}, None, None),
        ("buzzer", {}, None, None),
        ("siren", {}, None, None),
        None,
        ("motor3", {}, None, None),
        ("motor6", {}, None, None),
        ("motor1", {}, None, None),
        ("motordc", {}, None, None),
        None,
        ("resistor", {}, None, None),
    ]),
    ("cat_sensors", ("prox3", {}), [
        ("prox2", {"stype": "ind"}, None, None),
        ("prox3", {"stype": "ind"}, None, None),
        ("prox3", {"stype": "photo"}, "Fotocellula 3 fili", "Photoelectric sensor, 3-wire"),
        ("prox3", {"stype": "cap"}, "Sensore capacitivo 3 fili", "Capacitive sensor, 3-wire"),
        None,
        ("pressure", {}, None, None),
        ("thermostat", {}, None, None),
        ("float", {}, None, None),
    ]),
    ("cat_plc", ("plc_in", {"n": "4"}), [
        ("plc_in", {}, None, None),
        ("plc_out", {}, None, None),
        ("valve", {}, None, None),
    ]),
    ("cat_conn", ("terminal", {}), [
        ("terminal", {}, None, None),
        ("tstrip", {}, None, None),
        ("@junction", {}, "Nodo di giunzione", "Junction node"),
        ("offpage", {}, None, None),
    ]),
]


def entry_name(entry, lang):
    sid, preset, it, en = entry
    if it:
        return it if lang == "it" else en
    return LIB[sid].name(lang)


def comp_key(sym, props, name):
    """Tasto associato al comando: quello delle proprietà o, per i simboli con tasto
    automatico, la cifra finale del nome (S1 → "1", fino a 9)."""
    k = props.get("key", "") or ""
    if not k and sym.auto_key:
        m = re.search(r"(\d+)$", name or "")
        if m and 1 <= int(m.group(1)) <= 9:
            k = m.group(1)
    return k


# simboli cartoon del livello Scuola elementare
from .symbols_kids import KIDS_CATEGORIES  # noqa: E402,F401
# simboli del livello Scuola media
from .symbols_media import MEDIA_CATEGORIES  # noqa: E402,F401
