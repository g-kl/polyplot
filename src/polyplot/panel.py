"""Panels: units that draw themselves at an assigned size (inches) into an svg file."""
import base64
import hashlib
import inspect
import io
import json
import re
import sys
import sysconfig
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.text import Text

from . import compose, svgtext
from . import mpl as mplh
from ._version import __version__
from .theme import resolve


@dataclass
class Finding:
    level: str
    where: str
    message: str


@dataclass
class Rendered:
    path: Path
    w: float
    h: float
    findings: list = field(default_factory=list)
    axes: list = field(default_factory=list)
    deps: list = field(default_factory=list)
    cached: bool = False


def user_dir() -> Path:
    """Directory of the nearest calling file outside polyplot, else the working directory."""
    frame = sys._getframe(1)
    while frame is not None:
        g = frame.f_globals
        mod = str(g.get("__name__", ""))
        if mod != "polyplot" and not mod.startswith("polyplot."):
            f = g.get("__file__")
            return Path(f).resolve().parent if f else Path.cwd()
        frame = frame.f_back
    return Path.cwd()


# ---------------------------------------------------------------- inspection

_MATH_SEG = re.compile(r"(?<!\\)\$.*?(?<!\\)\$")
_MATHY = re.compile(r"\blog_?\d|\^|_\{|[Ͱ-Ͽ]|<=|>=|!="
                    r"|\b(?:alpha|beta|gamma|delta|Delta|epsilon|lambda|rho|sigma|theta|tau|omega)\b")


CUTOFF_TOL = 0.01   # inches drawn past a panel edge before it counts as cut off


def _examples(texts, n=3):
    uniq = list(dict.fromkeys(texts))
    shown = ", ".join(repr(s) for s in uniq[:n])
    return shown + (f" +{len(uniq) - n} more" if len(uniq) > n else "")


def _drawn_texts(fig):
    """Visible text, minus labels of ticks outside the view limits: matplotlib keeps those
    but never draws them."""
    undrawn = set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            lo, hi = sorted(axis.get_view_interval())
            eps = 1e-9 * max(hi - lo, 1e-300)
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                loc = tick.get_loc()
                if loc is None or not lo - eps <= loc <= hi + eps:
                    undrawn.update((id(tick.label1), id(tick.label2)))
    return [t for t in fig.findobj(Text)
            if t.get_visible() and t.get_text().strip() and id(t) not in undrawn]


def cutoff_findings(fig, name):
    """An error per edge that drawn content runs past. The panel's cell clips at its edges,
    so whatever is out there is missing from the figure."""
    W, H = fig.get_size_inches()
    bb = fig.get_tightbbox()
    over = {"left": -bb.x0, "bottom": -bb.y0, "right": bb.x1 - W, "top": bb.y1 - H}
    edges = {e: d for e, d in over.items() if d > CUTOFF_TOL}
    if not edges:
        return []
    names = {e: [] for e in edges}
    for t in _drawn_texts(fig):
        x0, y0, x1, y1 = t.get_window_extent().extents / fig.dpi
        for e, d in (("left", -x0), ("bottom", -y0), ("right", x1 - W), ("top", y1 - H)):
            if e in names and d > CUTOFF_TOL:
                names[e].append(t.get_text())
    return [Finding("error", name, f"cut off at the {e} edge by {d:.2f} in: "
                                   f"{_examples(names[e]) if names[e] else 'something other than text'}"
                                   f" (needs more {e} margin)")
            for e, d in edges.items()]


def inspect_figure(fig, name, theme, small=None):
    """Findings (cut off, font floor, titles, bare math) and axes boxes in inches for a
    finished figure."""
    fig.draw_without_rendering()
    W, H = fig.get_size_inches()
    findings, tiny, allowed, mathy = cutoff_findings(fig, name), {}, [], []
    for t in fig.findobj(Text):
        s = t.get_text()
        if not t.get_visible() or not s.strip():
            continue
        size = t.get_fontsize()
        if size < theme.font_floor - 1e-6:
            if small is not None and size >= small[0] - 1e-6:
                allowed.append(s)
            else:
                tiny.setdefault(round(size, 2), []).append(s)
        if _MATHY.search(_MATH_SEG.sub("", s)):
            mathy.append(s)
    for size, texts in sorted(tiny.items()):
        findings.append(Finding("error", name, f"{size:g} pt text under the {theme.font_floor:g} pt "
                                               f"floor: {_examples(texts)}"))
    if allowed:
        findings.append(Finding("note", name, f"small text allowed ({small[1]}): {_examples(allowed)}"))
    for s in dict.fromkeys(mathy):
        findings.append(Finding("warn", name, f"{s!r} looks like math outside $...$"))
    for ax in fig.axes:
        if hasattr(ax, "_colorbar"):
            continue
        for loc in ("left", "center", "right"):
            title = ax.get_title(loc)
            if title.strip():
                findings.append(Finding("warn", name, f"axes title {title!r}"))
    axes = []
    for ax in fig.axes:
        if ax.get_visible():
            p = ax.get_position()
            axes.append([p.x0 * W, p.y0 * H, p.width * W, p.height * H])
    return findings, axes


def allow_small(fig, reason: str, min_size: float = 0.0):
    """Exempt text of at least ``min_size`` pt in ``fig`` from the font floor, with a reason."""
    fig._polyplot_small = (float(min_size), reason)
    return fig


# ---------------------------------------------------------------- panels

class Panel:
    """Base class: something that renders itself at (w, h) inches to an svg path."""
    fixed = False
    cacheable = True

    def __init__(self, name, w=None, h=None, letter=True, letter_offset=None, dead_space=None):
        self.name = name
        self.w, self.h = w, h
        self.letter = letter
        self.letter_offset = letter_offset
        self.dead_space = dead_space

    def at(self, **kw):
        """This panel placed with overrides: w, h, letter, letter_offset, name, dead_space."""
        from .layout import Item
        return Item(self, **kw)

    def sources(self) -> list:
        return []

    def fingerprint(self) -> list:
        """What the cache keys on besides size and theme: digests of the source files."""
        return [[f, _digest(f)] for f in self.sources()]

    def draw(self, w, h, theme, path) -> Rendered:
        raise NotImplementedError

    def render(self, w, h, theme, path, cache=None) -> Rendered:
        if cache is not None and self.cacheable:
            hit = cache.lookup(self, w, h, theme, path)
            if hit is not None:
                return hit
        r = self.draw(w, h, theme, Path(path))
        if cache is not None and self.cacheable:
            cache.store(self, w, h, theme, r)
        return r

    def save(self, path, w=None, h=None, theme=None) -> Rendered:
        """Render on its own to ``path`` (relative to the caller's directory)."""
        w = self.w if w is None else w
        h = self.h if h is None else h
        if w is None or h is None:
            raise ValueError(f"{self.name}: no size; pass w= and h=")
        path = Path(path)
        if not path.is_absolute():
            path = user_dir() / path
        path.parent.mkdir(parents=True, exist_ok=True)
        return self.draw(w, h, resolve(theme), path)

    def __repr__(self):
        return f"{type(self).__name__}({self.name!r}, w={self.w}, h={self.h})"


class Canvas:
    """A matplotlib figure of exactly (w, h) inches with inch-based placement helpers.

    Boxes are (x, y, w, h) in inches from the panel's bottom-left corner.
    """

    def __init__(self, w, h, theme):
        self.w, self.h, self.theme = float(w), float(h), theme
        self.fig = plt.figure(figsize=(self.w, self.h))
        self.small = None
        self.deps = []

    def frac(self, box):
        x, y, bw, bh = box
        return [x / self.w, y / self.h, bw / self.w, bh / self.h]

    def inner(self, margins=None):
        """The box left by ``margins`` (left, bottom, right, top), default the theme's."""
        l, b, r, t = self.theme.margins if margins is None else margins
        return (l, b, self.w - l - r, self.h - b - t)

    def axes(self, box=None, *, margins=None, **kw):
        return self.fig.add_axes(self.frac(box or self.inner(margins)), **kw)

    def axes_grid(self, nrows, ncols, box=None, *, wgap=0.1, hgap=0.1, margins=None, **kw):
        """An (nrows, ncols) array of axes tiling ``box`` with gaps in inches, top row first."""
        x, y, bw, bh = box or self.inner(margins)
        cw = (bw - wgap * (ncols - 1)) / ncols
        rh = (bh - hgap * (nrows - 1)) / nrows
        out = np.empty((nrows, ncols), dtype=object)
        for i in range(nrows):
            for j in range(ncols):
                out[i, j] = self.axes((x + j * (cw + wgap), y + (nrows - 1 - i) * (rh + hgap),
                                       cw, rh), **kw)
        return out

    def key(self, box, items, **kw):
        ax = self.fig.add_axes(self.frac(box))
        mplh.key(ax, items, theme=self.theme, **kw)
        return ax

    def cbar(self, box, mappable, label=None, **kw):
        return mplh.cbar(self.fig.add_axes(self.frac(box)), mappable, label, theme=self.theme, **kw)

    def text(self, x, y, s, **kw):
        kw.setdefault("fontsize", self.theme.fs_key)
        kw.setdefault("color", self.theme.ink)
        return self.fig.text(x / self.w, y / self.h, s, **kw)

    def allow_small(self, reason: str, min_size: float = 0.0):
        self.small = (float(min_size), reason)

    def depends_on(self, *paths):
        self.deps.extend(str(Path(p).resolve()) for p in paths)


class MplPanel(Panel):
    """A function ``fn(c: Canvas)`` drawing into a figure of the assigned size."""

    def __init__(self, fn, w=None, h=None, letter=True, letter_offset=None, name=None,
                 dead_space=None):
        super().__init__(name or fn.__name__, w, h, letter, letter_offset, dead_space)
        self.fn = fn
        self.__doc__ = fn.__doc__
        self.__wrapped__ = fn

    def sources(self):
        return source_files(self.fn)

    def fingerprint(self):
        return fingerprint(self.fn)

    def draw(self, w, h, theme, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        with mpl.rc_context(theme.rc()):
            c = Canvas(w, h, theme)
            try:
                self.fn(c)
                findings = _size_check(c.fig, w, h, self.name)
                more, axes = inspect_figure(c.fig, self.name, theme, c.small)
                c.fig.savefig(path, format="svg", transparent=True, metadata={"Date": None})
            finally:
                plt.close(c.fig)
        return Rendered(path, w, h, findings + more, axes, c.deps)


class CallablePanel(Panel):
    """A plain function ``fn(w, h) -> matplotlib Figure`` of that size."""

    def __init__(self, fn, w=None, h=None, letter=True, letter_offset=None, name=None,
                 dead_space=None):
        super().__init__(name or getattr(fn, "__name__", "panel"), w, h, letter, letter_offset,
                         dead_space)
        self.fn = fn

    def sources(self):
        return source_files(self.fn)

    def fingerprint(self):
        return fingerprint(self.fn)

    def draw(self, w, h, theme, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        with mpl.rc_context(theme.rc()):
            fig = self.fn(w, h)
            if fig is None or not hasattr(fig, "savefig"):
                raise TypeError(f"{self.name} must return a matplotlib Figure")
            try:
                findings = _size_check(fig, w, h, self.name)
                more, axes = inspect_figure(fig, self.name, theme, getattr(fig, "_polyplot_small", None))
                fig.savefig(path, format="svg", transparent=True, metadata={"Date": None})
            finally:
                plt.close(fig)
        return Rendered(path, w, h, findings + more, axes, [])


def _size_check(fig, w, h, name):
    fw, fh = fig.get_size_inches()
    if abs(fw - w) > 1e-3 or abs(fh - h) > 1e-3:
        return [Finding("error", name, f"figure is {fw:.3f} x {fh:.3f} in, assigned {w:.3f} x {h:.3f}")]
    return []


class SvgCanvas:
    """Hand-built svg in inches from the bottom-left corner; text is drawn as glyph paths."""

    def __init__(self, w, h, theme, panel_dir, name):
        self.w, self.h, self.theme = float(w), float(h), theme
        self.root = ET.Element(compose.q("svg"), {
            "width": f"{self.w * 72:.3f}pt", "height": f"{self.h * 72:.3f}pt",
            "viewBox": f"0 0 {self.w * 72:.3f} {self.h * 72:.3f}", "version": "1.1"})
        self.small = None
        self.deps = []
        self.findings = []
        self._dir, self._name, self._n = Path(panel_dir), name, 0
        self._tiny, self._allowed = [], []

    def pt(self, x, y):
        """(x, y) inches from the bottom-left to svg points from the top-left."""
        return x * 72.0, (self.h - y) * 72.0

    def raw(self, xml):
        """Append raw svg markup in points, y down."""
        for el in compose.fragment(xml) if isinstance(xml, str) else [xml]:
            self.root.append(el)

    def text(self, x, y, s, *, size=None, color=None, weight="normal", italic=False,
             anchor="start", valign="baseline"):
        size = self.theme.fs_text if size is None else float(size)
        if size < self.theme.font_floor - 1e-6:
            if self.small is not None and size >= self.small[0] - 1e-6:
                self._allowed.append(s)
            else:
                self._tiny.append((size, s))
        X, Y = self.pt(x, y)
        self.raw(svgtext.text_path(s, X, Y, size, color=color, weight=weight, italic=italic,
                                   anchor=anchor, valign=valign, theme=self.theme))

    def rect(self, x, y, w, h, *, r=0.0, fill="none", stroke=None, lw=None):
        """Rectangle with bottom-left corner (x, y) inches; ``r`` corner radius in pt."""
        X, Y = self.pt(x, y + h)
        ET.SubElement(self.root, compose.q("rect"), {
            "x": f"{X:.3f}", "y": f"{Y:.3f}", "width": f"{w * 72:.3f}", "height": f"{h * 72:.3f}",
            "rx": f"{r:.3f}", "fill": fill, "stroke": stroke or self.theme.ink,
            "stroke-width": f"{self.theme.axes_lw if lw is None else lw:.3f}"})

    def line(self, xs, ys, *, color=None, lw=None, dash=None):
        pts = " ".join("{:.3f},{:.3f}".format(*self.pt(x, y)) for x, y in zip(xs, ys))
        attrs = {"points": pts, "fill": "none", "stroke": color or self.theme.ink,
                 "stroke-width": f"{self.theme.axes_lw if lw is None else lw:.3f}",
                 "stroke-linecap": "round", "stroke-linejoin": "round"}
        if dash:
            attrs["stroke-dasharray"] = " ".join(f"{d:g}" for d in dash)
        ET.SubElement(self.root, compose.q("polyline"), attrs)

    def arrow(self, x0, y0, x1, y1, *, color=None, lw=None, head=4.0):
        """A straight arrow from (x0, y0) to (x1, y1) inches; ``head`` length in pt."""
        import math
        color = color or self.theme.ink
        lw = self.theme.axes_lw if lw is None else lw
        X0, Y0 = self.pt(x0, y0)
        X1, Y1 = self.pt(x1, y1)
        a = math.atan2(Y1 - Y0, X1 - X0)
        bx, by = X1 - head * math.cos(a), Y1 - head * math.sin(a)
        wx, wy = 0.45 * head * -math.sin(a), 0.45 * head * math.cos(a)
        self.raw(f'<line x1="{X0:.3f}" y1="{Y0:.3f}" x2="{bx:.3f}" y2="{by:.3f}" stroke="{color}" '
                 f'stroke-width="{lw:.3f}" stroke-linecap="round"/>'
                 f'<path d="M {X1:.3f} {Y1:.3f} L {bx + wx:.3f} {by + wy:.3f} '
                 f'L {bx - wx:.3f} {by - wy:.3f} Z" fill="{color}"/>')

    def circle(self, x, y, r, *, fill=None, stroke="none", lw=None):
        """Circle at (x, y) with radius ``r``, all in inches."""
        X, Y = self.pt(x, y)
        ET.SubElement(self.root, compose.q("circle"), {
            "cx": f"{X:.3f}", "cy": f"{Y:.3f}", "r": f"{r * 72:.3f}",
            "fill": fill or self.theme.ink, "stroke": stroke,
            "stroke-width": f"{self.theme.axes_lw if lw is None else lw:.3f}"})

    def image(self, src, box):
        """Embed a raster (array or image file) stretched over ``box`` (x, y, w, h) inches."""
        x, y, w, h = box
        if isinstance(src, (str, Path)):
            src = Path(src)
            self.deps.append(str(src.resolve()))
            data = src.read_bytes()
            mime = "image/jpeg" if src.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        else:
            from PIL import Image
            a = np.asarray(src)
            if a.dtype.kind == "f":
                a = (np.clip(a, 0, 1) * 255).round().astype(np.uint8)
            buf = io.BytesIO()
            Image.fromarray(a).save(buf, format="PNG")
            data, mime = buf.getvalue(), "image/png"
        X, Y = self.pt(x, y + h)
        ET.SubElement(self.root, compose.q("image"), {
            "x": f"{X:.3f}", "y": f"{Y:.3f}", "width": f"{w * 72:.3f}", "height": f"{h * 72:.3f}",
            "preserveAspectRatio": "none",
            compose.HREF: f"data:{mime};base64,{base64.b64encode(data).decode()}"})

    def panel(self, box, panel):
        """Render any panel at ``box`` (x, y, w, h) inches and nest it here."""
        sub = as_panel(panel)
        x, y, w, h = box
        if sub.fixed:
            w, h = sub.w, sub.h
        self._n += 1
        r = sub.render(w, h, self.theme, self._dir / f"{self._name}__{self._n}_{sub.name}.svg")
        self.findings.extend(r.findings)
        self.deps.extend(r.deps)
        root = compose.parse(r.path)
        for meta in root.findall(compose.q("metadata")):
            root.remove(meta)
        compose.inline_styles(root)
        nw, nh = compose.native_size(root)
        if root.get("viewBox") is None:
            root.set("viewBox", f"0 0 {nw * 96:.4f} {nh * 96:.4f}")
        compose.prefix_ids(root, f"s{self._n}_")
        X, Y = self.pt(x, y + h)
        root.set("x", f"{X:.3f}")
        root.set("y", f"{Y:.3f}")
        root.set("width", f"{w * 72:.3f}")
        root.set("height", f"{h * 72:.3f}")
        self.root.append(root)
        return root

    def allow_small(self, reason: str, min_size: float = 0.0):
        self.small = (float(min_size), reason)

    def depends_on(self, *paths):
        self.deps.extend(str(Path(p).resolve()) for p in paths)


class SvgPanel(Panel):
    """A function ``fn(s: SvgCanvas)`` drawing raw svg at the assigned size."""

    def __init__(self, fn, w=None, h=None, letter=True, letter_offset=None, name=None,
                 dead_space=None):
        super().__init__(name or fn.__name__, w, h, letter, letter_offset, dead_space)
        self.fn = fn
        self.__wrapped__ = fn

    def sources(self):
        return source_files(self.fn)

    def fingerprint(self):
        return fingerprint(self.fn)

    def draw(self, w, h, theme, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        s = SvgCanvas(w, h, theme, path.parent, self.name)
        with mpl.rc_context(theme.rc()):
            self.fn(s)
        path.write_bytes(ET.tostring(s.root, xml_declaration=True, encoding="utf-8"))
        findings = list(s.findings)
        by_size = {}
        for size, txt in s._tiny:
            by_size.setdefault(round(size, 2), []).append(txt)
        for size, texts in sorted(by_size.items()):
            findings.append(Finding("error", self.name, f"{size:g} pt text under the "
                                                        f"{theme.font_floor:g} pt floor: {_examples(texts)}"))
        if s._allowed:
            findings.append(Finding("note", self.name,
                                    f"small text allowed ({s.small[1]}): {_examples(s._allowed)}"))
        return Rendered(path, w, h, findings, [], s.deps)


class FilePanel(Panel):
    """An existing svg placed at its native size, or scaled uniformly to a given w or h."""
    fixed = True
    cacheable = False

    def __init__(self, path, name=None, letter=True, letter_offset=None, dead_space=None,
                 w=None, h=None):
        p = Path(path)
        nw, nh = compose.native_size(compose.parse(p))
        if w is not None and h is not None:
            raise ValueError(f"{p.name}: give w or h, not both; the aspect ratio is kept")
        if h is not None:
            w = nw * h / nh
        elif w is not None:
            h = nh * w / nw
        else:
            w, h = nw, nh
        super().__init__(name or p.stem, w, h, letter, letter_offset, dead_space)
        self.path = p.resolve()
        self.native = (nw, nh)

    def draw(self, w, h, theme, path):
        findings = []
        n = self.path.read_text(errors="ignore").count("<text")
        if n:
            findings.append(Finding("warn", self.name, f"{n} <text> elements; they render in "
                                    f"whatever font the viewer has (convert text to outlines)"))
        return Rendered(self.path, self.w, self.h, findings, [], [str(self.path)])


def panel(fn=None, *, size=None, w=None, h=None, letter=True, letter_offset=None, name=None,
          dead_space=None):
    """Decorator: ``fn(c)`` draws a panel on a Canvas ``c`` of the size the layout assigns.

    ``size``/``w``/``h`` (inches) are defaults the layout uses when it is not told otherwise.
    ``dead_space`` overrides the theme's empty-margin threshold (inches), or False to skip it.
    """
    if size is not None:
        w, h = size

    def wrap(f):
        return MplPanel(f, w, h, letter, letter_offset, name, dead_space)
    return wrap(fn) if fn is not None else wrap


def svg_panel(fn=None, *, size=None, w=None, h=None, letter=True, letter_offset=None, name=None,
              dead_space=None):
    """Decorator: ``fn(s)`` draws raw svg on an SvgCanvas ``s`` of the assigned size."""
    if size is not None:
        w, h = size

    def wrap(f):
        return SvgPanel(f, w, h, letter, letter_offset, name, dead_space)
    return wrap(fn) if fn is not None else wrap


def svg_file(path, *, w=None, h=None, name=None, letter=True, letter_offset=None,
             dead_space=None):
    """An existing svg (relative paths resolve against the caller's directory).

    Placed at its native size unless ``w`` or ``h`` (inches) is given, in which case it is
    scaled uniformly to that width or height.
    """
    p = Path(path)
    if not p.is_absolute():
        p = user_dir() / p
    return FilePanel(p, name, letter, letter_offset, dead_space, w=w, h=h)


def as_panel(x) -> Panel:
    if isinstance(x, Panel):
        return x
    if isinstance(x, (str, Path)):
        p = Path(x)
        if not p.is_absolute():
            p = user_dir() / p
        return FilePanel(p)
    if callable(x):
        return CallablePanel(x)
    raise TypeError(f"cannot use {x!r} as a panel")


# ---------------------------------------------------------------- cache

_SYS_PATHS = tuple(str(Path(sysconfig.get_paths()[k]).resolve())
                   for k in ("stdlib", "platstdlib", "purelib", "platlib"))
_DIGESTS = {}


def _file_of(obj):
    if inspect.ismodule(obj):
        return getattr(obj, "__file__", None)
    mod = sys.modules.get(getattr(obj, "__module__", None) or "")
    return getattr(mod, "__file__", None)


def _is_local(f) -> bool:
    f = str(Path(f).resolve())
    return f.endswith(".py") and not f.startswith(_SYS_PATHS)


def source_files(fn) -> list:
    """The file defining ``fn`` plus local (non-stdlib, non-site-packages) modules it references."""
    files = set()
    own = inspect.getsourcefile(fn) if inspect.isfunction(fn) else _file_of(fn)
    if own:
        files.add(str(Path(own).resolve()))
    for v in getattr(fn, "__globals__", {}).values():
        f = _file_of(v)
        if f and _is_local(f):
            files.add(str(Path(f).resolve()))
    return sorted(files)


def fingerprint(fn) -> list:
    """Digests of ``fn``'s module with every other panel function's source cut out, plus the
    other local modules it references; editing one panel leaves its siblings cached."""
    own = inspect.getsourcefile(fn) if inspect.isfunction(fn) else None
    out = []
    if own:
        own = str(Path(own).resolve())
        text = Path(own).read_text()
        mod = sys.modules.get(getattr(fn, "__module__", "") or "")
        for v in (vars(mod).values() if mod else ()):
            other = getattr(v, "fn", None)
            if isinstance(v, Panel) and other is not None and other is not fn \
                    and inspect.isfunction(other) and inspect.getsourcefile(other) \
                    and str(Path(inspect.getsourcefile(other)).resolve()) == own:
                try:
                    text = text.replace(inspect.getsource(other), "")
                except (OSError, TypeError):
                    pass
        out.append([own, hashlib.sha256(text.encode()).hexdigest()])
    out += [[f, _digest(f)] for f in source_files(fn) if f != own]
    return out


def _digest(path) -> str:
    p = Path(path)
    try:
        st = p.stat()
    except FileNotFoundError:
        return "missing"
    k = (str(p), st.st_mtime_ns, st.st_size)
    if k not in _DIGESTS:
        _DIGESTS[k] = hashlib.sha256(p.read_bytes()).hexdigest()
    return _DIGESTS[k]


def _stat(path):
    try:
        st = Path(path).stat()
        return [st.st_mtime_ns, st.st_size]
    except FileNotFoundError:
        return None


class Cache:
    """Per-directory record of rendered panels keyed on source, size and theme."""

    def __init__(self, panel_dir):
        self.file = Path(panel_dir) / ".polyplot-cache.json"
        try:
            self.data = json.loads(self.file.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            self.data = {}

    def key(self, panel, w, h, theme, path) -> str:
        parts = [type(panel).__name__, panel.name, str(path), round(float(w), 4),
                 round(float(h), 4), repr(theme), __version__, panel.fingerprint()]
        return hashlib.sha256(json.dumps(parts).encode()).hexdigest()

    def lookup(self, panel, w, h, theme, path):
        e = self.data.get(str(path))
        if not e or not Path(path).exists() or e["key"] != self.key(panel, w, h, theme, path):
            return None
        if any(_stat(d) != s for d, s in e["deps"].items()):
            return None
        return Rendered(Path(path), w, h, [Finding(**f) for f in e["findings"]], e["axes"],
                        list(e["deps"]), cached=True)

    def store(self, panel, w, h, theme, r):
        self.data[str(r.path)] = {"key": self.key(panel, w, h, theme, r.path),
                                  "deps": {d: _stat(d) for d in r.deps},
                                  "findings": [asdict(f) for f in r.findings], "axes": r.axes}

    def deps(self) -> list:
        return sorted({d for e in self.data.values() for d in e["deps"]})

    def save(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(self.data, indent=1))
