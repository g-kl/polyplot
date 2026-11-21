Schematics and cartoons are often easier to make elsewhere (biorender, illustrator, etc.). Add a preexisting svg with `pp.svg_file`:

```python
embryo = pp.svg_file("assets/mouse_embryo.svg", h=1.8)
```

The path is relative to the file that calls `svg_file`, not to wherever you run python from. The result is a panel like any other: it goes in a row, gets a letter, and can sit inside a box.

### its size

This svg in its natural form is too big for a 1.8 in row. `h=1.8` scales it to 1.8 in tall and keeps its shape, so it comes out 1.3 in wide. `w=` does the same from the width.

Without `h=`, polyplot still shrinks it to the row height, but warns:

```
polyplot  native.svg  6.50 x 1.90 in  3 rendered, 0 cached, 1 svg files  (1.1 s)
  warn   mouse_embryo  svg scaled by 0.240 to fit its 1.300 x 1.800 in cell; font sizes not guaranteed (svg_file(..., h=) sets the size)
```

Scaling a drawing scales its text too, hence the warning. This cartoon has no text, so it's harmless here.

:::aside making cartoons/diagrams in python
For a schematic you'd rather draw in python, `@pp.svg_panel` gives a canvas with `s.rect`, `s.arrow`, `s.text`, `s.image` and `s.panel`. See [panels and the canvas](#canvas).
:::
