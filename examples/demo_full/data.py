"""Synthetic data for the demo figure, generated once per process."""
from functools import cache

import numpy as np

TYPES = ["neural", "crest", "mesoderm", "endoderm", "blood", "epiblast"]
CONDITIONS = ["control", "knockdown", "rescue"]
METHODS = ["ours", "baseline A", "baseline B", "baseline C"]
GENES = ["Tbx5", "Gata6", "Hand1", "Nkx2-5", "Myh6", "Irx3", "Sox2", "Foxa2", "Msx2",
         "Pax3", "Mecom", "Klf2"]


@cache
def embedding(n=50_000, seed=0):
    rng = np.random.default_rng(seed)
    centres = np.array([[-2.5, 1.5], [-1.0, 2.8], [1.4, 1.2], [2.6, -1.4], [-0.4, -2.4], [0.2, 0.1]])
    spread = np.array([0.55, 0.35, 0.7, 0.45, 0.3, 0.4])
    k = rng.choice(len(TYPES), n, p=[0.25, 0.1, 0.3, 0.15, 0.08, 0.12])
    xy = centres[k] + rng.normal(size=(n, 2)) * spread[k, None]
    bend = 0.35 * np.sin(xy[:, 0])
    xy[:, 1] += bend
    pseudotime = np.hypot(*(xy - centres[5]).T) / 4 + rng.normal(0, 0.03, n)
    return xy[:, 0], xy[:, 1], k, np.clip(pseudotime, 0, 1)


@cache
def curves(seed=1):
    rng = np.random.default_rng(seed)
    t = np.linspace(7.5, 9.5, 40)
    onset = rng.uniform(7.8, 8.8, len(TYPES))
    rate = rng.uniform(3, 7, len(TYPES))
    y = 1 / (1 + np.exp(-rate[:, None] * (t[None] - onset[:, None])))
    return t, y * rng.uniform(0.7, 1.0, (len(TYPES), 1))


@cache
def conditions(seed=2):
    rng = np.random.default_rng(seed)
    return [rng.normal(m, s, 60) for m, s in ((1.0, 0.25), (0.45, 0.3), (0.85, 0.28))]


@cache
def method_scores(seed=3):
    rng = np.random.default_rng(seed)
    base = np.array([0.42, 0.71, 0.66, 0.9])
    return {m: base[i] * rng.uniform(0.95, 1.05, 3) for i, m in enumerate(METHODS)}


@cache
def heat(seed=4):
    rng = np.random.default_rng(seed)
    return rng.normal(0, 1, (len(GENES[:7]), len(TYPES))).round(2)


@cache
def composition(seed=5):
    rng = np.random.default_rng(seed)
    p = rng.dirichlet(np.full(len(TYPES), 2.0), 5)
    return [f"E{d}" for d in (7.5, 8.0, 8.5, 9.0, 9.5)], p


@cache
def volcano(n=600, seed=6):
    rng = np.random.default_rng(seed)
    lfc = rng.normal(0, 1.0, n)
    p = np.clip(np.exp(-np.abs(lfc) * rng.uniform(1.0, 4.0, n)), 1e-12, 1)
    lfc[:len(GENES)] = rng.choice([-1, 1], len(GENES)) * rng.uniform(2.0, 3.5, len(GENES))
    p[:len(GENES)] = 10.0 ** -rng.uniform(4, 9, len(GENES))
    return lfc, -np.log10(p)


@cache
def calibration(seed=7):
    rng = np.random.default_rng(seed)
    n = np.array([30, 100, 300, 1000, 3000, 10000, 30000])
    err = 2.0 / np.sqrt(n) * rng.uniform(0.9, 1.1, len(n))
    return n, err


@cache
def heldout(seed=8):
    rng = np.random.default_rng(seed)
    frac = np.linspace(0.05, 0.5, 10)
    return frac, {m: 0.2 + (0.4 + 0.25 * i) * frac + rng.normal(0, 0.01, len(frac))
                  for i, m in enumerate(METHODS)}


@cache
def timeline(seed=9):
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 48, 97)
    y = {c: np.cumsum(rng.normal(0.02 * (1 - i), 0.15, len(t))) for i, c in enumerate(CONDITIONS)}
    return t, y
