"""Lettore DXF minimo per i test: controlla la struttura del file e raccoglie le entità.

Non è un lettore completo: basta per verificare i file DXF R12 scritti da schemacad.export.
"""


def read_pairs(path):
    with open(path, encoding="cp1252") as f:
        lines = f.read().splitlines()
    assert len(lines) % 2 == 0, "numero di righe dispari: coppie codice/valore incomplete"
    pairs = []
    for i in range(0, len(lines), 2):
        code = int(lines[i].strip())          # ogni codice di gruppo è un intero
        pairs.append((code, lines[i + 1]))
    return pairs


def parse(path):
    """Restituisce (header, layers, entità). Ogni entità: (tipo, {codice: [valori]})."""
    pairs = read_pairs(path)
    assert pairs[-1] == (0, "EOF"), "manca EOF"
    header, layers, ents = {}, {}, []
    i, n = 0, len(pairs)
    section = None
    depth = 0
    while i < n:
        code, val = pairs[i]
        if code == 0 and val == "SECTION":
            assert section is None, "SECTION annidata"
            section = pairs[i + 1][1]
            depth += 1
            i += 2
            continue
        if code == 0 and val == "ENDSEC":
            section = None
            depth -= 1
            i += 1
            continue
        if code == 0 and val == "EOF":
            break
        if section == "HEADER" and code == 9:
            header[val] = pairs[i + 1][1]
            i += 2
            continue
        if code == 0 and section in ("TABLES", "ENTITIES"):
            data = {}
            j = i + 1
            while j < n and pairs[j][0] != 0:
                data.setdefault(pairs[j][0], []).append(pairs[j][1])
                j += 1
            if section == "TABLES" and val == "LAYER":
                layers[data[2][0]] = int(data.get(62, ["7"])[0])
            elif section == "ENTITIES":
                ents.append((val, data))
            i = j
            continue
        i += 1
    assert depth == 0 and section is None, "sezioni non chiuse"
    return header, layers, ents


def shapes(ents):
    """Raggruppa POLYLINE/VERTEX/SEQEND; restituisce [(tipo, dati, vertici)]."""
    out = []
    cur = None
    for t, d in ents:
        if t == "POLYLINE":
            cur = (t, d, [])
            out.append(cur)
        elif t == "VERTEX":
            assert cur is not None, "VERTEX fuori da una POLYLINE"
            cur[2].append((float(d[10][0]), float(d[20][0]), float(d.get(42, ["0"])[0])))
        elif t == "SEQEND":
            assert cur is not None, "SEQEND senza POLYLINE"
            cur = None
        else:
            out.append((t, d, []))
    assert cur is None, "POLYLINE senza SEQEND"
    return out
