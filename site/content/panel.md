polyplot builds figures from panel functions and a specified layout. we'll first start with how to build a panel.

### making a little panel

A panel is just a function decorated with `@pp.panel`. It receives as input a canvas, `c`, and returns a matplotlib figure.

{{code examples/demo/panels.py#somites}}

`c.axes()` adds axes inside the theme's default margins, which leave room for ordinary tick labels and an axis label. If something doesn't fit, the build [says so](#build). The panel never sets a font, a font size or a line width; those come from the theme.

While you work on one panel, render it by itself at the size it will have in the figure:

```python
somites.save("somites.svg", w=1.7, h=1.8)
```

{{figure somites --native | `somites` alone at 1.7 × 1.8 in, at the same scale as the figure above. Its text is already the size it will be in the figure.}}

### placing things in inches

To skip the default margins, pass `c.axes` a box: `(x, y, w, h)` in inches from the panel's bottom-left corner. `c.w` and `c.h` are the panel's size, so a box can stretch with it. The two embeddings put the points at the top of the panel and a key or colorbar at the bottom:

{{code examples/demo/panels.py#map_axes}}

{{code examples/demo/panels.py#types_map}}

`c.key(box, items)` and `c.cbar(box, mappable, label)` draw a legend and a flat colorbar in a box, the same way `c.axes` places axes.

The 50,000 points are drawn with `rasterized=True`, so they become one embedded image at 300 dpi while the axes and text stay vector.

:::aside plain functions
Any function `f(w, h)` that returns a matplotlib figure of that size works as a panel, with no decorator and no polyplot import. The demo's `calibration` is one. Existing plotting code can join a figure as it is.
:::