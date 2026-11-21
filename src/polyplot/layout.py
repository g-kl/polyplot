"""Layout nodes and their size resolution. Geometry is in inches, origin top-left, y down."""
from dataclasses import dataclass, field, fields

from . import svgtext
from .panel import Panel, as_panel
from .theme import LETTERS, Theme

BOX_FIELDS = tuple(f.name for f in fields(Theme) if f.name.startswith("box_"))


class LayoutError(ValueError):
    pass


@dataclass
class Cell:
    panel: Panel
    name: str
    x: float
    y: float
    w: float
    h: float
    pw: float
    ph: float
    dead_space: object = None


@dataclass
class BoxGeom:
    title: str
    x0: float
    y0: float
    x1: float
    y1: float
    theme: object = None                     # the figure theme with this box's overrides


@dataclass
class Slot:
    x: float
    y: float
    names: tuple
    explicit: str | None = None
    offset: tuple = (0.0, 0.0)
    letter: str | None = None


@dataclass
class Plan:
    w: float
    h: float
    cells: list = field(default_factory=list)
    boxes: list = field(default_factory=list)
    slots: list = field(default_factory=list)
    notes: list = field(default_factory=list)


class _Ctx:
    def __init__(self, theme):
        self.theme = theme
        self.cells, self.boxes, self.slots, self.notes = [], [], [], []


def split(total, sizes, gap, what, justify="start"):
    """Resolve child sizes along one axis: fixed ones kept, ``None`` ones share what is left.

    Returns (sizes, offsets). Raises LayoutError when fixed sizes overflow ``total``.
    """
    n = len(sizes)
    avail = total - gap * max(n - 1, 0)
    fixed = sum(s for s in sizes if s is not None)
    flex = [i for i, s in enumerate(sizes) if s is None]
    rem = avail - fixed
    if rem < -1e-6:
        need = fixed + gap * max(n - 1, 0)
        raise LayoutError(f"{what}: needs {need:.3f} in but has {total:.3f} in (over by {-rem:.3f})")
    out = list(sizes)
    if flex:
        if rem <= 1e-6:
            raise LayoutError(f"{what}: no room left for {len(flex)} flexible child(ren)")
        for i in flex:
            out[i] = rem / len(flex)
        rem = 0.0
    lead, between = 0.0, gap
    if justify == "center":
        lead = rem / 2
    elif justify == "end":
        lead = rem
    elif justify == "spread" and n > 1:
        between = gap + rem / (n - 1)
    elif justify not in ("start", "spread"):
        raise LayoutError(f"{what}: unknown justify {justify!r}")
    offs, pos = [], lead
    for s in out:
        offs.append(pos)
        pos += s + between
    return out, offs


class Node:
    w = None
    h = None

    def pref_w(self, t):
        return self.w

    def pref_h(self, t):
        return self.h

    def place(self, x, y, w, h, ctx, lettered, where):
        raise NotImplementedError


def node(x) -> Node:
    """Coerce a panel, item, path, callable, list (a row) or None (a flexible gap) to a Node."""
    if isinstance(x, Node):
        return x
    if x is None:
        return Gap()
    if isinstance(x, list):
        return row(x)
    return Item(as_panel(x))


class Item(Node):
    """A panel placed with optional overrides."""

    def __init__(self, panel, *, w=None, h=None, letter=None, letter_offset=None, name=None,
                 dead_space=None):
        self.panel = as_panel(panel)
        self.w, self.h = w, h
        self.letter = letter
        self.letter_offset = letter_offset
        self.name = name
        self.dead_space = dead_space

    def at(self, **kw):
        merged = dict(w=self.w, h=self.h, letter=self.letter, letter_offset=self.letter_offset,
                      name=self.name, dead_space=self.dead_space)
        merged.update(kw)
        return Item(self.panel, **merged)

    def pref_w(self, t):
        return self.w if self.w is not None else self.panel.w

    def pref_h(self, t):
        return self.h if self.h is not None else self.panel.h

    def place(self, x, y, w, h, ctx, lettered, where):
        name = self.name or self.panel.name
        pw, ph = w, h
        if self.panel.fixed:
            pw, ph = self.panel.w, self.panel.h
            if pw > w + 1e-6 or ph > h + 1e-6:
                k = min(w / pw, h / ph)
                pw, ph = pw * k, ph * k
                ctx.notes.append(("warn", name, f"svg scaled by {k:.3f} to fit its "
                                                f"{w:.3f} x {h:.3f} in cell; font sizes not guaranteed "
                                                f"(svg_file(..., h=) sets the size)"))
        ds = self.dead_space if self.dead_space is not None else self.panel.dead_space
        ctx.cells.append(Cell(self.panel, name, x, y, w, h, pw, ph, ds))
        letter = self.letter if self.letter is not None else self.panel.letter
        if letter is False:
            return
        explicit = letter if isinstance(letter, str) else None
        if explicit is None and not lettered:
            return
        off = self.letter_offset if self.letter_offset is not None else self.panel.letter_offset
        ctx.slots.append(Slot(x, y, (name,), explicit, tuple(off or (0.0, 0.0))))


class Gap(Node):
    """Empty space; ``None`` sizes flex."""

    def __init__(self, w=None, h=None):
        self.w, self.h = w, h

    def place(self, x, y, w, h, ctx, lettered, where):
        pass


class Linear(Node):
    """Children along one axis ("h" for a row, "v" for a column)."""

    def __init__(self, axis, children, sizes=None, gap=None, justify="start", w=None, h=None):
        self.axis = axis
        self.children = [node(c) for c in children]
        if sizes is not None and len(sizes) != len(self.children):
            raise LayoutError(f"{len(sizes)} sizes for {len(self.children)} children")
        self.sizes = list(sizes) if sizes is not None else [None] * len(self.children)
        self.gap = gap
        self.justify = justify
        self.w, self.h = w, h

    def _gap(self, t):
        if self.gap is not None:
            return self.gap
        return t.col_gap if self.axis == "h" else t.row_gap

    def _main(self, t):
        get = (lambda c: c.pref_w(t)) if self.axis == "h" else (lambda c: c.pref_h(t))
        return [s if s is not None else get(c) for c, s in zip(self.children, self.sizes)]

    def _along(self, t):
        main = self._main(t)
        if any(v is None for v in main):
            return None
        return sum(main) + self._gap(t) * max(len(main) - 1, 0)

    def _across(self, t):
        get = (lambda c: c.pref_h(t)) if self.axis == "h" else (lambda c: c.pref_w(t))
        vals = [v for v in (get(c) for c in self.children) if v is not None]
        return max(vals) if vals else None

    def pref_w(self, t):
        if self.w is not None:
            return self.w
        return self._along(t) if self.axis == "h" else self._across(t)

    def pref_h(self, t):
        if self.h is not None:
            return self.h
        return self._across(t) if self.axis == "h" else self._along(t)

    def place(self, x, y, w, h, ctx, lettered, where):
        t = ctx.theme
        total = w if self.axis == "h" else h
        main = self._main(t)
        if self.axis == "h":
            main = [_fit_row(c, m, h) if s is None else m
                    for c, s, m in zip(self.children, self.sizes, main)]
        sizes, offs = split(total, main, self._gap(t), where, self.justify)
        for i, (c, s, o) in enumerate(zip(self.children, sizes, offs)):
            sub = f"{where}, item {i + 1}"
            if self.axis == "h":
                c.place(x + o, y, s, h, ctx, lettered, sub)
            else:
                c.place(x, y + o, w, s, ctx, lettered, sub)


def _fit_row(child, width, h):
    """The width a fixed svg taller than its row will have once scaled down to the row height."""
    if (isinstance(child, Item) and child.panel.fixed and child.w is None and child.h is None
            and child.panel.h > h + 1e-6):
        return child.panel.w * h / child.panel.h
    return width


class Grid(Node):
    """Rows sharing one set of column widths."""

    def __init__(self, rows, w=None, h=None, gap=None, row_gap=None):
        self.rows = [[node(c) for c in r] for r in rows]
        self.ncol = max(len(r) for r in self.rows)
        self.colw = list(w) if w is not None else [None] * self.ncol
        self.rowh = list(h) if h is not None else [None] * len(self.rows)
        if len(self.colw) != self.ncol or len(self.rowh) != len(self.rows):
            raise LayoutError("grid: w needs one entry per column and h one per row")
        self.gap, self.row_gap = gap, row_gap
        self.w = self.h = None

    def _cols(self, t):
        out = []
        for j, cw in enumerate(self.colw):
            if cw is None:
                vals = [r[j].pref_w(t) for r in self.rows if j < len(r)]
                vals = [v for v in vals if v is not None]
                cw = max(vals) if vals else None
            out.append(cw)
        return out

    def _rows(self, t):
        out = []
        for i, rh in enumerate(self.rowh):
            if rh is None:
                vals = [v for v in (c.pref_h(t) for c in self.rows[i]) if v is not None]
                rh = max(vals) if vals else None
            out.append(rh)
        return out

    def _gaps(self, t):
        return (t.col_gap if self.gap is None else self.gap,
                t.row_gap if self.row_gap is None else self.row_gap)

    def pref_w(self, t):
        cols = self._cols(t)
        return None if None in cols else sum(cols) + self._gaps(t)[0] * (len(cols) - 1)

    def pref_h(self, t):
        rows = self._rows(t)
        return None if None in rows else sum(rows) + self._gaps(t)[1] * (len(rows) - 1)

    def place(self, x, y, w, h, ctx, lettered, where):
        t = ctx.theme
        cg, rg = self._gaps(t)
        cw, cx = split(w, self._cols(t), cg, f"{where} columns")
        rh, ry = split(h, self._rows(t), rg, f"{where} rows")
        for i, r in enumerate(self.rows):
            for j, c in enumerate(r):
                c.place(x + cx[j], y + ry[i], cw[j], rh[i], ctx, lettered,
                        f"{where}, row {i + 1} col {j + 1}")


def _title_h(title, t):
    if not title:
        return 0.0
    b = svgtext.bounds(title, t.box_title_size, theme=t)
    return (b[3] - b[2]) / 72.0


class Box(Node):
    """A rounded border around ``child`` with its title set into the top edge.

    ``style`` overrides the theme's ``box_*`` fields for this box, named without the prefix:
    ``color``, ``lw``, ``title_color``, ``title_size``, ``corner_pt`` and so on.
    """

    def __init__(self, title, child, letter=False, letter_offset=None, name=None, style=None):
        self.title = title
        self.child = node(child)
        self.letter = letter
        self.letter_offset = letter_offset
        self.name = name or title
        self.w = self.h = None
        self.style = {f"box_{k}": v for k, v in (style or {}).items()}
        unknown = sorted(k[4:] for k in self.style if k not in BOX_FIELDS)
        if unknown:
            raise TypeError(f"box {title!r}: no box style {', '.join(map(repr, unknown))}; "
                            f"choose from {', '.join(k[4:] for k in BOX_FIELDS)}")

    def theme(self, t):
        """``t`` with this box's style applied."""
        return t.replace(**self.style) if self.style else t

    def chrome(self, t):
        """(left, top, right, bottom) inches between the box's cell and its content."""
        t = self.theme(t)
        pl, pb, pr, pt = t.box_pad
        gutter = t.box_letter_gutter if self.letter else 0.0
        return (t.box_inset + gutter + pl, t.box_inset + _title_h(self.title, t) / 2 + pt,
                t.box_inset + pr, t.box_inset + pb)

    def pref_w(self, t):
        cw = self.child.pref_w(t)
        if cw is None:
            return None
        l, _, r, _ = self.chrome(t)
        return cw + l + r

    def pref_h(self, t):
        ch = self.child.pref_h(t)
        if ch is None:
            return None
        _, top, _, b = self.chrome(t)
        return ch + top + b

    def place(self, x, y, w, h, ctx, lettered, where):
        t = self.theme(ctx.theme)
        l, top, r, b = self.chrome(ctx.theme)
        gutter = t.box_letter_gutter if self.letter else 0.0
        if self.letter:
            explicit = self.letter if isinstance(self.letter, str) else None
            ctx.slots.append(Slot(x, y, (self.name,), explicit,
                                  tuple(self.letter_offset or (0.0, 0.0))))
        ctx.boxes.append(BoxGeom(self.title, x + t.box_inset + gutter,
                                 y + t.box_inset + _title_h(self.title, t) / 2,
                                 x + w - t.box_inset, y + h - t.box_inset, t))
        if w - l - r <= 0 or h - top - b <= 0:
            raise LayoutError(f"{where}: box {self.title!r} too small for its padding")
        self.child.place(x + l, y + top, w - l - r, h - top - b, ctx,
                         lettered and not self.letter, f"{where} ({self.title})")


class Group(Node):
    """Children that share one panel letter at the group's top-left corner."""

    def __init__(self, child, letter=True, letter_offset=None, name=None):
        self.child = node(child)
        self.letter = letter
        self.letter_offset = letter_offset
        self.name = name
        self.w = self.h = None

    def pref_w(self, t):
        return self.child.pref_w(t)

    def pref_h(self, t):
        return self.child.pref_h(t)

    def place(self, x, y, w, h, ctx, lettered, where):
        if self.letter is not False:
            explicit = self.letter if isinstance(self.letter, str) else None
            if explicit or lettered:
                ctx.slots.append(Slot(x, y, (self.name,) if self.name else (), explicit,
                                      tuple(self.letter_offset or (0.0, 0.0))))
        self.child.place(x, y, w, h, ctx, False, where)


def row(children, h=None, w=None, gap=None, justify="start"):
    """Children side by side. ``w``: child widths (None entries flex); ``h``: the row height."""
    return Linear("h", children, sizes=w, gap=gap, justify=justify, h=h)


def col(children, h=None, w=None, gap=None, justify="start"):
    """Children stacked. ``h``: child heights (None entries flex); ``w``: the column width."""
    return Linear("v", children, sizes=h, gap=gap, justify=justify, w=w)


def grid(rows, w=None, h=None, gap=None, row_gap=None):
    """Rows sharing column widths ``w`` (None entries flex), with row heights ``h``."""
    return Grid(rows, w=w, h=h, gap=gap, row_gap=row_gap)


def box(title, children, *, letter=False, letter_offset=None, name=None, **style):
    """A titled group border; a list of children is a row. ``letter=True`` gives the box one letter.

    Keyword arguments override the theme's ``box_*`` fields for this box only, named without
    the prefix: ``pp.box("knockdown", [a, b], color="#8a8a8a", lw=0.5)``.
    """
    return Box(title, children, letter=letter, letter_offset=letter_offset, name=name,
               style=style)


def group(children, *, letter=True, letter_offset=None, name=None):
    """Children under one shared letter; a list of children is a row."""
    return Group(children, letter=letter, letter_offset=letter_offset, name=name)


def gap(w=None, h=None):
    return Gap(w, h)


def resolve(root: Node, width: float, theme, pad: float) -> Plan:
    """Place ``root`` in a page ``width`` wide with ``pad`` on every side; letters assigned."""
    ctx = _Ctx(theme)
    inner_w = width - 2 * pad
    h = root.pref_h(theme)
    if h is None:
        missing = []
        if isinstance(root, Linear):
            missing = [i + 1 for i, c in enumerate(root.children)
                       if root.sizes[i] is None and c.pref_h(theme) is None]
        raise LayoutError(f"figure height unknown; give rows {missing or '?'} a height (h=)")
    root.place(pad, pad, inner_w, h, ctx, True, "figure")
    assign_letters(ctx.slots, theme.letters())
    return Plan(width, h + 2 * pad, ctx.cells, ctx.boxes, ctx.slots, ctx.notes)


def assign_letters(slots, letters=LETTERS):
    """Explicit letters as written; the rest from ``letters`` in order, skipping any taken."""
    used = {s.explicit.lower() for s in slots if s.explicit}
    auto = iter(c for c in letters if c.lower() not in used)
    for s in slots:
        if s.explicit:
            s.letter = s.explicit
            continue
        s.letter = next(auto, None)
        if s.letter is None:
            raise LayoutError(f"more lettered panels than letters ({len(letters)}); "
                              f"set letter= on some of them")
