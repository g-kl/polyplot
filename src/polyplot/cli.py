"""Command line: polyplot build | watch | check."""
import argparse
import runpy
import sys
from pathlib import Path

from . import checks, figure


def run_script(script, overrides) -> int:
    """Run a figure script as __main__ with build overrides; build any figure it never built."""
    script = Path(script).resolve()
    figure.OVERRIDES.clear()
    figure.OVERRIDES.update(overrides)
    figure.BUILT.clear()
    sys.path.insert(0, str(script.parent))
    argv = sys.argv
    sys.argv = [str(script)]
    try:
        ns = runpy.run_path(str(script), run_name="__main__")
        if not figure.BUILT:
            figs = [v for v in ns.values() if isinstance(v, figure.Figure)]
            if not figs:
                print(f"{script.name}: no Figure built or defined", file=sys.stderr)
                return 2
            for f in figs:
                f.build()
    except figure.CheckError:
        return 1
    finally:
        sys.argv = argv
        sys.path.remove(str(script.parent))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="polyplot")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="run a figure script")
    b.add_argument("script")
    b.add_argument("--force", action="store_true", help="re-render every panel")
    b.add_argument("--cache", action="store_true", help="reuse panels whose sources are unchanged")
    b.add_argument("--panel", action="append", default=[], help="re-render this panel (implies --cache for the rest)")
    b.add_argument("--overlay", action="store_true", help="also write <name>.overlay.png")
    b.add_argument("--no-strict", action="store_true", help="do not fail on check errors")

    w = sub.add_parser("watch", help="rebuild a figure script whenever its sources change")
    w.add_argument("script")
    w.add_argument("--overlay", action="store_true")
    w.add_argument("--serve", type=int, nargs="?", const=8765, default=None, metavar="PORT")
    w.add_argument("--interval", type=float, default=0.5)

    c = sub.add_parser("check", help="check any svg: width, tab colours, unconverted text")
    c.add_argument("svg", nargs="+")
    c.add_argument("--page-w", type=float, default=6.5)

    a = p.parse_args(argv)
    if a.cmd == "build":
        ov = {"force": a.force, "cache": a.cache or bool(a.panel), "only": tuple(a.panel),
              "overlay": a.overlay}
        if a.no_strict:
            ov["strict"] = False
        return run_script(a.script, ov)
    if a.cmd == "watch":
        from .watch import watch
        return watch(a.script, overlay=a.overlay, serve=a.serve, interval=a.interval)
    if a.cmd == "check":
        code = 0
        for path in a.svg:
            fs = checks.check_svg(path, a.page_w)
            print(checks.report(fs, header=f"polyplot check  {path}") if fs else f"polyplot check  {path}  ok")
            code |= any(f.level == "error" for f in fs)
        return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
