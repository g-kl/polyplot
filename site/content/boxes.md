It is sometimes helpful to add structure within a figure. I like these little boxes around panels. Below, we make them with `pp.box`

{{code examples/demo/figure.py}}

{{figure demo --wide | The finished figure, with boxes.}}

`pp.box(title, children)` draws a rounded border around its children with the title set into the top edge. The border's room (about 0.07 in at the sides and 0.16 in at the top) comes out of the children's space, so nothing needs adjusting by hand. Its color, line width and title come from the theme, and any of them can be changed for one box, e.g. `pp.box("benchmark", [...], color=pp.MUTED)`. See [changing it](#changing).

### other groupings

| | does |
|---|---|
| `pp.box("title", [a, b])` | a border around a row of panels; each keeps its own letter |
| `pp.box("title", [a, b], letter=True)` | the same, but the box gets one letter instead |
| `pp.box("title", pp.col([a, b]))` | a border around a column |
| `pp.group([a, b])` | one letter for several panels, no border |
| `pp.col([a, b], h=[...])` | panels stacked inside one cell of a row |
| `pp.gap(w)` | empty space; `None` in a row is a flexible gap |

These nest: a row can hold a column, a box can hold a row of columns, and so on.
