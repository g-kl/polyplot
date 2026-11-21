Every build runs these. An error raises `pp.CheckError` after the files are written, unless the figure has `strict=False`.

| check | level |
|---|---|
| figure wider than the page | error |
| text under the font floor (6 pt) without `c.allow_small` | error |
| text or marks past the edge of a matplotlib panel, where the cell cuts them off | error |
| a tab10 or tab20 color in a fill or stroke, or covering many pixels of an embedded image | error |
| an axes title | warning |
| two palette roles sharing most of their colors | warning |
| an empty margin over 0.12 in in any cell, measured after letters are drawn | warning |
| a label that looks like math outside `$...$`, such as `log2`, `^` or a greek letter name | warning |
| an svg file scaled to fit its cell | warning |
| `<text>` elements in an svg file | warning |
| a nudge that matches no letter or panel | warning |

`dead_space=` on a panel changes its white-space threshold, or turns the check off with `False`; a key or a legend column usually wants that.

The theme replaces matplotlib's default color cycle, which is tab10, with ink and greys, so a series with no color set never trips the tab check. It just comes out grey.
