"""Bundled fonts (Latin Modern Sans, CMU Serif) and their registration with matplotlib."""
from pathlib import Path

from matplotlib import font_manager as fm

FONTS_DIR = Path(__file__).parent / "fonts"
SANS = "Latin Modern Sans"
SERIF = "CMU Serif"
_FILES = ("lmsans10-regular.otf", "lmsans10-bold.otf", "cmunrm.otf", "cmunti.otf")
_registered = False


def register_fonts():
    """Add the bundled faces to matplotlib's font manager (idempotent)."""
    global _registered
    if _registered:
        return
    have = {Path(e.fname).name for e in fm.fontManager.ttflist}
    for name in _FILES:
        path = FONTS_DIR / name
        if name not in have and path.exists():
            fm.fontManager.addfont(str(path))
    _registered = True
