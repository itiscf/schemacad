"""Avvio dell'applicazione."""
import os
import sys

from PySide6.QtWidgets import QApplication

from . import i18n, levels
from .settings import APP_NAME, settings


def _file_level(path):
    """Livello salvato nel progetto, o None se il file non si legge."""
    import json
    from .scene import Project
    try:
        with open(path, "r", encoding="utf-8") as f:
            return Project.file_level(json.load(f))
    except (OSError, ValueError, AttributeError):
        return None


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SchemaCAD.SchemaCAD.1")
        except (AttributeError, OSError):
            pass
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("SchemaCAD")
    app.setStyle("Fusion")
    lang = settings().language or i18n.system_language()
    i18n.set_language(lang)

    from .mainwindow import MainWindow
    from .icons import app_icon
    app.setWindowIcon(app_icon())
    files = [a for a in argv[1:] if not a.startswith("-") and os.path.isfile(a)]
    # splash con i crediti (SPEC §3.1), poi la scelta del livello
    from .splash import show_splash
    show_splash(app)
    # livello: quello del progetto aperto con doppio clic, altrimenti lo si chiede (SPEC §5.1)
    lv = _file_level(files[0]) if files else None
    if lv is None:
        from .dialogs import LevelDialog
        dlg = LevelDialog(levels.AVAILABLE, levels.valid(settings().level), language=lang)
        if not dlg.exec() or not dlg.chosen:
            return 0
        lv = dlg.chosen
        # da qui in poi tutto è nella lingua scelta nella finestra
        i18n.set_language(dlg.language)
        settings().language = dlg.language
    levels.set_level(lv)
    settings().level = lv
    w = MainWindow()
    if files:
        w.open_path(os.path.abspath(files[0]))
    w.showMaximized()
    code = app.exec()
    # saluto alla chiusura, nella lingua in uso (SPEC §3.1)
    from .splash import show_goodbye
    show_goodbye(app)
    return code
