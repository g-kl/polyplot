"""Synthetic data for the demo figure, generated once per process."""
from functools import cache

import numpy as np

TYPES = ["neural", "crest", "mesoderm", "endoderm", "blood", "epiblast"]
CONDITIONS = ["control", "KD", "rescue"]
METHODS = ["ours", "baseline A", "baseline B", "baseline C"]
GENES = ["Tbx6", "Msgn1", "Hes7", "Lfng", "Dll1", "Meox1", "Tcf15", "Pax3"]


@cache
def embedding(n=50_000, seed=0):
    rng = np.random.default_rng(seed)
    centers = np.array([[-2.5, 1.5], [-1.0, 2.8], [1.4, 1.2], [2.6, -1.4], [-0.4, -2.4], [0.2, 0.1]])
    spread = np.array([0.55, 0.35, 0.7, 0.45, 0.3, 0.4])
    k = rng.choice(len(TYPES), n, p=[0.25, 0.1, 0.3, 0.15, 0.08, 0.12])
    xy = centers[k] + rng.normal(size=(n, 2)) * spread[k, None]
    xy[:, 1] += 0.35 * np.sin(xy[:, 0])
    pseudotime = np.hypot(*(xy - centers[5]).T) / 4 + rng.normal(0, 0.03, n)
    return xy[:, 0], xy[:, 1], k, np.clip(pseudotime, 0, 1)


@cache
def somites(n=48, seed=1):
    rng = np.random.default_rng(seed)
    stage = np.sort(rng.uniform(8.0, 10.0, n))
    count = np.clip(np.round(13.5 * (stage - 7.6) + rng.normal(0, 1.6, n)), 1, None)
    return stage, count


@cache
def conditions(seed=2):
    rng = np.random.default_rng(seed)
    return [rng.normal(m, s, 60) for m, s in ((1.0, 0.25), (0.45, 0.3), (0.85, 0.28))]


@cache
def volcano(n=600, seed=3):
    rng = np.random.default_rng(seed)
    lfc = rng.normal(0, 1.0, n)
    p = np.clip(np.exp(-np.abs(lfc) * rng.uniform(1.0, 4.0, n)), 1e-12, 1)
    k = len(GENES)
    lfc[:k] = rng.choice([-1, 1], k) * rng.uniform(2.0, 3.5, k)
    p[:k] = 10.0 ** -rng.uniform(5, 9, k)
    return lfc, -np.log10(p)


@cache
def heldout(seed=4):
    rng = np.random.default_rng(seed)
    frac = np.linspace(0.05, 0.5, 10)
    return frac, {m: 0.2 + (0.4 + 0.25 * i) * frac + rng.normal(0, 0.01, len(frac))
                  for i, m in enumerate(METHODS)}


@cache
def calibration(seed=5):
    rng = np.random.default_rng(seed)
    n = np.array([30, 100, 300, 1000, 3000, 10000, 30000])
    return n, 2.0 / np.sqrt(n) * rng.uniform(0.9, 1.1, len(n))
