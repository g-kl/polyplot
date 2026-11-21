`from polyplot import mpl as pm`. Each helper works on any matplotlib axes, inside a polyplot panel or not.

| helper | does |
|---|---|
| `pm.despine(ax, keep=("left", "bottom"))` | hide every spine not kept |
| `pm.bare(ax)` | no ticks, no spines; for embeddings and images |
| `pm.key(ax, items, ...)` | the key behind `c.key`, laid out in inches, columns sized to their labels, optional rounded frame |
| `pm.cbar(cax, mappable, label, ...)` | the colorbar behind `c.cbar` |
| `pm.window(x, y, box)` | x and y limits around the dense part of a point cloud, widened to the box's aspect ratio |
| `pm.repel(ax, xs, ys, labels)` | label placement that sweeps collisions apart, with leader lines when a label has to move |
| `pm.scale_axis(ax, "x", values, log=False)` | a 0-to-max linear axis, or a 1-2-5 log axis, with tick labels chosen to fit |
| `pm.boxes(ax, data, colors)` | box plots without fliers, tinted boxes, jittered points on top |
| `pm.fmt(v)`, `pm.fmt_log(v)` | tick label formatting; `fmt_log` writes powers of ten from 1000 up as mathtext, `$10^{3}$` |
