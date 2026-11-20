import matplotlib.pyplot as plt
import numpy as np

import data as D
import polyplot as pp
from colors import CONDITION, METHOD, TYPE
from polyplot import mpl as pm


@pp.panel
def curves(c):
    t, y = D.curves()
    ax = c.axes((0.34, 0.62, c.w - 0.40, c.h - 0.76))
    for name, row in zip(D.TYPES, y):
        ax.plot(t, row, color=TYPE[name], lw=1.0)
    ax.set_xlabel("time (E)")
    ax.set_ylabel("share shifted")
    ax.set_ylim(0, 1)
    ax.set_yticks([0, 0.5, 1], ["0", "0.5", "1"])
    c.key((0.04, 0.02, c.w - 0.08, 0.34), [(n, TYPE[n], "-") for n in D.TYPES], ncol=2, line=0.14)


@pp.panel(letter_offset=(0.0, 0.02))
def conditions(c):
    ax = c.axes(margins=(0.40, 0.22, 0.04, 0.12))
    pm.boxes(ax, D.conditions(), list(CONDITION.values()))
    ax.set_xticks([1, 2, 3], list(CONDITION))
    ax.tick_params(axis="x", length=0)
    ax.set_ylabel("effect")


@pp.panel
def methods(c):
    scores = D.method_scores()
    ax = c.axes(margins=(0.62, 0.30, 0.10, 0.12))
    for i, m in enumerate(D.METHODS):
        pm.lollipop(ax, i, scores[m].mean(), METHOD[m], hollow=(m == "baseline C"))
    ax.set_yticks(range(len(D.METHODS)), D.METHODS)
    ax.set_ylim(len(D.METHODS) - 0.5, -0.5)
    ax.tick_params(axis="y", length=0)
    pm.despine(ax, keep=("bottom",))
    ax.set_xlabel("distortion")


@pp.panel
def heat(c):
    m = D.heat()
    ax = c.axes((0.40, 0.30, c.w - 0.74, c.h - 0.38))
    im = ax.imshow(m, cmap="RdBu_r", vmin=-2, vmax=2, aspect="auto")
    ax.set_yticks(range(m.shape[0]), D.GENES[:m.shape[0]], fontstyle="italic")
    ax.set_xticks(range(m.shape[1]), [t[:4] for t in D.TYPES], rotation=90)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    c.cbar((c.w - 0.28, 0.30, 0.05, c.h - 0.38), im, "z-score", ticks=[-2, 0, 2])


@pp.panel
def composition(c):
    stages, p = D.composition()
    ax = c.axes(margins=(0.40, 0.30, 0.10, 0.12))
    left = np.zeros(len(stages))
    for j, name in enumerate(D.TYPES):
        ax.barh(range(len(stages)), p[:, j], left=left, color=TYPE[name], height=0.72)
        left += p[:, j]
    ax.set_yticks(range(len(stages)), stages)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.5, 1])
    ax.set_xlabel("proportion")
    ax.tick_params(axis="y", length=0)
    pm.despine(ax, keep=("bottom",))


@pp.panel
def volcano(c):
    lfc, nl = D.volcano()
    ax = c.axes()
    sig = (np.abs(lfc) > 1.5) & (nl > 3)
    ax.scatter(lfc[~sig], nl[~sig], s=2, color=pp.GREY, linewidths=0, rasterized=True)
    ax.scatter(lfc[sig], nl[sig], s=3, color=METHOD["ours"], linewidths=0)
    idx = np.arange(len(D.GENES))
    pm.repel(ax, lfc[idx], nl[idx], D.GENES, fs=6.0, sweeps=8)
    ax.set_xlabel(r"$\log_2$ fold change")
    ax.set_ylabel(r"$-\log_{10}\,p$")


def calibration(w, h):
    n, err = D.calibration()
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0.40 / w, 0.30 / h, (w - 0.48) / w, (h - 0.42) / h])
    ax.plot(n, err, "o-", color=METHOD["ours"], ms=3, mec="white", mew=0.5)
    pm.scale_axis(ax, "x", n, log=True)
    ax.set_xlabel("cells")
    ax.set_ylabel("error")
    return fig


def _mini(c, k, bottom):
    t, y = D.curves()
    ax = c.axes(margins=(0.20, bottom, 0.04, 0.04))
    ax.fill_between(t, 0, y[k], color=TYPE[D.TYPES[k]], alpha=0.35, lw=0)
    ax.plot(t, y[k], color=TYPE[D.TYPES[k]])
    ax.set_ylim(0, 1.25)
    ax.set_yticks([0, 1])
    ax.set_xticks([8, 9])
    ax.text(0.04, 0.96, D.TYPES[k], transform=ax.transAxes, va="top", fontsize=c.theme.fs_key)
    return ax


@pp.panel
def mini_neural(c):
    _mini(c, 0, bottom=0.08).set_xticklabels([])


@pp.panel
def mini_blood(c):
    _mini(c, 4, bottom=0.16)


@pp.panel
def heldout_error(c):
    frac, y = D.heldout()
    ax = c.axes()
    for m in D.METHODS:
        ax.plot(frac, y[m], color=METHOD[m], ls="--" if m == "baseline C" else "-")
    ax.set_xlabel("held-out fraction")
    ax.set_ylabel("error")


@pp.panel
def heldout_rank(c):
    frac, y = D.heldout()
    ranks = np.argsort(np.argsort(np.vstack([y[m] for m in D.METHODS]), axis=0), axis=0) + 1
    ax = c.axes()
    for i, m in enumerate(D.METHODS):
        ax.plot(frac, ranks[i] + 0.04 * i, "o", ms=2.5, color=METHOD[m])
    ax.set_yticks([1, 2, 3, 4])
    ax.invert_yaxis()
    ax.set_xlabel("held-out fraction")
    ax.set_ylabel("rank")


@pp.panel
def timeline(c):
    t, y = D.timeline()
    ax = c.axes((0.40, 0.52, c.w - 0.46, c.h - 0.60))
    for name, v in y.items():
        ax.plot(t, v, color=CONDITION[name])
    ax.axhline(0, color=pp.GREY, lw=0.5, zorder=0)
    ax.set_xlabel("hours")
    ax.set_ylabel(r"$\Delta$ signal")
    ax.set_xlim(0, 48)
    c.key((0.10, 0.02, c.w - 0.14, 0.14), [(n, CONDITION[n], "-") for n in D.CONDITIONS],
          ncol=3, line=0.14)


@pp.panel(dead_space=False)
def method_key(c):
    c.key((0.0, 0.35, c.w, c.h - 0.7), [(m, METHOD[m], "--" if m == "baseline C" else "-")
                                         for m in D.METHODS], line=0.16, align="left")
