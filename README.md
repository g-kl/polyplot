# polyplot

Multipanel publication figures from matplotlib panels. Every panel is drawn at the exact size the layout gives it, with text as vector paths in Latin Modern Sans, then nested into one SVG and exported to PDF and PNG. Nothing is ever rescaled, so a 6 pt label stays 6 pt. A build also checks the visual rules: nothing cut off at a panel's edge, font floor, no tab10/tab20, no axes titles, no dead space, math in mathtext, and the page width.

polyplot has no opinion about where your numbers come from or how your project is laid out. Plot functions can live in any file and load data however you like. polyplot takes over at "draw this panel at w × h inches" and "put these panels on a page".

**Docs and tutorial: [g-kl.github.io/polyplot](https://g-kl.github.io/polyplot/)**

![demo](docs/assets/figures/demo.png)

## install

```
pip install git+https://github.com/g-kl/polyplot
pip install -e ".[dev]"     # or, from a clone; needs matplotlib, numpy, cairosvg, pillow
```

## the demo

`examples/demo/` is the figure above, and the one the tutorial walks through: a cartoon from a drawing program (`assets/mouse_embryo.svg`), seven matplotlib panels in `panels.py`, synthetic data in `data.py`, and this layout:

```python
import polyplot as pp
from panels import calibration, conditions, heldout, somites, time_map, types_map, volcano

embryo = pp.svg_file("assets/mouse_embryo.svg", h=1.8)

fig = pp.Figure("imgs/demo")
fig.row([embryo, types_map, time_map, somites], h=1.8)
fig.row([pp.box("knockdown", [conditions, volcano]),
         pp.box("benchmark", [heldout, calibration])], h=1.7)

if __name__ == "__main__":
    fig.build()
```

```
polyplot build examples/demo/figure.py --overlay
```

## workflow

### 1. write panels

```python
import polyplot as pp

@pp.panel
def somites(c):                        # c: a Canvas of the size the layout assigns
    ax = c.axes()                      # axes inside the theme's default margins
    ax.scatter(stage, count, s=7, color="#9c5468")
    ax.set_xlabel("stage")
    ax.set_ylabel("somite pairs")

@pp.panel
def types_map(c):
    ax = c.axes((0.24, 0.50, c.w - 0.28, c.h - 0.54))        # inch box: x, y, w, h from bottom-left
    ...
    c.key((0.02, 0.02, c.w - 0.04, 0.44), list(TYPE.items()), ncol=2)
```

The canvas `c` provides `c.fig`, `c.w`, `c.h`, `c.theme`, `c.axes(box=None, margins=None)`, `c.axes_grid(...)`, `c.key(box, items, ...)`, `c.cbar(box, mappable, label)`, `c.text(x, y, s)`, `c.allow_small(reason, min_size)` (exempt dense text from the 6 pt floor, with a reason) and `c.depends_on(path)` (tie the panel's cache to a data file).

Other kinds of panel:

| kind | how |
|---|---|
| plain matplotlib | any function `f(w, h) -> Figure`, passed to the layout as is; your plot code doesn't need to import polyplot |
| svg drawn in code | `@pp.svg_panel` gives `s` with `s.text` (glyphs as paths, mathtext ok), `s.rect`, `s.line`, `s.arrow`, `s.circle`, `s.image(array_or_png, box)`, `s.panel(box, other_panel)`, `s.raw(markup)` |
| existing svg | `pp.svg_file("cartoon.svg", h=1.8)` from any tool; native size unless `h=` or `w=` scales it (aspect kept). One taller than its row is shrunk to the row height with a warning |

Any panel renders on its own with `somites.save("somites.svg", w=1.7, h=1.8)`.

### 2. lay out and build

**Sizes.** All sizes are in inches.
- A width of `None` shares the space that is left.
- A panel's declared `w`, or an svg file's width, is fixed.
- Every panel in a row gets the row's height.
- The page is `page_w - 2 * page_pad` wide (6.5 in and 0.05 in by default). A row that doesn't fit raises an error saying which row and by how much.

**Layout nodes.**

| node | does |
|---|---|
| `pp.row(children, h, w=[...])` | side by side |
| `pp.col(children, h=[...], w)` | stacked |
| `pp.grid(rows, w=[...], h=[...])` | rows that share column widths, so columns line up |
| `pp.box(title, children)` | rounded border with the title set into the top edge; children keep their own letters (`letter=True` gives the box one letter instead); `color=`, `lw=` and the other `box_*` theme fields, without the prefix, restyle one box |
| `pp.group(children)` | one letter for several panels |
| `pp.gap(w, h)` | spacer; `None` in a row is a flexible gap |

**Letters.** Letters go in reading order. By default each is bold, 16 pt, lowercase and sits inside its cell's top-left corner, with all letters on one baseline.
- `.at(letter=False)` skips a panel and `.at(letter="x")` sets one explicitly; auto letters skip any that are taken.
- Nudges are in inches, with +x right and +y up. Set one per panel with `@pp.panel(letter_offset=(dx, dy))` or `.at(letter_offset=...)`, per letter (either case) or panel name with `fig.nudge(key, dx, dy)`, or for every letter with the theme's `letter_offset`.
- Case, format, size, weight and font are theme fields: `letter_case="upper"`, `letter_format="({})"`, `letter_size`, `letter_weight`, `letter_font`.

**Build options.** `Figure(out, theme=, width=, pad=, formats=, panel_dir=, pdf_version="1.5", copy_to=[...], strict=True)`.
- `pdf_version` rewrites the PDF through ghostscript, for pdfTeX.
- `copy_to` hands outputs off to a manuscript folder.
- When a check finds an error, the build still writes everything and then raises `pp.CheckError`.

### 3. iterate

```
polyplot build figure.py                 # run the script; re-renders every panel
polyplot build figure.py --cache         # reuse panels whose code, size, theme and deps are unchanged
polyplot build figure.py --panel volcano # re-render one panel, reuse the rest
polyplot build figure.py --overlay       # also writes <name>.overlay.png
polyplot watch figure.py --overlay --serve 8765
polyplot check some.svg                  # width, tab colors and <text> elements of any svg
```

The cache keys each panel on its own function and its module's shared code, so editing one panel re-renders only that panel. The overlay draws cell frames (magenta), axes boxes (dashed cyan) and letter anchors, and shades any empty margin over the threshold:

![overlay](docs/assets/figures/demo_overlay.png)

## checks

| check | level |
|---|---|
| figure wider than the page | error |
| text under the font floor (6 pt) without `allow_small` | error |
| text or marks past the edge of a matplotlib panel, where the cell cuts them off | error |
| tab10/tab20 colors in a fill or stroke, or covering many pixels of an embedded raster | error |
| axes titles | warn |
| two palette roles sharing most of their colors | warn |
| empty margin in a cell over 0.12 in, counted after letters are drawn (`dead_space=` per panel overrides it or turns it off) | warn |
| labels that look like math outside `$...$` (`log2`, `^`, greek) | warn |
| an svg file scaled to fit its cell, or containing `<text>` elements | warn |

## theme

`pp.Theme` is a frozen dataclass whose defaults are the house style: Latin Modern Sans (bundled) with CM mathtext and text saved as paths; 7 / 6.5 / 6.5 pt labels / ticks / keys (`compact`; `standard` is 10 / 9 / 9); 0.6 pt axes, 2 pt ticks, no top or right spines, frameless keys; `#222` ink with an ink-and-grey color cycle in place of tab10; a 6.5 in page; 300 dpi.

```python
pp.set_theme("standard", font_floor=5.5)        # default for everything after this
pp.set_theme(font="DejaVu Sans", mathtext="dejavusans", letter_case="upper")
pp.set_theme(font=pp.add_font("fonts/Inter-Regular.otf", "fonts/Inter-Bold.otf"))
fig = pp.Figure("out", theme=pp.Theme(page_w=7.0))
pp.use_style()                                  # the look for ordinary matplotlib work
with pp.style("compact"): ...
```

`mathtext="custom"` sets math in the theme font itself.

## color

- `pp.palette(role, colors)` registers a palette and returns it unchanged. It rejects tab10/tab20 colors, and the build warns when two roles reuse the same colors.
- `pp.cvd_report(colors)` gives the smallest pairwise CIEDE2000 distance under normal vision and under protan, deutan and tritan simulation (Machado 2009); `pp.check_cvd(colors, min_de)` warns when any pair is too close.
- The neutrals are `pp.INK`, `pp.MUTED`, `pp.GREY` and `pp.BACKDROP`.

## matplotlib helpers (`polyplot.mpl`)

| helper | does |
|---|---|
| `despine`, `bare` | hide spines (`bare` also removes ticks) |
| `key` | a swatch or line key laid out in inches, columns sized to their labels, optional rounded frame |
| `cbar` | flat colorbar with a short-tick style; label above (horizontal) or beside |
| `window` | x/y limits around the dense part of a point cloud at a given aspect ratio |
| `repel` | label placement that sweeps collisions apart, with leader lines |
| `scale_axis` | 0-to-max linear or 1-2-5 log axis whose tick labels are chosen to fit |
| `boxes` | box plots with tinted boxes and jittered points |
| `fmt`, `fmt_log` | tick number formatting |

## docs

The site at [g-kl.github.io/polyplot](https://g-kl.github.io/polyplot/) is built from `site/` into `docs/`, which GitHub Pages serves from the `main` branch. See [site/README.md](site/README.md).

```
pip install -e ".[docs]"
python site/build.py --figures --serve
```

## tests

```
pytest
```
