#!/usr/bin/env python
"""Build the docs into docs/, which github pages serves from the main branch.

    python site/build.py                build the page
    python site/build.py --figures      redraw docs/assets/figures/ from examples/demo first
    python site/build.py --serve        build, serve docs/ at http://127.0.0.1:8765/, rebuild on save
    python site/build.py --check        fail on a broken reference or a missing figure

The site is one page. content/*.md is one file per section; the build concatenates them in
nav.yaml order into docs/index.html. Adapted from the linfo notes build.

Content files are ordinary markdown plus:

    {{figure demo --wide | a caption}}               docs/assets/figures/demo.svg (or .png)
    {{figure somites --native | a caption}}          shown at a fixed 150 px per inch
    {{code examples/demo/panels.py#somites | caption}}   a function or class, from the source
    {{code examples/demo/figure.py}}                 a whole file
    {{code examples/demo/figure.py#L4-L9}}           a line range

    :::aside label        a remark; floats into the margin on a wide screen
    :::key label          a boxed claim the skimmer should stop on
    :::detail title       a collapsed digression
"""
from __future__ import annotations

import argparse
import ast
import html
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown import Markdown
from markdown.extensions import Extension
from markdown.preprocessors import Preprocessor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "docs"
ASSETS = OUT / "assets"
FIGURES = ASSETS / "figures"
CONTENT = HERE / "content"
SUMMARY = CONTENT / "_summary.md"
STATIC = HERE / "static"
TEMPLATES = HERE / "templates"
NAV = HERE / "nav.yaml"

SITE = {
    "title": "polyplot",
    "tagline": "multipanel publication figures from matplotlib panels",   # meta description only
    "repo": "https://github.com/g-kl/polyplot",
}
CODE_URL = SITE["repo"] + "/blob/main/"
FIGURE_EXTS = (".svg", ".png")
NATIVE_PX_PER_IN = 150
PNG_DPI = 300


# ---------------------------------------------------------------------------- nav

@dataclass
class Section:
    slug: str
    title: str
    file: Path
    blurb: str = ""
    children: list = field(default_factory=list)


def load_nav() -> list[dict]:
    """[{part, pages: [Section]}] in reading order."""
    parts = []
    for item in yaml.safe_load(NAV.read_text()):
        pages = [Section(Path(e["file"]).stem, e["title"], CONTENT / e["file"],
                         e.get("blurb") or "") for e in item["pages"]]
        parts.append({"part": item["part"], "pages": pages})
    return parts


# ---------------------------------------------------------------------------- markdown

@dataclass
class Context:
    errors: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    page: str = ""

    def fail(self, msg):
        self.errors.append(f"{self.page}: {msg}")


_FENCE = re.compile(r"^:::[ \t]*(\w+)[ \t]*(.*?)[ \t]*$")
_CLOSE = re.compile(r"^:::[ \t]*$")
_DIRECTIVE = re.compile(r"^\{\{[ \t]*(\w+)[ \t]+(.*?)[ \t]*\}\}[ \t]*$")


class Blocks(Preprocessor):
    """::: blocks, rewritten into html with markdown="1" so their insides still render."""

    def __init__(self, md, ctx):
        super().__init__(md)
        self.ctx = ctx

    def run(self, lines):
        out, i = [], 0
        while i < len(lines):
            m = _FENCE.match(lines[i])
            if not m or _CLOSE.match(lines[i]):
                out.append(lines[i])
                i += 1
                continue
            kind, arg = m.groups()
            body = []
            i += 1
            while i < len(lines) and not _CLOSE.match(lines[i]):
                body.append(lines[i])
                i += 1
            i += 1
            label = html.escape(arg)
            if kind == "aside":
                head = f'<p class="aside-label">{label}</p>' if arg else ""
                out += ['<aside class="aside" markdown="1">', head, *body, "</aside>", ""]
            elif kind == "key":
                head = f'<p class="key-label">{label}</p>' if arg else ""
                out += ['<div class="key" markdown="1">', head, *body, "</div>", ""]
            elif kind == "detail":
                out += ['<details class="detail" markdown="1">',
                        f"<summary>{label or 'more'}</summary>", *body, "</details>", ""]
            else:
                self.ctx.fail(f"unknown ::: block {kind!r}")
        return out


class Directives(Preprocessor):
    """{{figure ...}} and {{code ...}} on a line of their own, stashed so markdown leaves them be."""

    def __init__(self, md, ctx):
        super().__init__(md)
        self.ctx = ctx

    def run(self, lines):
        out = []
        for line in lines:
            m = _DIRECTIVE.match(line)
            if not m:
                out.append(line)
                continue
            kind, arg = m.groups()
            fn = getattr(self, f"_{kind}", None)
            if fn is None:
                self.ctx.fail(f"unknown directive {kind!r}")
                out.append(line)
                continue
            target, _, caption = arg.partition("|")
            out.append(self.md.htmlStash.store(fn(target.strip(), caption.strip())))
        return out

    def _figure(self, target, caption):
        slug, *flags = target.split()
        cls = " ".join(["figure", *(f.lstrip("-") for f in flags)])
        cap = f"<figcaption>{caption}</figcaption>" if caption else ""
        for ext in FIGURE_EXTS:
            path = FIGURES / f"{slug}{ext}"
            if path.is_file():
                src = f"assets/figures/{slug}{ext}"
                size = _native_width(path) if "--native" in flags else ""
                alt = html.escape(re.sub(r"<[^>]+>", "", caption))
                return (f'<figure class="{cls}"><a href="{src}">'
                        f'<img src="{src}" alt="{alt}"{size}></a>{cap}</figure>')
        self.ctx.missing.append((slug, self.ctx.page))
        return (f'<figure class="slot slot-figure"><div class="slot-frame">'
                f'<span class="slot-kind">figure</span><span class="slot-name">{slug}</span>'
                f'<span class="slot-hint">python site/build.py --figures</span></div>{cap}</figure>')

    def _code(self, target, caption):
        try:
            ref = resolve_code(target)
        except CodeRefError as e:
            self.ctx.fail(str(e))
            return f'<p class="broken-block">{html.escape(str(e))}</p>'
        return code_html(ref, caption)


def _native_width(path):
    if path.suffix == ".png":
        from PIL import Image
        with Image.open(path) as im:
            w = im.size[0] / PNG_DPI
    else:
        from polyplot import compose
        w = compose.native_size(compose.parse(path))[0]
    return f' width="{round(w * NATIVE_PX_PER_IN)}"'


class _Ext(Extension):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx

    # After normalize_whitespace (30), which strips the stash's placeholder markers, and
    # before fenced_code (25) and md_in_html (20), which must see the blocks' html.
    def extendMarkdown(self, md):
        md.preprocessors.register(Blocks(md, self.ctx), "pp_blocks", 29)
        md.preprocessors.register(Directives(md, self.ctx), "pp_directives", 28)


def make_markdown(ctx):
    def slugify(value, sep):
        base = re.sub(r"[^\w\s-]", "", value.lower()).strip()
        return f"{Path(ctx.page).stem}-" + re.sub(r"[\s_-]+", sep, base)

    return Markdown(
        extensions=["fenced_code", "codehilite", "tables", "attr_list", "md_in_html",
                    "sane_lists", "toc", _Ext(ctx)],
        extension_configs={"codehilite": {"css_class": "hl", "guess_lang": False},
                           "toc": {"slugify": slugify}})


# ---------------------------------------------------------------------------- code refs

class CodeRefError(ValueError):
    pass


@dataclass
class CodeRef:
    path: str
    start: int
    end: int
    src: str
    whole: bool


def resolve_code(target) -> CodeRef:
    """``path``, ``path#Name``, ``path#Class.method`` or ``path#L3-L9`` in the repo."""
    rel, _, anchor = target.partition("#")
    file = ROOT / rel
    if not file.is_file():
        raise CodeRefError(f"{rel} does not exist")
    lines = file.read_text().splitlines()
    if not anchor:
        start, end = 1, len(lines)
    elif m := re.fullmatch(r"L(\d+)(?:-L(\d+))?", anchor):
        start = int(m.group(1))
        end = int(m.group(2) or start)
        if not 1 <= start <= end <= len(lines):
            raise CodeRefError(f"{target}: lines out of range (file has {len(lines)})")
    else:
        node = _find(ast.parse("\n".join(lines)), anchor.split("."))
        if node is None:
            raise CodeRefError(f"{target}: no {anchor} in {rel}")
        start = min([node.lineno] + [d.lineno for d in node.decorator_list])
        end = node.end_lineno
    while end > start and not lines[end - 1].strip():
        end -= 1
    return CodeRef(rel, start, end, "\n".join(lines[start - 1:end]) + "\n", not anchor)


def _find(tree, names):
    scope = tree.body
    node = None
    for name in names:
        node = next((n for n in scope if isinstance(n, (ast.FunctionDef, ast.ClassDef,
                                                         ast.AsyncFunctionDef))
                     and n.name == name), None)
        if node is None:
            return None
        scope = node.body
    return node


def code_html(ref: CodeRef, caption: str) -> str:
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import get_lexer_for_filename

    fmt = HtmlFormatter(cssclass="hl", linenos="inline", linenostart=ref.start)
    body = highlight(ref.src, get_lexer_for_filename(ref.path), fmt)
    url = CODE_URL + ref.path + ("" if ref.whole else f"#L{ref.start}-L{ref.end}")
    label = ref.path if ref.whole else f"{ref.path}, lines {ref.start}-{ref.end}"
    cap = f"<p>{caption}</p>" if caption else ""
    return (f'<figure class="codeblock">{cap}{body}'
            f'<figcaption><a href="{url}">{html.escape(label)}</a></figcaption></figure>')


# ---------------------------------------------------------------------------- build

def write(path: Path, text: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode()
    if path.exists() and path.read_bytes() == data:
        return False
    path.write_bytes(data)
    return True


def copy(src: Path, dst: Path) -> None:
    if dst.exists() and dst.read_bytes() == src.read_bytes():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def build() -> Context:
    ctx = Context()
    parts = load_nav()
    md = make_markdown(ctx)

    summary = ""
    if SUMMARY.is_file():
        ctx.page = SUMMARY.name
        md.reset()
        summary = md.convert(SUMMARY.read_text())

    body = []
    for part in parts:
        for s in part["pages"]:
            ctx.page = s.file.name
            if not s.file.is_file():
                ctx.fail("named in nav.yaml but does not exist")
                continue
            md.reset()
            body.append(f'<h2 id="{s.slug}">{s.title}</h2>')
            if s.blurb:
                body.append(f'<p class="lede">{s.blurb}</p>')
            body.append(md.convert(s.file.read_text()))

    env = Environment(loader=FileSystemLoader(TEMPLATES), undefined=StrictUndefined,
                      trim_blocks=True, lstrip_blocks=True, autoescape=False)
    write(OUT / "index.html", env.get_template("index.html").render(
        site=SITE, nav=parts, summary=summary, body="\n".join(body)))
    write(OUT / ".nojekyll", "")
    for src in sorted(STATIC.rglob("*")):
        if src.is_file():
            copy(src, ASSETS / src.relative_to(STATIC))
    return ctx


def report(ctx: Context, check: bool) -> int:
    print(f"built {OUT.relative_to(ROOT)}/index.html")
    for slug, page in ctx.missing:
        print(f"  missing figure {slug!r} in {page} (python site/build.py --figures)")
    for e in ctx.errors:
        print(f"  error: {e}", file=sys.stderr)
    return 1 if check and (ctx.errors or ctx.missing) else 0


def serve(port: int) -> None:
    """Serve docs/ and rebuild when anything under site/ or examples/demo/ changes."""
    import functools
    import http.server
    import threading
    import time

    class Handler(http.server.SimpleHTTPRequestHandler):
        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, *args):
            pass

    httpd = http.server.ThreadingHTTPServer(
        ("127.0.0.1", port), functools.partial(Handler, directory=str(OUT)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    print(f"serving http://127.0.0.1:{port}/  (ctrl-c to stop)")

    watched = [CONTENT, STATIC, TEMPLATES, NAV, ROOT / "examples" / "demo"]

    def stamp():
        files = []
        for w in watched:
            files += [w] if w.is_file() else [p for p in w.rglob("*") if p.is_file()
                                               and "imgs" not in p.parts
                                               and "__pycache__" not in p.parts]
        return {str(p): p.stat().st_mtime for p in files}

    last = stamp()
    try:
        while True:
            time.sleep(0.4)
            now = stamp()
            if now != last:
                last = now
                print("change detected, rebuilding")
                try:
                    report(build(), check=False)
                except Exception as e:                      # keep serving
                    print(f"build failed: {type(e).__name__}: {e}", file=sys.stderr)
    except KeyboardInterrupt:
        print("\nstopped")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--figures", action="store_true", help="redraw the figures first")
    ap.add_argument("--serve", action="store_true", help="serve docs/ and rebuild on save")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--check", action="store_true", help="fail on errors or missing figures")
    args = ap.parse_args()
    if args.figures:
        import figures
        figures.main()
    code = report(build(), args.check)
    if args.serve:
        serve(args.port)
        return 0
    return code


if __name__ == "__main__":
    raise SystemExit(main())
