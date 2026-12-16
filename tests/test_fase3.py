"""Test automatici della fase 3 (livelli di utilizzo), uno per criterio di accettazione (SPEC §5.6).

Avvio:  .venv\\Scripts\\python tests\\test_fase3.py
"""
import json
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtGui import QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from schemacad import i18n, levels, sounds  # noqa: E402
from schemacad.i18n import tr  # noqa: E402
from schemacad.items import ComponentItem, ShortCloudItem, WireItem  # noqa: E402
from schemacad.render import RenderFlags  # noqa: E402
from schemacad.scene import Project  # noqa: E402
from schemacad.settings import settings  # noqa: E402
from schemacad.simulator import Simulator, check_project  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv)


def close(w):
    """Chiude la finestra senza la domanda "Salvare le modifiche?"."""
    w.stop_sim()
    w.saved_state = w.history[w.hist_idx]
    w.close()


class Kids:
    """Schema di prova del livello elementare (morsetti collegati direttamente)."""

    def __init__(self, project=None):
        levels.set_level(levels.ELEMENTARE)
        self.pr = project or Project.new(levels.ELEMENTARE)
        self.sc = self.pr.sheets[0]
        self.x = 30

    def c(self, sid, name=""):
        it = ComponentItem(sid, None, name or self.pr.default_name(ComponentItem(sid).sym))
        it.setPos(QPointF(self.x, 60))
        self.x += 40
        self.sc.add(it)
        return it

    def w(self, c1, t1, c2, t2):
        wi = WireItem([c1.term_pos(t1), c2.term_pos(t2)], ("c", c1.uid, t1), ("c", c2.uid, t2))
        self.sc.add(wi)
        return wi

    def sim(self):
        s = Simulator(self.pr)
        s.start()
        return s


def test_menu_livello():
    """Criterio 1: dal menu Livello si passa da superiore a elementare e ritorno, subito."""
    from schemacad.mainwindow import MainWindow
    levels.set_level(levels.SUPERIORE)
    w = MainWindow()
    menus = [a.text().replace("&", "") for a in w.menuBar().actions()]
    assert "Livello" in menus and "Foglio" in menus
    assert len(w.cat_toolbar.actions()) == 9
    w.choose_level(levels.ELEMENTARE)
    assert levels.level() == levels.ELEMENTARE and w.project.level == levels.ELEMENTARE
    menus = [a.text().replace("&", "") for a in w.menuBar().actions()]
    assert "Foglio" not in menus, "elementare: un solo foglio"
    assert len(w.cat_toolbar.actions()) == 3, "solo Batteria, Comandi, Carichi"
    assert w.tabs.isHidden() and w.add_sheet_btn.isHidden()
    assert w.actions_["sim_start"].text() == "Prova"
    assert "elementare" in w.lbl_level.text()
    # funzioni non disponibili: niente proprietà, annotazioni, cartiglio
    tb = w.toolbars[0].actions()
    for k in ("act_properties", "mode_text", "mode_line", "mode_rect", "mode_ellipse",
              "act_project", "sim_pause"):
        assert w.actions_[k] not in tb, k
    w.choose_level(levels.SUPERIORE)
    assert len(w.cat_toolbar.actions()) == 9 and not w.tabs.isHidden()
    assert w.actions_["sim_start"].text() == "Simula"
    close(w)


def test_scelta_all_avvio():
    """Criterio 2: all'avvio la scelta del livello, con evidenziato l'ultimo usato;
    con un file .scs vale il livello del progetto."""
    from schemacad.app import _file_level
    from schemacad.dialogs import LevelDialog
    dlg = LevelDialog(levels.AVAILABLE, levels.ELEMENTARE)
    assert set(dlg.buttons) == {levels.ELEMENTARE, levels.MEDIA, levels.SUPERIORE}
    assert dlg.buttons[levels.ELEMENTARE].isChecked()
    assert not dlg.buttons[levels.SUPERIORE].isChecked()
    dlg.choose(levels.SUPERIORE)
    assert dlg.chosen == levels.SUPERIORE and dlg.result()
    k = Kids()
    k.c("k_battery")
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "kids.scs")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(k.pr.to_dict(), f)
        assert _file_level(p) == levels.ELEMENTARE
        old = os.path.join(d, "old.scs")   # file della v1.1, senza livello
        dd = k.pr.to_dict()
        del dd["level"]
        with open(old, "w", encoding="utf-8") as f:
            json.dump(dd, f)
        assert _file_level(old) == levels.SUPERIORE


def test_superiore_invariato():
    """Criterio 3: il livello superiore resta quello della v1.1 (i test delle fasi 1 e 2
    girano a livello superiore); i simboli cartoon non compaiono nelle sue categorie."""
    levels.set_level(levels.SUPERIORE)
    ids = {e[0] for _, _, entries in levels.categories() for e in entries if e}
    assert not any(i.startswith("k_") for i in ids)
    assert Project.new().level == levels.SUPERIORE
    assert not RenderFlags.kids and tr("sim_start") == "Simula"


def test_interruttore_lampadina():
    """Criterio 4: batteria, interruttore e lampadina: con l'interruttore chiuso si accende."""
    k = Kids()
    b = k.c("k_battery")
    s = k.c("k_switch")
    h = k.c("k_bulb")
    assert (b.name, s.name, h.name) == ("B1", "S1", "H1")
    k.w(b, "+", s, "1")
    k.w(s, "2", h, "1")
    w_back = k.w(h, "2", b, "-")
    sim = k.sim()
    assert not h.state.get("on")
    assert sim.press(s)
    assert s.state["act"] and h.state["on"], "lampadina accesa"
    assert w_back.color is not None and w_back.width, "corrente evidenziata sul ritorno al −"
    assert sim.press(s)                              # interruttore a scatto: si riapre
    assert not h.state["on"]
    # tasto automatico: S1 → "1"
    assert sim.key_press("1") and h.state["on"]
    sim.key_release("1")
    assert h.state["on"], "l'interruttore resta chiuso"
    sim.stop()
    assert all(c.state == {} for c in k.sc.components())


def test_pulsante_ventilatore():
    """Criterio 5: con il pulsante il ventilatore gira solo finché si tiene premuto."""
    k = Kids()
    b = k.c("k_battery")
    p = k.c("k_button")
    f = k.c("k_fan")
    z = k.c("k_buzzer")
    k.w(b, "+", p, "1")
    k.w(p, "2", f, "1")
    k.w(f, "2", b, "-")
    k.w(p, "2", z, "1")
    k.w(z, "2", b, "-")
    sim = k.sim()
    assert sim.press(p)
    assert f.state["on"] and f.state["dir"] == 1 and z.state["on"]
    sim.tick(0.25)
    assert abs(RenderFlags.anim_t - 0.25) < 1e-9, "le pale girano nel tempo"
    sim.release()
    assert not f.state["on"] and not z.state["on"], "rilasciato: si ferma"
    sim.stop()


def test_cortocircuito_nuvoletta():
    """Criterio 6: + collegato al − senza carichi: nuvoletta "Cortocircuito!", prova ferma."""
    from schemacad.mainwindow import MainWindow
    levels.set_level(levels.ELEMENTARE)
    w = MainWindow()
    k = Kids(w.project)
    b = k.c("k_battery")
    s = k.c("k_button")
    k.w(b, "+", s, "1")
    k.w(s, "2", b, "-")
    w.commit()
    w.start_sim()
    assert w.sim is not None and w.short_cloud is None
    w.sim_press(s, None)
    assert w.sim is not None and w.sim.short, "la prova resta ferma sul cortocircuito"
    assert isinstance(w.short_cloud, ShortCloudItem) and w.short_cloud.scene() is k.sc
    assert w.short_cloud.text == "Cortocircuito!"
    assert w.short_cloud.pos().y() < b.body_rect_scene().top(), "sopra la batteria"
    assert all(wi.uid in w.sim.short_wires for wi in k.sc.wires()), "percorso evidenziato"
    assert w.lbl_sim.text() == "CORTOCIRCUITO!"
    assert not w.sim.press(s), "nessun comando durante il cortocircuito"
    w.stop_sim()
    assert w.short_cloud is None and not any(isinstance(i, ShortCloudItem) for i in k.sc.items())
    close(w)


def test_salva_e_riapri():
    """Criterio 7: progetto elementare salvato e riaperto identico; in superiore chiede di
    cambiare livello."""
    from schemacad.mainwindow import MainWindow
    levels.set_level(levels.ELEMENTARE)
    w = MainWindow()
    k = Kids(w.project)
    b = k.c("k_battery")
    h = k.c("k_bulb")
    k.w(b, "+", h, "1")
    w.commit()
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "circuito.scs")
        assert w.write_file(p)
        before = w.snapshot()
        w.file_new()
        assert w.open_path(p)
        assert w.snapshot() == before, "riaperto identico"
        # in superiore: rifiuto → non si apre; accetto → passa all'elementare
        w.apply_level(levels.SUPERIORE)
        w.load_project(Project.new())
        orig = QMessageBox.question
        try:
            QMessageBox.question = staticmethod(lambda *a, **kw: QMessageBox.No)
            assert not w.open_path(p) and levels.level() == levels.SUPERIORE
            QMessageBox.question = staticmethod(lambda *a, **kw: QMessageBox.Yes)
            assert w.open_path(p) and levels.level() == levels.ELEMENTARE
            assert w.snapshot() == before
        finally:
            QMessageBox.question = orig
        w.saved_state = w.history[w.hist_idx]
    close(w)


def test_controllo_prima_della_prova():
    """Elementare: prima della prova si controllano solo gli estremi di filo non collegati."""
    k = Kids()
    b = k.c("k_battery")
    k.sc.add(WireItem([b.term_pos("+"), QPointF(100, 0)], ("c", b.uid, "+"), None))
    probs = check_project(k.pr, tr)
    assert [p[0] for p in probs] == ["Filo con un estremo non collegato"]
    assert tr("chk_run") == "Prova comunque"


def test_luce_rotante():
    """Criterio 8: la luce rotante arancione è un carico: con l'interruttore chiuso lampeggia
    e gira (animazione nel tempo)."""
    k = Kids()
    ids = [e[0] for cat, _, entries in levels.categories() if cat == "cat_k_loads"
           for e in entries]
    assert ids == ["k_bulb", "k_fan", "k_buzzer", "k_beacon"]
    b = k.c("k_battery")
    s = k.c("k_switch")
    h = k.c("k_beacon")
    assert h.name == "H1" and h.sym.animated
    k.w(b, "+", s, "1")
    k.w(s, "2", h, "1")
    k.w(h, "2", b, "-")
    sim = k.sim()
    assert not h.state.get("on")
    sim.press(s)
    assert h.state["on"], "luce rotante accesa"
    img = QImage(200, 200, QImage.Format_ARGB32)
    for t in (0.0, 0.17, 0.33, 0.5):            # disegno in varie fasi della rotazione
        sim.tick(t)
        img.fill(Qt.white)
        p = QPainter(img)
        p.scale(4, 4)
        p.translate(25, 25)
        h.paint(p, None)
        p.end()
    sim.press(s)
    assert not h.state["on"]
    sim.stop()


def _buzzer_window():
    from schemacad.mainwindow import MainWindow
    levels.set_level(levels.ELEMENTARE)
    w = MainWindow()
    k = Kids(w.project)
    b = k.c("k_battery")
    s1 = k.c("k_switch")
    z = k.c("k_buzzer")
    s2 = k.c("k_button")
    k.w(b, "+", s1, "1")
    k.w(s1, "2", z, "1")
    k.w(z, "2", b, "-")
    k.w(b, "+", s2, "1")            # S2 collega direttamente + e −: cortocircuito
    k.w(s2, "2", b, "-")
    w.commit()
    return w, s1, s2


def test_suoni():
    """Criterio 9: il cicalino acceso suona di continuo e smette quando si spegne; il
    cortocircuito fa il botto (una volta sola) e zittisce il cicalino; Stop zittisce tutto."""
    w, s1, s2 = _buzzer_window()
    assert "Suoni" in [a.text() for m in w.menuBar().actions() if m.menu()
                       for a in m.menu().actions()]
    w.start_sim()
    assert not sounds.buzzer_on
    w.sim_press(s1, None)
    assert sounds.buzzer_on, "cicalino acceso: suono continuo"
    w.sim_press(s1, None)
    assert not sounds.buzzer_on, "cicalino spento: silenzio"
    w.sim_press(s1, None)
    assert sounds.buzzer_on
    n = sounds.explosions
    w.sim_press(s2, None)
    assert w.short_cloud is not None
    assert sounds.explosions == n + 1, "botto al cortocircuito"
    assert not sounds.buzzer_on
    w.sim_tick()
    assert sounds.explosions == n + 1, "il botto non si ripete"
    w.stop_sim()
    assert not sounds.buzzer_on
    # i suoni si possono disattivare dal menu Prova
    w.actions_["act_sound"].setChecked(False)
    assert not sounds.enabled() and settings().sound is False
    close(w)


def test_etichetta():
    """Criterio 10: ogni componente ha un'etichetta modificabile (F2, doppio clic o menu);
    vuota torna al nome automatico; si annulla, si salva e non cambia il tasto della prova."""
    from schemacad.symbols import comp_key
    w, s1, s2 = _buzzer_window()
    assert w.actions_["act_properties"].text() == "Cambia etichetta…"
    assert w.actions_["act_properties"] in [a for m in w.menuBar().actions() if m.menu()
                                            for a in m.menu().actions()]
    asked = []
    w.edit_label = lambda c: asked.append(c)          # al posto della finestrella
    w.edit_component(s1)
    k = w.current_sheet()
    k.clearSelection()
    s2.setSelected(True)
    w.edit_selected()
    assert asked == [s1, s2]
    w.set_label(s1, "  Luce   cucina  ")
    assert s1.props["label"] == "Luce cucina"
    assert comp_key(s1.sym, s1.props, s1.name) == "1", "il tasto resta 1"
    assert s1.boundingRect().width() > s2.boundingRect().width()
    w.undo()
    s1 = next(c for c in w.current_sheet().components() if c.name == "S1")
    assert "label" not in s1.props
    w.redo()
    s1 = next(c for c in w.current_sheet().components() if c.name == "S1")
    assert s1.props["label"] == "Luce cucina"
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "etichette.scs")
        assert w.write_file(p)
        w.file_new()
        assert w.open_path(p)
    s1 = next(c for c in w.current_sheet().components() if c.name == "S1")
    assert s1.props["label"] == "Luce cucina", "salvata nel progetto"
    w.set_label(s1, "")
    assert "label" not in s1.props, "vuota: torna il nome S1"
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
