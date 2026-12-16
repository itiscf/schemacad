"""Test dell'esportazione in formati aperti (SPEC §3.8): DXF, SVG e schema KiCad.

Avvio:  .venv\\Scripts\\python tests\\test_export.py
Se KiCad 8 o successivo è installato, lo schema esportato viene riletto con kicad-cli e i suoi
collegamenti vengono confrontati con quelli dello schema originale.
"""
import glob
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from PySide6.QtCore import QPointF  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from dxf_reader import parse, shapes  # noqa: E402
from schemacad import export, i18n, levels  # noqa: E402
from schemacad.items import ComponentItem, TextItem, WireItem  # noqa: E402
from schemacad.scene import Project, SheetScene  # noqa: E402
from schemacad.settings import settings  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv)


def kicad_cli():
    pats = [r"C:\Program Files\KiCad\*\bin\kicad-cli.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\KiCad\*\bin\kicad-cli.exe")]
    found = sorted(p for pat in pats for p in glob.glob(pat))
    return found[-1] if found else None


def circuit(sheets=1):
    """Teleavviamento: L1 – S1 (NC) – S2 (NA) // KM1 13-14 – bobina KM1 – N, più un testo."""
    levels.set_level(levels.SUPERIORE)
    pr = Project.new(levels.SUPERIORE)
    for i in range(1, sheets):
        pr.sheets.append(SheetScene(pr, "Foglio %d" % (i + 1)))
    sc = pr.sheets[0]
    pos = {"L": (60, 60), "S1": (60, 90), "S2": (60, 125), "A": (90, 125), "K": (60, 160),
           "N": (60, 190)}

    def c(key, sid, name="", **props):
        it = ComponentItem(sid, props, name)
        it.setPos(QPointF(*pos[key]))
        sc.add(it)
        return it

    def w(c1, t1, c2, t2):
        sc.add(WireItem([c1.term_pos(t1), c2.term_pos(t2)], ("c", c1.uid, t1), ("c", c2.uid, t2)))

    L = c("L", "line", pot="L1")
    s1 = c("S1", "pb_nc", "S1")
    s2 = c("S2", "pb_no", "S2")
    a = c("A", "aux_no", "KM1")
    k = c("K", "coil", "KM1")
    N = c("N", "line", pot="N")
    w(L, "1", s1, "11")
    w(s1, "12", s2, "13")
    w(s1, "12", a, "13")
    w(s2, "14", k, "A1")
    w(a, "14", k, "A1")
    w(k, "A2", N, "1")
    t = TextItem("Teleavviamento – 230 V, Ω", 3.0)
    t.setPos(QPointF(30, 30))
    sc.add(t)
    pr.info.update(title="Teleavviamento", author="Classe 4A", school="ITIS", date="16/12/2026")
    return pr


def our_nets(sheet):
    """Reti dello schema: insiemi di (nome, morsetto) dei componenti con nome."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            x = parent[x]
        return x

    for wi in sheet.wires():
        parent[find(tuple(wi.a))] = find(tuple(wi.b))
    groups = {}
    for c in sheet.components():
        if not c.name or c.sym.role == "none":
            continue
        for t in c.sym.terms(c.props):
            groups.setdefault(find(("c", c.uid, t.id)), set()).add((c.name, t.id))
    return {frozenset(g) for g in groups.values() if len(g) > 1}


def test_menu_solo_superiore():
    """Il sottomenu Esporta compare solo nel livello superiore."""
    from schemacad.mainwindow import MainWindow
    for lv in levels.AVAILABLE:
        levels.set_level(lv)
        w = MainWindow()
        file_menu = w.menuBar().actions()[0].menu()
        titles = [a.text() for a in file_menu.actions()]
        assert ("Esporta in altri formati" in titles) == (lv == levels.SUPERIORE), lv
        w.saved_state = w.history[w.hist_idx]
        w.close()


def test_dxf():
    """DXF R12: struttura valida, livelli, testi veri (Ω come \\U+03A9), y verso l'alto."""
    pr = circuit()
    with tempfile.TemporaryDirectory() as d:
        files = export.export_dxf(pr.sheets, os.path.join(d, "schema.dxf"))
        assert [os.path.basename(f) for f in files] == ["schema.dxf"]
        header, layers, ents = parse(files[0])
    assert header["$ACADVER"] == "AC1009"
    assert {"CORNICE", "SIMBOLI", "FILI", "TESTI"} <= set(layers)
    sh = shapes(ents)
    kinds = {t for t, _, _ in sh}
    assert {"LINE", "TEXT"} <= kinds
    texts = [d_[1][0] for t, d_, _ in sh if t == "TEXT"]
    for s in ("S1", "S2", "KM1", "11", "12", "A1", "A2"):
        assert s in texts, s
    assert any("\\U+03A9" in s for s in texts), "Ω con la sequenza Unicode di AutoCAD"
    # i fili sono nel livello FILI; il filo L1 – S1 è verticale in x = 60
    wires = [d_ for t, d_, _ in sh if t == "LINE" and d_[8][0] == "FILI"]
    assert len(wires) == 6
    # y verso l'alto: il titolo (y = 30 mm dall'alto) sta in alto nel foglio A4 orizzontale
    title = next(d_ for t, d_, _ in sh if t == "TEXT" and "Teleavviamento" in d_[1][0]
                 and d_[8][0] == "TESTI")
    assert abs(float(title[20][0]) - (210 - 30)) < 0.01
    # più fogli: un file per foglio
    pr2 = circuit(sheets=2)
    with tempfile.TemporaryDirectory() as d:
        files = export.export_dxf(pr2.sheets, os.path.join(d, "schema.dxf"))
        assert [os.path.basename(f) for f in files] == ["schema_1.dxf", "schema_2.dxf"]
        for f in files:
            parse(f)


def test_svg():
    """SVG in scala 1:1 (A4 orizzontale = 297 × 210 mm), leggibile."""
    from PySide6.QtSvg import QSvgRenderer
    pr = circuit()
    with tempfile.TemporaryDirectory() as d:
        files = export.export_svg(pr.sheets, os.path.join(d, "schema.svg"))
        root = ET.parse(files[0]).getroot()
        assert root.get("width", "").startswith("297") and root.get("height", "").startswith("210")
        r = QSvgRenderer(files[0])
        assert r.isValid()


def test_kicad():
    """Schema KiCad: parentesi bilanciate, un simbolo per componente, fili; con KiCad
    installato, i collegamenti riletti da kicad-cli sono quelli dello schema."""
    pr = circuit()
    sh = pr.sheets[0]
    with tempfile.TemporaryDirectory() as d:
        files = export.export_kicad(pr.sheets, os.path.join(d, "schema.kicad_sch"))
        txt = open(files[0], encoding="utf-8").read()
        depth = 0
        in_str = esc = False
        for ch in txt:
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                assert depth >= 0
        assert depth == 0 and not in_str
        assert txt.count("(symbol (lib_id") == len(sh.components())
        assert txt.count("(wire ") == 6
        assert '(title "Teleavviamento")' in txt and '(label "L1"' in txt
        cli = kicad_cli()
        if cli is None:
            print("    (KiCad non installato: verifica con kicad-cli saltata)")
            return
        net = os.path.join(d, "net.xml")
        r = subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml", "-o", net,
                            files[0]], capture_output=True, timeout=120)
        assert r.returncode == 0 and os.path.exists(net), r.stderr
        kn = set()
        names = {}
        for n in ET.parse(net).getroot().iter("net"):
            nodes = frozenset((x.get("ref"), x.get("pin")) for x in n.iter("node")
                              if not x.get("ref", "").startswith("#"))
            if len(nodes) > 1:
                kn.add(nodes)
            names[n.get("name")] = nodes
        assert kn == our_nets(sh), (kn, our_nets(sh))
        # le linee di alimentazione danno il nome alla rete
        assert names["/L1"] == {("S1", "11")} and names["/N"] == {("KM1", "A2")}


if __name__ == "__main__":
    i18n.set_language("it")
    saved_level = settings().level
    try:
        for name, fn in list(globals().items()):
            if name.startswith("test_"):
                fn()
                print("ok ", name)
    finally:
        settings().level = saved_level
        levels.set_level(levels.SUPERIORE)
    print("OK")
