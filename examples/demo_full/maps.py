import numpy as np
from matplotlib.colors import to_rgb

import data as D
import polyplot as pp
from colors import TYPE
from polyplot import mpl as pm

MAP = (0.24, 0.50)


def _map_box(c):
    return (MAP[0], MAP[1], c.w - MAP[0] - 0.04, c.h - MAP[1] - 0.04)


@pp.panel
def types_map(c):
    x, y, k, _ = D.embedding()
    box = _map_box(c)
    ax = c.axes(box)
    rgb = np.array([to_rgb(TYPE[t]) for t in D.TYPES])[k]
    ax.scatter(x, y, s=0.25, c=rgb, linewidths=0, rasterized=True)
    xl, yl = pm.window(x, y, box)
    ax.set_xlim(xl)
    ax.set_ylim(yl)
    pm.bare(ax)
    c.key((0.02, 0.02, c.w - 0.04, 0.44), list(TYPE.items()), ncol=2)


@pp.panel
def time_map(c):
    x, y, _, pt = D.embedding()
    box = _map_box(c)
    ax = c.axes(box)
    order = np.argsort(pt)
    sc = ax.scatter(x[order], y[order], s=0.25, c=pt[order], cmap="viridis", linewidths=0,
                    rasterized=True)
    xl, yl = pm.window(x, y, box)
    ax.set_xlim(xl)
    ax.set_ylim(yl)
    pm.bare(ax)
    c.cbar((0.3, 0.14, c.w - 0.6, 0.05), sc, "pseudotime", ticks=[0, 0.5, 1])
