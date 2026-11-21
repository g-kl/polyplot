### nodes

| node | does |
|---|---|
| `pp.row(children, h, w=[...])` | side by side; `w` has one entry per child, `None` to share what is left |
| `pp.col(children, h=[...], w)` | stacked; `h` has one entry per child |
| `pp.grid(rows, w=[...], h=[...])` | rows that share column widths, so columns line up |
| `pp.box(title, children, letter=False, **style)` | a rounded border with the title in its top edge; a list of children is a row; `style` overrides the theme's `box_*` fields for this box (`color=`, `lw=`, ...) |
| `pp.group(children)` | one letter for several panels |
| `pp.gap(w, h)` | empty space; `None` in a row is a flexible gap |

A plain list anywhere a node is expected is a row, and `None` is a flexible gap.

### sizes

- Inches throughout.
- A width of `None` shares the space left over after fixed widths.
- Fixed widths come from the row's `w=`, from `.at(w=)`, from a panel's own `size=`, or from an svg file's shape.
- Every panel in a row gets the row's height.
- An svg file taller than its row is scaled to the row height, with a warning that suggests setting `h=`.
- A row whose fixed widths don't fit is an error naming the row and the overflow.

### the figure

```python
fig = pp.Figure(out, theme=None, width=None, pad=None, formats=("svg", "pdf", "png"),
                panel_dir=None, pdf_version=None, copy_to=(), strict=True)
```

| | |
|---|---|
| `out` | output path without an extension, relative to the file that makes the figure |
| `theme` | a `Theme` or preset name; default the current theme |
| `width`, `pad` | override the theme's page width and padding |
| `panel_dir` | where rendered panels go, default `<out dir>/panels` |
| `pdf_version` | e.g. `"1.5"`: rewrite the pdf with ghostscript, for pdfTeX |
| `copy_to` | folders to copy the outputs into, such as a manuscript's figure directory |
| `strict` | raise `CheckError` when a check fails (after writing) |

`fig.row(...)`, `fig.grid(...)`, `fig.add(node)` and `fig.gap(h)` append to the figure; `fig.nudge(key, dx, dy)` moves a letter; `fig.build()` renders, checks and exports, and returns the paths written and the findings.
