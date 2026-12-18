# -*- mode: python ; coding: utf-8 -*-
# Build di SchemaCAD e Simulazione (usato da build.ps1):
#   - dist\SchemaCAD\          cartella per l'installer
#   - dist\SchemaCAD_portable.exe  versione portable (un solo file)
# Esclude le parti di Qt che il programma non usa: in particolare Qt Virtual Keyboard, che ha
# solo licenza GPL-3.0 (le altre librerie Qt incluse sono LGPL-3.0, vedi THIRD_PARTY_NOTICES.txt).
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
ICON = os.path.join(ROOT, "build_tools", "app.ico")

# file che non devono finire negli eseguibili (confronto sul percorso di destinazione)
UNUSED = ("qt6virtualkeyboard", "qtvirtualkeyboardplugin", "qt6qml", "qt6quick", "qt6opengl.dll",
          "qtqml", "qtquick", "/qml/", "\\qml\\",
          # connessioni sicure di Qt (OpenSSL 3): il programma non usa la rete
          "plugins/tls/", "libssl-3", "libcrypto-3")


def keep(entry):
    dest = entry[0].lower().replace("\\", "/")
    return not any(u.replace("\\", "/") in dest for u in UNUSED)


# licenze: incluse in entrambi gli eseguibili
LICENSE_DATAS = [(os.path.join(ROOT, "LICENSE"), "."),
                 (os.path.join(ROOT, "THIRD_PARTY_NOTICES.txt"), "."),
                 (os.path.join(ROOT, "licenses"), "licenses")]

a = Analysis(
    [os.path.join(ROOT, "run.py")],
    pathex=[ROOT],
    datas=LICENSE_DATAS,
    excludes=["numpy", "tkinter", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtOpenGL",
              "PySide6.QtVirtualKeyboard"],
    noarchive=False,
)
a.binaries = [b for b in a.binaries if keep(b)]
a.datas = [d for d in a.datas if keep(d)]
pyz = PYZ(a.pure)

# cartella per l'installer
exe_dir = EXE(pyz, a.scripts, [], exclude_binaries=True, name="SchemaCAD", console=False,
              upx=False, icon=ICON)
COLLECT(exe_dir, a.binaries, a.datas, upx=False, name="SchemaCAD")

# versione portable: un unico .exe
EXE(pyz, a.scripts, a.binaries, a.datas, [], name="SchemaCAD_portable", console=False,
    upx=False, runtime_tmpdir=None, icon=ICON)
