import time

import matplotlib.pyplot as plt
import numpy as np
import pytest

import polyplot as pp
from polyplot.panel import Cache, CallablePanel

T = pp.Theme()


def levels(r):
    return [(f.level, f.message) for f in r.findings]


def test_panel_renders_exact_size_with_paths(tmp_path):
    @pp.panel(size=(2.0, 1.5))
    def p(c):
        ax = c.axes()
        ax.plot([0, 1], [0, 1])
        ax.set_xlabel("x")

    r = p.save(tmp_path / "p.svg")
    text = r.path.read_text()
    assert 'width="144pt"' in text and 'height="108pt"' in text
    assert "<text" not in text
    assert r.findings == []
    assert len(r.axes) == 1
    l, b, rt, t = T.margins
    assert r.axes[0] == pytest.approx([l, b, 2.0 - l - rt, 1.5 - b - t])


def test_font_floor_error_and_allow_small(tmp_path):
    @pp.panel(size=(2.0, 1.5))
    def small(c):
        ax = c.axes()
        ax.plot([0, 1])
        ax.tick_params(labelsize=5)

    r = small.save(tmp_path / "s.svg")
    errs = [m for lvl, m in levels(r) if lvl == "error"]
    assert errs and "5 pt" in errs[0]

    @pp.panel(size=(2.0, 1.5))
    def allowed(c):
        ax = c.axes()
        ax.plot([0, 1])
        ax.tick_params(labelsize=5)
        c.allow_small("dense ticks", min_size=5)

    r = allowed.save(tmp_path / "a.svg")
    assert [lvl for lvl, _ in levels(r)] == ["note"]


def test_title_and_math_warnings(tmp_path):
    @pp.panel(size=(2.0, 1.5))
    def p(c):
        ax = c.axes()
        ax.set_title("a title")
        ax.set_xlabel("log2 fold change")
        ax.set_ylabel(r"$\log_2$ ok")

    msgs = levels(p.save(tmp_path / "p.svg"))
    assert ("warn", "axes title 'a title'") in msgs
    assert any("log2 fold change" in m for _, m in msgs)
    assert not any("$\\log_2$ ok" in m for _, m in msgs)


def test_text_past_an_edge_is_cut_off(tmp_path):
    @pp.panel(size=(1.6, 1.5))
    def p(c):
        ax = c.axes()
        ax.barh([0, 1, 2], [3, 5, 2])
        ax.set_yticks([0, 1, 2], ["Wnt signaling", "Notch signaling", "FGF signaling"])

    errs = [m for lvl, m in levels(p.save(tmp_path / "p.svg")) if lvl == "error"]
    assert len(errs) == 1
    assert errs[0].startswith("cut off at the left edge by ")
    assert "'Notch signaling'" in errs[0] and "more left margin" in errs[0]


def test_non_text_past_an_edge_is_cut_off(tmp_path):
    @pp.panel(size=(2.0, 1.5))
    def p(c):
        ax = c.axes()
        ax.set_xlim(0, 1)
        ax.plot([0, 1.3], [0, 1], clip_on=False)

    errs = [m for lvl, m in levels(p.save(tmp_path / "p.svg")) if lvl == "error"]
    assert len(errs) == 1 and "right edge" in errs[0] and "something other than text" in errs[0]


def test_undrawn_tick_labels_are_not_cut_off(tmp_path):
    @pp.panel(size=(2.0, 1.5))
    def p(c):
        ax = c.axes(margins=(0.40, 0.30, 0.06, 0.04))
        ax.plot([0, 1], [0, 35])
        ax.set_ylim(0, 35)          # the locator still makes a tick at 40, above the panel

    assert 40 in ax_ticks(p, tmp_path)
    assert levels(p.save(tmp_path / "p.svg")) == []


def ax_ticks(p, tmp_path):
    import matplotlib as mpl
    from polyplot.panel import Canvas
    with mpl.rc_context(T.rc()):
        c = Canvas(2.0, 1.5, T)
        p.fn(c)
        c.fig.draw_without_rendering()
        ticks = list(c.fig.axes[0].get_yticks())
        plt.close(c.fig)
    return ticks


def test_colorbar_label_is_not_a_title(tmp_path):
    @pp.panel(size=(2.0, 1.5))
    def p(c):
        ax = c.axes((0.3, 0.5, 1.5, 0.9))
        im = ax.imshow(np.arange(9).reshape(3, 3))
        c.cbar((0.3, 0.12, 1.5, 0.06), im, "value")

    assert levels(p.save(tmp_path / "p.svg")) == []


def test_callable_panel_and_size_mismatch(tmp_path):
    def good(w, h):
        fig = plt.figure(figsize=(w, h))
        fig.add_axes([0.25, 0.3, 0.7, 0.6]).plot([0, 1])
        return fig

    def bad(w, h):
        return plt.figure(figsize=(w + 1, h))

    pg = CallablePanel(good)
    assert levels(pg.draw(2.0, 1.0, T, tmp_path / "g.svg")) == []
    pb = CallablePanel(bad)
    assert any("assigned" in m for _, m in levels(pb.draw(2.0, 1.0, T, tmp_path / "b.svg")))


def test_svg_panel_draws_and_checks(tmp_path):
    @pp.svg_panel(size=(2.0, 1.0))
    def d(s):
        s.rect(0.1, 0.1, 1.0, 0.5, r=3)
        s.text(0.2, 0.3, "label", size=7)
        s.text(0.2, 0.7, "tiny", size=4)
        s.circle(1.5, 0.5, 0.1, fill="#0f6b6e")
        s.line([0, 2], [0.9, 0.9], dash=(2, 1))
        s.image(np.ones((4, 4, 3)) * 0.5, (1.2, 0.1, 0.3, 0.3))

    r = d.save(tmp_path / "d.svg")
    assert any(lvl == "error" and "4 pt" in m for lvl, m in levels(r))
    text = r.path.read_text()
    assert "<text" not in text and "data:image/png;base64" in text


def test_svg_panel_nests_a_matplotlib_panel(tmp_path):
    @pp.panel
    def inner(c):
        c.axes().plot([0, 1])

    @pp.svg_panel(size=(2.0, 1.0))
    def outer(s):
        s.panel((1.0, 0.0, 1.0, 1.0), inner)

    r = outer.save(tmp_path / "o.svg")
    assert (tmp_path / "outer__1_inner.svg").exists()
    assert r.path.read_text().count("<svg") == 2


def test_cache_hits_and_dependency_invalidation(tmp_path):
    data = tmp_path / "data.txt"
    data.write_text("1")
    calls = []

    @pp.panel
    def p(c):
        c.depends_on(data)
        calls.append(1)
        c.axes().plot([0, float(data.read_text())])

    cache = Cache(tmp_path)
    path = tmp_path / "p.svg"
    for _ in range(2):
        p.render(2.0, 1.0, T, path, cache=cache)
    assert len(calls) == 1
    assert p.render(2.0, 1.2, T, path, cache=cache).cached is False
    assert len(calls) == 2
    time.sleep(0.01)
    data.write_text("22")
    p.render(2.0, 1.2, T, path, cache=cache)
    assert len(calls) == 3
    cache.save()
    hit = Cache(tmp_path).lookup(p, 2.0, 1.2, T, path)
    assert hit is not None and hit.cached


def test_cache_key_changes_with_theme(tmp_path):
    @pp.panel
    def p(c):
        c.axes()

    cache = Cache(tmp_path)
    assert cache.key(p, 1, 1, T, "x") != cache.key(p, 1, 1, T.replace(fs_tick=7), "x")


def test_editing_one_panel_keeps_siblings_cached(tmp_path, monkeypatch):
    src = tmp_path / "plots_mod.py"
    src.write_text(
        "import polyplot as pp\n"
        "SCALE = 1.0\n"
        "@pp.panel\n"
        "def one(c):\n"
        "    c.axes().plot([0, SCALE])\n"
        "@pp.panel\n"
        "def two(c):\n"
        "    c.axes().plot([0, 2])\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    import importlib
    mod = importlib.import_module("plots_mod")
    before = {n: getattr(mod, n).fingerprint() for n in ("one", "two")}
    src.write_text(src.read_text().replace("plot([0, 2])", "plot([0, 3])"))
    import linecache
    linecache.clearcache()
    mod = importlib.reload(mod)
    after = {n: getattr(mod, n).fingerprint() for n in ("one", "two")}
    assert before["one"] == after["one"] and before["two"] != after["two"]
    src.write_text(src.read_text().replace("SCALE = 1.0", "SCALE = 2.0"))
    linecache.clearcache()
    mod = importlib.reload(mod)
    assert mod.one.fingerprint() != after["one"] and mod.two.fingerprint() != after["two"]


def test_svg_file_with_text_elements_warns(tmp_path):
    svg = tmp_path / "labeled.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1in" height="1in">'
                   '<text x="5" y="20">E9.5</text></svg>')
    r = pp.svg_file(svg).draw(1.0, 1.0, pp.Theme(), tmp_path / "unused.svg")
    assert [f.level for f in r.findings] == ["warn"] and "outlines" in r.findings[0].message
