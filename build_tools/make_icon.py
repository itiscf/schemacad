"""Genera build_tools/app.ico dall'icona disegnata dal programma."""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication([])
from schemacad.icons import app_icon_pixmap  # noqa: E402

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.ico")
ok = app_icon_pixmap(256).save(out, "ICO")
print("icona:", out, ok)
