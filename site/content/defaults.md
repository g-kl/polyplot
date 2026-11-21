Below we go through `pp.Theme`, a frozen dataclass of named settings. These are the values of the default preset, `compact`.

### type

| | default | why |
|---|---|---|
| font | Latin Modern Sans, bundled with polyplot | i like it; matches latex |
| math | Computer Modern, via matplotlib's mathtext (`$\log_2$`) | latex |
| sizes | axis labels 7 pt, tick labels and keys 6.5 pt, box titles 7.5 pt | so we can read it lol |
| floor | nothing under 6 pt |  |
| text in the output | drawn as vector outlines, not as font references | the svg and pdf look the same in every viewer and need no fonts installed |
| titles | none | i think these are usually redundant with fig caption |
| letters | bold 16 pt lowercase, inside the top-left corner, bottom aligned | see [letters](#letters) |

### lines and marks

| | default |
|---|---|
| axes and ticks | 0.6 pt lines, 2 pt ticks pointing out, 2 pt between tick and label |
| spines | left and bottom only |
| data lines | 1 pt, round caps |
| markers | 3 pt; scatter points without edges |
| legends | no frame; `c.key` lays them out in inches with 2.4 pt swatches |
| colorbars | flat, no outline, short ticks (`c.cbar`) |
| boxes | 0.7 pt line, 4 pt rounded corners, title set into the top edge |

### color

| | default | why |
|---|---|---|
| ink | `#222222` for text, axes and ticks | slightly softer than pure black next to colored marks |
| default cycle | ink and greys | |
| forbidden | every tab10 and tab20 color | have some personality my friend |
| palettes | one per concept, registered by name | you shouldn't use the same color to mean two things |

### page and spacing

| | default | why |
|---|---|---|
| width | 6.5 in, with 0.05 in padding on each side | \textwidth |
| gaps | none between panels | spacing inside the panels instead |
| axes margins | 0.40 in left, 0.30 bottom, 0.06 right, 0.12 top | room for tick labels and an axis label at the default sizes |
| white space | any empty margin over 0.12 gives warning | no dead space ! |

### output

svg, pdf and png. The png, and anything drawn with `rasterized=True`, is 300 dpi. Panels are drawn on a transparent background and placed on a white page.

### presets

`compact`, the default. `standard` is for things where we don't have to be as space efficient (e.g. notes).
