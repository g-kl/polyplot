"""Bundled fonts (Latin Modern Sans, CMU Serif) and their registration with matplotlib."""
from pathlib import Path

from matplotlib import font_manager as fm

FONTS_DIR = Path(__file__).parent / "fonts"
SANS = "Latin Modern Sans"
SERIF = "CMU Serif"
_FILES = ("lmsans10-regular.otf", "lmsans10-bold.otf", "cmunrm.otf", "cmunti.otf")
_registered = False


def add_font(*paths) -> str:
    """Register font files (.otf/.ttf) with matplotlib and return the first one's family name.

    Relative paths resolve against the calling file's directory. Pass the regular face and
    any bold or italic faces of the same family together, then use the name as a theme font:
    ``pp.set_theme(font=pp.add_font("fonts/Inter-Regular.otf", "fonts/Inter-Bold.otf"))``.
    """
    from .panel import user_dir

    if not paths:
        raise TypeError("add_font needs at least one font file")
    names = []
    for path in paths:
        path = Path(path).expanduser()
        if not path.is_absolute():
            path = user_dir() / path
        if not path.is_file():
            raise FileNotFoundError(path)
        fm.fontManager.addfont(str(path))
        names.append(fm.FontProperties(fname=str(path)).get_name())
    return names[0]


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
