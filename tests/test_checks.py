import base64
import io
import warnings

import numpy as np
import pytest
from PIL import Image

import polyplot as pp
from polyplot import checks, palettes


def _png(a):
    buf = io.BytesIO()
    Image.fromarray(a).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def test_tab_colours_in_vector_and_raster():
    a = np.zeros((40, 40, 3), np.uint8)
    a[:10, :10] = (0xff, 0x7f, 0x0e)
    a[20, 20] = (0x1f, 0x77, 0xb4)
    a[30:, 30:] = (0x7f, 0x7f, 0x7f)
    svg = (f'<svg><path fill="#2CA02C"/><path stroke="#0f6b6e"/>'
           f'<image href="data:image/png;base64,{_png(a)}"/></svg>')
    assert checks.tab_colours(svg) == ["#2ca02c", "#ff7f0e"]


def test_palette_rejects_tab_and_reports_reuse():
    with pytest.raises(ValueError, match="tab10"):
        pp.palette("bad", ["#1f77b4", "#0f6b6e"])
    pp.palette("methods", {"a": "#0f6b6e", "b": "#c47a3d", "c": "#7a3d8c"})
    pp.palette("celltypes", ["#0f6b6e", "#c47a3d", "#7a3d8c", "#3d8c4a"])
    pp.palette("other", ["#2c6e8f", "#d17a2a"])
    reuse = palettes.reuse_report()
    assert [(a, b) for a, b, _ in reuse] == [("methods", "celltypes")]
    assert [f.level for f in checks.palette_findings()] == ["warn"]


def test_neutrals_do_not_count_as_reuse():
    pp.palette("a", [pp.INK, pp.GREY, "#0f6b6e"])
    pp.palette("b", [pp.INK, pp.GREY, "#c47a3d"])
    assert palettes.reuse_report() == []


def test_cvd_report_flags_red_green():
    rep = pp.cvd_report(["#d62a2a", "#2aa02a"])
    assert rep["normal"][0] > 30
    assert rep["deutan"][0] < rep["normal"][0] / 2
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        assert not pp.check_cvd(["#c8102e", "#3d8c4a"], min_de=25)
        assert w


def test_delta_e2000_reference_pair():
    # Sharma et al. (2005) test data, pair 1
    lab1 = np.array([[50.0, 2.6772, -79.7751]])
    lab2 = np.array([[50.0, 0.0, -82.7485]])
    assert palettes.delta_e2000(lab1, lab2)[0] == pytest.approx(2.0425, abs=1e-4)


def test_ink_margins():
    img = np.full((100, 200, 3), 255, np.uint8)
    img[20:60, 50:150] = 0
    m = checks.ink_margins(img, 0, 0, 2.0, 1.0, 100)
    assert m == pytest.approx((0.5, 0.2, 0.5, 0.4))
    assert checks.ink_margins(np.full((10, 10, 3), 255, np.uint8), 0, 0, 0.1, 0.1, 100) is None


def test_check_svg_standalone(tmp_path):
    p = tmp_path / "x.svg"
    p.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="7in" height="1in">'
                 '<text fill="#2ca02c">hi</text></svg>')
    kinds = sorted(f.level for f in pp.check_svg(p))
    assert kinds == ["error", "error", "warn"]
