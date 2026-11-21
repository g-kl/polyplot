polyplot builds figures from panel functions and a specified layout. we'll first start with how to build a panel.

### making a little panel

A panel is just a function decorated with `@pp.panel`. It receives a canvas, `c`, holding a matplotlib figure already at the panel's final size, and draws into it.

{{code examples/demo/panels.py#somites}}

`c.axes()` adds axes inside the theme's default margins, which leave room for ordinary tick labels and an axis label. If something doesn't fit, the build [says so](#build). The panel never sets a font, a font size or a line width; those come from the theme.

While you work on one panel, render it by itself at the size it will have in the figure:

```python
somites.save("somites.svg", w=1.7, h=1.8)
```

{{figure somites --native | `somites` alone at 1.7 × 1.8 in}}

:::aside plain functions
Any function `f(w, h)` that returns a matplotlib figure of that size works as a panel, with no decorator and no polyplot import. The demo's `calibration` is one. Existing plotting code can join a figure as it is.
:::