"""Checks on rendered svgs: forbidden colours, page width, dead space, unconverted text, palettes."""
import base64
import io
import re
from pathlib import Path

import numpy as np

from . import compose, palettes
from .panel import Finding

_HEX = re.compile(r"#([0-9a-fA-F]{6})\b")
_PNG = re.compile(r"data:image/png;base64,([A-Za-z0-9+/=\s]+)")
_TAB_NAMES = {}
_RASTER_SKIP = {"#7f7f7f", "#c7c7c7"}


def _tab_name(h):
    if not _TAB_NAMES:
        from matplotlib.colors import TABLEAU_COLORS
        _TAB_NAMES.update({v.lower(): k for k, v in TABLEAU_COLORS.items()})
    return _TAB_NAMES.get(h, "tab20")


def tab_colours(svg_text: str, min_pixels: int = 25, min_frac: float = 0.002) -> list:
    """tab10/tab20 colours used in vector fills/strokes, or as embedded-png pixels.

    A raster colour counts when at least ``min_pixels`` and ``min_frac`` of the opaque pixels
    are exactly that colour (so a smooth colormap passing through one is not flagged); the
    two tab greys are not checked in rasters.
    """
    found = {"#" + m.lower() for m in _HEX.findall(svg_text)} & palettes.FORBIDDEN
    from PIL import Image
    for b64 in _PNG.findall(svg_text):
        try:
            im = Image.open(io.BytesIO(base64.b64decode(re.sub(r"\s", "", b64)))).convert("RGBA")
        except Exception:
            continue
        a = np.asarray(im).reshape(-1, 4)
        a = a[a[:, 3] == 255][:, :3]
        if not len(a):
            continue
        uniq, counts = np.unique(a, axis=0, return_counts=True)
        need = max(min_pixels, min_frac * len(a))
        for c, n in zip(uniq, counts):
            h = "#%02x%02x%02x" % tuple(int(v) for v in c)
            if n >= need and h in palettes.FORBIDDEN and h not in _RASTER_SKIP:
                found.add(h)
    return sorted(found)


def colour_findings(path, where) -> list:
    bad = tab_colours(Path(path).read_text(errors="ignore"))
    if not bad:
        return []
    shown = ", ".join(f"{h} ({_tab_name(h)})" for h in bad)
    return [Finding("error", where, f"tab10/tab20 colours: {shown}")]


def width_findings(w_in, page_w, where="figure") -> list:
    if w_in > page_w + 1e-6:
        return [Finding("error", where, f"{w_in:.3f} in wide; page is {page_w:g} in")]
    return []


def text_element_findings(path, where) -> list:
    n = Path(path).read_text(errors="ignore").count("<text")
    if n:
        return [Finding("warn", where, f"{n} <text> elements; fonts depend on the viewer "
                                       f"(save with svg.fonttype='path')")]
    return []


def raster(svg_path, dpi=100) -> np.ndarray:
    """The svg rendered on white as an (h, w, 3) uint8 array."""
    import cairosvg
    from PIL import Image
    w_in, _ = compose.native_size(compose.parse(svg_path))
    png = cairosvg.svg2png(url=str(svg_path), output_width=int(round(w_in * dpi)),
                           background_color="white")
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))


def ink_margins(img, x, y, w, h, dpi, thresh=245):
    """Empty (left, top, right, bottom) inches inside a cell of a rendered page; None if blank."""
    x0, y0 = int(round(x * dpi)), int(round(y * dpi))
    x1, y1 = int(round((x + w) * dpi)), int(round((y + h) * dpi))
    crop = img[y0:y1, x0:x1]
    if crop.size == 0:
        return None
    ink = (crop < thresh).any(axis=2)
    rows, cols = np.flatnonzero(ink.any(axis=1)), np.flatnonzero(ink.any(axis=0))
    if not len(rows):
        return None
    return (cols[0] / dpi, rows[0] / dpi, (crop.shape[1] - 1 - cols[-1]) / dpi,
            (crop.shape[0] - 1 - rows[-1]) / dpi)


def dead_space_findings(img, cells, dpi, limit) -> tuple:
    """Findings for cells whose empty margins exceed ``limit`` inches, and the margins per cell."""
    out, margins = [], {}
    sides = ("left", "top", "right", "bottom")
    for c in cells:
        m = ink_margins(img, c.x, c.y, c.w, c.h, dpi)
        margins[c.name] = m
        lim = limit if c.dead_space is None else c.dead_space
        if lim is False:
            continue
        if m is None:
            out.append(Finding("warn", c.name, "cell is blank"))
            continue
        wide = [f"{s} {v:.2f}" for s, v in zip(sides, m) if v > lim]
        if wide:
            out.append(Finding("warn", c.name, "empty margin (in): " + ", ".join(wide)))
    return out, margins


def palette_findings() -> list:
    return [Finding("warn", "palettes", f"roles {a!r} and {b!r} share {j:.0%} of their colours")
            for a, b, j in palettes.reuse_report()]


def report(findings, header=None) -> str:
    lines = [header] if header else []
    order = {"error": 0, "warn": 1, "note": 2}
    width = max((len(f.where) for f in findings), default=0)
    for f in sorted(findings, key=lambda f: order.get(f.level, 3)):
        lines.append(f"  {f.level:<5}  {f.where:<{width}}  {f.message}")
    return "\n".join(lines)


def check_svg(path, page_w=6.5) -> list:
    """Standalone checks for any svg: width, tab colours, text not converted to paths."""
    path = Path(path)
    w, _ = compose.native_size(compose.parse(path))
    return (width_findings(w, page_w, path.name) + colour_findings(path, path.name)
            + text_element_findings(path, path.name))
