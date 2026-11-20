import numpy as np
from matplotlib import colormaps
from matplotlib.colors import to_rgb

import data as D
import polyplot as pp
from colors import TYPE
from polyplot import mpl as pm

BOX_W = 0.50
BOX_Y = 0.20


@pp.panel
def tiny_curves(c):
    t, y = D.curves()
    ax = c.axes((0.04, 0.06, c.w - 0.08, c.h - 0.12))
    for name, row in zip(D.TYPES[:3], y):
        ax.plot(t, row, color=TYPE[name], lw=0.9)
    pm.bare(ax)


def density_thumb(bins=48):
    x, y, _, _ = D.embedding()
    h, _, _ = np.histogram2d(y, x, bins=bins)
    v = np.log1p(h[::-1]) / np.log1p(h.max())
    rgb = colormaps["Greys"](0.05 + 0.9 * v)[..., :3]
    return rgb


@pp.svg_panel
def pipeline(s):
    gap = (s.w - 0.28 - 0.05 - 3 * BOX_W) / 2
    xs = [0.28 + i * (BOX_W + gap) for i in range(3)]
    bh = s.h - BOX_Y - 0.06
    for x, label in zip(xs, ("cells", "embedding", "trajectories")):
        s.rect(x, BOX_Y, BOX_W, bh, r=3, stroke=pp.GREY)
        s.text(x + BOX_W / 2, BOX_Y - 0.15, label, size=7, anchor="middle")
    for a, b in zip(xs[:-1], xs[1:]):
        s.arrow(a + BOX_W + 0.02, BOX_Y + bh / 2, b - 0.02, BOX_Y + bh / 2, head=3.5)

    rng = np.random.default_rng(3)
    for k in range(36):
        name = D.TYPES[k % len(D.TYPES)]
        s.circle(xs[0] + rng.uniform(0.08, BOX_W - 0.08), BOX_Y + rng.uniform(0.08, bh - 0.08),
                 0.022, fill=TYPE[name])

    side = BOX_W - 0.08
    s.image(density_thumb(), (xs[1] + 0.04, BOX_Y + (bh - side) / 2, side, side))
    s.text(xs[1] + BOX_W / 2, BOX_Y + 0.07, r"$z \in \mathbb{R}^2$", size=6.5, anchor="middle")

    s.panel((xs[2], BOX_Y + 0.25, BOX_W, bh - 0.5), tiny_curves)
    s.text(xs[2] + BOX_W / 2, BOX_Y + 0.07, r"$x(t)$", size=6.5, anchor="middle")
    s.text(xs[2] + BOX_W / 2, BOX_Y + bh - 0.14, "fates", size=6.5, anchor="middle",
           color=to_rgb_hex(TYPE["neural"]))


def to_rgb_hex(c):
    r, g, b = to_rgb(c)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"
