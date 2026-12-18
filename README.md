# SchemaCAD e Simulazione

Editor di schemi elettrici (comando, potenza, automazione) per Windows, con simboli IEC 60617.
Fase 1 (progettazione), fase 2 (simulazione logica), fase 3 (livelli di utilizzo:
Scuola elementare e Scuola superiore) e fase 4 (Scuola media, con calcolo di volt e ohm)
secondo `SPEC.md`. All'avvio il programma chiede il livello.

## Avvio da sorgente
```
.venv\Scripts\python run.py [file.scs]
```

## Test
```
.venv\Scripts\python tests\test_fase1.py
.venv\Scripts\python tests\test_fase2.py
.venv\Scripts\python tests\test_fase3.py
.venv\Scripts\python tests\test_fase4.py
.venv\Scripts\python tests\test_export.py
```

## Creazione degli eseguibili
```
powershell -ExecutionPolicy Bypass -File build.ps1
```
Risultati in `dist\`:
- `SchemaCAD_portable.exe` — versione portable, un solo file, nessuna installazione;
- `SchemaCAD\` — cartella del programma usata dall'installer;
- `SchemaCAD_Setup_1.6.0.exe` — installer, creato solo se è installato Inno Setup 6.

## Struttura
| File | Contenuto |
|------|-----------|
| `schemacad/symbols.py` | libreria simboli e categorie |
| `schemacad/symbols_kids.py` | simboli cartoon del livello Scuola elementare |
| `schemacad/symbols_media.py` | simboli del livello Scuola media |
| `schemacad/dcsim.py` | simulazione con volt e ohm del livello Scuola media |
| `schemacad/export.py` | esportazione in DXF, SVG e schema KiCad |
| `schemacad/tips.py` | testi dei suggerimenti (tooltip) |
| `schemacad/sounds.py` | suoni del livello elementare (esplosione, cicalino), generati dal programma |
| `schemacad/levels.py` | livelli di utilizzo (elementare, media, superiore) |
| `schemacad/items.py` | componenti, fili, nodi, testi, forme |
| `schemacad/scene.py` | foglio, cornice e cartiglio, progetto multi-foglio |
| `schemacad/editor.py` | strumenti, griglia, snap a oggetto, fili elastici |
| `schemacad/mainwindow.py` | menu, barra a categorie, schede, file, annulla/ripeti |
| `schemacad/printing.py` | stampa ed esportazione PDF 1:1 |
| `schemacad/simulator.py` | simulazione logica e controlli prima dell'avvio |
| `schemacad/i18n.py` | testi italiano/inglese |

## Licenza

SchemaCAD e Simulazione è software libero con licenza **MIT** (file [LICENSE](LICENSE)),
Copyright (c) 2026 Claudio Ferrero.

Gli eseguibili contengono anche Qt 6 e PySide6 (LGPL v3), FFmpeg (LGPL v2.1 o successiva) e
Python (licenza PSF): elenco e testi delle licenze in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt)
e nella cartella [licenses](licenses). La build esclude Qt Virtual Keyboard (solo GPL v3), che il
programma non usa.
