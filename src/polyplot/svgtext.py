"""Text drawn as SVG paths in the theme font, panel letters, and fieldset-style box borders."""
from functools import lru_cache

import matplotlib as mpl
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path
from matplotlib.textpath import TextPath

from .fonts import register_fonts
from .theme import math_rc, resolve

_CMDS = {Path.MOVETO: "M", Path.LINETO: "L", Path.CURVE3: "Q", Path.CURVE4: "C"}
_NPTS = {Path.MOVETO: 1, Path.LINETO: 1, Path.CURVE3: 2, Path.CURVE4: 3}
ITALIC_SHEAR = 0.2126


@lru_cache(maxsize=4096)
def _glyphs(s, size, weight, italic, family, mathtext):
    register_fonts()
    with mpl.rc_context(math_rc(family, mathtext)):
        tp = TextPath((0, 0), s, prop=FontProperties(family=family, weight=weight, size=size))
    v = tp.vertices.copy()
    if italic:
        v[:, 0] += ITALIC_SHEAR * v[:, 1]
    codes = tp.codes
    drawn = v[(codes != Path.CLOSEPOLY) & (codes != Path.STOP)] if codes is not None else v
    return v, codes, drawn


def bounds(s, size, *, weight="normal", italic=False, family=None, theme=None):
    """(xmin, xmax, ymin, ymax) of the visible glyphs in pt, baseline at y=0, y up."""
    t = resolve(theme)
    if not s:
        return (0.0, 0.0, 0.0, 0.0)
    _, _, d = _glyphs(s, float(size), weight, italic, family or t.font, t.mathtext)
    if len(d) == 0:
        return (0.0, 0.0, 0.0, 0.0)
    return (float(d[:, 0].min()), float(d[:, 0].max()),
            float(d[:, 1].min()), float(d[:, 1].max()))


def text_path(s, x, y, size, *, color=None, weight="normal", italic=False,
              anchor="start", valign="baseline", family=None, theme=None):
    """A ``<path>`` element string drawing ``s`` at (x, y) in pt, svg coordinates (y down).

    ``anchor`` in {start, middle, end} aligns the visible glyph bounds horizontally.
    ``valign`` in {baseline, center, top, bottom} sets what y refers to.
    ``family`` overrides the theme font.
    """
    t = resolve(theme)
    if not s:
        return ""
    v, codes, drawn = _glyphs(s, float(size), weight, italic, family or t.font, t.mathtext)
    if len(drawn) == 0:
        return ""
    xmin, xmax = drawn[:, 0].min(), drawn[:, 0].max()
    ymin, ymax = drawn[:, 1].min(), drawn[:, 1].max()
    if valign == "center":
        y += (ymin + ymax) / 2
    elif valign == "top":
        y += ymax
    elif valign == "bottom":
        y += ymin
    elif valign != "baseline":
        raise ValueError(f"unknown valign {valign!r}")
    dx = x + {"start": -xmin, "middle": -(xmin + xmax) / 2, "end": -xmax}[anchor]
    d, i = [], 0
    while i < len(codes):
        code = codes[i]
        if code == Path.CLOSEPOLY:
            d.append("Z")
            i += 1
        elif code == Path.STOP:
            i += 1
        else:
            n = _NPTS[code]
            d.append(_CMDS[code] + " ".join(
                f"{v[i + k, 0] + dx:.2f} {y - v[i + k, 1]:.2f}" for k in range(n)))
            i += n
    fill = color or t.ink
    return f'<path d="{"".join(d)}" fill="{fill}" fill-rule="evenodd"/>'


def letter_text(ch, theme=None) -> str:
    """A panel letter as printed, after the theme's ``letter_format`` (e.g. "(a)")."""
    return resolve(theme).letter_format.format(ch)


def letter_baseline(theme=None) -> float:
    """Distance in pt from the top of the tallest letter to the baseline, in the theme's
    letter font, size, weight, case and format."""
    t = resolve(theme)
    return bounds(letter_text(t.letters(), t), t.letter_size, weight=t.letter_weight,
                  family=t.letter_font, theme=t)[3]


def letter_path(ch, x, y, *, theme=None):
    """A panel letter whose top line sits at (x, y) in pt (svg coordinates).

    Every letter shares the baseline ``y + letter_baseline()``, so short letters (a, c, e)
    line up with tall ones (b, d, f).
    """
    t = resolve(theme)
    return text_path(letter_text(ch, t), x, y + letter_baseline(t), t.letter_size,
                     color=t.letter_color, weight=t.letter_weight, family=t.letter_font, theme=t)


def box_border_d(x0, y0, x1, y1, title_w, *, r=4.0, gap=10.0):
    """Path data for a rounded rectangle (pt) whose top edge has a centered gap for a title."""
    if title_w <= 0:
        return (f"M {x0 + r:.2f} {y0:.2f} L {x1 - r:.2f} {y0:.2f} "
                f"Q {x1:.2f} {y0:.2f} {x1:.2f} {y0 + r:.2f} L {x1:.2f} {y1 - r:.2f} "
                f"Q {x1:.2f} {y1:.2f} {x1 - r:.2f} {y1:.2f} L {x0 + r:.2f} {y1:.2f} "
                f"Q {x0:.2f} {y1:.2f} {x0:.2f} {y1 - r:.2f} L {x0:.2f} {y0 + r:.2f} "
                f"Q {x0:.2f} {y0:.2f} {x0 + r:.2f} {y0:.2f} Z")
    cx = (x0 + x1) / 2.0
    g = title_w + gap
    gx0, gx1 = cx - g / 2.0, cx + g / 2.0
    return (f"M {gx0:.2f} {y0:.2f} L {x0 + r:.2f} {y0:.2f} "
            f"Q {x0:.2f} {y0:.2f} {x0:.2f} {y0 + r:.2f} L {x0:.2f} {y1 - r:.2f} "
            f"Q {x0:.2f} {y1:.2f} {x0 + r:.2f} {y1:.2f} L {x1 - r:.2f} {y1:.2f} "
            f"Q {x1:.2f} {y1:.2f} {x1:.2f} {y1 - r:.2f} L {x1:.2f} {y0 + r:.2f} "
            f"Q {x1:.2f} {y0:.2f} {x1 - r:.2f} {y0:.2f} L {gx1:.2f} {y0:.2f}")


def text_width(s, size, **kw) -> float:
    b = bounds(s, size, **kw)
    return b[1] - b[0]
