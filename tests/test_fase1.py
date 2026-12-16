"""Test automatici della fase 1 (eseguibili senza finestra).

Avvio:  .venv\\Scripts\\python -m pytest tests  (oppure: python tests\\test_fase1.py)
"""
import json
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QPointF  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from schemacad import i18n  # noqa: E402
from schemacad.editor import Snap, merge_junctions  # noqa: E402
from schemacad.items import ComponentItem, WireItem  # noqa: E402
from schemacad.symbols import LIB  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv)


def make_window():
    from schemacad.mainwindow import MainWindow
    from schemacad.settings import settings
    settings().snap = True
    settings().grid = 5.0
    w = MainWindow()
    w.resize(1200, 800)
    w.view.resetTransform()
    w.view.scale(4, 4)
    return w


def place(w, sid, x, y, preset=None, rot=0):
    v = w.view
    v.set_mode("place", (sid, preset or {}))
    v.g_rot = rot
    v.press_place(QPointF(x, y))
    v.set_mode("select")
    return [c for c in w.current_sheet().components()][-1]


def wire(w, a, b, corners=()):
    """Disegna un filo come farebbe l'utente: clic su a, eventuali angoli, clic su b."""
    v = w.view
    v.set_mode("wire")
    v.press_wire(a)
    for c in corners:
        v.hover = v.find_snap(c)
        v.press_wire(c)
    v.hover = v.find_snap(b)
    v.press_wire(b)
    v.set_mode("select")


def test_symbols_on_grid():
    """Tutti i morsetti cadono su multipli di 5 mm in ogni rotazione."""
    for sid, sym in LIB.items():
        for rot in range(4):
            for mir in (False, True):
                c = ComponentItem(sid, rot=rot, mirror=mir)
                for t, p in c.terminals():
                    assert abs(p.x() / 5 - round(p.x() / 5)) < 1e-6, (sid, t.id, p)
                    assert abs(p.y() / 5 - round(p.y() / 5)) < 1e-6, (sid, t.id, p)


def test_autoritenuta_and_persistence():
    w = make_window()
    sc = w.current_sheet()
    l1 = place(w, "line", 50, 30, {"pot": "L1"})
    sb = place(w, "pb_nc", 50, 55)          # arresto
    sm = place(w, "pb_no", 50, 95)          # marcia
    km_aux = place(w, "aux_no", 85, 95)     # autoritenuta
    km = place(w, "coil", 50, 135)
    n = place(w, "line", 50, 170, {"pot": "N"})
    assert sb.name == "S1" and sm.name == "S2"
    assert km.name == "KM1"
    assert km_aux.name == "KM1", "il contatto prende il nome della bobina"

    t = lambda c, tid: c.term_pos(tid)
    wire(w, t(l1, "1"), t(sb, "11"))
    wire(w, t(sb, "12"), t(sm, "13"))
    wire(w, t(sm, "14"), t(km, "A1"))
    wire(w, t(km, "A2"), t(n, "1"))
    # autoritenuta: dal punto a metà del filo S1-S2 al contatto KM1 (derivazione con nodo)
    mid = (t(sb, "12") + t(sm, "13")) / 2
    wire(w, mid, t(km_aux, "13"))
    mid2 = (t(sm, "14") + t(km, "A1")) / 2
    wire(w, t(km_aux, "14"), mid2)

    wires = sc.wires()
    assert len(sc.junctions()) == 2, "due nodi di derivazione"
    assert len(wires) == 8, len(wires)
    for wi in wires:
        assert wi.a is not None and wi.b is not None, "tutti i fili sono collegati"
        for (p, q) in wi.segments():
            assert abs(p.x() - q.x()) < 1e-6 or abs(p.y() - q.y()) < 1e-6, "fili ortogonali"

    # spostamento del contattore: i fili restano attaccati
    km.setSelected(True)
    w.view.apply_move(QPointF(20, 10))
    w.commit()
    for wi in sc.wires_on([km.uid]):
        ends = [wi.pts[0], wi.pts[-1]]
        assert any((e - km.term_pos(tid)).manhattanLength() < 1e-6 for e in ends
                   for tid in ("A1", "A2"))

    # salva e riapri: identico
    path = os.path.join(tempfile.mkdtemp(), "prova.scs")
    assert w.write_file(path)
    before = json.dumps(w.project.to_dict(), sort_keys=True)
    w2 = make_window()
    assert w2.open_path(path)
    after = json.dumps(w2.project.to_dict(), sort_keys=True)
    assert before == after

    # annulla / ripeti
    n_before = len(sc.components())
    w.undo()
    w.redo()
    assert len(w.current_sheet().components()) == n_before

    # PDF
    pdf = os.path.join(tempfile.mkdtemp(), "prova.pdf")
    from schemacad.printing import export_pdf
    assert export_pdf(w.project.sheets, pdf)
    assert os.path.getsize(pdf) > 2000
    return w


def test_delete_merges_wires():
    w = make_window()
    sc = w.current_sheet()
    a = place(w, "line", 40, 30, {"pot": "L1"})
    b = place(w, "lamp", 40, 80)
    c = place(w, "lamp", 80, 80)
    wire(w, a.term_pos("1"), b.term_pos("X1"))
    mid = (a.term_pos("1") + b.term_pos("X1")) / 2
    wire(w, mid, c.term_pos("X1"))
    assert len(sc.junctions()) == 1 and len(sc.wires()) == 3
    # elimina la derivazione: il nodo sparisce e i due tratti tornano un filo unico
    br = [x for x in sc.wires() if x.b == ("c", c.uid, "X1") or x.a == ("c", c.uid, "X1")][0]
    sc.clearSelection()
    br.setSelected(True)
    w.view.delete_selection()
    assert len(sc.junctions()) == 0
    assert len(sc.wires()) == 1
    ww = sc.wires()[0]
    assert {ww.a, ww.b} == {("c", a.uid, "1"), ("c", b.uid, "X1")}


def test_language_switch():
    w = make_window()
    w.set_language("en")
    assert w.menuBar().actions()[0].text() == "&File"
    assert w.actions_["act_save_as"].text() == "Save as…"
    w.set_language("it")
    assert w.actions_["act_save_as"].text() == "Salva con nome…"


def test_multi_sheet():
    w = make_window()
    w.add_sheet()
    assert len(w.project.sheets) == 2
    place(w, "coil", 50, 50)
    w.move_sheet(-1)
    assert w.project.sheets.index(w.current_sheet()) == 0
    d = w.project.to_dict()
    assert len(d["sheets"]) == 2 and len(d["sheets"][0]["items"]) == 1


def render_png(w, path):
    """Immagine del foglio corrente (per controllo visivo)."""
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtCore import Qt
    sc = w.current_sheet()
    r = sc.paper_rect()
    img = QImage(int(r.width() * 5), int(r.height() * 5), QImage.Format_ARGB32)
    img.fill(Qt.white)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    sc.render(p, source=r)
    p.end()
    img.save(path)


if __name__ == "__main__":
    i18n.set_language("it")
    test_symbols_on_grid()
    w = test_autoritenuta_and_persistence()
    test_delete_merges_wires()
    test_language_switch()
    test_multi_sheet()
    if len(sys.argv) > 1:
        render_png(w, sys.argv[1])
    print("OK")
