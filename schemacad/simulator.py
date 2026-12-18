"""Motore di simulazione logica (fase 2).

Principio (SPEC §4.1):
  - i fili e i contatti chiusi sono conduttori ideali: formano le "reti";
  - una rete prende i potenziali delle alimentazioni collegate (L1, L2, L3, N, PE, +, −);
  - due potenziali di valore diverso nella stessa rete = cortocircuito;
  - un utilizzatore è alimentato se i suoi morsetti sono su reti con potenziali di valore diverso;
  - le bobine comandano i contatti con lo stesso nome; si ricalcola fino a uno stato stabile.
"""
from collections import deque

from PySide6.QtGui import QColor

from .items import ComponentItem, JunctionItem, WireItem
from .render import KIDS_CURRENT_W, RenderFlags
from .symbols import comp_key

# valore elettrico di ogni potenziale: N, PE e − sono tutti "0"
POT_VALUE = {"L1": "L1", "L2": "L2", "L3": "L3", "L": "L1", "N": "0", "PE": "0", "-": "0",
             "+": "+"}
PHASES = ("L1", "L2", "L3")
# colore dei fili in tensione (SPEC §4.4)
POT_COLOR = {"L1": QColor("#8d5524"), "L2": QColor("#111111"), "L3": QColor("#7a7a7a"),
             "N": QColor("#1565c0"), "PE": QColor("#2e7d32"), "+": QColor("#d32f2f"),
             "-": QColor("#1565c0")}
SHORT_COLOR = QColor("#ff00c8")
CURRENT_W = 0.75

NO_IDS = {"pb_no", "sel_no", "ls_no", "aux_no", "t_no_on", "t_no_off", "t_no_cyc", "th_no",
          "k_button", "k_switch"}
NC_IDS = {"pb_nc", "sel_nc", "ls_nc", "estop", "aux_nc", "t_nc_on", "t_nc_off", "t_nc_cyc",
          "th_nc"}
CT_IDS = {"pressure", "thermostat", "float"}
MOMENTARY = {"pb_no", "pb_nc", "k_button"}
TOGGLE = {"sel_no", "sel_nc", "ls_no", "ls_nc", "estop", "prox2", "prox3", "k_switch"} | CT_IDS
BREAKERS = {"mt", "disc", "mpcb"}
TWO_TERM_LOADS = {"coil", "coil_ton", "coil_toff", "coil_tpl", "valve", "lamp", "buzzer", "siren",
                  "resistor", "motor1", "k_bulb", "k_fan", "k_buzzer",
                  "k_beacon"}
COILS = {"coil", "coil_ton", "coil_toff", "coil_tpl"}
TIMER_COILS = {"coil_ton", "coil_toff", "coil_tpl"}
FLIP_TIME = 0.35      # secondi in cui la clessidra si capovolge (pausa-lavoro)


def _pole_pairs(comp, n=None):
    ts = [t.id for t in comp.sym.terms(comp.props)]
    return [(ts[i], ts[i + 1]) for i in range(0, len(ts) - 1, 2)]


class Simulator:
    def __init__(self, project):
        self.project = project
        self.comps = [c for s in project.sheets for c in s.components()]
        self.wires = [w for s in project.sheets for w in s.wires()]
        self.juncs = [j for s in project.sheets for j in s.junctions()]
        self.by_uid = {c.uid: c for c in self.comps}
        self.user = {}        # stato dei comandi manuali, per uid
        self.coil_on = {}     # bobine alimentate, per uid
        self.timers = {}      # stato dei temporizzatori, per uid della bobina
        self.loads_on = {}    # utilizzatori alimentati: uid -> dict di stato
        self.short = None     # descrizione del cortocircuito
        self.short_wires = set()
        self.paused = False
        self.unstable = False
        self.pressed_keys = {}
        self.pressed_comp = None
        self.short_refs = ()  # morsetti delle due alimentazioni in cortocircuito
        self.anim_t = 0.0
        self.animated = [c for c in self.comps if c.sym.animated]

    # ================================================================== avvio / arresto
    def start(self):
        for c in self.comps:
            sid = c.sym.id
            if sid in MOMENTARY or sid in TOGGLE:
                self.user[c.uid] = {"act": False}
            elif sid in BREAKERS:
                self.user[c.uid] = {"closed": c.props.get("init", "open") == "closed"}
            elif sid == "thermal":
                self.user[c.uid] = {"tripped": False}
            elif sid == "sel3":
                self.user[c.uid] = {"pos": 0}
            elif sid == "plc_out":
                self.user[c.uid] = {"outputs": {}}
            if sid in TIMER_COILS:
                self.timers[c.uid] = {"elapsed": 0.0, "active": False, "flip_t": None}
        for s in self.project.sheets:
            s.clearSelection()
        self.solve()

    def stop(self):
        for c in self.comps:
            c.state = {}
            c.update()
        for w in self.wires:
            w.color = None
            w.width = None
            w.update()
        for j in self.juncs:
            j.color = None
            j.update()

    # ================================================================== comandi
    def is_operable(self, comp):
        sid = comp.sym.id
        return sid in MOMENTARY or sid in TOGGLE or sid in BREAKERS or sid in (
            "thermal", "sel3", "plc_out")

    def press(self, comp, local_pt=None):
        """Clic su un comando. local_pt: punto in coordinate del simbolo (per le uscite PLC)."""
        if self.paused or self.short or comp.uid not in self.user:
            return False
        sid = comp.sym.id
        u = self.user[comp.uid]
        if sid in MOMENTARY:
            u["act"] = True
            self.pressed_comp = comp
        elif sid in TOGGLE:
            u["act"] = not u["act"]
        elif sid in BREAKERS:
            u["closed"] = not u["closed"]
        elif sid == "thermal":
            u["tripped"] = not u["tripped"]
        elif sid == "sel3":
            # sequenza 0 → 1 → 0 → 2 → 0 …
            seq = u.setdefault("_seq", 0) + 1
            u["_seq"] = seq
            u["pos"] = [1, 0, 2, 0][(seq - 1) % 4]
        elif sid == "plc_out":
            n = int(comp.props.get("n", 8))
            if local_pt is None:
                return False
            i = int(round(local_pt.x() / 10.0)) - 1
            if 0 <= i < n:
                u["outputs"][i] = not u["outputs"].get(i, False)
            else:
                return False
        self.solve()
        return True

    def release(self):
        c = self.pressed_comp
        self.pressed_comp = None
        if c is not None and c.uid in self.user:
            self.user[c.uid]["act"] = False
            self.solve()

    def comps_for_key(self, key):
        return [c for c in self.comps
                if key and comp_key(c.sym, c.props, c.name) == key and c.uid in self.user]

    def key_press(self, key):
        if self.paused or self.short:
            return False
        comps = self.comps_for_key(key)
        if not comps:
            return False
        for c in comps:
            sid = c.sym.id
            if sid in MOMENTARY:
                self.user[c.uid]["act"] = True
            else:
                self.press(c)
        self.pressed_keys[key] = comps
        self.solve()
        return True

    def key_release(self, key):
        comps = self.pressed_keys.pop(key, [])
        changed = False
        for c in comps:
            if c.sym.id in MOMENTARY:
                self.user[c.uid]["act"] = False
                changed = True
        if changed:
            self.solve()

    # ================================================================== tempo
    def tick(self, dt):
        """Avanza il tempo reale di dt secondi (fermo in pausa)."""
        if self.paused or self.short:
            return False
        # animazioni (ventilatore, cicalino): avanzano solo a simulazione in corso
        self.anim_t += dt
        RenderFlags.anim_t = self.anim_t
        for c in self.animated:
            if c.state.get("on"):
                c.update()
        changed = False
        for uid, t in self.timers.items():
            c = self.by_uid[uid]
            T = float(c.props.get("time", 5.0))
            on = self.coil_on.get(uid, False)
            if c.sym.id == "coil_tpl":
                # pausa-lavoro: alimentata, alterna pausa (contatti a riposo) e lavoro
                if on:
                    t["elapsed"] += dt
                    T = float(c.props.get("work" if t["active"] else "pause", 2.0))
                    if t["elapsed"] >= T:
                        t["elapsed"] -= T
                        t["active"] = not t["active"]
                        t["flip_t"] = self.anim_t
                    changed = True
            elif c.sym.id == "coil_ton":
                if on and not t["active"]:
                    t["elapsed"] += dt
                    if t["elapsed"] >= T:
                        t["active"] = True
                    changed = True
            else:
                if not on and t["active"]:
                    t["elapsed"] += dt
                    if t["elapsed"] >= T:
                        t["active"] = False
                        t["elapsed"] = 0.0
                    changed = True
        if changed or self.unstable:
            self.solve()
            return True
        return False

    # ================================================================== rete elettrica
    def _contact_act(self, c, k_on, kt_on, f_trip):
        sid = c.sym.id
        if c.uid in self.user and "act" in self.user[c.uid]:
            return self.user[c.uid]["act"]
        g = c.sym.group
        if g == "K":
            return c.name in k_on
        if g == "KT":
            return c.name in kt_on
        if g == "F":
            return c.name in f_trip
        return False

    def _conductors(self, c, k_on, kt_on, f_trip):
        """Coppie di morsetti collegate internamente (contatti chiusi, fusibili, morsetti…)."""
        sid = c.sym.id
        u = self.user.get(c.uid, {})
        ts = [t.id for t in c.sym.terms(c.props)]
        if sid in NO_IDS or sid in NC_IDS or sid in CT_IDS:
            act = self._contact_act(c, k_on, kt_on, f_trip)
            closed_rest = sid in NC_IDS or (sid in CT_IDS and c.props.get("ct", "no") == "nc")
            return [(ts[0], ts[1])] if act != closed_rest else []
        if sid == "main":
            return _pole_pairs(c) if c.name in k_on else []
        if sid in ("fuse", "thermal"):
            return _pole_pairs(c)
        if sid in BREAKERS:
            return _pole_pairs(c) if u.get("closed") else []
        if sid == "sel3":
            pos = u.get("pos", 0)
            return [("1", "2")] if pos == 1 else ([("1", "4")] if pos == 2 else [])
        if sid == "prox2":
            return [("BN", "BU")] if u.get("act") else []
        if sid == "prox3":
            if not u.get("act"):
                return []
            return [("BN", "BK")] if c.props.get("out", "PNP") == "PNP" else [("BU", "BK")]
        if sid == "terminal":
            return [("a", "b")]
        if sid == "tstrip":
            return [(ts[i], ts[i + 1]) for i in range(0, len(ts), 2)]
        if sid == "plc_out":
            outs = u.get("outputs", {})
            return [("1L", "Q0.%d" % i) for i, v in outs.items() if v]
        return []

    def _build_graph(self, k_on, kt_on, f_trip):
        adj = {}

        def edge(a, b, key):
            adj.setdefault(a, []).append((b, key))
            adj.setdefault(b, []).append((a, key))

        for w in self.wires:
            a = tuple(w.a) if w.a else ("free", w.uid, 0)
            b = tuple(w.b) if w.b else ("free", w.uid, 1)
            edge(a, b, ("w", w.uid))
        offpage = {}
        for c in self.comps:
            for i, (t1, t2) in enumerate(self._conductors(c, k_on, kt_on, f_trip)):
                edge(("c", c.uid, t1), ("c", c.uid, t2), ("e", c.uid, i))
            if c.sym.id == "offpage" and c.name:
                offpage.setdefault(c.name, []).append(("c", c.uid, "1"))
        for name, refs in offpage.items():
            for i in range(1, len(refs)):
                edge(refs[0], refs[i], ("o", name, i))
        return adj

    def _sources(self):
        src = {}
        for c in self.comps:
            sid = c.sym.id
            if sid == "line":
                src[("c", c.uid, "1")] = c.props.get("pot", "L1")
            elif sid in ("sup3", "sup1", "supdc", "k_battery"):
                for t in c.sym.terms(c.props):
                    src[("c", c.uid, t.id)] = t.id
        return src

    @staticmethod
    def _components(adj, nodes):
        comp_of = {}
        groups = []
        for n in nodes:
            if n in comp_of:
                continue
            gi = len(groups)
            members = []
            dq = deque([n])
            comp_of[n] = gi
            while dq:
                x = dq.popleft()
                members.append(x)
                for y, _ in adj.get(x, ()):
                    if y not in comp_of:
                        comp_of[y] = gi
                        dq.append(y)
            groups.append(members)
        return comp_of, groups

    # ================================================================== calcolo
    def solve(self):
        src = self._sources()
        k_on, kt_on, f_trip = self._actives()
        result = None
        self.unstable = True
        for _ in range(40):
            adj = self._build_graph(k_on, kt_on, f_trip)
            nodes = set(adj) | set(src)
            for c in self.comps:
                for t in c.sym.terms(c.props):
                    nodes.add(("c", c.uid, t.id))
            comp_of, groups = self._components(adj, nodes)
            pots = [set() for _ in groups]
            for ref, p in src.items():
                pots[comp_of[ref]].add(p)
            # cortocircuito
            for gi, ps in enumerate(pots):
                vals = {POT_VALUE[p] for p in ps}
                if len(vals) > 1:
                    self._report_short(adj, src, groups[gi], ps)
                    result = (adj, comp_of, groups, pots)
                    self._apply_visuals(*result)
                    return self.short
            self._eval_loads(comp_of, pots)
            nk, nkt, nf = self._actives()
            result = (adj, comp_of, groups, pots)
            if (nk, nkt, nf) == (k_on, kt_on, f_trip):
                self.unstable = False
                break
            k_on, kt_on, f_trip = nk, nkt, nf
        self._k_on, self._kt_on, self._f_trip = k_on, kt_on, f_trip
        self._apply_visuals(*result)
        return None

    def _actives(self):
        k_on = frozenset(c.name for c in self.comps
                         if c.sym.id == "coil" and self.coil_on.get(c.uid))
        kt = set()
        for c in self.comps:
            if c.sym.id == "coil_toff" and self.coil_on.get(c.uid):
                t = self.timers[c.uid]
                t["active"] = True
                t["elapsed"] = 0.0
            if c.sym.id in ("coil_ton", "coil_tpl") and not self.coil_on.get(c.uid):
                t = self.timers[c.uid]
                t["active"] = False
                t["elapsed"] = 0.0
                t["flip_t"] = None
            if c.uid in self.timers and self.timers[c.uid]["active"]:
                kt.add(c.name)
        f_trip = frozenset(c.name for c in self.comps
                           if c.sym.id == "thermal" and self.user.get(c.uid, {}).get("tripped"))
        return k_on, frozenset(kt), f_trip

    def _val(self, comp_of, pots, ref):
        ps = pots[comp_of[ref]] if ref in comp_of else set()
        vals = {POT_VALUE[p] for p in ps}
        return next(iter(vals)) if len(vals) == 1 else None

    def _eval_loads(self, comp_of, pots):
        loads = {}
        coil_on = {}
        V = lambda c, tid: self._val(comp_of, pots, ("c", c.uid, tid))
        for c in self.comps:
            sid = c.sym.id
            ts = [t.id for t in c.sym.terms(c.props)]
            st = None
            if sid in TWO_TERM_LOADS:
                a, b = V(c, ts[0]), V(c, ts[1])
                on = a is not None and b is not None and a != b
                st = {"on": on}
                if sid == "motor1":
                    st["dir"] = 1 if on else 0
                elif sid == "k_fan":
                    st["dir"] = (1 if a == "+" else -1) if on else 0
                if sid in COILS:
                    coil_on[c.uid] = on
            elif sid == "motordc":
                a, b = V(c, "A1"), V(c, "A2")
                on = {a, b} == {"+", "0"}
                st = {"on": on, "dir": (1 if a == "+" else -1) if on else 0}
            elif sid == "motor3":
                st = self._three_phase(V(c, "U"), V(c, "V"), V(c, "W"))
            elif sid == "motor6":
                st = self._motor6(c, comp_of, V)
            elif sid == "plc_in":
                n = int(c.props.get("n", 8))
                st = {"inputs": {i: V(c, "I0.%d" % i) in ("+",) + PHASES for i in range(n)}}
            if st is not None:
                loads[c.uid] = st
        self.loads_on = loads
        self.coil_on = coil_on

    @staticmethod
    def _three_phase(u, v, w):
        if None in (u, v, w) or {u, v, w} != set(PHASES):
            return {"on": False, "dir": 0}
        order = [u, v, w]
        fwd = order in (["L1", "L2", "L3"], ["L2", "L3", "L1"], ["L3", "L1", "L2"])
        return {"on": True, "dir": 1 if fwd else -1}

    def _motor6(self, c, comp_of, V):
        ends = [("c", c.uid, t) for t in ("U2", "V2", "W2")]
        star = len({comp_of.get(e) for e in ends}) == 1
        u1, v1, w1 = V(c, "U1"), V(c, "V1"), V(c, "W1")
        if star:
            return self._three_phase(u1, v1, w1)
        u2, v2, w2 = V(c, "U2"), V(c, "V2"), V(c, "W2")
        windings_ok = all(a is not None and b is not None and a != b and a in PHASES and
                          b in PHASES for a, b in ((u1, u2), (v1, v2), (w1, w2)))
        if not windings_ok:
            return {"on": False, "dir": 0}
        return self._three_phase(u1, v1, w1)

    # ================================================================== cortocircuito
    def _report_short(self, adj, src, members, ps):
        mset = set(members)
        srcs = [(r, p) for r, p in src.items() if r in mset]
        a = srcs[0]
        b = next(s for s in srcs if POT_VALUE[s[1]] != POT_VALUE[a[1]])
        # percorso più breve tra le due alimentazioni
        prev = {a[0]: None}
        dq = deque([a[0]])
        while dq:
            x = dq.popleft()
            if x == b[0]:
                break
            for y, key in adj.get(x, ()):
                if y not in prev:
                    prev[y] = (x, key)
                    dq.append(y)
        path_wires = set()
        x = b[0]
        while prev.get(x):
            x, key = prev[x]
            if key[0] == "w":
                path_wires.add(key[1])
        self.short_wires = path_wires
        self.short_refs = (a[0], b[0])
        la = "−" if a[1] == "-" else a[1]
        lb = "−" if b[1] == "-" else b[1]
        self.short = "%s – %s" % (la, lb)

    # ================================================================== aspetto
    def _apply_visuals(self, adj, comp_of, groups, pots):
        k_on, kt_on, f_trip = self._actives()
        # simboli
        for c in self.comps:
            sid = c.sym.id
            st = {}
            u = self.user.get(c.uid, {})
            if sid in NO_IDS or sid in NC_IDS or sid in CT_IDS:
                st["act"] = self._contact_act(c, k_on, kt_on, f_trip)
            elif sid == "main":
                st["act"] = c.name in k_on
            elif sid in BREAKERS:
                st["closed"] = u.get("closed", False)
            elif sid == "thermal":
                st["tripped"] = u.get("tripped", False)
            elif sid == "sel3":
                st["pos"] = u.get("pos", 0)
            elif sid in ("prox2", "prox3"):
                st["act"] = u.get("act", False)
            elif sid == "plc_out":
                st["outputs"] = dict(u.get("outputs", {}))
            st.update(self.loads_on.get(c.uid, {}))
            if c.uid in self.timers:
                t = self.timers[c.uid]
                T = float(c.props.get("time", 5.0))
                on = self.coil_on.get(c.uid)
                if sid == "coil_tpl":
                    T = float(c.props.get("work" if t["active"] else "pause", 2.0))
                    counting = on
                else:
                    counting = (sid == "coil_ton" and on and not t["active"]) or \
                               (sid == "coil_toff" and not on and t["active"])
                if counting:
                    st["remain"] = max(0.0, T - t["elapsed"])
                    st["hg"] = min(1.0, t["elapsed"] / T) if T > 0 else 1.0
                elif sid == "coil_toff":
                    st["hg"] = 0.0 if on else 1.0      # in attesa (sopra) / finito (sotto)
                else:
                    st["hg"] = 1.0 if t["active"] else 0.0
                ft = t.get("flip_t")
                if counting and ft is not None and self.anim_t - ft < FLIP_TIME:
                    # si capovolge: la sabbia, tutta sotto, con mezzo giro torna sopra
                    st["flip"] = 180.0 * (self.anim_t - ft) / FLIP_TIME
                    st["hg"] = 1.0
            if st != c.state:
                c.state = st
                c.update()
        # fili
        carrying = set() if self.short else self._current_edges(adj, comp_of, groups)
        for w in self.wires:
            a = tuple(w.a) if w.a else ("free", w.uid, 0)
            ps = pots[comp_of[a]] if a in comp_of else set()
            col, width = None, None
            if self.short and w.uid in self.short_wires:
                col, width = SHORT_COLOR, 1.0
            elif ps:
                col = self._net_color(ps)
                if ("w", w.uid) in carrying:
                    width = KIDS_CURRENT_W if RenderFlags.kids else CURRENT_W
            if col != w.color or width != w.width:
                w.color, w.width = col, width
                w.update()
        for j in self.juncs:
            ref = ("j", j.uid)
            ps = pots[comp_of[ref]] if ref in comp_of else set()
            col = self._net_color(ps) if ps else None
            if col != j.color:
                j.color = col
                j.update()

    @staticmethod
    def _net_color(ps):
        for p in ("L1", "L", "L2", "L3", "+", "N", "-", "PE"):
            if p in ps:
                return POT_COLOR["L1" if p == "L" else p]
        return None

    def _load_terminals(self):
        """Morsetti degli utilizzatori alimentati (dove la corrente esce dalla rete)."""
        out = set()
        for c in self.comps:
            st = self.loads_on.get(c.uid, {})
            if st.get("on"):
                for t in c.sym.terms(c.props):
                    out.add(("c", c.uid, t.id))
            if c.sym.id == "plc_in":
                for i, lit in st.get("inputs", {}).items():
                    if lit:
                        out.add(("c", c.uid, "I0.%d" % i))
                        out.add(("c", c.uid, "M"))
        return out

    def _current_edges(self, adj, comp_of, groups):
        """Tratti percorsi da corrente: tra un'alimentazione e un utilizzatore alimentato."""
        src = set(self._sources())
        loads = self._load_terminals()
        carrying = set()
        for members in groups:
            mset = set(members)
            S = src & mset
            T = loads & mset
            if not S or not T:
                continue
            edges = {}
            for x in members:
                for y, key in adj.get(x, ()):
                    edges[key] = (x, y)
            for key, (x, y) in edges.items():
                rx = self._reach(adj, x, key)
                ry = self._reach(adj, y, key)
                if (rx & S and ry & T) or (ry & S and rx & T):
                    carrying.add(key)
        return carrying

    @staticmethod
    def _reach(adj, start, skip):
        seen = {start}
        dq = deque([start])
        while dq:
            x = dq.popleft()
            for y, key in adj.get(x, ()):
                if key != skip and y not in seen:
                    seen.add(y)
                    dq.append(y)
        return seen


# ====================================================================== controlli preliminari

def check_project(project, tr):
    """Problemi da segnalare prima dell'avvio: lista di (testo, foglio, elemento)."""
    probs = []
    masters = {}
    for s in project.sheets:
        for c in s.components():
            if c.sym.role == "master" and c.name:
                masters.setdefault((c.sym.group, c.name), []).append((s, c))
    for s in project.sheets:
        for c in s.components():
            if c.sym.role == "slave" and (c.sym.group, c.name) not in masters:
                probs.append((tr("chk_no_coil", name=c.name or "?", sheet=s.name), s, c))
    for (g, name), lst in masters.items():
        if len(lst) > 1:
            for s, c in lst:
                probs.append((tr("chk_duplicate", name=name, sheet=s.name), s, c))
    for s in project.sheets:
        for w in s.wires():
            if w.a is None or w.b is None:
                probs.append((tr("chk_free_wire", sheet=s.name), s, w))
    return probs
