"""Neutrals, a registry of named colour roles, the forbidden tab10/tab20 sets, and a CVD check."""
import itertools
import warnings

import numpy as np

INK, MUTED, GREY, BACKDROP = "#222222", "#8a8a8a", "#c9c9c9", "#e9e9ec"
NEUTRALS = {INK, MUTED, GREY, BACKDROP, "#ffffff", "#000000"}

TAB10 = ("#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
         "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf")
TAB20 = ("#1f77b4", "#aec7e8", "#ff7f0e", "#ffbb78", "#2ca02c", "#98df8a", "#d62728",
         "#ff9896", "#9467bd", "#c5b0d5", "#8c564b", "#c49c94", "#e377c2", "#f7b6d2",
         "#7f7f7f", "#c7c7c7", "#bcbd22", "#dbdb8d", "#17becf", "#9edae5")
FORBIDDEN = frozenset(TAB10) | frozenset(TAB20)

_registry: dict = {}


def _hex(c) -> str:
    from matplotlib.colors import to_hex
    return to_hex(c).lower()


def palette(role: str, colors):
    """Register ``colors`` (a list or a {key: colour} dict) under ``role`` and return it unchanged."""
    values = list(colors.values()) if isinstance(colors, dict) else list(colors)
    hexes = [_hex(c) for c in values]
    bad = sorted(set(hexes) & FORBIDDEN)
    if bad:
        raise ValueError(f"palette {role!r} uses tab10/tab20 colours: {', '.join(bad)}")
    _registry[role] = tuple(hexes)
    return colors


def registered() -> dict:
    return dict(_registry)


def clear_registry():
    _registry.clear()


def reuse_report(min_overlap: float = 0.5) -> list:
    """Pairs of roles whose non-neutral colour sets overlap by at least ``min_overlap`` (Jaccard)."""
    out = []
    for (ra, ca), (rb, cb) in itertools.combinations(_registry.items(), 2):
        a, b = set(ca) - NEUTRALS, set(cb) - NEUTRALS
        if not a or not b:
            continue
        j = len(a & b) / len(a | b)
        if j >= min_overlap:
            out.append((ra, rb, j))
    return out


# cvd simulation (Machado et al. 2009, severity 1.0) applied in linear rgb
_CVD = {
    "protan": np.array([[0.152286, 1.052583, -0.204868],
                        [0.114503, 0.786281, 0.099216],
                        [-0.003882, -0.048116, 1.051998]]),
    "deutan": np.array([[0.367322, 0.860646, -0.227968],
                        [0.280085, 0.672501, 0.047413],
                        [-0.011820, 0.042940, 0.968881]]),
    "tritan": np.array([[1.255528, -0.076749, -0.178779],
                        [-0.078411, 0.930809, 0.147602],
                        [0.004733, 0.691367, 0.303900]]),
}


def _to_rgb(colors) -> np.ndarray:
    from matplotlib.colors import to_rgb
    return np.array([to_rgb(c) for c in colors])


def _lin(srgb):
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def _delin(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def _lab(srgb):
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = _lin(srgb) @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.column_stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]),
                            200 * (f[:, 1] - f[:, 2])])


def delta_e2000(lab1, lab2):
    """CIEDE2000 colour difference between rows of two Lab arrays."""
    L1, a1, b1 = lab1.T
    L2, a2, b2 = lab2.T
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(C1p * C2p == 0, 0, dh)
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hs = h1p + h2p
    hbp = np.where(np.abs(h1p - h2p) > 180, (hs + 360) / 2, hs / 2) % 360
    hbp = np.where(C1p * C2p == 0, hs, hbp)
    T = (1 - 0.17 * np.cos(np.radians(hbp - 30)) + 0.24 * np.cos(np.radians(2 * hbp))
         + 0.32 * np.cos(np.radians(3 * hbp + 6)) - 0.20 * np.cos(np.radians(4 * hbp - 63)))
    dth = 30 * np.exp(-(((hbp - 275) / 25) ** 2))
    Rc = 2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / np.sqrt(20 + (Lbp - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
    Rt = -np.sin(np.radians(2 * dth)) * Rc
    return np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2
                   + Rt * (dCp / Sc) * (dHp / Sh))


def simulate(colors, kind: str) -> np.ndarray:
    """sRGB colours as seen under ``kind`` in {"normal", "protan", "deutan", "tritan"}."""
    rgb = _to_rgb(colors)
    if kind == "normal":
        return rgb
    return _delin(_lin(rgb) @ _CVD[kind].T)


def cvd_report(colors) -> dict:
    """Smallest pairwise CIEDE2000 distance, and the pair that has it, per vision type."""
    colors = list(colors.values()) if isinstance(colors, dict) else list(colors)
    out = {}
    pairs = list(itertools.combinations(range(len(colors)), 2))
    if not pairs:
        return out
    i, j = np.array(pairs).T
    for kind in ("normal", "protan", "deutan", "tritan"):
        lab = _lab(simulate(colors, kind))
        d = delta_e2000(lab[i], lab[j])
        k = int(np.argmin(d))
        out[kind] = (float(d[k]), colors[i[k]], colors[j[k]])
    return out


def check_cvd(colors, min_de: float = 10.0, warn: bool = True) -> bool:
    """Whether every pair stays at least ``min_de`` apart under every vision type."""
    ok = True
    for kind, (d, a, b) in cvd_report(colors).items():
        if d < min_de:
            ok = False
            if warn:
                warnings.warn(f"{kind}: {a} and {b} are only {d:.1f} apart (CIEDE2000)",
                              stacklevel=2)
    return ok
