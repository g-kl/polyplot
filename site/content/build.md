`fig.build()`, or `polyplot build figure.py` from the shell, renders every panel, nests them into one svg, runs the checks, and writes the svg, pdf and png. The demo prints:

```
polyplot  imgs/demo.svg  6.50 x 3.60 in  7 rendered, 0 cached, 1 svg files  (2.4 s)
  warn   time_map  empty margin (in): bottom 0.16
  wrote  demo.svg, demo.pdf, demo.png
```

The warning is the space left under c's colorbar, which sits level with b's key. It's kept on purpose so the overlay below has something to show.

When a panel breaks one of the rules, the report says which panel and why. Here, from a panel with a 5 pt axis label and a title:

```
polyplot  tiny.svg  6.50 x 1.90 in  1 rendered, 0 cached  (0.3 s)
  error  somites  5 pt text under the 6 pt floor: 'stage'
  warn   somites  axes title 'somites'
  wrote  tiny.svg, tiny.pdf, tiny.png
```

Errors raise `pp.CheckError` after the files are written, so you can still look at them; warnings don't stop the build. `pp.Figure(..., strict=False)`, or `--no-strict`, reports errors without raising. The full list is under [checks](#checks).

The error you'll hit most is a label that doesn't fit. Each panel is clipped at its edges, so long category names in the default margins get cut off, and the build says where:

```
  error  pathways  cut off at the left edge by 0.25 in: 'Wnt signaling', 'Notch signaling', 'FGF signaling' (needs more left margin)
```

`c.axes(margins=(0.75, 0.30, 0.06, 0.12))` gives them room.

### overlay

```
polyplot build figure.py --overlay
```

also writes `demo.overlay.png`, which draws the layout over the figure:

{{figure demo_overlay --wide | Magenta frames are cells, dashed cyan boxes are axes, and the crosses are letter anchors. An empty margin over 0.12 in (dead space) is shaded magenta, like the strip under c's colorbar.}}

### iterating

Building the whole figure takes a few seconds. When you're working on one panel, there are faster ways:

```
polyplot build figure.py --cache              # reuse panels whose code, size and theme are unchanged
polyplot build figure.py --panel volcano      # redraw one panel, reuse the rest
polyplot watch figure.py --overlay --serve 8765   # rebuild on every save, preview at http://127.0.0.1:8765/
```

The cache keys each panel on its own source code. Editing `volcano` redraws only `volcano`. Editing something many panels share, like `data.py` or the palettes at the top of `panels.py`, redraws all of them. If a panel reads a file, `c.depends_on(path)` makes it redraw when the file changes.
