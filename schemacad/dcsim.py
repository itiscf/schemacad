"""Simulazione con volt e ohm del livello Scuola media (SPEC §6.3).

  - fili e contatti chiusi sono conduttori ideali: formano le reti (come nella fase 2);
  - alimentatori e batterie: generatori di tensione con una piccola resistenza interna
    (equivalente di Norton, così il sistema non è mai singolare);
  - resistenze e carichi: conduttanze; i carichi da tensione e potenza nominali;
  - LED: tensione di soglia più una piccola resistenza, modello a tratti (acceso/spento)
    ricalcolato finché lo stato è coerente;
  - analisi nodale (G·v = i) risolta con l'eliminazione di Gauss.
"""
from collections import deque

from PySide6.QtGui import QColor

from .i18n import tr
from .simulator import CURRENT_W, SHORT_COLOR, Simulator
from .symbols_media import LED_VF, SEL_POS, _sel_out, vn

# parametri elettrici
R_INT = {"m_psu": 0.2, "m_aa": 0.15, "m_li": 0.1, "m_gel": 0.05}   # per elemento
CELL_V = {"m_aa": 1.5, "m_li": 3.6}
P_NOM = {"m_lamp": 1.0, "m_motor": 2.0, "m_buzzer": 0.2, "m_beacon": 2.0,   # watt
         "m_chime": 4.0, "m_fluo": 8.0,
         "m_ton": 0.5, "m_toff": 0.5, "m_tpl": 0.5}      # bobine dei temporizzatori
LED_RD = 5.0            # resistenza del LED acceso (ohm)
LED_FULL = 0.020        # corrente di piena luminosità (A)
LED_MAX = 0.040         # oltre questa corrente il LED si brucia (A)
SRC_MAX = 5.0           # corrente massima di un'alimentazione prima del cortocircuito (A)
ON_FRACTION = 0.5       # un carico funziona da metà della tensione nominale
GMIN = 1e-9
I_EPS = 1e-4            # corrente sotto cui un filo non è "percorso da corrente"

SOURCES = set(R_INT)
LOADS = set(P_NOM)
POLARIZED = {"m_motor", "m_buzzer", "m_led"}
TRANSIENT = {"m_chime", "m_fluo"}    # carichi animati anche dopo l'accensione o lo spegnimento
TRANSIENT_TIME = 2.0                 # secondi di animazione dopo un cambio di stato
SRC_ANIM = 1e-3                      # corrente oltre la quale la sorgente mostra l'energia
MTIMERS = {"m_ton", "m_toff", "m_tpl"}
FLIP_TIME = 0.35                     # capovolgimento della clessidra (pausa-lavoro)
TOGGLE2 = {"m_switch", "m_sel01", "m_dev", "m_inv"}
THREE = set(SEL_POS)
COMMANDS = {"m_button", "m_comm"} | TOGGLE2 | THREE
POS_INIT = {"m_sel102": 1, "m_lever": 1}

COL_HIGH = QColor("#d32f2f")
COL_LOW = QColor("#1565c0")
COL_MID = QColor("#ef6c00")


def source_params(c):
    sid = c.sym.id
    if sid == "m_psu":
        return float(c.props.get("v", "12")), R_INT[sid]
    if sid in CELL_V:
        n = max(1, int(c.props.get("n", 1)))
        return n * CELL_V[sid], n * R_INT[sid]
    return 12.0, R_INT[sid]


def solve_linear(A, b):
    """Eliminazione di Gauss con pivot parziale (A è modificata)."""
    n = len(b)
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(A[i][k]))
        if abs(A[p][k]) < 1e-30:
            continue
        if p != k:
            A[k], A[p] = A[p], A[k]
            b[k], b[p] = b[p], b[k]
        akk = A[k][k]
        rk = A[k]
        for i in range(k + 1, n):
            f = A[i][k] / akk
            if f:
                ri = A[i]
                for j in range(k, n):
                    ri[j] -= f * rk[j]
                b[i] -= f * b[k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = b[i] - sum(A[i][j] * x[j] for j in range(i + 1, n))
        x[i] = s / A[i][i] if abs(A[i][i]) > 1e-30 else 0.0
    return x


class DCSimulator(Simulator):
    def __init__(self, project):
        super().__init__(project)
        self.volts = {}          # rete -> tensione
        self.currents = {}       # uid -> corrente nell'elemento (A, dal 1° al 2° morsetto)
        self.burnt = None        # LED bruciato
        self.cloud_text = None
        self.short_label = None
        self.short_hint = None
        self._bounce = {}
        self._trans = {}         # uid -> (acceso, istante dell'ultimo cambio) per TRANSIENT
        # temporizzatori: uid -> tempo trascorso, uscita attivata, istante del capovolgimento
        self.mt = {c.uid: {"elapsed": 0.0, "active": False, "flip_t": None}
                   for c in self.comps if c.sym.id in MTIMERS}

    # ================================================================== comandi
    def start(self):
        for c in self.comps:
            sid = c.sym.id
            if sid == "m_button":
                self.user[c.uid] = {"act": False}
            elif sid in COMMANDS:
                self.user[c.uid] = {"pos": POS_INIT.get(sid, 0)}
        for s in self.project.sheets:
            s.clearSelection()
        self.solve()

    def tick(self, dt):
        r = super().tick(dt)
        if not (self.paused or self.short) and self.mt:
            if self._advance_timers(dt):
                self.solve()
                r = True
        if not (self.paused or self.short):
            # il campanello fa "don" anche dopo lo spegnimento: si ridisegna per un po'
            for c in self.animated:
                t0 = c.state.get("t0")
                if not c.state.get("on") and t0 is not None and \
                        self.anim_t - t0 < TRANSIENT_TIME:
                    c.update()
        return r

    def _coil(self, uid):
        return bool(self.loads_on.get(uid, {}).get("on"))

    @staticmethod
    def _period(c, t):
        if c.sym.id == "m_tpl":
            return float(c.props.get("work" if t["active"] else "pause", 2.0))
        return float(c.props.get("time", 3.0))

    def _advance_timers(self, dt):
        """Fa scorrere il tempo dei temporizzatori; True se un'uscita o un conteggio cambia."""
        changed = False
        for uid, t in self.mt.items():
            c = self.by_uid[uid]
            sid, on, T = c.sym.id, self._coil(uid), self._period(c, t)
            if sid == "m_ton" and on and not t["active"]:
                t["elapsed"] += dt
                if t["elapsed"] >= T:
                    t["active"] = True
                changed = True
            elif sid == "m_toff" and not on and t["active"]:
                t["elapsed"] += dt
                if t["elapsed"] >= T:
                    t["active"], t["elapsed"] = False, 0.0
                changed = True
            elif sid == "m_tpl" and on:
                t["elapsed"] += dt
                if t["elapsed"] >= T:
                    t["elapsed"] -= T
                    t["active"] = not t["active"]
                    t["flip_t"] = self.anim_t
                changed = True
        return changed

    def _settle_timers(self):
        """Effetti immediati della bobina; True se un'uscita cambia (si ricalcola)."""
        changed = False
        for uid, t in self.mt.items():
            sid, on = self.by_uid[uid].sym.id, self._coil(uid)
            before = t["active"]
            if sid == "m_toff" and on:          # TOFF: l'uscita scatta subito
                t["active"], t["elapsed"] = True, 0.0
            elif sid in ("m_ton", "m_tpl") and not on:
                t["active"], t["elapsed"], t["flip_t"] = False, 0.0, None
            changed |= before != t["active"]
        return changed

    def _timer_visuals(self):
        for uid, t in self.mt.items():
            c = self.by_uid[uid]
            sid, on, T = c.sym.id, self._coil(uid), self._period(c, t)
            if sid == "m_tpl":
                counting = on
            elif sid == "m_ton":
                counting = on and not t["active"]
            else:
                counting = not on and t["active"]
            st = dict(c.state)
            for k in ("remain", "flip"):
                st.pop(k, None)
            st["out"] = t["active"]
            if counting and not self.short:
                st["remain"] = max(0.0, T - t["elapsed"])
                st["hg"] = min(1.0, t["elapsed"] / T)
                ft = t["flip_t"]
                if ft is not None and self.anim_t - ft < FLIP_TIME:
                    st["flip"] = 180.0 * (self.anim_t - ft) / FLIP_TIME
                    st["hg"] = 1.0
            elif sid == "m_toff":
                st["hg"] = 0.0 if on else 1.0
            else:
                st["hg"] = 1.0 if t["active"] else 0.0
            if st != c.state:
                c.state = st
                c.update()

    def is_operable(self, comp):
        return comp.sym.id in COMMANDS

    def _step(self, comp, local_pt=None):
        sid = comp.sym.id
        u = self.user[comp.uid]
        if sid == "m_button":
            u["act"] = True
        elif sid in TOGGLE2:
            u["pos"] = 1 - u["pos"]
        elif sid == "m_comm":
            u["pos"] = (u["pos"] + 1) % 4
        elif sid in THREE:
            if local_pt is not None:
                u["pos"] = max(0, u["pos"] - 1) if local_pt.x() < 0 else min(2, u["pos"] + 1)
            else:   # tasto: avanti e indietro tra le posizioni
                d = self._bounce.get(comp.uid, 1)
                if not 0 <= u["pos"] + d <= 2:
                    d = -d
                self._bounce[comp.uid] = d
                u["pos"] += d

    def press(self, comp, local_pt=None):
        if self.paused or self.short or comp.uid not in self.user:
            return False
        self._step(comp, local_pt)
        if comp.sym.id == "m_button":
            self.pressed_comp = comp
        self.solve()
        return True

    def key_press(self, key):
        if self.paused or self.short:
            return False
        comps = self.comps_for_key(key)
        if not comps:
            return False
        for c in comps:
            self._step(c)
        self.pressed_keys[key] = comps
        self.solve()
        return True

    def key_release(self, key):
        comps = self.pressed_keys.pop(key, [])
        changed = False
        for c in comps:
            if c.sym.id == "m_button":
                self.user[c.uid]["act"] = False
                changed = True
        if changed:
            self.solve()

    def _conductors(self, c, *_):
        sid = c.sym.id
        u = self.user.get(c.uid, {})
        if sid == "m_button":
            return [("1", "2")] if u.get("act") else []
        pos = u.get("pos", 0)
        if sid in ("m_switch", "m_sel01"):
            return [("1", "2")] if pos == 1 else []
        if sid == "m_dev":
            return [("C", "1")] if pos == 0 else [("C", "2")]
        if sid == "m_comm":
            return [[], [("C", "1")], [("C", "1"), ("C", "2")], [("C", "2")]][pos]
        if sid == "m_inv":
            return [("A", "C"), ("B", "D")] if pos == 0 else [("A", "D"), ("B", "C")]
        if sid in THREE:
            out = _sel_out(sid, pos)
            return [("C", str(out))] if out else []
        if sid in MTIMERS:
            return [("15", "18")] if self.mt[c.uid]["active"] else [("15", "16")]
        return []

    # ================================================================== calcolo
    def solve(self):
        for _ in range(10):
            res = self._solve_once()
            if res or not self._settle_timers():
                break
        if self.mt:
            self._timer_visuals()
        return self.short

    def _solve_once(self):
        adj = self._build_graph(None, None, None)
        nodes = set(adj)
        for c in self.comps:
            for t in c.sym.terms(c.props):
                nodes.add(("c", c.uid, t.id))
        comp_of, groups = self._components(adj, nodes)
        net = lambda c, tid: comp_of[("c", c.uid, tid)]
        self.short = None
        self.short_wires = set()
        self.burnt = None

        # elementi: (tipo, componente, rete 1, rete 2)
        elems = []
        for c in self.comps:
            sid = c.sym.id
            if sid in SOURCES:
                elems.append(("src", c, net(c, "+"), net(c, "-")))
            elif sid == "m_res" or sid in LOADS:
                ts = [t.id for t in c.sym.terms(c.props)]
                elems.append(("res", c, net(c, ts[0]), net(c, ts[1])))
            elif sid == "m_led":
                elems.append(("led", c, net(c, "+"), net(c, "-")))

        # cortocircuito diretto: + e − della stessa alimentazione nella stessa rete
        for kind, c, a, b in elems:
            if kind == "src" and a == b:
                self._set_short(c, adj, path=(("c", c.uid, "+"), ("c", c.uid, "-")))
                self._finish(elems, comp_of, groups, adj, {})
                return self.short

        V, I = self._nodal(elems)
        # corrente eccessiva in un'alimentazione (es. due alimentazioni diverse in parallelo)
        for kind, c, a, b in elems:
            if kind == "src" and abs(I[c.uid]) > SRC_MAX:
                self._set_short(c, adj, nets=(a, b), comp_of=comp_of, amps=abs(I[c.uid]))
                break
        if not self.short:
            for kind, c, a, b in elems:
                if kind == "led" and I[c.uid] > LED_MAX:
                    self._set_burnt(c, I[c.uid])
                    break
        self.volts, self.currents = V, I
        self._finish(elems, comp_of, groups, adj, V)
        return self.short

    def _nodal(self, elems):
        used = sorted({n for _, _, a, b in elems for n in (a, b)})
        idx = {n: i for i, n in enumerate(used)}
        led_on = {c.uid: False for k, c, _, _ in elems if k == "led"}
        for _ in range(40):
            N = len(used)
            A = [[0.0] * N for _ in range(N)]
            rhs = [0.0] * N
            for i in range(N):
                A[i][i] += GMIN

            def stamp(a, b, g):
                ia, ib = idx[a], idx[b]
                A[ia][ia] += g
                A[ib][ib] += g
                A[ia][ib] -= g
                A[ib][ia] -= g

            def inject(n, cur):
                rhs[idx[n]] += cur

            for kind, c, a, b in elems:
                if a == b:
                    continue
                if kind == "src":
                    v, r = source_params(c)
                    stamp(a, b, 1.0 / r)
                    inject(a, v / r)
                    inject(b, -v / r)
                elif kind == "res":
                    stamp(a, b, 1.0 / self._resistance(c))
                elif kind == "led":
                    if led_on[c.uid]:
                        g = 1.0 / LED_RD
                        vf = LED_VF.get(c.props.get("color", "R"), 1.8)
                        stamp(a, b, g)
                        inject(a, g * vf)
                        inject(b, -g * vf)
                    else:
                        stamp(a, b, GMIN)
            x = solve_linear(A, rhs)
            V = {n: x[idx[n]] for n in used}
            changed = False
            for kind, c, a, b in elems:
                if kind != "led":
                    continue
                vd = V[a] - V[b]
                vf = LED_VF.get(c.props.get("color", "R"), 1.8)
                if not led_on[c.uid] and vd > vf + 1e-6:
                    led_on[c.uid] = changed = True
                elif led_on[c.uid] and vd < vf - 1e-9:
                    led_on[c.uid] = False
                    changed = True
            if not changed:
                break
        I = {}
        for kind, c, a, b in elems:
            va, vb = V.get(a, 0.0), V.get(b, 0.0)
            if kind == "src":
                v, r = source_params(c)
                I[c.uid] = (v - (va - vb)) / r          # corrente erogata dal +
            elif kind == "res":
                I[c.uid] = (va - vb) / self._resistance(c)
            else:
                vf = LED_VF.get(c.props.get("color", "R"), 1.8)
                I[c.uid] = (va - vb - vf) / LED_RD if led_on[c.uid] and a != b else 0.0
        return V, I

    @staticmethod
    def _resistance(c):
        sid = c.sym.id
        if sid == "m_res":
            return max(0.1, float(c.props.get("r", "330")))
        v = vn(c.props)
        return v * v / P_NOM[sid]

    # ================================================================== guasti
    def _set_short(self, c, adj, path=None, nets=None, comp_of=None, amps=None):
        self.short = c.name or "G"
        self.short_refs = (("c", c.uid, "+"), ("c", c.uid, "-"))
        if path:
            self.short_wires = self._path_wires(adj, *path)
        elif nets:
            self.short_wires = {w.uid for w in self.wires
                                if comp_of.get(tuple(w.a) if w.a else None) in nets}
        self.cloud_text = tr("short_cloud")
        self.short_label = tr("sim_short_label_m")
        if amps is None:
            self.short_hint = tr("hint_short_m", name=c.name or "?")
        else:
            self.short_hint = tr("hint_overcurrent_m", name=c.name or "?",
                                 a=("%.1f" % amps).replace(".", ","))

    def _set_burnt(self, c, amps):
        self.burnt = c
        self.short = "LED %s" % c.name
        self.short_refs = (("c", c.uid, "+"),)
        self.cloud_text = tr("cloud_led")
        self.short_label = tr("sim_led_label")
        self.short_hint = tr("hint_led_burnt", name=c.name or "?", ma="%d" % round(amps * 1000),
                             max="%d" % round(LED_MAX * 1000))

    @staticmethod
    def _path_wires(adj, a, b):
        prev = {a: None}
        dq = deque([a])
        while dq:
            x = dq.popleft()
            if x == b:
                break
            for y, key in adj.get(x, ()):
                if y not in prev:
                    prev[y] = (x, key)
                    dq.append(y)
        out = set()
        x = b
        while prev.get(x):
            x, key = prev[x]
            if key[0] == "w":
                out.add(key[1])
        return out

    # ================================================================== aspetto
    def _finish(self, elems, comp_of, groups, adj, V):
        I = self.currents if V else {}
        loads = {}
        for kind, c, a, b in elems:
            sid = c.sym.id
            if kind == "src":
                cur = I.get(c.uid, 0.0)
                loads[c.uid] = {"on": abs(cur) > SRC_ANIM, "dir": 1 if cur >= 0 else -1}
                continue
            va, vb = V.get(a, 0.0), V.get(b, 0.0)
            vd = va - vb
            if sid == "m_led":
                cur = I.get(c.uid, 0.0)
                st = {"on": cur > 1e-5, "lvl": min(1.0, cur / LED_FULL)}
                if self.burnt is c:
                    st = {"on": False, "burnt": True}
            elif sid == "m_res":
                continue
            else:
                n = vn(c.props)
                mag = vd if sid in POLARIZED and sid != "m_motor" else abs(vd)
                on = mag >= ON_FRACTION * n
                st = {"on": on, "lvl": min(1.5, abs(vd) / n) if on else 0.0}
                if sid == "m_motor":
                    st["dir"] = (1 if vd > 0 else -1) if on else 0
                if sid in TRANSIENT:
                    prev_on, t0 = self._trans.get(c.uid, (False, None))
                    if on != prev_on:
                        t0 = self.anim_t
                        self._trans[c.uid] = (on, t0)
                    st["t0"] = t0
            loads[c.uid] = st
        self.loads_on = loads
        # simboli
        for c in self.comps:
            sid = c.sym.id
            st = {}
            u = self.user.get(c.uid, {})
            if sid == "m_button":
                st["act"] = u.get("act", False)
            elif sid in COMMANDS:
                st["pos"] = u.get("pos", 0)
            st.update(loads.get(c.uid, {}))
            if st != c.state:
                c.state = st
                c.update()
        # fili: colore secondo la tensione, più spessi dove passa corrente
        colors = self._net_colors(elems, V)
        carrying = self._carrying(elems, comp_of, groups, adj, I) if V else set()
        for w in self.wires:
            a = tuple(w.a) if w.a else ("free", w.uid, 0)
            col, width = colors.get(comp_of.get(a)), None
            if self.short and w.uid in self.short_wires and not self.burnt:
                col, width = SHORT_COLOR, 1.0
            elif col is not None and ("w", w.uid) in carrying:
                width = CURRENT_W
            if col != w.color or width != w.width:
                w.color, w.width = col, width
                w.update()
        for j in self.juncs:
            col = colors.get(comp_of.get(("j", j.uid)))
            if col != j.color:
                j.color = col
                j.update()

    @staticmethod
    def _net_colors(elems, V):
        """Rosso la rete più alta, blu la più bassa, arancione le intermedie (per isola)."""
        parent = {}

        def find(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        powered = set()
        for kind, c, a, b in elems:
            parent[find(a)] = find(b)
            if kind == "src":
                powered.add(a)
        islands = {}
        for n in V:
            islands.setdefault(find(n), []).append(n)
        out = {}
        for root, nets in islands.items():
            if not any(find(p) == root for p in powered):
                continue
            vs = [V[n] for n in nets]
            lo, hi = min(vs), max(vs)
            span = hi - lo
            if span < 0.05:
                continue
            for n in nets:
                f = (V[n] - lo) / span
                out[n] = COL_LOW if f < 0.02 else (COL_HIGH if f > 0.98 else COL_MID)
        return out

    def _carrying(self, elems, comp_of, groups, adj, I):
        """Tratti di filo tra morsetti percorsi da corrente nella stessa rete."""
        hot = set()
        for kind, c, a, b in elems:
            if abs(I.get(c.uid, 0.0)) > I_EPS:
                for t in c.sym.terms(c.props):
                    hot.add(("c", c.uid, t.id))
        carrying = set()
        for members in groups:
            H = hot & set(members)
            if len(H) < 2:
                continue
            edges = {}
            for x in members:
                for y, key in adj.get(x, ()):
                    if key[0] == "w":
                        edges[key] = (x, y)
            for key, (x, y) in edges.items():
                if self._reach(adj, x, key) & H and self._reach(adj, y, key) & H:
                    carrying.add(key)
        return carrying
