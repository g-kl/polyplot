# polyplot

Multipanel publication figures from matplotlib panels. Every panel is drawn at the exact size the layout gives it, with text as vector paths in Latin Modern Sans, then nested into one SVG and exported to PDF and PNG. Nothing is ever rescaled, so a 6 pt label stays 6 pt. A build also checks the visual rules: font floor, no tab10/tab20, no axes titles, no dead space, math in mathtext, and the page width.

polyplot has no opinion about where your numbers come from or how your project is laid out. Plot functions can live in any file and load data however you like. polyplot takes over at "draw this panel at w × h inches" and "put these panels on a page".

![demo](docs/demo_full.png)

## install

```
pip install -e .            # from this repo; needs matplotlib, numpy, cairosvg, pillow
```

## workflow

### 1. write panels

```python
import polyplot as pp

@pp.panel
def response(c):                       # c: a Canvas of the size the layout assigns
    ax = c.axes()                      # axes inside the theme's default margins
    ax.plot(t, y, color="#0f6b6e")
    ax.set_xlabel("time (h)")
    ax.set_ylabel(r"$\Delta$ signal")

@pp.panel(size=(1.6, 1.65))            # optional default size, used when the layout doesn't set one
def curves(c):
    ax = c.axes((0.34, 0.62, c.w - 0.40, c.h - 0.76))     # inch box: x, y, w, h from bottom-left
    ...
    c.key((0.04, 0.02, c.w - 0.08, 0.34), [("neural", TEAL, "-"), ("crest", GREEN, "-")], ncol=2, line=0.14)
```

The canvas `c` provides:
- `c.fig`, `c.w`, `c.h`
- `c.axes(box=None, margins=None)`
- `c.axes_grid(nrows, ncols, box, wgap, hgap)`
- `c.key(box, items, ...)`
- `c.cbar(box, mappable, label)`
- `c.text(x, y, s)`
- `c.allow_small(reason, min_size)` to exempt dense text from the 6 pt floor, with a reason
- `c.depends_on(path)` to tie the panel's cache to a data file

Other kinds of panel:

| kind | how |
|---|---|
| plain matplotlib | any function `f(w, h) -> Figure`, passed to the layout as is; your plot code doesn't need to import polyplot |
| hand-drawn svg | `@pp.svg_panel` gives `s` with `s.text` (glyphs as paths, mathtext ok), `s.rect`, `s.line`, `s.arrow`, `s.circle`, `s.image(array_or_png, box)`, `s.panel(box, other_panel)`, `s.raw(markup)` |
| existing svg | `pp.svg_file("diagram.svg")` places it at its native size, from any tool |

Any panel renders on its own with `response.save("x.svg", w=2, h=1.5)`.

### 2. lay out and build

```python
import polyplot as pp
from maps import types_map, time_map
from stats import curves, conditions, methods, heat, composition, volcano, calibration, ...

fig = pp.Figure("imgs/demo_full")                     # relative to this file; writes .svg .pdf .png
fig.row([pipeline, types_map, time_map, pp.svg_file("assets/pathway.svg")],
        w=[2.15, None, None, None], h=1.75)
fig.grid([[curves, conditions, methods, heat],
          [composition, volcano, calibration, pp.group(pp.col([mini_neural, mini_blood]))]],
         w=[1.6, None, None, 1.5], h=[1.65, 1.6])
fig.row([pp.box("held-out cells", pp.row([err, rank, key.at(letter=False)], w=[None, None, 0.85])),
         timeline], w=[4.1, None], h=1.6)
fig.nudge("volcano", dx=-0.02).nudge("k", dy=0.02)

if __name__ == "__main__":
    fig.build()
```

**Sizes.** All sizes are in inches.
- A width of `None` shares the space that is left.
- A panel's declared `w`, or an svg file's native width, is fixed.
- Every panel in a row gets the row's height.
- The page is `page_w - 2 * page_pad` wide (6.5 in and 0.05 in by default). A row that doesn't fit raises an error saying which row and by how much.

**Layout nodes.**

| node | does |
|---|---|
| `pp.row(children, h, w=[...])` | side by side |
| `pp.col(children, h=[...], w)` | stacked |
| `pp.grid(rows, w=[...], h=[...])` | rows that share column widths, so columns line up |
| `pp.box(title, children)` | rounded border with the title set into the top edge; children keep their own letters (`letter=True` gives the box one letter instead) |
| `pp.group(children)` | one letter for several panels |
| `pp.gap(w, h)` | spacer; `None` in a row is a flexible gap |

**Letters.** Letters a, b, c… go in reading order. Each is bold, 16 pt, lowercase and sits inside its cell's top-left corner, with all letters on one baseline.
- `.at(letter=False)` skips a panel and `.at(letter="x")` sets one explicitly; auto letters skip any that are taken.
- Nudges are in inches, with +x right and +y up. Set one per panel with `@pp.panel(letter_offset=(dx, dy))` or `.at(letter_offset=...)`, per letter or panel name with `fig.nudge(key, dx, dy)`, or for every letter with the theme's `letter_offset`.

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
polyplot check some.svg                  # width, tab colours and <text> elements of any svg
```

`watch` rebuilds when a plot module, a local module it imports, or a `depends_on` file changes.
- The cache keys each panel on its own function and its module's shared code, so editing one panel re-renders only that panel. Editing a constant or helper they share re-renders all of them.
- `--serve` opens an auto-reloading preview at `http://127.0.0.1:PORT/`. VS Code's image preview of the PNG also refreshes on its own.
- The overlay draws cell frames (magenta), axes boxes (dashed cyan) and letter anchors, and shades any empty margin over the threshold:

![overlay](docs/demo_full_overlay.png)

## checks

| check | level |
|---|---|
| figure wider than the page | error |
| text under the font floor (6 pt) without `allow_small` | error |
| tab10/tab20 colours in a fill or stroke, or covering many pixels of an embedded raster | error |
| axes titles | warn |
| two palette roles sharing most of their colours | warn |
| empty margin in a cell over 0.12 in, counted after letters are drawn (`dead_space=` per panel overrides it or turns it off) | warn |
| labels that look like math outside `$...$` (`log2`, `^`, greek) | warn |
| an svg file scaled down to fit its cell | warn |

The theme replaces matplotlib's default colour cycle, which is tab10, with an ink cycle, so a series with no colour set never comes out tab blue.

## theme

`pp.Theme` is a frozen dataclass whose defaults are the house style:
- **fonts:** Latin Modern Sans (bundled), CM mathtext, text saved as paths;
- **sizes:** `compact` preset 7 / 6.5 / 6.5 pt (label / tick / key); `standard` preset 10 / 9 / 9;
- **lines:** 0.6 pt axes and 2 pt ticks; top and right spines off; frameless legends;
- **colours:** `#222` ink;
- **page:** 6.5 in wide with a 0.05 in pad;
- **default margins:** 0.40 / 0.30 / 0.06 / 0.12 in;
- **output:** 300 dpi.

```python
pp.set_theme("standard", font_floor=5.5)        # default for everything after this
fig = pp.Figure("out", theme=pp.Theme(page_w=7.0))
pp.use_style()                                  # the look for ordinary matplotlib work
with pp.style("compact"): ...
```

## colour

- `pp.palette(role, colours)` registers a palette and returns it unchanged. It rejects tab10/tab20 colours, and the build warns when two roles reuse the same colours.
- `pp.cvd_report(colours)` gives the smallest pairwise CIEDE2000 distance under normal vision and under protan, deutan and tritan simulation (Machado 2009).
- `pp.check_cvd(colours, min_de)` warns when any pair is too close.
- The neutrals are `pp.INK`, `pp.MUTED`, `pp.GREY` and `pp.BACKDROP`.

## matplotlib helpers (`polyplot.mpl`)

| helper | does |
|---|---|
| `despine`, `bare` | hide spines (`bare` also removes ticks) |
| `key` | a swatch or line key laid out in inches, columns sized to their labels, optional rounded frame |
| `cbar` | flat colourbar with a short-tick style; label above (horizontal) or beside |
| `window` | x/y limits around the dense part of a point cloud at a given aspect ratio |
| `repel` | label placement that sweeps collisions apart, with leader lines |
| `scale_axis` | 0-to-max linear or 1-2-5 log axis whose tick labels are chosen to fit |
| `lollipop`, `boxes` | the house lollipop and box-plus-points |
| `fmt`, `fmt_log` | tick number formatting |

## examples

- `examples/demo_basic`: five panels, a key column, mathtext.
- `examples/demo_full` (above):
  - a shared-column grid, keys under panels, colourbars, a rasterised 50k-point embedding;
  - an svg diagram with an embedded raster and a nested matplotlib inset, an external svg, a plain-callable panel;
  - a titled box, a one-letter group, letter nudges.

```
polyplot build examples/demo_full/figure.py --overlay
```

## tests

```
pytest
```
