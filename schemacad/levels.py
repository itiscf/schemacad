"""Livelli di utilizzo (SPEC §5, §6): stesso programma per scuole diverse.

Il livello attivo decide simboli, menu e strumenti disponibili. Il progetto salva il
livello per cui è stato fatto.
"""
from . import i18n
from .render import RenderFlags

ELEMENTARE = "elementare"
MEDIA = "media"
SUPERIORE = "superiore"

# livelli offerti nel menu e all'avvio, nell'ordine
AVAILABLE = (ELEMENTARE, MEDIA, SUPERIORE)
DEFAULT = SUPERIORE

_LEVEL = DEFAULT


def level():
    return _LEVEL


def is_kids(lv=None):
    return (lv or _LEVEL) == ELEMENTARE


def is_media(lv=None):
    return (lv or _LEVEL) == MEDIA


def has_cloud(lv=None):
    """Nuvoletta, esplosione e suoni (elementare e media)."""
    return (lv or _LEVEL) in (ELEMENTARE, MEDIA)


def valid(lv):
    return lv if lv in AVAILABLE else DEFAULT


def set_level(lv):
    global _LEVEL
    _LEVEL = valid(lv)
    RenderFlags.kids = _LEVEL == ELEMENTARE
    # i testi con variante "@k" (elementare) o "@m" (media) sostituiscono quelli normali
    i18n.set_variant({ELEMENTARE: "k", MEDIA: "m"}.get(_LEVEL, ""))


def name(lv=None):
    return i18n.tr("level_" + (lv or _LEVEL))


def categories(lv=None):
    from .symbols import CATEGORIES, KIDS_CATEGORIES, MEDIA_CATEGORIES
    lv = lv or _LEVEL
    return {ELEMENTARE: KIDS_CATEGORIES, MEDIA: MEDIA_CATEGORIES}.get(lv, CATEGORIES)
