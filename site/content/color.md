The demo's palettes are defined once, at the top of `panels.py`, and every panel takes its colors from that:

{{code examples/demo/panels.py#L9-L13}}

`pp.palette(role, colors)` registers a palette under a name and returns it unchanged. It raises right away if any color is from tab10 or tab20, and the build warns when two roles share most of their colors, e.g. if "condition" and "method" used the same reds and blues.

### color-vision check

`pp.cvd_report(colors)` gives, for normal vision and for simulated protanopia, deuteranopia and tritanopia, the closest pair of colors and how far apart they are in CIEDE2000. Below about 10, two colors are hard to tell apart. For the demo's cell-type palette:

```python
>>> pp.cvd_report(TYPE)
{'normal': (22.1, '#40ADA6', '#1C6F68'),
 'protan': (7.0, '#40ADA6', '#A39D92'),
 'deutan': (12.0, '#40ADA6', '#9C74B4'),
 'tritan': (13.3, '#9C74B4', '#A39D92')}
```

### neutrals

`pp.INK` (`#222222`), `pp.MUTED` (`#8a8a8a`), `pp.GREY` (`#c9c9c9`) and `pp.BACKDROP` (`#e9e9ec`) are the greys the theme itself uses. The volcano plot draws its background genes in `pp.GREY` and the fitted line in panel d uses it too.

Colormaps such as viridis are fine. The tab check looks for tab10 and tab20 colors in fills and strokes, and in embedded images when they cover more than a few pixels.
