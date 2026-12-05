"""Resolving power: can an observable answer the question being asked of it?"""

from __future__ import annotations

from typing import Sequence

import numpy as np


def block_noise(frame, col: str, group: str = "peak") -> float:
    """Relative scatter between blocks at fixed conditions, averaged over groups."""
    g = frame.groupby(group)[col]
    return float((g.std() / g.mean()).mean())


def dynamic_range(frame, col: str, by: str) -> float:
    """ln(max/min) of the per-`by` mean of `col` -- the signal, in log space."""
    per = frame.groupby(by)[col].mean()
    return float(np.log(per.max() / per.min()))


def verdict(ratio: float) -> str:
    """Three coarse bands."""
    if ratio > 10:
        return "RESOLVES"
    return "MARGINAL" if ratio > 3 else "CANNOT_RESOLVE"


def variance_reduction(resid: np.ndarray) -> float:
    """How much the scatter shrinks when the rows are averaged."""
    resid = np.asarray(resid, dtype=float)
    return float(resid.std(ddof=1) / resid.mean(axis=0).std(ddof=1))


def averaging_test(resid: np.ndarray, n_perm: int = 20000,
                   seed: int = 1) -> dict:
    """Does the block scatter average down, or is part of it common?"""
    resid = np.asarray(resid, dtype=float)
    obs = variance_reduction(resid)
    rng = np.random.default_rng(seed)
    null = np.empty(n_perm)
    for i in range(n_perm):
        null[i] = variance_reduction(
            np.array([rng.permutation(row) for row in resid]))
    return {
        "observed": obs,
        "null_median": float(np.median(null)),
        "null_lo90": float(np.percentile(null, 5)),
        "null_hi90": float(np.percentile(null, 95)),
        "p_common": float((null <= obs).mean()),
    }


def common_variance_fraction(observed: float, n_groups: int) -> float:
    """Fraction of the block variance shared across groups, from `observed`."""
    inv = 1.0 / observed**2
    f = (inv - 1.0 / n_groups) / (1.0 - 1.0 / n_groups)
    return float(min(max(f, 0.0), 1.0))


def projection(signal_mhz: Sequence[float], noise_mhz: float,
               noise_cut: float = 1.0) -> list:
    """Signal-to-block-noise for a set of candidate signal sizes."""
    return [float(s / (noise_mhz / noise_cut)) for s in signal_mhz]
