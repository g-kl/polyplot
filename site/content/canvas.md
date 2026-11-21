### kinds of panel

| kind | how |
|---|---|
| matplotlib | `@pp.panel` on `f(c)`, where `c` is a canvas of the assigned size |
| plain matplotlib | any `f(w, h)` that returns a figure of that size, used as is |
| svg drawn in code | `@pp.svg_panel` on `f(s)`, where `s` draws shapes and text as svg |
| svg file | `pp.svg_file(path, h=None, w=None)`, native size unless `h` or `w` is given |

`@pp.panel` and `@pp.svg_panel` take `size=(w, h)` (a default the layout uses when it isn't told otherwise), `letter=` (`False`, or a fixed letter), `letter_offset=(dx, dy)`, `name=` and `dead_space=` (a per-panel empty-margin threshold in inches, or `False` to skip the check). `svg_file` takes the same options except `size`.

`panel.at(w=, h=, letter=, letter_offset=, name=, dead_space=)` overrides any of them for one placement. `panel.save(path, w=, h=)` renders a panel alone.

### the matplotlib canvas, `c`

Boxes are `(x, y, w, h)` in inches from the panel's bottom-left corner.

| | |
|---|---|
| `c.fig`, `c.w`, `c.h`, `c.theme` | the matplotlib figure, its size in inches, the theme |
| `c.axes(box=None, margins=None)` | axes at a box, or inside margins (left, bottom, right, top), default the theme's |
| `c.axes_grid(nrows, ncols, box, wgap, hgap)` | an array of axes tiling a box, top row first |
| `c.key(box, items, ncol=1, line=0, frame=False, align="center")` | a key; an item is `(label, color)` or `(label, color, marker)`, and with `line=` > 0 each swatch is a line sample that long in inches |
| `c.cbar(box, mappable, label, ticks=None)` | a flat colorbar, horizontal or vertical from the box's shape |
| `c.text(x, y, s)` | text at a point in inches, at the key size |
| `c.allow_small(reason, min_size=0)` | let this panel's text go under the 6 pt floor, with a reason that is printed in the report |
| `c.depends_on(path)` | redraw this panel when a file changes |

### the svg canvas, `s`

Coordinates are inches from the bottom-left; text sizes are in points, drawn as outlines in the theme font with mathtext.

| | |
|---|---|
| `s.text(x, y, s, size=, color=, weight=, anchor="start", valign="baseline")` | text |
| `s.rect(x, y, w, h, r=0, fill=, stroke=, lw=)` | rectangle; `r` is the corner radius in pt |
| `s.line(xs, ys, color=, lw=, dash=)` | polyline |
| `s.arrow(x0, y0, x1, y1, head=4)` | straight arrow; `head` in pt |
| `s.circle(x, y, r, fill=, stroke=)` | circle, radius in inches |
| `s.image(array_or_path, box)` | an embedded raster stretched over a box |
| `s.panel(box, other_panel)` | any panel rendered at a box and nested here |
| `s.raw(markup)` | raw svg in points, y down |
