"""Figure: rows of panels laid out on a page, rendered, composed, exported and checked."""
import json
import os
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from . import checks, compose, layout, svgtext
from .export import export, svg_to_png
from .panel import Cache, Finding, user_dir
from .theme import resolve

PT = compose.PT
OVERRIDES = {}
BUILT = []
OVERLAY_INK = "#e0218a"
OVERLAY_AXES = "#1aa3c8"


def _keys(slot):
    """What ``Figure.nudge`` can call a slot: its letter in either case, or a panel name."""
    return dict.fromkeys((slot.letter, slot.letter.lower(), slot.letter.upper(), *slot.names))


class CheckError(RuntimeError):
    def __init__(self, findings):
        self.findings = findings
        n = sum(f.level == "error" for f in findings)
        super().__init__(f"{n} check error(s):\n" + checks.report(
            [f for f in findings if f.level == "error"]))


@dataclass
class Result:
    svg: Path
    paths: list
    findings: list
    plan: object
    rendered: list


class Figure:
    """A page assembled from rows of panels.

    ``out`` is the output path without extension (relative paths resolve against the file
    that creates the Figure). Panels render to ``panel_dir`` (default ``<out dir>/panels``).
    """

    def __init__(self, out=None, *, theme=None, width=None, pad=None,
                 formats=("svg", "pdf", "png"), panel_dir=None, pdf_version=None, copy_to=(),
                 strict=True):
        self.base = user_dir()
        self.out = out
        self._theme = theme
        self.width, self.pad = width, pad
        self.formats = tuple(formats)
        self.panel_dir = panel_dir
        self.pdf_version = pdf_version
        self.copy_to = copy_to
        self.strict = strict
        self.children = []
        self.nudges = {}

    @property
    def theme(self):
        return resolve(self._theme)

    def row(self, children, h=None, w=None, gap=None, justify="start"):
        """Append a row; ``w`` lists child widths (None entries share the rest), ``h`` its height."""
        self.children.append(layout.row(children, h=h, w=w, gap=gap, justify=justify))
        return self

    def grid(self, rows, w=None, h=None, gap=None, row_gap=None):
        """Append rows that share column widths ``w``, with row heights ``h``."""
        self.children.append(layout.grid(rows, w=w, h=h, gap=gap, row_gap=row_gap))
        return self

    def add(self, *nodes):
        self.children.extend(layout.node(n) for n in nodes)
        return self

    def gap(self, h):
        self.children.append(layout.gap(h=h))
        return self

    def nudge(self, key, dx=0.0, dy=0.0):
        """Shift the letter of panel ``key`` (a letter in either case, or a panel name) by inches,
        +x right, +y up."""
        ox, oy = self.nudges.get(key, (0.0, 0.0))
        self.nudges[key] = (ox + dx, oy + dy)
        return self

    def layout(self):
        t = self.theme
        if not self.children:
            raise layout.LayoutError("figure has no rows")
        width = t.page_w if self.width is None else self.width
        pad = t.page_pad if self.pad is None else self.pad
        return layout.resolve(layout.col(self.children), width, t, pad)

    def letter_xy(self, slot):
        """Top-left of a slot's letter (ascender line, glyph left edge) in page inches."""
        t = self.theme
        dx = t.letter_inset[0] + t.letter_offset[0] + slot.offset[0]
        dy = t.letter_offset[1] + slot.offset[1]
        for key in _keys(slot):
            nx, ny = self.nudges.get(key, (0.0, 0.0))
            dx, dy = dx + nx, dy + ny
        return slot.x + dx, slot.y + t.letter_inset[1] - dy

    def _paths(self, out):
        out = Path(out or self.out or "figure")
        if not out.is_absolute():
            out = self.base / out
        if out.suffix.lower() in (".svg", ".pdf", ".png"):
            out = out.with_suffix("")
        pdir = Path(self.panel_dir) if self.panel_dir else out.parent / "panels"
        if not pdir.is_absolute():
            pdir = self.base / pdir
        return Path(str(out) + ".svg"), pdir

    def build(self, out=None, *, force=None, cache=None, only=None, overlay=None, strict=None,
              quiet=None):
        """Render, compose, check and export. Raises CheckError after writing if a check fails."""
        o = dict(force=False, cache=False, only=(), overlay=False, strict=self.strict, quiet=False)
        o.update(OVERRIDES)
        o.update({k: v for k, v in dict(force=force, cache=cache, only=only, overlay=overlay,
                                         strict=strict, quiet=quiet).items() if v is not None})
        t0 = time.time()
        t = self.theme
        svg_path, pdir = self._paths(out)
        plan = self.layout()
        findings = [Finding(lvl, w, m) for lvl, w, m in plan.notes]
        known = {k for s in plan.slots for k in _keys(s)}
        for key in self.nudges:
            if key not in known:
                findings.append(Finding("warn", "figure", f"nudge {key!r} matches no letter or panel"))

        store = Cache(pdir)
        use_cache = o["cache"] and not o["force"]
        counts, rendered, n_cached = {}, [], 0
        for cell in plan.cells:
            counts[cell.name] = counts.get(cell.name, 0) + 1
            fname = cell.name if counts[cell.name] == 1 else f"{cell.name}_{counts[cell.name]}"
            path = pdir / f"{fname}.svg"
            r = None
            if use_cache and cell.panel.cacheable and cell.name not in o["only"]:
                r = store.lookup(cell.panel, cell.pw, cell.ph, t, path)
            if r is None:
                try:
                    r = cell.panel.draw(cell.pw, cell.ph, t, path)
                except Exception as e:
                    if hasattr(e, "add_note"):
                        e.add_note(f"polyplot: while drawing panel {cell.name!r} at "
                                   f"{cell.pw:.2f} x {cell.ph:.2f} in")
                    raise
                if cell.panel.cacheable:
                    store.store(cell.panel, cell.pw, cell.ph, t, r)
            else:
                n_cached += 1
            rendered.append(r)
            findings.extend(r.findings)
        store.save()
        n_files = sum(not c.panel.cacheable for c in plan.cells)
        n_drawn = len(rendered) - n_cached - n_files

        m = compose.Master(plan.w, plan.h)
        g = m.layer("panels")
        for cell, r in zip(plan.cells, rendered):
            m.nest(r.path, cell.x, cell.y, cell.pw, cell.ph, parent=g)
        g = m.layer("boxes")
        for b in plan.boxes:
            bt = b.theme or t
            tw = svgtext.text_width(b.title, bt.box_title_size, theme=bt) if b.title else 0.0
            d = svgtext.box_border_d(b.x0 * PT, b.y0 * PT, b.x1 * PT, b.y1 * PT, tw,
                                     r=bt.box_corner_pt, gap=bt.box_title_gap_pt)
            m.add(f'<path d="{d}" fill="none" stroke="{bt.box_color}" stroke-width="{bt.box_lw}" '
                  f'stroke-linejoin="round" stroke-linecap="round"/>', parent=g)
            if b.title:
                m.add(svgtext.text_path(b.title, (b.x0 + b.x1) / 2 * PT, b.y0 * PT,
                                        bt.box_title_size, color=bt.box_title_color,
                                        anchor="middle", valign="center", theme=bt), parent=g)
                if bt.box_title_size < t.font_floor:
                    findings.append(Finding("error", "boxes", f"box title {b.title!r} at "
                                                              f"{bt.box_title_size:g} pt"))
        g = m.layer("letters")
        for s in plan.slots:
            x, y = self.letter_xy(s)
            m.add(svgtext.letter_path(s.letter, x * PT, y * PT, theme=t), parent=g)
        m.write(svg_path)

        findings += checks.width_findings(plan.w, t.page_w)
        seen = set()
        for cell, r in zip(plan.cells, rendered):
            if r.path not in seen:
                seen.add(r.path)
                findings += checks.color_findings(r.path, cell.name)
        findings += checks.palette_findings()
        img = checks.raster(svg_path, dpi=100)
        dead, margins = checks.dead_space_findings(img, plan.cells, 100, t.dead_space)
        findings += dead

        copy_to = [c if Path(c).is_absolute() else self.base / c
                   for c in ([self.copy_to] if isinstance(self.copy_to, (str, Path)) else self.copy_to)]
        written, warns = export(svg_path, self.formats, dpi=t.png_dpi,
                                pdf_version=self.pdf_version, copy_to=copy_to)
        findings += [Finding("warn", "export", w) for w in warns]
        if o["overlay"]:
            written.append(self._overlay(svg_path, plan, rendered, margins))
        if "svg" not in self.formats:
            svg_path.unlink(missing_ok=True)
        self._manifest(plan, rendered, written)

        if not o["quiet"]:
            try:
                shown = svg_path.relative_to(Path.cwd())
            except ValueError:
                shown = svg_path
            print(checks.report(findings, header=(
                f"polyplot  {shown}  {plan.w:.2f} x {plan.h:.2f} in  "
                f"{n_drawn} rendered, {n_cached} cached"
                + (f", {n_files} svg files" if n_files else "") + "  "
                f"({time.time() - t0:.1f} s)")))
            print("  wrote  " + ", ".join(p.name for p in written))
        BUILT.append(self)
        result = Result(svg_path, written, findings, plan, rendered)
        if o["strict"] and any(f.level == "error" for f in findings):
            raise CheckError(findings)
        return result

    def _overlay(self, svg_path, plan, rendered, margins):
        t = self.theme
        root = compose.parse(svg_path)
        g = ET.SubElement(root, compose.q("g"), {"id": "overlay"})
        for cell, r in zip(plan.cells, rendered):
            ET.SubElement(g, compose.q("rect"), {
                "x": f"{cell.x * PT:.2f}", "y": f"{cell.y * PT:.2f}",
                "width": f"{cell.w * PT:.2f}", "height": f"{cell.h * PT:.2f}",
                "fill": "none", "stroke": OVERLAY_INK, "stroke-width": "0.5"})
            if not cell.panel.fixed:
                for ax, ay, aw, ah in r.axes:
                    ET.SubElement(g, compose.q("rect"), {
                        "x": f"{(cell.x + ax) * PT:.2f}",
                        "y": f"{(cell.y + cell.ph - ay - ah) * PT:.2f}",
                        "width": f"{aw * PT:.2f}", "height": f"{ah * PT:.2f}", "fill": "none",
                        "stroke": OVERLAY_AXES, "stroke-width": "0.4",
                        "stroke-dasharray": "2 1.5"})
            mg = margins.get(cell.name)
            if mg:
                l, tp, rt, b = mg
                strips = [(cell.x, cell.y, l, cell.h), (cell.x, cell.y, cell.w, tp),
                          (cell.x + cell.w - rt, cell.y, rt, cell.h),
                          (cell.x, cell.y + cell.h - b, cell.w, b)]
                lim = t.dead_space if cell.dead_space is None else cell.dead_space
                for v, (sx, sy, sw, sh) in zip(mg, strips):
                    if lim is not False and v > lim:
                        ET.SubElement(g, compose.q("rect"), {
                            "x": f"{sx * PT:.2f}", "y": f"{sy * PT:.2f}", "width": f"{sw * PT:.2f}",
                            "height": f"{sh * PT:.2f}", "fill": OVERLAY_INK, "fill-opacity": "0.12"})
            for el in compose.fragment(svgtext.text_path(
                    cell.name, (cell.x + 0.02) * PT, (cell.y + cell.h - 0.02) * PT, 5.0,
                    color=OVERLAY_INK, theme=t)):
                g.append(el)
        for s in plan.slots:
            x, y = self.letter_xy(s)
            X, Y = x * PT, y * PT
            ET.SubElement(g, compose.q("path"), {
                "d": f"M {X - 3:.2f} {Y:.2f} L {X + 3:.2f} {Y:.2f} M {X:.2f} {Y - 3:.2f} L {X:.2f} {Y + 3:.2f}",
                "stroke": OVERLAY_INK, "stroke-width": "0.5", "fill": "none"})
        tmp = svg_path.with_name(svg_path.stem + ".overlay.svg")
        tmp.write_bytes(ET.tostring(root, xml_declaration=True, encoding="utf-8"))
        png = svg_to_png(tmp, svg_path.with_name(svg_path.stem + ".overlay.png"), self.theme.png_dpi,
                         background="white")
        tmp.unlink()
        return png

    def _manifest(self, plan, rendered, written):
        target = os.environ.get("POLYPLOT_MANIFEST")
        if not target:
            return
        sources = sorted({f for c in plan.cells for f in c.panel.sources()})
        deps = sorted({d for r in rendered for d in r.deps})
        with open(target, "a") as fh:
            fh.write(json.dumps({"sources": sources, "deps": deps,
                                 "outputs": [str(p) for p in written]}) + "\n")

    def __repr__(self):
        return f"Figure({self.out!r}, rows={len(self.children)})"
