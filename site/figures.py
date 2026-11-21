#!/usr/bin/env python
"""Draw the pictures the docs show, from examples/demo, into docs/assets/figures/.

    python site/figures.py          (or: python site/build.py --figures)

Every picture is built by polyplot from the demo's own code, so the page shows exactly what
the tutorial's code makes. Builds go to site/.cache/ (gitignored); only the files the page
uses are copied out.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEMO = ROOT / "examples" / "demo"
CACHE = HERE / ".cache"
OUT = ROOT / "docs" / "assets" / "figures"


def main():
    sys.path.insert(0, str(DEMO))
    import polyplot as pp
    import figure as demo
    from panels import somites, time_map, types_map

    OUT.mkdir(parents=True, exist_ok=True)

    def keep(name, as_name=None):
        shutil.copyfile(CACHE / name, OUT / (as_name or name))
        print(f"  docs/assets/figures/{as_name or name}")

    print("drawing the docs figures")
    demo.fig.build(CACHE / "demo", overlay=True, quiet=True)
    keep("demo.svg")
    keep("demo.png")
    keep("demo.overlay.png", "demo_overlay.png")

    somites.save(CACHE / "somites.svg", w=1.7, h=1.8)
    keep("somites.svg")

    first = pp.Figure(CACHE / "row1", formats=("svg",))
    first.row([demo.embryo, types_map, time_map, somites], h=1.8)
    first.build(quiet=True)
    keep("row1.svg")

    pp.set_theme(font="DejaVu Sans", mathtext="dejavusans", letter_case="upper", letter_size=14)
    try:
        demo.fig.build(CACHE / "restyled", quiet=True)
    finally:
        pp.set_theme("compact")
    keep("restyled.svg")


if __name__ == "__main__":
    main()
