"""Impostazioni persistenti dell'applicazione."""
from PySide6.QtCore import QSettings

APP_NAME = "SchemaCAD e Simulazione"
APP_VERSION = "1.4.0"
APP_AUTHOR = "Claudio Ferrero"
FILE_EXT = ".scs"


class AppSettings:
    def __init__(self):
        self.qs = QSettings("SchemaCAD", "SchemaCAD")

    def _get(self, key, default, typ):
        v = self.qs.value(key, default)
        try:
            if typ is bool:
                if isinstance(v, str):
                    return v.lower() in ("1", "true", "yes")
                return bool(v)
            return typ(v)
        except (TypeError, ValueError):
            return default

    # griglia
    @property
    def grid(self):
        g = self._get("grid/step", 5.0, float)
        return g if g in (2.5, 5.0) else 5.0

    @grid.setter
    def grid(self, v):
        self.qs.setValue("grid/step", float(v))

    @property
    def show_grid(self):
        return self._get("grid/show", True, bool)

    @show_grid.setter
    def show_grid(self, v):
        self.qs.setValue("grid/show", bool(v))

    @property
    def snap(self):
        return self._get("grid/snap", True, bool)

    @snap.setter
    def snap(self, v):
        self.qs.setValue("grid/snap", bool(v))

    # lingua
    @property
    def language(self):
        return self.qs.value("ui/language", "")

    @language.setter
    def language(self, v):
        self.qs.setValue("ui/language", v)

    # livello di utilizzo usato l'ultima volta
    @property
    def level(self):
        return self.qs.value("ui/level", "")

    @level.setter
    def level(self, v):
        self.qs.setValue("ui/level", v)

    # suoni del livello elementare
    @property
    def sound(self):
        return self._get("ui/sound", True, bool)

    @sound.setter
    def sound(self, v):
        self.qs.setValue("ui/sound", bool(v))

    # file recenti
    @property
    def recent(self):
        v = self.qs.value("files/recent", [])
        if isinstance(v, str):
            v = [v]
        return list(v or [])

    def add_recent(self, path):
        r = [p for p in self.recent if p != path]
        r.insert(0, path)
        self.qs.setValue("files/recent", r[:8])

    def remove_recent(self, path):
        self.qs.setValue("files/recent", [p for p in self.recent if p != path])


SETTINGS = None


def settings():
    global SETTINGS
    if SETTINGS is None:
        SETTINGS = AppSettings()
    return SETTINGS
