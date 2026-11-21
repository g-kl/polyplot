
In the lineage-inpainting project, I came up with a strategy for making sophisticated, beautiful figures. Below, I'll include my figure making guidelines. Rather than me explaining the exact workflow, you can read through the analysis/figures/ examples.

One thing I realize that there are many plotting libraries in python, e.g. matplotlib and seaborn, and many fancier things like rust and GPU-based alternatives. But something that is clearly lacking is a tool for making these big multipanel publication ready figures.

Do you think there is a clean sort of library we could develop which will help make the construction of these things easier, rather than having these huge behemoth figure generating scripts rewritten for every project?

This should carry my strong visual style and opinions. Here are the guidelines:
- compute in python, assemble svg directly or with html (since MPL arrangements can be tricky)
- have a figure/ subfolder
- have a figure/numerical_results/ subfolder 
- write plots to figure/imgs/
- have a set of scripts which computes everything
- have a separate set of scripts which will load from numerical results and make plots and assemble, then save to imgs
- it is often helpful to have a style file with all the configs.
- figures should be within page size (max width 6.5)
- figure/ has a top level concept.md where the top of the file explains the idea of the figure, and the bottom half explains which files implement what, and where source data for the figure comes from. should be lowercase, informal, not too verbose, minimal formatting.
- font should be Computer Modern Sans or Latin Modern Sans, and readable. nothing lower than 6, unless absolutely necessary.
- color palettes: never ever use the tab10 or tab20 defaults. don't reuse color palettes for different settings.
- avoid plot titles unless necessary for clarity. try to keep axes labels concise.
- latex render any math
- minimal dead/white space

code details:
- minimal narration/exposition in the comments -- just describe what the code does. no comments saying "this is what we want to see" or "this is why we don't do this other thing". no caveats, no interpretation, no result description.
- try to avoid script bloat, import from elsewhere when possible, specify imports/dependent code in the concept.md
- add the imgs/ folder to the gitignore
- do not use the 80 character line splitting (let it autowrap) in the concept.md or other explanatory text.
- panel labelling code is in utils/ and fonts are in fonts/.
# implementation

polyplot is a python package (src layout) that only covers styling and assembly: panels are matplotlib (or hand-drawn svg) drawn at the exact size the layout assigns, text as paths, nested into one master svg, exported to pdf/png, and checked against the rules above. it says nothing about folder structure or where numbers come from. install with `pip install -e .[dev]`; the conda env is `polyplot` (python 3.13).

## files
- `src/polyplot/theme.py`: the `Theme` dataclass (fonts, sizes, line widths, margins, page width, letter case / format / font / weight, box style, check thresholds), the `compact` and `standard` presets, rc mapping (incl. `mathtext="custom"`), `set_theme` / `use_style` / `style()`.
- `src/polyplot/fonts.py` + `src/polyplot/fonts/`: latin modern sans and cmu serif with their licences, registered with matplotlib on first use; `add_font` for any other font file.
- `src/polyplot/panel.py`: `@pp.panel` (Canvas with inch boxes, key, cbar, allow_small, depends_on), `@pp.svg_panel` (SvgCanvas), `pp.svg_file` (native size, or scaled to `h=` / `w=`), plain `f(w, h) -> Figure` callables, the save-time checks (cut-off content, font floor, titles, bare math), and the on-disk panel cache keyed on each panel's own source.
- `src/polyplot/layout.py`: row / col / grid / box / group / gap nodes, inch size resolution (fixed widths kept, `None` shares the rest, an svg taller than its row takes its scaled width), letter slots and auto lettering in the theme's case. pure geometry, no rendering.
- `src/polyplot/figure.py`: `Figure` — resolves the layout, renders panels, composes the master, runs checks, exports, writes the overlay.
- `src/polyplot/compose.py`: master svg, nesting with automatic id prefixes, svg length parsing.
- `src/polyplot/svgtext.py`: text as glyph paths, panel letters on a shared baseline, fieldset box borders.
- `src/polyplot/export.py`: cairosvg pdf/png, ghostscript pdf version downgrade, copy_to.
- `src/polyplot/checks.py`: tab10/tab20 scan (vector + embedded rasters), page width, dead space per cell, palette reuse, report formatting, standalone svg check.
- `src/polyplot/palettes.py`: neutrals, the palette role registry, tab lists, cvd simulation and ciede2000.
- `src/polyplot/mpl.py`: despine, bare, key, cbar, window, repel, scale_axis, boxes, fmt.
- `src/polyplot/watch.py`, `src/polyplot/cli.py`: `polyplot build | watch | check`.
- `examples/demo`: the one synthetic figure (rng data): a cartoon svg top left, seven panels, two boxes. it is also the tutorial. `examples/*/imgs/` is gitignored.
- `site/`: the docs source (markdown, templates, css adapted from the linfo notes, `figures.py` drawing the pictures from the demo); `site/build.py` writes `docs/`, which github pages serves from main. `docs/assets/figures/` also holds the readme previews.
- `tests/`: geometry, svg nesting, panel checks, cache, color checks, end-to-end builds, the demo, cli.

## where things came from (pool-and-split)
- `utils/svg_assembly.py` -> compose.py, export.py (ids are now prefixed automatically; inches at the api, points inside).
- `utils/figure_labels.py` -> svgtext.py (bounds now skip closepoly vertices, which used to shift anchored text by the side bearing).
- the ten `apply_rc` copies in `analysis/figures/*/style.py` -> theme.py.
- `tbx5/config.py` `figure` / `save` / `key` / `hcbar` / `window` / `repel` -> panel.py Canvas and mpl.py.
- `grid_summary/style.py` `scale_axis`, `perturb/plot_gnomad_box.py` boxes -> mpl.py.
- `utils/palettes.py` neutrals and the one-color-per-concept idea -> palettes.py.

## run
    pytest
    polyplot build examples/demo/figure.py --overlay
    polyplot watch examples/demo/figure.py --overlay --serve 8765
    python site/build.py --figures --serve
