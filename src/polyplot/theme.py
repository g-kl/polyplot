"""The house style: one frozen Theme holding every size, color and layout constant."""
from contextlib import contextmanager
from dataclasses import dataclass, replace

import matplotlib as mpl
from cycler import cycler

from .fonts import SANS, register_fonts
from .palettes import INK, MUTED

LETTERS = "abcdefghijklmnopqrstuvwxyz"
LETTER_CASES = ("lower", "upper")


def math_rc(font: str, mathtext: str) -> dict:
    """rcParams for mathtext. ``"custom"`` sets math in ``font`` itself."""
    rc = {"mathtext.fontset": mathtext}
    if mathtext == "custom":
        rc.update({"mathtext.rm": font, "mathtext.sf": font, "mathtext.tt": font,
                   "mathtext.it": f"{font}:italic", "mathtext.bf": f"{font}:bold"})
    return rc


@dataclass(frozen=True)
class Theme:
    font: str = SANS
    mathtext: str = "cm"
    fs_text: float = 7.0
    fs_label: float = 7.0
    fs_tick: float = 6.5
    fs_key: float = 6.5
    axes_lw: float = 0.6
    tick_len: float = 2.0
    tick_pad: float = 2.0
    label_pad: float = 2.0
    line_lw: float = 1.0
    marker_size: float = 3.0
    ink: str = INK
    muted: str = MUTED
    cycle: tuple = (INK, MUTED, "#555555", "#b0b0b0")

    # default axes margins inside a panel, inches: left, bottom, right, top
    margins: tuple = (0.40, 0.30, 0.06, 0.12)

    page_w: float = 6.5
    page_pad: float = 0.05
    row_gap: float = 0.0
    col_gap: float = 0.0

    letter_size: float = 16.0
    letter_case: str = "lower"               # "lower" (a, b, c) or "upper" (A, B, C)
    letter_format: str = "{}"                # how a letter is printed: "({})" gives (a), "{}." gives a.
    letter_font: str | None = None           # None: the theme font
    letter_weight: str = "bold"
    letter_inset: tuple = (0.03, 0.03)       # inches right / down from a cell's top-left corner
    letter_offset: tuple = (0.0, 0.0)        # global nudge, inches, +x right, +y up
    letter_color: str = INK

    box_title_size: float = 7.5
    box_color: str = INK
    box_title_color: str = INK
    box_lw: float = 0.7
    box_inset: float = 0.025                 # border inset from the box's cell, inches
    box_pad: tuple = (0.045, 0.04, 0.045, 0.10)  # border to content: left, bottom, right, top
    box_corner_pt: float = 4.0
    box_title_gap_pt: float = 10.0
    box_letter_gutter: float = 0.24          # room left of a lettered box's border

    key_marker: float = 2.4                  # points
    key_gap: float = 0.032                   # swatch edge to label, inches
    key_colgap: float = 0.07
    key_pad: float = 0.045
    key_round: float = 0.03
    key_frame: str = "#c6cacf"

    raster_dpi: int = 300
    png_dpi: int = 300
    font_floor: float = 6.0
    dead_space: float = 0.12

    def __post_init__(self):
        if self.letter_case not in LETTER_CASES:
            raise ValueError(f"letter_case must be one of {LETTER_CASES}, not {self.letter_case!r}")
        if "{}" not in self.letter_format:
            raise ValueError(f"letter_format needs a {{}} for the letter, got {self.letter_format!r}")

    def letters(self) -> str:
        """The automatic letter sequence, in the theme's case."""
        return LETTERS.upper() if self.letter_case == "upper" else LETTERS

    def rc(self) -> dict:
        register_fonts()
        return {
            "font.family": self.font,
            "font.size": self.fs_text,
            **math_rc(self.font, self.mathtext),
            "axes.unicode_minus": False,
            "svg.fonttype": "path",
            "svg.hashsalt": "polyplot",
            "pdf.fonttype": 42,
            "savefig.dpi": self.raster_dpi,
            "savefig.transparent": True,
            "savefig.bbox": "standard",
            "text.color": self.ink,
            "axes.edgecolor": self.ink,
            "axes.labelcolor": self.ink,
            "axes.linewidth": self.axes_lw,
            "axes.labelsize": self.fs_label,
            "axes.titlesize": self.fs_label,
            "axes.labelpad": self.label_pad,
            "axes.titlepad": 3.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.prop_cycle": cycler(color=list(self.cycle)),
            "xtick.color": self.ink,
            "ytick.color": self.ink,
            "xtick.labelsize": self.fs_tick,
            "ytick.labelsize": self.fs_tick,
            "xtick.major.width": self.axes_lw,
            "ytick.major.width": self.axes_lw,
            "xtick.minor.width": self.axes_lw * 0.8,
            "ytick.minor.width": self.axes_lw * 0.8,
            "xtick.major.size": self.tick_len,
            "ytick.major.size": self.tick_len,
            "xtick.minor.size": self.tick_len * 0.6,
            "ytick.minor.size": self.tick_len * 0.6,
            "xtick.major.pad": self.tick_pad,
            "ytick.major.pad": self.tick_pad,
            "legend.fontsize": self.fs_key,
            "legend.frameon": False,
            "legend.handlelength": 1.2,
            "legend.handletextpad": 0.4,
            "legend.borderaxespad": 0.2,
            "legend.labelspacing": 0.3,
            "legend.columnspacing": 1.0,
            "lines.linewidth": self.line_lw,
            "lines.markersize": self.marker_size,
            "lines.solid_capstyle": "round",
            "patch.linewidth": 0.5,
            "scatter.edgecolors": "none",
        }

    def replace(self, **kw) -> "Theme":
        return replace(self, **kw)


PRESETS = {
    "compact": Theme(),
    "standard": Theme(fs_text=10.0, fs_label=10.0, fs_tick=9.0, fs_key=9.0,
                      box_title_size=9.0, axes_lw=0.7, margins=(0.52, 0.40, 0.08, 0.14)),
}

_current = [PRESETS["compact"]]


def resolve(theme=None) -> Theme:
    if theme is None:
        return _current[0]
    if isinstance(theme, str):
        return PRESETS[theme]
    return theme


def get_theme() -> Theme:
    return _current[0]


def set_theme(theme=None, **kw) -> Theme:
    """Set the default theme from a preset name or Theme, with field overrides."""
    _current[0] = resolve(theme).replace(**kw)
    return _current[0]


def use_style(theme=None, **kw) -> Theme:
    """Apply the theme to matplotlib's global rcParams, for standalone plotting."""
    t = resolve(theme).replace(**kw)
    mpl.rcParams.update(t.rc())
    return t


@contextmanager
def style(theme=None, **kw):
    """Apply the theme inside a ``with`` block."""
    t = resolve(theme).replace(**kw)
    with mpl.rc_context(t.rc()):
        yield t
