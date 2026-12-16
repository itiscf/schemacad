"""Test automatici della fase 4 (livello Scuola media), uno per criterio di accettazione (SPEC §6.5).

Avvio:  .venv\\Scripts\\python tests\\test_fase4.py
"""
import json
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtGui import QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from schemacad import i18n, levels, sounds  # noqa: E402
from schemacad.dcsim import DCSimulator  # noqa: E402
from schemacad.items import ComponentItem, ShortCloudItem, WireItem, paint_symbol  # noqa: E402
from schemacad.scene import Project  # noqa: E402
from schemacad.settings import settings  # noqa: E402
from schemacad.symbols import LIB  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv)


def close(w):
    """Chiude la finestra senza la domanda "Salvare le modifiche?"."""
    w.stop_sim()
    w.saved_state = w.history[w.hist_idx]
    w.close()


class Media:
    """Schema di prova del livello media (morsetti collegati direttamente con i fili)."""

    def __init__(self, project=None):
        levels.set_level(levels.MEDIA)
        self.pr = project or Project.new(levels.MEDIA)
        self.sc = self.pr.sheets[0]
        self.x = 30

    def c(self, sid, **props):
        sym = LIB[sid]
        it = ComponentItem(sid, props, self.pr.default_name(sym))
        it.setPos(QPointF(self.x, 80))
        self.x += 40
        self.sc.add(it)
        return it

    def w(self, c1, t1, c2, t2):
        wi = WireItem([c1.term_pos(t1), c2.term_pos(t2)], ("c", c1.uid, t1), ("c", c2.uid, t2))
        self.sc.add(wi)
        return wi

    def sim(self):
        s = DCSimulator(self.pr)
        s.start()
        return s


def led_circuit(k, src, res=None, color="R"):
    """Alimentazione → (resistenza) → LED → alimentazione. Ritorna il LED."""
    d = k.c("m_led", color=color)
    if res:
        r = k.c("m_res", r=res)
        k.w(src, "+", r, "1")
        k.w(r, "2", d, "+")
    else:
        k.w(src, "+", d, "+")
    k.w(d, "-", src, "-")
    return d


def test_menu_e_livello_salvato():
    """Criterio 1: Scuola media nel menu Livello e all'avvio; il progetto salva il livello."""
    from schemacad.app import _file_level
    from schemacad.dialogs import LevelDialog
    from schemacad.mainwindow import MainWindow
    assert levels.AVAILABLE == (levels.ELEMENTARE, levels.MEDIA, levels.SUPERIORE)
    dlg = LevelDialog(levels.AVAILABLE, levels.MEDIA)
    assert dlg.buttons[levels.MEDIA].isChecked()
    levels.set_level(levels.SUPERIORE)
    w = MainWindow()
    names = [a.text() for a in w.level_menu.actions()]
    assert names == ["Scuola elementare", "Scuola media", "Scuola superiore"]
    w.choose_level(levels.MEDIA)
    assert levels.level() == levels.MEDIA and w.project.level == levels.MEDIA
    assert "media" in w.lbl_level.text()
    k = Media(w.project)
    k.c("m_aa")
    w.commit()
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "media.scs")
        assert w.write_file(p)
        assert _file_level(p) == levels.MEDIA
        before = w.snapshot()
        w.file_new()
        assert w.open_path(p) and w.snapshot() == before
    close(w)


def test_categorie_e_cartiglio():
    """Criterio 2: categorie Alimentazione, Interruttori, Carichi con tutti i simboli; cartiglio,
    più fogli e finestra delle proprietà come nel superiore."""
    from schemacad.mainwindow import MainWindow
    levels.set_level(levels.MEDIA)
    cats = levels.categories()
    assert [c[0] for c in cats] == ["cat_m_supply", "cat_m_switches", "cat_m_loads"]
    ids = [e[0] for _, _, es in cats for e in es if e]
    assert ids.count("m_psu") == 3
    for sid in ("m_aa", "m_li", "m_gel", "m_button", "m_switch", "m_dev", "m_comm", "m_inv",
                "m_sel01", "m_sel102", "m_sel012", "m_lever", "m_led", "m_res", "m_lamp",
                "m_motor", "m_buzzer", "m_beacon"):
        assert sid in ids, sid
    w = MainWindow()
    w.load_project(Project.new(levels.MEDIA))
    assert len(w.cat_toolbar.actions()) == 3
    menus = [a.text().replace("&", "") for a in w.menuBar().actions()]
    assert "Foglio" in menus and not w.tabs.isHidden()
    assert w.actions_["act_properties"].text() == "Proprietà…"
    assert "Suoni" in [a.text() for m in w.menuBar().actions() if m.menu()
                       for a in m.menu().actions()]
    # tutti i simboli si disegnano, a riposo e in funzione
    img = QImage(300, 300, QImage.Format_ARGB32)
    for sid in set(ids):
        for st in ({}, {"on": True, "lvl": 1.0, "dir": 1, "pos": 1, "act": True},
                   {"burnt": True}):
            img.fill(Qt.white)
            p = QPainter(img)
            p.translate(150, 150)
            p.scale(5, 5)
            paint_symbol(p, LIB[sid], LIB[sid].default_props(), "X1", state=st)
            p.end()
    close(w)


def test_led_con_resistenza():
    """Criterio 3: alimentatore 9 V, 330 Ω, LED rosso: acceso, circa 21 mA."""
    k = Media()
    g = k.c("m_psu", v="9")
    d = led_circuit(k, g, "330")
    sim = k.sim()
    i = sim.currents[d.uid]
    assert 0.019 < i < 0.023, i
    assert d.state["on"] and 0.9 < d.state["lvl"] <= 1.0 and not sim.short
    # al contrario resta spento
    k2 = Media()
    g2 = k2.c("m_psu", v="9")
    d2 = k2.c("m_led")
    r2 = k2.c("m_res", r="330")
    k2.w(g2, "+", r2, "1")
    k2.w(r2, "2", d2, "-")
    k2.w(d2, "+", g2, "-")
    s2 = k2.sim()
    assert not d2.state["on"] and abs(s2.currents[d2.uid]) < 1e-6
    # LED blu a 5 V con 1 kΩ: (5 − 3) / 1000 ≈ 2 mA, acceso debole
    k3 = Media()
    d3 = led_circuit(k3, k3.c("m_psu", v="5"), "1000", "B")
    s3 = k3.sim()
    assert 0.0015 < s3.currents[d3.uid] < 0.0025 and d3.state["on"]


def test_led_senza_resistenza_si_brucia():
    """Criterio 4: LED senza resistenza (o con una troppo piccola): bruciato, esplosione,
    nuvoletta "LED bruciato!"."""
    from schemacad.mainwindow import MainWindow
    k0 = Media()
    d0 = led_circuit(k0, k0.c("m_psu", v="12"), "100")          # 100 mA: troppo
    s0 = k0.sim()
    assert s0.burnt is d0 and d0.state.get("burnt")
    levels.set_level(levels.MEDIA)
    w = MainWindow()
    w.load_project(Project.new(levels.MEDIA))
    k = Media(w.project)
    g = k.c("m_psu", v="9")
    s = k.c("m_switch")
    d = k.c("m_led")
    k.w(g, "+", s, "1")
    k.w(s, "2", d, "+")
    k.w(d, "-", g, "-")
    w.commit()
    w.start_sim()
    assert w.short_cloud is None
    n = sounds.explosions
    w.sim_press(s, None)
    assert w.sim.burnt is d and d.state.get("burnt")
    assert sounds.explosions == n + 1, "esplosione"
    assert isinstance(w.short_cloud, ShortCloudItem) and w.short_cloud.text == "LED bruciato!"
    assert w.short_cloud.pos().y() < d.body_rect_scene().top(), "sopra il LED"
    assert w.lbl_sim.text() == "LED BRUCIATO!"
    assert not w.sim.press(s), "simulazione ferma fino a Stop"
    w.stop_sim()
    assert w.short_cloud is None and not d.state
    close(w)


def test_portabatterie():
    """Criterio 5: 4 stilo = 6 V, 10 stilo = 15 V; limiti 10 stilo e 5 al litio."""
    k = Media()
    b = k.c("m_aa", n=4)
    r = k.c("m_res", r="1000")
    k.w(b, "+", r, "1")
    k.w(r, "2", b, "-")
    sim = k.sim()
    assert abs(sim.currents[r.uid] - 6.0 / 1000.6) < 1e-6
    sym = LIB["m_aa"]
    assert sym.extra({"n": 4}, "it") == "4 × 1,5 V = 6 V"
    assert sym.extra({"n": 10}, "it") == "10 × 1,5 V = 15 V"
    pn = {p.key: p for p in sym.props}["n"]
    assert (pn.minimum, pn.maximum) == (1, 10)
    pl = {p.key: p for p in LIB["m_li"].props}["n"]
    assert (pl.minimum, pl.maximum) == (1, 5)
    assert LIB["m_li"].extra({"n": 5}, "it") == "5 × 3,6 V = 18 V"
    # due portabatterie in serie: le tensioni si sommano (3 V + 7,2 V)
    k2 = Media()
    b1 = k2.c("m_aa", n=2)
    b2 = k2.c("m_li", n=2)
    r2 = k2.c("m_res", r="1000")
    k2.w(b1, "+", r2, "1")
    k2.w(r2, "2", b2, "-")
    k2.w(b2, "+", b1, "-")
    s2 = k2.sim()
    assert not s2.short
    assert abs(s2.currents[r2.uid] - 10.2 / (1000 + 0.3 + 0.2)) < 1e-6
    # e la batteria al gel dà 12 V
    k3 = Media()
    gel = k3.c("m_gel")
    r3 = k3.c("m_res", r="100")
    k3.w(gel, "+", r3, "1")
    k3.w(r3, "2", gel, "-")
    assert abs(k3.sim().currents[r3.uid] - 12 / 100.05) < 1e-6


def _conducts(sim, c):
    return sorted(tuple(sorted(p)) for p in sim._conductors(c))


def test_posizioni_dei_comandi():
    """Criterio 6: ogni comando collega i morsetti giusti in ogni posizione."""
    k = Media()
    cs = {sid: k.c(sid) for sid in ("m_button", "m_switch", "m_dev", "m_comm", "m_inv",
                                     "m_sel01", "m_sel102", "m_sel012", "m_lever")}
    sim = k.sim()
    L, R = QPointF(-5, 0), QPointF(5, 0)     # clic a sinistra / a destra del simbolo
    b = cs["m_button"]
    assert _conducts(sim, b) == []
    sim.press(b)
    assert _conducts(sim, b) == [("1", "2")]
    sim.release()
    assert _conducts(sim, b) == []
    seq = []
    for _ in range(2):
        seq.append(_conducts(sim, cs["m_switch"]))
        sim.press(cs["m_switch"])
    assert seq == [[], [("1", "2")]]
    dev = cs["m_dev"]
    assert _conducts(sim, dev) == [("1", "C")]
    sim.press(dev)
    assert _conducts(sim, dev) == [("2", "C")]
    comm = cs["m_comm"]
    seq = []
    for _ in range(5):
        seq.append(_conducts(sim, comm))
        sim.press(comm)
    assert seq == [[], [("1", "C")], [("1", "C"), ("2", "C")], [("2", "C")], []]
    inv = cs["m_inv"]
    assert _conducts(sim, inv) == [("A", "C"), ("B", "D")]
    sim.press(inv)
    assert _conducts(sim, inv) == [("A", "D"), ("B", "C")]
    s01 = cs["m_sel01"]
    assert _conducts(sim, s01) == []
    sim.press(s01, R)
    assert _conducts(sim, s01) == [("1", "2")]
    # 1-0-2: parte da 0; sinistra → 1, destra → 0 → 2
    s = cs["m_sel102"]
    assert _conducts(sim, s) == []
    sim.press(s, L)
    assert _conducts(sim, s) == [("1", "C")]
    sim.press(s, L)
    assert _conducts(sim, s) == [("1", "C")], "già tutto a sinistra"
    sim.press(s, R)
    sim.press(s, R)
    assert _conducts(sim, s) == [("2", "C")]
    # 0-1-2: parte da 0
    s = cs["m_sel012"]
    seq = []
    for _ in range(3):
        seq.append(_conducts(sim, s))
        sim.press(s, R)
    assert seq == [[], [("1", "C")], [("2", "C")]]
    # leva SX-0-DX: parte da 0
    lv = cs["m_lever"]
    assert _conducts(sim, lv) == []
    sim.press(lv, L)
    assert _conducts(sim, lv) == [("1", "C")] and lv.state["pos"] == 0
    sim.press(lv, R)
    sim.press(lv, R)
    assert _conducts(sim, lv) == [("2", "C")]
    # con il tasto le posizioni si scorrono avanti e indietro
    key = "8"
    lv.props["key"] = key
    got = []
    for _ in range(4):
        sim.key_press(key)
        sim.key_release(key)
        got.append(lv.state["pos"])
    assert got == [1, 0, 1, 2], got


def test_deviatore_e_invertitore():
    """Criterio 7: deviatore con due lampadine; invertitore che cambia il verso del motorino."""
    k = Media()
    g = k.c("m_psu", v="12")
    dv = k.c("m_dev")
    h1 = k.c("m_lamp")
    h2 = k.c("m_lamp")
    k.w(g, "+", dv, "C")
    k.w(dv, "1", h1, "1")
    k.w(dv, "2", h2, "1")
    k.w(h1, "2", g, "-")
    k.w(h2, "2", g, "-")
    sim = k.sim()
    assert h1.state["on"] and not h2.state["on"]
    sim.press(dv)
    assert h2.state["on"] and not h1.state["on"]
    # invertitore: A,B dall'alimentazione; C,D al motorino
    k2 = Media()
    g2 = k2.c("m_aa", n=8)
    inv = k2.c("m_inv")
    m = k2.c("m_motor")
    m.props["vn"] = "12"
    k2.w(g2, "+", inv, "A")
    k2.w(g2, "-", inv, "B")
    k2.w(inv, "C", m, "+")
    k2.w(inv, "D", m, "-")
    s2 = k2.sim()
    assert m.state["on"] and m.state["dir"] == 1
    s2.press(inv)
    assert m.state["on"] and m.state["dir"] == -1
    # tensione troppo bassa: il motorino da 12 V con 1 stilo non parte
    k3 = Media()
    g3 = k3.c("m_aa", n=1)
    m3 = k3.c("m_motor")
    k3.w(g3, "+", m3, "+")
    k3.w(m3, "-", g3, "-")
    k3.sim()
    assert not m3.state["on"]


def test_cortocircuito():
    """Criterio 8: + e − dell'alimentatore collegati direttamente: nuvoletta ed esplosione."""
    from schemacad.mainwindow import MainWindow
    levels.set_level(levels.MEDIA)
    w = MainWindow()
    w.load_project(Project.new(levels.MEDIA))
    k = Media(w.project)
    g = k.c("m_psu", v="5")
    s = k.c("m_button")
    k.w(g, "+", s, "1")
    k.w(s, "2", g, "-")
    w.commit()
    w.start_sim()
    n = sounds.explosions
    w.sim_press(s, None)
    assert w.sim.short and sounds.explosions == n + 1
    assert w.short_cloud is not None and w.short_cloud.text == "Cortocircuito!"
    assert all(wi.uid in w.sim.short_wires for wi in k.sc.wires())
    assert w.lbl_sim.text() == "CORTOCIRCUITO!"
    w.stop_sim()
    close(w)
    # due alimentazioni diverse in parallelo: corrente troppo alta
    k2 = Media()
    a = k2.c("m_psu", v="5")
    b = k2.c("m_psu", v="12")
    k2.w(a, "+", b, "+")
    k2.w(a, "-", b, "-")
    s2 = k2.sim()
    assert s2.short and s2.burnt is None


def test_cicalino_suona():
    """Dal livello elementare: il cicalino alimentato suona (polarizzato)."""
    from schemacad.mainwindow import MainWindow
    levels.set_level(levels.MEDIA)
    w = MainWindow()
    w.load_project(Project.new(levels.MEDIA))
    k = Media(w.project)
    g = k.c("m_psu", v="12")
    s = k.c("m_switch")
    z = k.c("m_buzzer")
    k.w(g, "+", s, "1")
    k.w(s, "2", z, "+")
    k.w(z, "-", g, "-")
    w.commit()
    w.start_sim()
    w.sim_press(s, None)
    assert z.state["on"] and sounds.buzzer_on
    w.sim_press(s, None)
    assert not sounds.buzzer_on
    close(w)


def test_autore_e_suggerimenti():
    """Informazioni con il nome dell'autore; ogni azione, categoria e simbolo ha un suggerimento."""
    from schemacad.dialogs import about_text
    from schemacad.mainwindow import MainWindow
    assert "Claudio Ferrero" in about_text()
    assert "Claude Opus" in about_text()
    for lv in levels.AVAILABLE:
        levels.set_level(lv)
        w = MainWindow()
        for k, a in w.actions_.items():
            assert "<br>" in a.toolTip() and "tip_" not in a.toolTip(), (lv, k)
        for act in w.cat_toolbar.actions():
            btn = w.cat_toolbar.widgetForAction(act)
            assert "<br>" in btn.toolTip()
            for x in btn.menu().actions():
                if x.text():
                    assert "<br>" in x.toolTip() and "?" not in x.toolTip(), (lv, x.text())
        close(w)
    levels.set_level(levels.MEDIA)
    w = MainWindow()
    btn = w.cat_toolbar.widgetForAction(w.cat_toolbar.actions()[2])
    led = next(x for x in btn.menu().actions() if x.text() == "LED")
    assert "40 mA" in led.toolTip()
    close(w)


if __name__ == "__main__":
    i18n.set_language("it")
    saved_level, saved_sound = settings().level, settings().sound
    settings().sound = False          # test muti: lo stato dei suoni è verificato lo stesso
    try:
        for name, fn in list(globals().items()):
            if name.startswith("test_"):
                fn()
                print("ok ", name)
    finally:
        settings().level = saved_level
        settings().sound = saved_sound
        levels.set_level(levels.SUPERIORE)
    print("OK")
