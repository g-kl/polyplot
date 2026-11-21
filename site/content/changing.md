If you don't like my presets you can change them in a few different ways:

```python
pp.set_theme("standard")                          # a preset, for everything built after this line
pp.set_theme(fs_label=8, letter_case="upper")     # change fields of the current theme
fig = pp.Figure("imgs/demo", theme=pp.get_theme().replace(page_w=7.0))   # one figure only
```

Put `set_theme` at the top of `figure.py`, before anything is built. Panels read the theme through `c.theme` (`c.theme.fs_key`, `c.theme.ink`), so a panel that takes its sizes from there follows the change too. Changing the theme also invalidates the panel cache, so everything is redrawn.

For plotting outside a polyplot figure, such as a notebook, `pp.use_style()` applies the same look to matplotlib globally, and `with pp.style(): ...` applies it inside a block.

### fonts

`font` takes any family matplotlib can find. That includes fonts installed on your system, and font files you register yourself:

```python
pp.set_theme(font="Helvetica")                    # installed on this machine
pp.set_theme(font=pp.add_font("fonts/Inter-Regular.otf", "fonts/Inter-Bold.otf"))
```

`pp.add_font` registers the files (paths relative to the calling file) and returns the family name. Pass the bold face too, or bold text such as panel letters falls back to the regular weight.

Math keeps Computer Modern unless you change `mathtext`. The options are matplotlib's: `"cm"` (the default), `"stixsans"` and `"dejavusans"`, or `"custom"` to set math in your own font. `"custom"` needs the font's italic face, since variables are italic.

Because text ends up as outlines, the font only needs to be installed where the figure is built. Your coauthors and the journal don't need it.

DejaVu Sans ships with matplotlib, so this works anywhere:

```python
pp.set_theme(font="DejaVu Sans", mathtext="dejavusans", letter_case="upper", letter_size=14)
```

{{figure restyled --wide | The demo with only those four settings changed; the panels and layout are untouched. The letters are 14 pt because at the default 16 pt the capital G and H touch their top tick labels.}}

### letters

| field | default | for example |
|---|---|---|
| `letter_case` | `"lower"` | `"upper"` gives A, B, C |
| `letter_format` | `"{}"` | `"({})"` gives (a); `"{}."` gives a. |
| `letter_size` | `16` | `12`, in pt |
| `letter_weight` | `"bold"` | `"normal"` |
| `letter_font` | `None`, meaning the theme font | `"DejaVu Sans"`, or a name from `pp.add_font` |
| `letter_color` | `#222222` | |
| `letter_inset` | `(0.03, 0.03)` | inches in from the cell's top-left corner |
| `letter_offset` | `(0, 0)` | a nudge applied to every letter, inches |

`fig.nudge` matches a letter in either case, so `fig.nudge("f", ...)` keeps working after a switch to capitals. A letter set explicitly with `.at(letter="x")` is printed exactly as written.

:::key wider letters need room
A letter shares the panel's top-left corner with the top tick label, which starts about 0.2 in from the left edge. At 16 pt a bold "g" is 0.11 in wide, "G" 0.13 in and "(g)" 0.27 in. Capitals fit at a slightly smaller size. Brackets don't, so give the panels a larger top margin, which drops the first tick label below the letter, or nudge the letters that collide. The [overlay](#build) shows where each letter is anchored.
:::

### boxes

Every box takes its look from the theme's `box_*` fields. Set them with `set_theme` for every box, or pass them to `pp.box` without the prefix to change one:

```python
pp.set_theme(box_color=pp.MUTED, box_lw=0.5)                 # every box
pp.box("benchmark", [heldout, calibration], color=pp.MUTED)  # this box only
```

| field | default | |
|---|---|---|
| `box_color`, `box_title_color` | `#222222` | the border and the title |
| `box_lw` | 0.7 | border width (pt) |
| `box_title_size` | 7.5 | pt |
| `box_corner_pt` | 4 | corner radius (pt) |
| `box_title_gap_pt` | 10 | break in the border around the title, beyond the title's width (pt) |
| `box_pad` | (0.045, 0.04, 0.045, 0.10) | border to contents: left, bottom, right, top (in) |
| `box_inset` | 0.025 | border in from the box's cell (in) |
| `box_letter_gutter` | 0.24 | room left of the border for a lettered box's letter (in) |

### sizes and spacing

| field | default | |
|---|---|---|
| `fs_label`, `fs_tick`, `fs_key`, `fs_text` | 7, 6.5, 6.5, 7 | axis labels, tick labels, keys, other text (pt) |
| `axes_lw`, `line_lw`, `marker_size` | 0.6, 1.0, 3.0 | pt |
| `margins` | (0.40, 0.30, 0.06, 0.12) | default axes margins: left, bottom, right, top (in) |
| `page_w`, `page_pad` | 6.5, 0.05 | in |
| `row_gap`, `col_gap` | 0, 0 | space between rows and between panels (in) |
| `font_floor` | 6.0 | smallest allowed text (pt) |
| `dead_space` | 0.12 | largest empty margin before a warning (in) |
| `png_dpi`, `raster_dpi` | 300, 300 | |

The rest, including the key geometry, is in [`theme.py`](https://github.com/g-kl/polyplot/blob/main/src/polyplot/theme.py).
