"""Matplotlib helpers in the house style: spines, keys, colourbars, crops, label placement, scales."""
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import (FixedLocator, FuncFormatter, LogLocator, NullFormatter,
                               NullLocator)

from .palettes import GREY
from .theme import resolve


def despine(ax, keep=("left", "bottom")):
    """Hide every spine not in ``keep``."""
    for name, sp in ax.spines.items():
        sp.set_visible(name in keep)


def bare(ax):
    """No ticks, no spines."""
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def fmt(v, digits=3) -> str:
    return f"{v:.{digits}g}"


def fmt_log(v) -> str:
    """A log-axis tick label: $10^{k}$ for powers of ten at or beyond 1e3 / 1e-3, else ``fmt``."""
    k = np.log10(v) if v > 0 else 0.0
    if np.isclose(k, round(k)) and abs(round(k)) >= 3:
        return f"$10^{{{int(round(k))}}}$"
    return fmt(v)


def text_sizes(ax, labels, fs) -> np.ndarray:
    """(width, height) of each label in display pixels, measured with the figure's renderer."""
    r = ax.figure.canvas.get_renderer()
    out = []
    for s in labels:
        t = ax.text(0, 0, s, fontsize=fs)
        e = t.get_window_extent(r)
        out.append((e.width, e.height))
        t.remove()
    return np.asarray(out, float).reshape(-1, 2)


def key(ax, items, *, ncol=1, fs=None, ms=None, gap=None, colgap=None, frame=False, pad=None,
        line=0.0, color=None, align="center", theme=None):
    """A swatch key drawn in a bare axes, laid out in inches and filled column by column.

    An item is (label, colour) or (label, colour, marker). With ``line`` > 0 every swatch
    is a line sample of that length in inches and the third element is a linestyle.
    Columns are as wide as their labels and the block is centred in the axes (``align``
    "left" puts it at the left edge, past the frame padding); ``frame`` draws a rounded frame ``pad`` inches out from the block over the axes' full height.
    """
    t = resolve(theme)
    fs = t.fs_key if fs is None else fs
    ms = t.key_marker if ms is None else ms
    gap = t.key_gap if gap is None else gap
    colgap = t.key_colgap if colgap is None else colgap
    pad = t.key_pad if pad is None else pad
    color = t.ink if color is None else color

    bare(ax)
    fig = ax.figure
    w_in = ax.get_position().width * fig.get_figwidth()
    h_in = ax.get_position().height * fig.get_figheight()
    ax.set_xlim(0, w_in)
    ax.set_ylim(h_in, 0)

    rows = int(np.ceil(len(items) / ncol))
    lab_w = text_sizes(ax, [i[0] for i in items], fs)[:, 0] / fig.dpi
    half = line / 2 if line else ms / 144.0
    cols = [lab_w[c * rows:(c + 1) * rows] for c in range(ncol)]
    cw = [2 * half + gap + (c.max() if len(c) else 0.0) for c in cols]
    row_h = h_in / rows
    block = sum(cw) + colgap * (ncol - 1)
    x0 = (pad if frame else 0.0) if align == "left" else (w_in - block) / 2

    for i, item in enumerate(items):
        c, r = divmod(i, rows)
        x = x0 + sum(cw[:c]) + colgap * c
        y = (r + 0.5) * row_h
        if line:
            ax.plot([x, x + 2 * half], [y, y], color=item[1], lw=0.9,
                    ls=item[2] if len(item) > 2 else "-", clip_on=False)
        else:
            ax.plot([x + half], [y], marker=item[2] if len(item) > 2 else "o", ms=ms,
                    color=item[1], mec=item[1], mew=0.8, clip_on=False, ls="none")
        ax.text(x + 2 * half + gap, y, item[0], va="center", ha="left", fontsize=fs,
                color=color, clip_on=False)

    if frame:
        from matplotlib.patches import FancyBboxPatch
        ax.add_patch(FancyBboxPatch(
            (x0 - pad, 0.0), block + 2 * pad, h_in,
            boxstyle=f"round,pad=0,rounding_size={t.key_round}", fc="none",
            ec=t.key_frame, lw=0.4, clip_on=False, zorder=0))
    return ax


def cbar(cax, mappable, label=None, *, orientation=None, ticks=None, ticklabels=None,
         theme=None):
    """A flat colourbar in ``cax``: no outline, short ticks, label above (horizontal) or beside."""
    t = resolve(theme)
    fig = cax.figure
    if orientation is None:
        pos = cax.get_position()
        wide = pos.width * fig.get_figwidth() >= pos.height * fig.get_figheight()
        orientation = "horizontal" if wide else "vertical"
    cb = fig.colorbar(mappable, cax=cax, orientation=orientation)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=t.fs_key, width=0.4, length=1.8, pad=1.0)
    if ticks is not None:
        cb.set_ticks(ticks)
    if ticklabels is not None:
        cb.set_ticklabels(ticklabels)
    if label:
        cb.set_label(label, fontsize=t.fs_key, labelpad=2.0)
        if orientation == "horizontal":
            cb.ax.xaxis.set_label_position("top")
    return cb


def window(x, y, aspect, *, main=False, bins=60, frac=0.02, pad=0.04):
    """(xlim, ylim) around the dense part of a point cloud, widened to ``aspect`` (w / h).

    A histogram bin holding at least ``frac`` of the densest bin is in frame; ``main``
    keeps only the connected block of bins around the densest one (needs scipy).
    ``aspect`` may also be an axes box (x, y, w, h) or a size (w, h).
    """
    if not np.isscalar(aspect):
        aspect = aspect[-2] / aspect[-1]
    h, xe, ye = np.histogram2d(x, y, bins=bins)
    m = h >= frac * h.max()
    if main:
        from scipy import ndimage
        lab, _ = ndimage.label(m)
        m = lab == lab[np.unravel_index(np.argmax(h), h.shape)]
    xi, yi = np.nonzero(m)
    x0, x1 = xe[xi.min()], xe[xi.max() + 1]
    y0, y1 = ye[yi.min()], ye[yi.max() + 1]
    p = pad * max(x1 - x0, y1 - y0)
    x0, x1, y0, y1 = x0 - p, x1 + p, y0 - p, y1 + p
    have = (x1 - x0) / (y1 - y0)
    if have < aspect:
        g = ((y1 - y0) * aspect - (x1 - x0)) / 2
        x0, x1 = x0 - g, x1 + g
    else:
        g = ((x1 - x0) / aspect - (y1 - y0)) / 2
        y0, y1 = y0 - g, y1 + g
    return (x0, x1), (y0, y1)


def _overlap(box, others):
    dx = (np.minimum(box[:, None, 2], others[None, :, 2])
          - np.maximum(box[:, None, 0], others[None, :, 0]))
    dy = (np.minimum(box[:, None, 3], others[None, :, 3])
          - np.maximum(box[:, None, 1], others[None, :, 1]))
    return np.clip(dx, 0, None) * np.clip(dy, 0, None)


def _cut(a, b, boxes):
    d = np.where(np.abs(b - a) < 1e-9, 1e-9, b - a)
    t0 = (boxes[:, None, :2] - a[None]) / d[None]
    t1 = (boxes[:, None, 2:] - a[None]) / d[None]
    lo = np.maximum(np.minimum(t0, t1).max(2), 0.0)
    hi = np.minimum(np.maximum(t0, t1).min(2), 1.0)
    return lo < hi


def repel(ax, xs, ys, labels, *, fs=None, color=None, ms=2.4, gap=1.5, step=1.8, pad=0.8,
          frame_pad=1.0, rows=15, cols=7, rings=(0.0, 3.0, 7.0, 12.0, 18.0), sweeps=14,
          line_color=GREY, theme=None):
    """Place each label near its point, sweeping collisions apart; leader lines when displaced.

    Candidates sit beside a point at one of ``rows`` heights or above/below it at one of
    ``cols`` offsets, on rings outward. Cost: overlap with other labels and markers, area
    outside the axes (plus ``frame_pad`` pt), crossings with other leaders, distance.
    Lengths are in points.
    """
    t = resolve(theme)
    fs = t.fs_key if fs is None else fs
    color = t.ink if color is None else color
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    fig = ax.figure
    fig.canvas.draw()
    ppp = fig.dpi / 72.0
    frame = np.array(ax.get_window_extent(fig.canvas.get_renderer()).extents)
    frame += np.array([-1, -1, 1, 1]) * frame_pad * ppp
    p = ax.transData.transform(np.column_stack([xs, ys]))
    wh = text_sizes(ax, labels, fs) + 2 * pad * ppp
    marks = np.column_stack([p - ms * ppp, p + ms * ppp])
    ref = float(np.median(wh[:, 0] * wh[:, 1]))

    def ladder(n):
        a, b, c = (v.ravel() for v in np.meshgrid([1.0, -1.0], np.arange(n),
                                                  np.asarray(rings), indexing="ij"))
        return a, ((b + 1) // 2) * step * np.where(b % 2, 1.0, -1.0), gap + c, c

    beside, over = ladder(rows), ladder(cols)
    ring = np.concatenate([beside[3], over[3]])

    lab = np.zeros((len(labels), 2))
    for _ in range(sweeps):
        for i in range(len(labels)):
            off = np.column_stack([
                np.concatenate([beside[0] * (beside[2] * ppp + wh[i, 0] / 2), over[1] * ppp]),
                np.concatenate([beside[1] * ppp, over[0] * (over[2] * ppp + wh[i, 1] / 2)])])
            c = p[i] + off
            box = np.column_stack([c - wh[i] / 2, c + wh[i] / 2])
            rest = np.delete(np.column_stack([p + lab - wh / 2, p + lab + wh / 2]), i, axis=0)
            out = ((np.clip(frame[0] - box[:, 0], 0, None)
                    + np.clip(box[:, 2] - frame[2], 0, None)) * wh[i, 1]
                   + (np.clip(frame[1] - box[:, 1], 0, None)
                      + np.clip(box[:, 3] - frame[3], 0, None)) * wh[i, 0])
            cost = ((12.0 * _overlap(box, rest).sum(1)
                     + 2.0 * _overlap(box, np.delete(marks, i, axis=0)).sum(1)
                     + 16.0 * out) / ref
                    + 1.5 * (_cut(np.repeat(p[[i]], len(c), 0), c, rest).sum(0)
                             + _cut(np.delete(p, i, 0), np.delete(p + lab, i, 0), box).sum(1))
                    + 0.05 * np.linalg.norm(off, axis=1) / ppp + 0.06 * ring)
            lab[i] = off[int(np.argmin(cost))]

    out = []
    for i, (s, c) in enumerate(zip(labels, np.broadcast_to(np.asarray(color, object), len(labels)))):
        lead = np.hypot(*(np.abs(lab[i]) - wh[i] / 2).clip(0, None)) > gap * ppp
        out.append(ax.annotate(
            s, (xs[i], ys[i]), textcoords="offset points", zorder=4,
            xytext=tuple(lab[i] / ppp), ha="center", va="center", fontsize=fs, color=c,
            annotation_clip=False,
            arrowprops=dict(arrowstyle="-", lw=0.3, color=line_color, shrinkA=0.0,
                            shrinkB=1.0) if lead else None))
    return out


def _labels_fit(ax, ticks, ha_first, overhang_pt, fs, label=fmt, gap_pt=3.0):
    import matplotlib as mpl
    fig = ax.figure
    px = fig.dpi / 72.0
    renderer = fig.canvas.get_renderer()
    prop = FontProperties(family=mpl.rcParams["font.family"], size=fs)
    w = []
    for v in ticks:
        s = label(v)
        math = s.startswith("$")
        w.append(renderer.get_text_width_height_descent(s, prop, ismath=math)[0])
    x = ax.transData.transform([(v, 0.0) for v in ticks])[:, 0]
    ext = [(xi, xi + wi) if i == 0 and ha_first == "left" else (xi - wi / 2, xi + wi / 2)
           for i, (xi, wi) in enumerate(zip(x, w))]
    x0, x1 = ax.transAxes.transform([(0, 0), (1, 0)])[:, 0]
    if ext[0][0] < x0 - overhang_pt * px or ext[-1][1] > x1 + overhang_pt * px:
        return False
    return all(ext[i + 1][0] - ext[i][1] >= gap_pt * px for i in range(len(ext) - 1))


def scale_axis(ax, which, values, *, log=False, pad=0.08, overhang_pt=0.0, theme=None):
    """Set a metric axis ("x" or "y") from the values it shows; returns the limits.

    Linear: from 0 (or below, for negatives) past the maximum, ticks at 0 and the largest
    one-digit value whose label fits. Log: from the 1-2-5 floor under the smallest positive
    value, 1-2-5 ticks with gridlines and minor ticks, labels only where they fit.
    ``overhang_pt`` is how far a label may reach past a spine.
    """
    t = resolve(theme)
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    hi = float(v.max()) if v.size else 1.0
    axis = ax.xaxis if which == "x" else ax.yaxis
    pos = v[v > 0]
    log = log and pos.size > 0
    if log:
        e = int(np.floor(np.log10(pos.min())))
        floor = max(m * 10.0 ** e for m in (1, 2, 5) if m * 10.0 ** e <= pos.min())
        top = 10.0 ** (np.log10(hi) + max(np.log10(hi / floor) * pad, 0.03))
        lim = (floor, top)
        ks = range(e, int(np.ceil(np.log10(top))) + 1)
        ticks = [m * 10.0 ** k for k in ks for m in (1, 2, 5) if floor <= m * 10.0 ** k <= top]
        minor = (3, 4, 6, 7, 8, 9)
        if len(ticks) < 3:
            ticks = [m * 10.0 ** k for k in ks for m in range(1, 10)
                     if floor <= m * 10.0 ** k <= top]
            minor = ()
        decades = [x for x in ticks if np.isclose(np.log10(x) % 1, 0)]
        sets = ([ticks] + ([decades] if len(decades) > 2 else [])
                + [[floor, x] for x in reversed(ticks[1:])] + [[floor]])
        ha_first = "left"
    else:
        lo = min(0.0, float(v.min())) if v.size else 0.0
        span = (hi - lo) or 1.0
        lim = (lo - span * pad if lo < 0 else 0.0, hi + span * pad)
        e = int(np.floor(np.log10(hi))) if hi > 0 else 0
        cands = [m * 10.0 ** k for k in (e - 1, e) for m in range(1, 10) if 0 < m * 10.0 ** k <= hi]
        sets = [[0.0, c] for c in reversed(cands)] + [[cands[-1] if cands else hi]]
        ha_first = "center"
    getattr(ax, f"set_{which}scale")("log" if log else "linear")
    getattr(ax, f"set_{which}lim")(*lim)
    label = fmt_log if log else fmt
    labelled = next(s for s in sets if len(s) == 1 or which == "y"
                    or _labels_fit(ax, s, ha_first, overhang_pt, t.fs_tick, label))
    if log:
        axis.set_major_locator(FixedLocator(ticks))
        axis.set_major_formatter(FuncFormatter(
            lambda x, _: fmt_log(x) if any(np.isclose(x, lv) for lv in labelled) else ""))
        axis.set_minor_locator(LogLocator(base=10, subs=minor, numticks=50) if minor
                               else NullLocator())
        axis.set_minor_formatter(NullFormatter())
        ax.grid(True, axis=which, which="major", color=GREY, lw=0.4)
        ax.set_axisbelow(True)
        if which == "x":
            axis.get_majorticklabels()[0].set_ha("left")
    else:
        axis.set_major_locator(FixedLocator(labelled))
        axis.set_major_formatter(FuncFormatter(lambda x, _: fmt(x)))
    return lim


def lollipop(ax, y, value, color, *, x0=0.0, lw=1.5, ms=5.0, hollow=False):
    """A horizontal stem from ``x0`` to ``value`` at ``y`` with a white-edged dot (hollow: white fill)."""
    ax.hlines(y, x0, value, color=color, lw=lw, alpha=0.85, zorder=2)
    ax.plot(value, y, "o", ms=ms, mfc="white" if hollow else color,
            mec=color if hollow else "white", mew=0.8 if hollow else 0.6, zorder=4)


def boxes(ax, data, colors, *, positions=None, widths=0.62, alpha=0.6, points=True,
          jitter=0.16, point_size=3.0, seed=0, theme=None):
    """Boxplots without fliers, tinted boxes with ink lines, and jittered points on top."""
    t = resolve(theme)
    positions = list(range(1, len(data) + 1)) if positions is None else list(positions)
    bp = ax.boxplot(data, positions=positions, widths=widths, showfliers=False,
                    patch_artist=True,
                    medianprops=dict(color=t.ink, linewidth=1.0),
                    whiskerprops=dict(color=t.ink, linewidth=0.7),
                    capprops=dict(color=t.ink, linewidth=0.7),
                    boxprops=dict(linewidth=0.7))
    for patch, c in zip(bp["boxes"], colors):
        patch.set_facecolor(c)
        patch.set_alpha(alpha)
        patch.set_edgecolor(t.ink)
    if points:
        rng = np.random.default_rng(seed)
        for x, v in zip(positions, data):
            v = np.asarray(v)
            ax.scatter(x + rng.uniform(-jitter, jitter, len(v)), v, s=point_size,
                       color=t.ink, alpha=0.35, linewidths=0, zorder=3)
    return bp
