"""Test automatici della fase 2 (simulazione), uno per criterio di accettazione (SPEC §4.10).

Avvio:  .venv\\Scripts\\python tests\\test_fase2.py
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QPointF  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from schemacad import i18n  # noqa: E402
from schemacad.i18n import tr  # noqa: E402
from schemacad.items import ComponentItem, WireItem  # noqa: E402
from schemacad.scene import Project, SheetScene  # noqa: E402
from schemacad.simulator import Simulator, check_project  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv)


class Builder:
    """Costruisce schemi di prova collegando direttamente i morsetti."""

    def __init__(self, sheets=1):
        self.pr = Project.new()
        for i in range(1, sheets):
            self.pr.sheets.append(SheetScene(self.pr, "Foglio %d" % (i + 1)))
        self.x = 20

    def c(self, sid, name="", sheet=0, **props):
        it = ComponentItem(sid, props, name)
        it.setPos(QPointF(self.x, 50))
        self.x += 25
        self.pr.sheets[sheet].add(it)
        return it

    def w(self, c1, t1, c2, t2, sheet=0):
        sc = self.pr.sheets[sheet]
        wi = WireItem([c1.term_pos(t1), c2.term_pos(t2)], ("c", c1.uid, t1), ("c", c2.uid, t2))
        sc.add(wi)
        return wi

    def sim(self):
        s = Simulator(self.pr)
        s.start()
        return s


def power_circuit(b, km_names=("KM1",), reverse=False):
    """Alimentazione 3F → fusibili → contattore(i) → relè termico → motore."""
    sup = b.c("sup3")
    fu = b.c("fuse", "F1", poles="3")
    th = b.c("thermal", "F2")
    mo = b.c("motor3", "M1")
    for i, ph in enumerate(("L1", "L2", "L3")):
        b.w(sup, ph, fu, str(2 * i + 1))
    kms = []
    for k, name in enumerate(km_names):
        km = b.c("main", name, poles="3")
        kms.append(km)
        order = (0, 1, 2) if k == 0 else (2, 1, 0)   # secondo contattore: L1 e L3 scambiate
        for i in range(3):
            b.w(fu, str(2 * i + 2), km, str(2 * i + 1))
            b.w(km, str(2 * order[i] + 2), th, str(2 * i + 1))
    for i, t in enumerate(("U", "V", "W")):
        b.w(th, str(2 * i + 2), mo, t)
    return sup, th, mo, kms


def test_autoritenuta():
    """Criterio 1: marcia, autoritenuta, arresto; motore e percorso della corrente (2 fogli)."""
    b = Builder(sheets=2)
    sup, th, mo, (km_main,) = power_circuit(b)
    # comando sul foglio 2
    L = b.c("line", sheet=1, pot="L1")
    N = b.c("line", sheet=1, pot="N")
    f95 = b.c("th_nc", "F2", sheet=1)
    s1 = b.c("pb_nc", "S1", sheet=1)
    s2 = b.c("pb_no", "S2", sheet=1, key="A")
    aux = b.c("aux_no", "KM1", sheet=1)
    km = b.c("coil", "KM1", sheet=1)
    b.w(L, "1", f95, "95", 1)
    b.w(f95, "96", s1, "11", 1)
    b.w(s1, "12", s2, "13", 1)
    b.w(s1, "12", aux, "13", 1)
    b.w(s2, "14", km, "A1", 1)
    b.w(aux, "14", km, "A1", 1)
    b.w(km, "A2", N, "1", 1)
    sim = b.sim()
    assert not km.state.get("on") and not mo.state.get("on")
    assert sim.press(s2)                       # premo marcia
    assert km.state["on"] and aux.state["act"] and km_main.state["act"]
    assert mo.state["on"] and mo.state["dir"] == 1
    sim.release()                              # rilascio: autoritenuta
    assert km.state["on"] and mo.state["on"], "autoritenuta"
    # percorso della corrente evidenziato (tratto più spesso) e fili colorati per fase
    ww = [w for w in b.pr.sheets[1].wires() if w.b == ("c", km.uid, "A1")]
    assert all(w.width for w in ww if w.a[1] == aux.uid), "corrente nel ramo di autoritenuta"
    assert [w for w in ww if w.a[1] == s2.uid][0].width is None, "pulsante aperto: niente corrente"
    assert all(w.color is not None for w in b.pr.sheets[0].wires())
    sim.press(s1)                              # arresto
    sim.release()
    assert not km.state["on"] and not mo.state["on"]
    # tastiera: tasto A sul pulsante di marcia (a impulso)
    assert sim.key_press("A")
    assert km.state["on"]
    sim.key_release("A")
    assert km.state["on"]
    # criterio 4: scatto del relè termico ferma il motore, il riarmo permette di ripartire
    sim.press(th)
    assert th.state["tripped"] and f95.state["act"]
    assert not km.state["on"] and not mo.state["on"]
    sim.press(th)
    assert not km.state["on"], "dopo il riarmo il motore resta fermo finché non si preme marcia"
    sim.press(s2)
    sim.release()
    assert mo.state["on"]
    # criterio 6: allo Stop tutto torna come disegnato
    before = Project.to_dict(b.pr)
    sim.stop()
    assert all(c.state == {} for s in b.pr.sheets for c in s.components())
    assert all(w.color is None and w.width is None for s in b.pr.sheets for w in s.wires())
    assert Project.to_dict(b.pr) == before


def test_inversione_e_cortocircuito():
    """Criterio 2: inversione di marcia; senza interblocco i due contattori chiusi = cortocircuito."""
    b = Builder()
    sup, th, mo, (k1m, k2m) = power_circuit(b, ("KM1", "KM2"))
    L = b.c("line", pot="L1")
    N = b.c("line", pot="N")
    sa = b.c("sel_no", "S1")
    sb = b.c("sel_no", "S2")
    nc_a = b.c("aux_nc", "KM2")   # interblocco: NC di KM2 nel ramo di KM1
    nc_b = b.c("aux_nc", "KM1")
    k1 = b.c("coil", "KM1")
    k2 = b.c("coil", "KM2")
    b.w(L, "1", sa, "13")
    b.w(L, "1", sb, "13")
    b.w(sa, "14", nc_a, "21")
    b.w(nc_a, "22", k1, "A1")
    b.w(sb, "14", nc_b, "21")
    b.w(nc_b, "22", k2, "A1")
    b.w(k1, "A2", N, "1")
    b.w(k2, "A2", N, "1")
    sim = b.sim()
    sim.press(sa)
    assert mo.state["on"] and mo.state["dir"] == 1
    sim.press(sb)                                   # interblocco: KM2 non si eccita
    assert not k2.state["on"] and sim.short is None
    sim.press(sa)
    assert k2.state["on"] and mo.state["dir"] == -1, "verso invertito"
    sim.stop()

    # senza interblocco: ponticello sui contatti NC (li tolgo dal circuito)
    for w in list(b.pr.sheets[0].wires()):
        if nc_a.uid in (w.a[1], w.b[1]) or nc_b.uid in (w.a[1], w.b[1]):
            b.pr.sheets[0].remove(w)
    b.w(sa, "14", k1, "A1")
    b.w(sb, "14", k2, "A1")
    sim = Simulator(b.pr)
    sim.start()
    sim.press(sa)
    assert sim.short is None
    sim.press(sb)
    assert sim.short is not None, "i due contattori chiusi insieme: cortocircuito"
    assert "L1" in sim.short and "L3" in sim.short
    assert sim.short_wires, "percorso evidenziato"
    assert not sim.press(sa), "simulazione ferma dopo il cortocircuito"
    sim.stop()


def test_stella_triangolo():
    """Criterio 3: avviamento Y/Δ con temporizzatore 5 s, conto alla rovescia e pausa."""
    b = Builder()
    sup = b.c("sup3")
    km = b.c("main", "KM1", poles="3")
    kmy = b.c("main", "KM2", poles="3")
    kmd = b.c("main", "KM3", poles="3")
    mo = b.c("motor6", "M1")
    for i, ph in enumerate(("L1", "L2", "L3")):
        b.w(sup, ph, km, str(2 * i + 1))
    for i, t in enumerate(("U1", "V1", "W1")):
        b.w(km, str(2 * i + 2), mo, t)
    # stella: KM2 unisce U2, V2, W2
    for i, t in enumerate(("U2", "V2", "W2")):
        b.w(mo, t, kmy, str(2 * i + 1))
    b.w(kmy, "2", kmy, "4")
    b.w(kmy, "4", kmy, "6")
    # triangolo: KM3 collega U2→V1, V2→W1, W2→U1
    for i, (t2, t1) in enumerate((("U2", "V1"), ("V2", "W1"), ("W2", "U1"))):
        b.w(mo, t2, kmd, str(2 * i + 1))
        b.w(kmd, str(2 * i + 2), mo, t1)
    # comando
    L = b.c("line", pot="L1")
    N = b.c("line", pot="N")
    s = b.c("sel_no", "S1")
    k1 = b.c("coil", "KM1")
    kt = b.c("coil_ton", "KT1", time=5.0)
    tnc = b.c("t_nc_on", "KT1")
    tno = b.c("t_no_on", "KT1")
    ky = b.c("coil", "KM2")
    kd = b.c("coil", "KM3")
    b.w(L, "1", s, "13")
    for coil in (k1, kt):
        b.w(s, "14", coil, "A1")
    b.w(s, "14", tnc, "55")
    b.w(s, "14", tno, "67")
    b.w(tnc, "56", ky, "A1")
    b.w(tno, "68", kd, "A1")
    for coil in (k1, kt, ky, kd):
        b.w(coil, "A2", N, "1")
    sim = b.sim()
    sim.press(s)
    assert k1.state["on"] and ky.state["on"] and not kd.state["on"]
    assert mo.state["on"], "motore avviato a stella"
    sim.tick(2.0)
    assert abs(kt.state["remain"] - 3.0) < 1e-6, "conto alla rovescia visibile"
    sim.paused = True
    sim.tick(10.0)
    assert abs(kt.state["remain"] - 3.0) < 1e-6, "la pausa congela il conteggio"
    sim.paused = False
    sim.tick(2.9)
    assert ky.state["on"] and not kd.state["on"]
    sim.tick(0.2)
    assert not ky.state["on"] and kd.state["on"], "commutazione a triangolo dopo 5 s"
    assert mo.state["on"] and mo.state["dir"] == 1, "motore a triangolo"
    assert "remain" not in kt.state
    # se la bobina perde alimentazione il conteggio si azzera
    sim.press(s)
    sim.press(s)
    assert abs(kt.state["remain"] - 5.0) < 1e-6
    sim.stop()


def test_off_delay_and_plc():
    b = Builder()
    L = b.c("line", pot="+")
    M = b.c("line", pot="-")
    s = b.c("sel_no", "S1")
    kt = b.c("coil_toff", "KT1", time=3.0)
    t = b.c("t_no_off", "KT1")
    h = b.c("lamp", "H1")
    b.w(L, "1", s, "13")
    b.w(s, "14", kt, "A1")
    b.w(kt, "A2", M, "1")
    b.w(L, "1", t, "67")
    b.w(t, "68", h, "X1")
    b.w(h, "X2", M, "1")
    # PLC: sensore → ingresso; uscita forzata → elettrovalvola
    pin = b.c("plc_in", "A1", n="4")
    pout = b.c("plc_out", "A2", n="4")
    sen = b.c("prox3", "B1")
    yv = b.c("valve", "YV1")
    b.w(L, "1", sen, "BN")
    b.w(sen, "BU", M, "1")
    b.w(sen, "BK", pin, "I0.2")
    b.w(pin, "M", M, "1")
    b.w(L, "1", pout, "1L")
    b.w(pout, "Q0.1", yv, "A1")
    b.w(yv, "A2", M, "1")
    sim = b.sim()
    sim.press(s)
    assert h.state["on"]
    sim.press(s)
    assert h.state["on"] and abs(kt.state["remain"] - 3.0) < 1e-6, "ritardo alla diseccitazione"
    sim.tick(3.1)
    assert not h.state["on"]
    assert not pin.state["inputs"][2]
    sim.press(sen)
    assert pin.state["inputs"][2], "ingresso PLC acceso dal sensore PNP"
    assert sim.press(pout, QPointF(20, 15))       # clic sull'uscita Q0.1
    assert yv.state["on"] and pout.state["outputs"][1]
    sim.stop()


def test_pausa_lavoro_e_clessidra():
    """Bobina pausa-lavoro: alimentata alterna pausa e lavoro; la clessidra scorre e si
    capovolge a ogni fase; TON e TOFF mostrano la clessidra durante il conteggio."""
    b = Builder()
    L = b.c("line", pot="L1")
    N = b.c("line", pot="N")
    s = b.c("sel_no", "S1")
    kt = b.c("coil_tpl", "KT1", pause=2.0, work=1.0)
    tno = b.c("t_no_cyc", "KT1")
    tnc = b.c("t_nc_cyc", "KT1")
    h1 = b.c("lamp", "H1")
    h2 = b.c("lamp", "H2")
    b.w(L, "1", s, "13")
    b.w(s, "14", kt, "A1")
    b.w(L, "1", tno, "67")
    b.w(L, "1", tnc, "55")
    b.w(tno, "68", h1, "X1")
    b.w(tnc, "56", h2, "X1")
    for x in (kt,):
        b.w(x, "A2", N, "1")
    b.w(h1, "X2", N, "1")
    b.w(h2, "X2", N, "1")
    sim = b.sim()
    assert kt.state["hg"] == 0.0 and "remain" not in kt.state, "ferma: sabbia tutta sopra"
    assert not h1.state["on"] and h2.state["on"]
    sim.press(s)
    assert abs(kt.state["remain"] - 2.0) < 1e-6 and kt.state["hg"] == 0.0
    sim.tick(1.0)
    assert abs(kt.state["hg"] - 0.5) < 1e-6, "metà della sabbia è scesa"
    assert not h1.state["on"] and h2.state["on"], "pausa: contatti a riposo"
    sim.tick(1.05)
    assert h1.state["on"] and not h2.state["on"], "lavoro"
    assert "flip" in kt.state, "la clessidra si capovolge"
    sim.tick(0.5)
    assert "flip" not in kt.state and abs(kt.state["remain"] - 0.45) < 1e-6
    sim.tick(0.5)
    assert not h1.state["on"] and h2.state["on"], "di nuovo pausa"
    sim.press(s)
    assert not h1.state["on"] and kt.state["hg"] == 0.0 and "remain" not in kt.state
    sim.stop()
    # la clessidra della TON durante il conteggio
    b = Builder()
    L = b.c("line", pot="L1")
    N = b.c("line", pot="N")
    s = b.c("sel_no", "S1")
    kt = b.c("coil_ton", "KT1", time=4.0)
    b.w(L, "1", s, "13")
    b.w(s, "14", kt, "A1")
    b.w(kt, "A2", N, "1")
    sim = b.sim()
    sim.press(s)
    sim.tick(1.0)
    assert abs(kt.state["hg"] - 0.25) < 1e-6
    sim.tick(3.5)
    assert kt.state["hg"] == 1.0 and "remain" not in kt.state
    sim.stop()


def test_check_project():
    """Criterio 5: contatto KM3 senza bobina, fili scollegati, nomi duplicati."""
    i18n.set_language("it")
    b = Builder()
    b.c("aux_no", "KM3")
    b.c("coil", "KM1")
    b.c("coil", "KM1")
    sc = b.pr.sheets[0]
    sc.add(WireItem([QPointF(0, 0), QPointF(10, 0)]))
    probs = check_project(b.pr, tr)
    texts = [p[0] for p in probs]
    assert any("KM3" in t and "senza bobina" in t for t in texts), texts
    assert sum("stesso nome KM1" in t for t in texts) == 2
    assert any("non collegato" in t for t in texts)


def test_window_sim_mode():
    """La finestra entra e esce dalla simulazione bloccando la modifica."""
    from schemacad.mainwindow import MainWindow
    w = MainWindow()
    sc = w.current_sheet()
    L = ComponentItem("line", {"pot": "L1"}, "")
    L.setPos(QPointF(50, 30))
    sc.add(L)
    w.commit()
    w.start_sim()
    assert w.sim is not None and w.view.mode == "sim"
    assert not w.actions_["act_delete"].isEnabled() and not w.actions_["mode_wire"].isEnabled()
    w.pause_sim(True)
    assert w.sim.paused
    w.set_language("en")
    assert not w.actions_["act_delete"].isEnabled()
    w.stop_sim()
    assert w.sim is None and w.view.mode == "select"
    assert w.actions_["act_delete"].isEnabled()
    w.set_language("it")


if __name__ == "__main__":
    i18n.set_language("it")
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
    print("OK")
