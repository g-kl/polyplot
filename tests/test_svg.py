import re
import xml.etree.ElementTree as ET

import pytest

import polyplot as pp
from polyplot import compose, svgtext

NS = "{http://www.w3.org/2000/svg}"


def _panel_svg(path, glyph_id="glyph"):
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'width="72pt" height="36pt" viewBox="0 0 72 36">'
        f'<defs><path id="{glyph_id}" d="M0 0 L1 1"/><clipPath id="clip"><rect width="5" height="5"/></clipPath></defs>'
        f'<g clip-path="url(#clip)"><use xlink:href="#{glyph_id}"/></g>'
        '<g style="clip-path: url(#clip)"/></svg>')
    return path


def test_length_units():
    assert compose.length_in("72pt") == 1.0
    assert compose.length_in("96") == 1.0
    assert compose.length_in("25.4mm") == pytest.approx(1.0)
    assert compose.length_in("2in") == 2.0


def test_nested_ids_are_unique_and_resolve(tmp_path):
    a = _panel_svg(tmp_path / "a.svg")
    b = _panel_svg(tmp_path / "b.svg")
    m = compose.Master(3.0, 1.0)
    m.nest(a, 0, 0)
    m.nest(b, 1.0, 0)
    root = m.root
    ids = [el.get("id") for el in root.iter() if el.get("id")]
    assert len(ids) == len(set(ids)) == 4
    refs = set()
    for el in root.iter():
        for v in el.attrib.values():
            refs.update(re.findall(r"url\(#([^)]+)\)", v))
            if v.startswith("#"):
                refs.add(v[1:])
    assert refs <= set(ids) and len(refs) == 4


def test_master_size_and_nest_position(tmp_path):
    m = compose.Master(6.5, 2.0)
    assert m.root.get("width") == "468.00pt"
    el = m.nest(_panel_svg(tmp_path / "a.svg"), 1.0, 0.5)
    assert float(el.get("x")) == 72.0 and float(el.get("y")) == 36.0
    assert float(el.get("width")) == 72.0 and float(el.get("height")) == 36.0


def test_text_path_is_vector_and_anchored():
    el = compose.fragment(svgtext.text_path("abc", 100, 50, 10, anchor="middle"))[0]
    assert el.tag == f"{NS}path"
    xs = [float(v) for v in re.findall(r"-?\d+\.?\d*", el.get("d"))][0::2]
    assert (min(xs) + max(xs)) / 2 == pytest.approx(100, abs=0.02)


def test_letters_share_a_baseline():
    def bottom(ch):
        d = compose.fragment(svgtext.letter_path(ch, 0, 0))[0].get("d")
        ys = [float(v) for v in re.findall(r"-?[0-9.]+ (-?[0-9.]+)", d)]
        return max(ys)
    assert bottom("a") == pytest.approx(bottom("b"), abs=0.2)
    assert bottom("a") == pytest.approx(svgtext.letter_baseline(), abs=0.2)


def test_box_border_has_title_gap():
    closed = svgtext.box_border_d(0, 0, 100, 50, 0)
    gapped = svgtext.box_border_d(0, 0, 100, 50, 30)
    assert closed.endswith("Z")
    assert gapped.startswith("M 30.00 0.00") and gapped.endswith("L 70.00 0.00")


def test_math_in_text_path():
    assert svgtext.text_width(r"$\log_2$ fc", 7) > svgtext.text_width("fc", 7)


def test_theme_presets_and_override():
    t = pp.Theme().replace(font_floor=5)
    assert t.font_floor == 5 and pp.PRESETS["compact"].font_floor == 6
    rc = pp.PRESETS["standard"].rc()
    assert rc["axes.labelsize"] == 10 and rc["svg.fonttype"] == "path"
    assert "#1f77b4" not in [c for c in rc["axes.prop_cycle"].by_key()["color"]]


def test_style_context_restores():
    import matplotlib as mpl
    before = mpl.rcParams["font.family"]
    with pp.style():
        assert mpl.rcParams["font.family"] == ["Latin Modern Sans"]
    assert mpl.rcParams["font.family"] == before


def test_parse_string_and_element():
    root = compose.parse('<svg xmlns="http://www.w3.org/2000/svg" width="1in" height="1in"/>')
    assert compose.native_size(root) == (1.0, 1.0)
    copy = compose.parse(root)
    assert copy is not root and ET.tostring(copy) == ET.tostring(root)


def test_letter_format_font_and_weight():
    t = pp.Theme(letter_format="({})", letter_weight="normal")
    assert svgtext.letter_text("a", t) == "(a)"
    plain = svgtext.text_width("a", t.letter_size, weight="bold")
    framed = svgtext.text_width("(a)", t.letter_size)
    d = compose.fragment(svgtext.letter_path("a", 0, 0, theme=t))[0].get("d")
    xs = [float(v) for v in re.findall(r"(-?[0-9.]+) -?[0-9.]+", d)]
    assert max(xs) - min(xs) == pytest.approx(framed, abs=0.05) and framed > plain
    serif = pp.Theme(letter_font=pp.SERIF)
    assert svgtext.letter_path("a", 0, 0, theme=serif) != svgtext.letter_path("a", 0, 0)


def test_upper_letters_share_a_baseline():
    t = pp.Theme(letter_case="upper")

    def bottom(ch):
        d = compose.fragment(svgtext.letter_path(ch, 0, 0, theme=t))[0].get("d")
        return max(float(v) for v in re.findall(r"-?[0-9.]+ (-?[0-9.]+)", d))
    assert bottom("A") == pytest.approx(bottom("B"), abs=0.2)
    assert bottom("A") == pytest.approx(svgtext.letter_baseline(t), abs=0.2)


def test_add_font_and_custom_mathtext():
    from polyplot.fonts import FONTS_DIR
    assert pp.add_font(FONTS_DIR / "cmunrm.otf") == pp.SERIF
    rc = pp.Theme(font="DejaVu Sans", mathtext="custom").rc()
    assert rc["mathtext.fontset"] == "custom" and rc["mathtext.it"] == "DejaVu Sans:italic"
    t = pp.Theme(font="DejaVu Sans", mathtext="custom")
    assert svgtext.text_width(r"$x^2$", 7, theme=t) > 0
    with pytest.raises(FileNotFoundError):
        pp.add_font("no-such-font.otf")


def _styled_svg(path, fill):
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="72pt" height="36pt" viewBox="0 0 72 36">'
        f'<defs><style>*{{stroke-linecap: butt}} .c{{fill: {fill}}}</style></defs>'
        '<rect class="c" width="5" height="5" style="stroke: #000"/></svg>')
    return path


def test_nested_styles_stay_in_their_panel(tmp_path):
    m = compose.Master(3.0, 1.0)
    m.nest(_styled_svg(tmp_path / "a.svg", "#ff0000"), 0, 0)
    m.nest(_styled_svg(tmp_path / "b.svg", "#0000ff"), 1.0, 0)
    m.add('<line x1="0" y1="0" x2="9" y2="0" stroke="#000" stroke-linecap="round"/>')
    assert not list(m.root.iter(f"{NS}style"))
    a, b = (svg.find(f"{NS}rect") for svg in m.root.findall(f"{NS}svg"))
    assert "fill: #ff0000" in a.get("style") and "fill: #0000ff" in b.get("style")
    assert a.get("style").endswith("stroke: #000")


def test_font_face_rules_are_kept(tmp_path):
    p = tmp_path / "f.svg"
    p.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="72pt" height="36pt">'
                 '<style>@font-face { font-family: X; src: url(x.woff) } text { fill: red }</style>'
                 '<text>t</text></svg>')
    m = compose.Master(2.0, 1.0)
    m.nest(p, 0, 0)
    (st,) = m.root.iter(f"{NS}style")
    assert "@font-face" in st.text and "fill" not in st.text
    assert "fill: red" in m.root.find(f".//{NS}text").get("style")
