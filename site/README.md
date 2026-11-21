# site

The docs: one page, read top to bottom, built from markdown into `docs/` at the repo root. GitHub Pages serves `docs/` from the `main` branch (Settings → Pages → Deploy from a branch → `main`, `/docs`). The build and the look are adapted from the linfo notes.

From the repo root, with `pip install -e ".[docs]"`:

```
python site/build.py                 # build docs/index.html
python site/build.py --figures       # first redraw docs/assets/figures/ from examples/demo
python site/build.py --serve         # serve docs/ at http://127.0.0.1:8765/, rebuild on save
python site/build.py --check         # fail on a broken reference or a missing figure
```

The output is committed, because Pages serves the repo as it is. Rebuild and commit `docs/` after editing anything here or in `examples/demo/`.

## layout

| path | what it is |
|---|---|
| `nav.yaml` | section order, titles, blurbs; the only place the outline lives |
| `content/*.md` | the prose, one file per section |
| `content/_summary.md` | the standfirst above the contents |
| `figures.py` | builds every picture the page shows from `examples/demo`, into `docs/assets/figures/` |
| `templates/` | jinja: `base.html`, `index.html`, `_nav.html` |
| `static/` | `tokens.css` (every color and size), `site.css` (layout and type, no hex values), `pygments.css`, `site.js`, the LM Sans woff2 pair |
| `build.py` | markdown to the one page |

A new section is one entry in `nav.yaml` and one file in `content/`. The title in `nav.yaml` is the section's heading, so a content file starts at `###`, and its anchor is the file stem (`letters.md` is `#letters`).

## writing

Ordinary markdown, one line per paragraph, plus:

```
{{figure demo --wide | caption}}               docs/assets/figures/demo.svg or .png
{{figure somites --native | caption}}          shown at a fixed 150 px per inch
{{code examples/demo/panels.py#somites}}       a function or class, pulled from the source
{{code examples/demo/figure.py}}               a whole file
{{code examples/demo/panels.py#L9-L13}}        a line range

:::aside label        a remark; floats into the margin on a wide screen
:::key label          a boxed claim; about one per section
:::detail title       a collapsed digression
```

`{{code}}` snippets come from the real files at build time and link to them on GitHub, so the tutorial can't drift from the demo. A line range is the exception: if lines move, `--check` only notices when the range falls off the end of the file, so prefer a symbol.

A missing figure renders as a labeled frame and is listed by the build; `--check` fails on it.
