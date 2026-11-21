We build figures as a series of rows, top to bottom. Here's the first row:

```python
import polyplot as pp
from panels import somites, time_map, types_map

embryo = pp.svg_file("assets/mouse_embryo.svg", h=1.8)

fig = pp.Figure("imgs/demo")
fig.row([embryo, types_map, time_map, somites], h=1.8)
fig.build()
```

{{figure row1 --wide | The first row. The cartoon's 1.3 in width comes from its aspect ratio; the other three panels split the remaining 5.1 in evenly.}}

`pp.Figure("imgs/demo")` names the output, relative to `figure.py`. `build()` writes `imgs/demo.svg`, `.pdf` and `.png`, and keeps each rendered panel in `imgs/panels/`.

### how sizes are decided

All sizes are in inches.

- **Height.** Every panel in a row gets the row's height, `h=1.8`.
- **Width.** Some panels, like the cartoon, have a fixed width. The rest split what's left evenly.
- **The page** is 6.5 in wide with 0.05 in of padding on each side, so a row has 6.4 in to fill. Change it per figure or in the theme.
- **No gaps.** Panels sit edge to edge. The space between two plots is the margins inside each panel.

To set widths yourself, give one per panel, with `None` for "share what's left":

```python
fig.row([embryo, types_map, time_map, somites], w=[None, 2.0, None, None], h=1.8)
```

A panel can also carry a default size, `@pp.panel(size=(1.6, 1.8))`, which the layout uses whenever the row doesn't specify explicitly.

:::aside columns that line up
`fig.grid([[a, b, c], [d, e, f]], w=[...], h=[...])` lays out rows that share column widths, so the panels in each column line up from row to row. Rows made with `fig.row` don't line up with each other.
:::
