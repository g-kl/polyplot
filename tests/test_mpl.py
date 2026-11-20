import numpy as np
import pytest

import polyplot as pp
from polyplot import mpl as pm

rng = np.random.default_rng(0)


def render(tmp_path, fn, size=(2.4, 1.8)):
    return pp.panel(size=size)(fn).save(tmp_path / "p.svg")


def test_key_lines_and_box(tmp_path):
    def p(c):
        c.key((0.1, 0.1, 2.0, 0.6), [("a", "#0f6b6e"), ("b", "#c47a3d", "s"), ("c", "#7a3d8c")],
              ncol=2, frame=True)
        c.key((0.1, 0.9, 2.0, 0.6), [("solid", "#0f6b6e", "-"), ("dash", "#c47a3d", "--")],
              line=0.2)
    assert render(tmp_path, p).findings == []


def test_window_aspect():
    x = np.r_[rng.normal(size=2000), [50.0]]
    y = np.r_[rng.normal(size=2000), [50.0]]
    (x0, x1), (y0, y1) = pm.window(x, y, (2.0, 1.0))
    assert (x1 - x0) / (y1 - y0) == pytest.approx(2.0)
    assert x1 < 10


def test_repel_places_labels(tmp_path):
    xs, ys = rng.uniform(0, 1, 12), rng.uniform(0, 1, 12)

    def p(c):
        ax = c.axes()
        ax.scatter(xs, ys, s=4, color=pp.INK)
        out = pm.repel(ax, xs, ys, [f"g{i}" for i in range(12)], sweeps=3)
        assert len(out) == 12
    assert [f.level for f in render(tmp_path, p).findings] == []


def test_scale_axis_linear_and_log(tmp_path):
    def p(c):
        a, b = c.axes_grid(1, 2, wgap=0.4)[0]
        lim = pm.scale_axis(a, "x", [0.3, 4.2, 7.9])
        assert lim[0] == 0 and lim[1] > 7.9
        lim = pm.scale_axis(b, "y", [0.02, 3.0, 150.0], log=True)
        assert lim[0] == pytest.approx(0.02)
    render(tmp_path, p)


def test_lollipop_boxes_cbar_despine(tmp_path):
    def p(c):
        a, b, d = c.axes_grid(1, 3, wgap=0.35)[0]
        pm.lollipop(a, 0, 1.5, "#0f6b6e")
        pm.lollipop(a, 1, 1.0, "#c47a3d", hollow=True)
        pm.boxes(b, [rng.normal(size=30), rng.normal(1, size=30)], ["#0f6b6e", "#c47a3d"])
        im = d.imshow(rng.uniform(size=(4, 4)), cmap="viridis")
        c.cbar((2.2, 0.3, 0.05, 1.2), im, "value")
        pm.despine(a, keep=("left",))
        assert not a.spines["bottom"].get_visible()
        pm.bare(d)
    assert [f.level for f in render(tmp_path, p, size=(2.6, 1.8)).findings] == []


def test_axes_grid_order(tmp_path):
    def p(c):
        g = c.axes_grid(2, 2, (0.0, 0.0, 2.0, 2.0), wgap=0.0, hgap=0.0)
        top_left = g[0, 0].get_position()
        assert top_left.y0 == pytest.approx(0.5) and top_left.x0 == pytest.approx(0.0)
    render(tmp_path, p, size=(2.0, 2.0))
