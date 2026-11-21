import pytest

import polyplot as pp
from polyplot import layout
from polyplot.layout import LayoutError, split

T = pp.Theme()


def plan(*rows, width=6.5, pad=0.0, theme=T):
    return layout.resolve(layout.col(list(rows)), width, theme, pad)


def test_split_flex_and_fixed():
    sizes, offs = split(6.0, [1.0, None, None], 0.0, "row")
    assert sizes == [1.0, 2.5, 2.5]
    assert offs == [0.0, 1.0, 3.5]


def test_split_gap_and_justify():
    sizes, offs = split(6.0, [1.0, 1.0], 1.0, "row", "center")
    assert sizes == [1.0, 1.0]
    assert offs == pytest.approx([1.5, 3.5])
    _, offs = split(6.0, [1.0, 1.0], 0.0, "row", "spread")
    assert offs == pytest.approx([0.0, 5.0])


def test_split_overflow_message():
    with pytest.raises(LayoutError, match=r"over by 0\.500"):
        split(6.0, [3.0, 3.5], 0.0, "row 2")


def test_split_no_room_for_flex():
    with pytest.raises(LayoutError, match="no room"):
        split(2.0, [2.0, None], 0.0, "row")


def test_row_fills_page_and_takes_height(P):
    p = plan(pp.row([P("a"), P("b"), P("c"), P("d")], h=1.5), pad=0.05)
    assert p.w == 6.5 and p.h == pytest.approx(1.6)
    xs = [c.x for c in p.cells]
    assert xs == pytest.approx([0.05, 1.65, 3.25, 4.85])
    assert all(c.w == pytest.approx(1.6) and c.h == 1.5 for c in p.cells)


def test_declared_panel_width_is_fixed(P):
    p = plan(pp.row([P("a", w=2.5), P("b"), P("c")], h=1.0))
    assert [c.w for c in p.cells] == pytest.approx([2.5, 2.0, 2.0])


def test_row_height_from_panels_or_error(P):
    p = plan(pp.row([P("a", h=1.2), P("b", h=1.4)]))
    assert p.h == pytest.approx(1.4)
    with pytest.raises(LayoutError, match="height unknown"):
        plan(pp.row([P("a"), P("b")]))


def test_overflowing_row_names_location(P):
    with pytest.raises(LayoutError, match="figure, item 2"):
        plan(pp.row([P("a")], h=1.0), pp.row([P("b"), P("c")], w=[4.0, 3.0], h=1.0))


def test_grid_shares_columns(P):
    p = plan(pp.grid([[P("a"), P("b"), P("c")], [P("d", w=1.0), P("e"), P("f")]],
                     w=[None, 2.0, None], h=[1.0, 1.0]))
    a, b, c, d, e, f = p.cells
    assert a.x == d.x and b.x == e.x and c.x == f.x
    assert a.w == d.w == pytest.approx(1.0)
    assert c.w == pytest.approx(3.5)
    assert d.y == pytest.approx(1.0)


def test_col_inside_row(P):
    p = plan(pp.row([P("a"), pp.col([P("b"), P("c")], h=[0.5, None])], h=2.0))
    a, b, c = p.cells
    assert b.x == c.x == pytest.approx(3.25)
    assert (b.h, c.h) == pytest.approx((0.5, 1.5))
    assert c.y == pytest.approx(0.5)


def test_letters_reading_order_skip_and_explicit(P):
    p = plan(pp.row([P("a"), P("key", letter=False), P("b")], h=1.0),
             pp.row([P("c").at(letter="z"), P("d"), P("e")], h=1.0))
    assert [s.letter for s in p.slots] == ["a", "b", "z", "c", "d"]


def test_explicit_letters_are_skipped_by_auto(P):
    p = plan(pp.row([P("a"), P("b").at(letter="a"), P("c")], h=1.0))
    assert [s.letter for s in p.slots] == ["b", "a", "c"]


def test_box_letters_children_by_default(P):
    p = plan(pp.row([pp.box("group", [P("a"), P("b")]), P("c")], h=1.5))
    assert [s.letter for s in p.slots] == ["a", "b", "c"]
    assert len(p.boxes) == 1
    b = p.boxes[0]
    a_cell = p.cells[0]
    assert a_cell.x > b.x0 and a_cell.y > b.y0
    assert a_cell.x + a_cell.w <= p.cells[1].x + 1e-9


def test_lettered_box_and_group_take_one_letter(P):
    p = plan(pp.row([pp.box("g", [P("a"), P("b")], letter=True), pp.group([P("c"), P("d")]), P("e")],
                    h=1.5))
    assert [s.letter for s in p.slots] == ["a", "b", "c"]
    assert p.slots[0].x == pytest.approx(0.0)
    assert p.boxes[0].x0 == pytest.approx(T.box_inset + T.box_letter_gutter)


def test_fixed_svg_scaled_down_with_note(tmp_path):
    svg = tmp_path / "big.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="288pt" height="144pt" '
                   'viewBox="0 0 288 144"><rect width="288" height="144"/></svg>')
    p = plan(pp.row([pp.svg_file(svg), None], w=[2.0, None], h=2.0))
    cell = p.cells[0]
    assert (cell.pw, cell.ph) == pytest.approx((2.0, 1.0))
    assert any("scaled by 0.500" in n[2] for n in p.notes)


def test_fixed_svg_native_size_when_it_fits(tmp_path):
    svg = tmp_path / "small.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1in" height="0.5in"/>')
    p = plan(pp.row([str(svg), None], h=1.0))
    cell = p.cells[0]
    assert (cell.w, cell.pw, cell.ph) == pytest.approx((1.0, 1.0, 0.5))
    assert not p.notes


def test_nudge_moves_letter(P):
    fig = pp.Figure()
    fig.row([P("a"), P("b")], h=1.0)
    plan_ = fig.layout()
    s = plan_.slots[1]
    x0, y0 = fig.letter_xy(s)
    fig.nudge("b", dx=-0.05, dy=0.04)
    fig.nudge("b", dx=0.01)
    x1, y1 = fig.letter_xy(s)
    assert (x1 - x0, y1 - y0) == pytest.approx((-0.04, -0.04))


def test_panel_letter_offset_and_at_override(P):
    fig = pp.Figure()
    base = P("a", letter_offset=(0.1, 0.0))
    fig.row([base, base.at(letter_offset=(0.0, 0.2))], h=1.0)
    p = fig.layout()
    (x0, y0), (x1, y1) = (fig.letter_xy(s) for s in p.slots)
    assert x0 - p.slots[0].x == pytest.approx(T.letter_inset[0] + 0.1)
    assert y1 - p.slots[1].y == pytest.approx(T.letter_inset[1] - 0.2)


def test_svg_file_scaled_to_height_or_width(tmp_path):
    svg = tmp_path / "cartoon.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="600" '
                   'viewBox="0 0 300 600"><rect width="300" height="600"/></svg>')
    by_h = pp.svg_file(svg, h=2.0)
    assert (by_h.w, by_h.h) == pytest.approx((1.0, 2.0))
    by_w = pp.svg_file(svg, w=0.5)
    assert (by_w.w, by_w.h) == pytest.approx((0.5, 1.0))
    p = plan(pp.row([by_h, None], h=2.0))
    assert (p.cells[0].w, p.cells[0].pw, p.cells[0].ph) == pytest.approx((1.0, 1.0, 2.0))
    assert not p.notes
    with pytest.raises(ValueError, match="not both"):
        pp.svg_file(svg, w=1.0, h=1.0)


def test_upper_case_letters_skip_explicit_any_case(P):
    up = T.replace(letter_case="upper")
    p = plan(pp.row([P("a"), P("b").at(letter="b"), P("c")], h=1.0), theme=up)
    assert [s.letter for s in p.slots] == ["A", "b", "C"]


def test_letter_theme_validation():
    with pytest.raises(ValueError, match="letter_case"):
        pp.Theme(letter_case="title")
    with pytest.raises(ValueError, match="letter_format"):
        pp.Theme(letter_format="(a)")


def test_too_many_letters(P):
    with pytest.raises(LayoutError, match="more lettered panels"):
        plan(pp.row([P(str(i)) for i in range(27)], h=1.0))


def test_nudge_matches_letter_in_either_case(P):
    fig = pp.Figure(theme=T.replace(letter_case="upper"))
    fig.row([P("a"), P("b")], h=1.0)
    s = fig.layout().slots[1]
    x0, _ = fig.letter_xy(s)
    fig.nudge("b", dx=0.1)
    fig.nudge("B", dx=0.1)
    x1, _ = fig.letter_xy(s)
    assert s.letter == "B" and x1 - x0 == pytest.approx(0.2)


def test_tall_svg_takes_its_scaled_width_in_a_row(tmp_path):
    svg = tmp_path / "tall.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="2in" height="4in"/>')
    p = plan(pp.row([pp.svg_file(svg), None], h=1.0))
    cell = p.cells[0]
    assert (cell.w, cell.pw, cell.ph) == pytest.approx((0.5, 0.5, 1.0))
    assert any("scaled by 0.250" in n[2] and "h=" in n[2] for n in p.notes)


def test_box_style_overrides_one_box(P):
    big = pp.box("big", [P("b")], title_size=10, pad=(0.1, 0.1, 0.1, 0.2))
    p = plan(pp.row([pp.box("plain", [P("a")]), big], h=1.5))
    plain, big = p.boxes
    assert plain.theme.box_title_size == T.box_title_size
    assert big.theme.box_title_size == 10 and big.theme.box_pad == (0.1, 0.1, 0.1, 0.2)
    assert p.cells[1].y - big.y0 > p.cells[0].y - plain.y0       # more room under the bigger title


def test_box_style_rejects_unknown_names():
    with pytest.raises(TypeError, match="no box style 'colour'.*color, title_color"):
        pp.box("x", [], colour="#888888")
