import numpy as np
import pytest

import polyplot as pp
from polyplot import cli, compose


@pp.panel
def line(c):
    ax = c.axes()
    ax.plot(np.linspace(0, 1, 10), np.linspace(0, 1, 10) ** 2, color="#0f6b6e")
    ax.set_xlabel("x")
    ax.set_ylabel("y")


@pp.panel
def tab_line(c):
    c.axes().plot([0, 1], [0, 1], color="tab:blue")


def test_build_writes_outputs_at_page_width(tmp_path):
    fig = pp.Figure(tmp_path / "fig")
    fig.row([line, line, line], h=1.5)
    fig.row([pp.box("pair", [line, line]), line], w=[4.0, None], h=1.7)
    res = fig.build(quiet=True)
    for ext in ("svg", "pdf", "png"):
        assert (tmp_path / f"fig.{ext}").exists()
    root = compose.parse(res.svg)
    assert compose.native_size(root) == pytest.approx((6.5, 3.3))
    assert "<text" not in res.svg.read_text()
    assert len(list((tmp_path / "panels").glob("*.svg"))) == 6
    assert not [f for f in res.findings if f.level == "error"]


def test_strict_raises_after_writing(tmp_path):
    fig = pp.Figure(tmp_path / "bad", formats=("svg",))
    fig.row([tab_line, line], h=1.5)
    with pytest.raises(pp.CheckError, match="tab:blue"):
        fig.build(quiet=True)
    assert (tmp_path / "bad.svg").exists()
    res = fig.build(quiet=True, strict=False)
    assert any(f.level == "error" for f in res.findings)


def test_cache_reuses_panels(tmp_path):
    fig = pp.Figure(tmp_path / "c", formats=("svg",))
    fig.row([line, line], h=1.5)
    fig.build(quiet=True, cache=True)
    res = fig.build(quiet=True, cache=True)
    assert all(r.cached for r in res.rendered)
    res = fig.build(quiet=True, cache=True, force=True)
    assert not any(r.cached for r in res.rendered)


def test_unknown_nudge_and_overlay(tmp_path):
    fig = pp.Figure(tmp_path / "o", formats=("png",))
    fig.row([line, line], h=1.5).nudge("zz", dx=0.1)
    res = fig.build(quiet=True, overlay=True)
    assert any("zz" in f.message for f in res.findings)
    assert (tmp_path / "o.overlay.png").exists()
    assert not (tmp_path / "o.svg").exists()


def test_dead_space_warning(tmp_path):
    @pp.panel
    def tiny(c):
        c.axes((0.4, 0.3, 0.3, 0.3)).plot([0, 1])

    fig = pp.Figure(tmp_path / "d", formats=("svg",))
    fig.row([tiny, line], h=2.0)
    res = fig.build(quiet=True)
    msgs = [f.message for f in res.findings if f.where == "tiny"]
    assert msgs and "right 2." in msgs[0] and "top" not in msgs[0]


def test_copy_to(tmp_path):
    fig = pp.Figure(tmp_path / "f", formats=("svg", "pdf"), copy_to=[tmp_path / "paper" / "fig1.pdf"])
    fig.row([line], h=1.5)
    fig.build(quiet=True)
    assert (tmp_path / "paper" / "fig1.pdf").exists()


def test_cli_build_runs_script(tmp_path):
    script = tmp_path / "make.py"
    script.write_text(
        "import polyplot as pp\n"
        "@pp.panel\n"
        "def p(c):\n"
        "    c.axes().plot([0, 1], [1, 0], color='#0f6b6e')\n"
        "fig = pp.Figure('out/fig', formats=('svg',))\n"
        "fig.row([p, p], h=1.2)\n")
    assert cli.main(["build", str(script)]) == 0
    assert (tmp_path / "out" / "fig.svg").exists()
    assert cli.main(["build", str(script), "--cache"]) == 0
    assert cli.main(["check", str(tmp_path / "out" / "fig.svg")]) == 0


def test_box_style_is_drawn(tmp_path):
    fig = pp.Figure(tmp_path / "b", formats=("svg",))
    fig.row([pp.box("grey", [line], color="#8a8a8a", lw=0.4, title_color="#8a8a8a"),
             pp.box("ink", [line])], h=1.6)
    fig.build(quiet=True)
    svg = (tmp_path / "b.svg").read_text()
    assert 'stroke="#8a8a8a" stroke-width="0.4"' in svg
    assert 'stroke="#222222" stroke-width="0.7"' in svg
    assert 'fill="#8a8a8a"' in svg


def test_small_box_title_is_an_error(tmp_path):
    fig = pp.Figure(tmp_path / "s", formats=("svg",), strict=False)
    fig.row([pp.box("tiny", [line], title_size=5), pp.box("fine", [line])], h=1.6)
    msgs = [(f.level, f.message) for f in fig.build(quiet=True).findings if f.where == "boxes"]
    assert msgs == [("error", "box title 'tiny' at 5 pt")]


@pp.svg_panel
def rounded(s):
    s.line([0.1, s.w - 0.1], [s.h / 2, s.h / 2], lw=2)
    s.panel((0, 0, s.w, s.h / 2), line)


def test_matplotlib_styles_do_not_leak(tmp_path):
    fig = pp.Figure(tmp_path / "fig", formats=("svg",))
    fig.row([line, rounded], h=1.5)
    res = fig.build(quiet=True)
    text = res.svg.read_text()
    assert "<style" not in text and "stroke-linecap: butt}" not in text
    assert 'stroke-linecap="round"' in text
