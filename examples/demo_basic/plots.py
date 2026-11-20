import numpy as np

import polyplot as pp

rng = np.random.default_rng(1)
GROUPS = pp.palette("groups", {"control": "#3b6fb6", "treated": "#c0392b"})
DOSES = pp.palette("doses", ["#0f6b6e", "#5c9a9c", "#a3c6c7"])

ctrl = rng.normal(0.0, 1.0, (300, 2))
trt = rng.normal(0.9, 0.8, (300, 2))
t = np.linspace(0, 10, 60)


@pp.panel
def scatter(c):
    ax = c.axes()
    for name, pts in (("control", ctrl), ("treated", trt)):
        ax.scatter(pts[:, 0], pts[:, 1], s=3, color=GROUPS[name], alpha=0.7)
    ax.set_xlabel(r"$z_1$")
    ax.set_ylabel(r"$z_2$")


@pp.panel
def response(c):
    ax = c.axes()
    for dose, col in zip((1, 2, 4), DOSES):
        ax.plot(t, 1 - np.exp(-t * dose / 6), color=col)
    ax.set_xlabel("time (h)")
    ax.set_ylabel("response")
    ax.set_ylim(0, 1.05)


@pp.panel
def bars(c):
    ax = c.axes(margins=(0.40, 0.16, 0.06, 0.12))
    vals = [ctrl[:, 0].std(), trt[:, 0].std()]
    ax.bar([0, 1], vals, color=list(GROUPS.values()), width=0.6)
    ax.set_xticks([0, 1], list(GROUPS))
    ax.set_ylabel(r"$\sigma(z_1)$")
    ax.tick_params(axis="x", length=0)


@pp.panel(dead_space=False)
def key(c):
    c.key((0.0, c.h - 0.55, c.w, 0.4), [(k, v) for k, v in GROUPS.items()], align="left")
    c.key((0.0, 0.25, c.w, 0.55), [(f"{d}x dose", col, "-") for d, col in zip((1, 2, 4), DOSES)],
          line=0.18, align="left")


@pp.panel
def hist(c):
    ax = c.axes()
    bins = np.linspace(-3, 4, 30)
    for name, pts in (("control", ctrl), ("treated", trt)):
        ax.hist(pts[:, 1], bins=bins, color=GROUPS[name], alpha=0.6)
    ax.set_xlabel(r"$z_2$")
    ax.set_ylabel("cells")
