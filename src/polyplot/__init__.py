"""polyplot: multipanel publication figures from matplotlib panels drawn at exact size."""
from . import mpl, palettes, svgtext
from ._version import __version__
from .checks import check_svg
from .figure import CheckError, Figure
from .fonts import SANS, SERIF, add_font, register_fonts
from .layout import LayoutError, box, col, gap, grid, group, row
from .palettes import BACKDROP, GREY, INK, MUTED, check_cvd, cvd_report, palette
from .panel import Canvas, SvgCanvas, allow_small, panel, svg_file, svg_panel
from .theme import PRESETS, Theme, get_theme, set_theme, style, use_style

__all__ = [
    "Figure", "CheckError", "LayoutError",
    "panel", "svg_panel", "svg_file", "allow_small", "Canvas", "SvgCanvas",
    "row", "col", "grid", "box", "group", "gap",
    "Theme", "PRESETS", "get_theme", "set_theme", "use_style", "style",
    "palette", "check_cvd", "cvd_report", "INK", "MUTED", "GREY", "BACKDROP",
    "check_svg", "add_font", "register_fonts", "SANS", "SERIF",
    "mpl", "palettes", "svgtext", "__version__",
]
