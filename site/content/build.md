`fig.build()` renders every panel, nests them into one svg, runs the checks, and writes the svg, pdf and png. The demo prints:

```
polyplot  imgs/demo.svg  6.50 x 3.60 in  7 rendered, 0 cached, 1 svg files  (2.4 s)
  warn   time_map  empty margin (in): bottom 0.16
  wrote  demo.svg, demo.pdf, demo.png
```

The warning is that there is dead space left under c's colorbar. I'm okay with that.

The report will say if there if the checks we run find anything weird. Here, from a panel with a 5 pt axis label and a title:

```
polyplot  tiny.svg  6.50 x 1.90 in  1 rendered, 0 cached  (0.3 s)
  error  somites  5 pt text under the 6 pt floor: 'stage'
  warn   somites  axes title 'somites'
  wrote  tiny.svg, tiny.pdf, tiny.png
```

The full list of things we check is in [checks](#checks). The main ones are for things where labels get cut off, text too small, colors reused, deadspace, and things like this.

### overlay

We can also generate these overlays to see what the layout looks like and if there are issues. In this case we have our little deadspace block.

```
polyplot build figure.py --overlay
```

also writes `demo.overlay.png`, which draws the layout over the figure:

{{figure demo_overlay --wide | Magenta frames are cells, dashed cyan boxes are axes, and the crosses are letter anchors. Any empty margin over 0.12 in is shaded magenta, like the strip under c's colorbar.}}

### iterating

you don't have to build the whole figure everytime. you can build in the following ways:

```
polyplot build figure.py --cache              # reuse panels whose code, size and theme are unchanged
polyplot build figure.py --panel volcano      # redraw one panel, reuse the rest
polyplot watch figure.py --overlay --serve 8765   # rebuild on every save, preview at http://127.0.0.1:8765/
```

The cache keys each panel on its own source code. Editing `volcano` redraws only `volcano`. Editing something many panels share, like `data.py` or the palettes at the top of `panels.py`, redraws all of them. If a panel reads a file, `c.depends_on(path)` makes it redraw when the file changes.
