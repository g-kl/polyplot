import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb

import data as D
import polyplot as pp
from polyplot import mpl as pm

TYPE = pp.palette("cell type", dict(zip(D.TYPES, ["#40ADA6", "#1C6F68", "#9C74B4", "#E3A600",
                                                  "#D6543A", "#A39D92"])))
CONDITION = pp.palette("condition", dict(zip(D.CONDITIONS, ["#bdbdbd", "#3b4796", "#5d8a4e"])))
METHOD = pp.palette("method", dict(zip(D.METHODS, ["#0f6b6e", "#c47a3d", "#7a3d8c", "#4a6fa5"])))
SOMITE = "#9c5468"                      # the first somite in assets/mouse_embryo.svg


def map_axes(c, bottom):
    """A bare axes over the top of the panel, framed on the embedding's dense region."""
    box = (0.24, bottom, c.w - 0.28, c.h - bottom - 0.04)
    ax = c.axes(box)
    x, y, _, _ = D.embedding()
    xlim, ylim = pm.window(x, y, box)
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    pm.bare(ax)
    return ax


@pp.panel
def types_map(c):
    x, y, k, _ = D.embedding()
    ax = map_axes(c, bottom=0.50)
    rgb = np.array([to_rgb(TYPE[t]) for t in D.TYPES])[k]
    ax.scatter(x, y, s=0.25, c=rgb, linewidths=0, rasterized=True)
    c.key((0.02, 0.02, c.w - 0.04, 0.44), list(TYPE.items()), ncol=2)


@pp.panel
def time_map(c):
    x, y, _, pt = D.embedding()
    ax = map_axes(c, bottom=0.50)
    order = np.argsort(pt)
    sc = ax.scatter(x[order], y[order], s=0.25, c=pt[order], cmap="viridis", linewidths=0,
                    rasterized=True)
    # "time" level with the first row of b's key; the build flags the space this leaves below
    c.cbar((0.30, 0.28, c.w - 0.56, 0.05), sc, "time", ticks=[0, 0.5, 1])


@pp.panel
def somites(c):
    stage, count = D.somites()
    ax = c.axes()
    slope, icept = np.polyfit(stage, count, 1)
    ax.plot([8, 10], [slope * 8 + icept, slope * 10 + icept], color=pp.GREY, lw=0.8, zorder=1)
    ax.scatter(stage, count, s=7, color=SOMITE, linewidths=0, zorder=2)
    ax.set_xlim(7.9, 10.1)
    ax.set_xticks([8, 9, 10], ["E8", "E9", "E10"])
    ax.set_ylim(0, None)
    ax.set_xlabel("stage")
    ax.set_ylabel("somites")


@pp.panel
def conditions(c):
    ax = c.axes(margins=(0.40, 0.22, 0.04, 0.12))
    pm.boxes(ax, D.conditions(), list(CONDITION.values()))
    ax.set_xticks([1, 2, 3], list(CONDITION))
    ax.tick_params(axis="x", length=0)
    ax.set_ylabel("segment length")


@pp.panel
def volcano(c):
    lfc, nl = D.volcano()
    ax = c.axes()
    hit = (np.abs(lfc) > 1.5) & (nl > 3)
    ax.scatter(lfc[~hit], nl[~hit], s=2, color=pp.GREY, linewidths=0, rasterized=True)
    ax.scatter(lfc[hit], nl[hit], s=3, color=CONDITION["KD"], linewidths=0)
    ax.set_xlim(-4.5, 4.5)
    named = np.arange(len(D.GENES))
    pm.repel(ax, lfc[named], nl[named], D.GENES, fs=6.0, sweeps=8)
    ax.set_xlabel(r"$\log_2$ fold change")
    ax.set_ylabel(r"$-\log_{10}\,p$")


@pp.panel
def heldout(c):
    frac, err = D.heldout()
    ax = c.axes((0.40, 0.62, c.w - 0.46, c.h - 0.74))
    for m in D.METHODS:
        ax.plot(frac, err[m], color=METHOD[m])
    ax.set_xlabel("held-out fraction")
    ax.set_ylabel("error")
    c.key((0.04, 0.02, c.w - 0.08, 0.30), [(m, METHOD[m], "-") for m in D.METHODS], ncol=2,
          line=0.14)


def calibration(w, h):
    n, err = D.calibration()
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0.40 / w, 0.30 / h, (w - 0.48) / w, (h - 0.42) / h])
    ax.plot(n, err, "o-", color=METHOD["ours"], ms=3, mec="white", mew=0.5)
    pm.scale_axis(ax, "x", n, log=True)
    ax.set_xlabel("cells")
    ax.set_ylabel("error")
    return fig
