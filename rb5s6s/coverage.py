"""Injection-recovery coverage of the collisional bound."""

from __future__ import annotations

from typing import Dict

import numpy as np

from .beta import collisional_slope
from .density import density_units

_TEMPS = (70.0, 90.0, 110.0, 130.0)
_N = np.array([density_units(t) for t in _TEMPS])
_NPTS = len(_TEMPS)
_W0 = 4.8            # MHz baseline width (natural (x) transit (x) laser, ~constant in N)
_SEM = 0.05         # within-block statistical error per condition (MHz)


def coverage_study(beta_true: float, *, block_sigma: float = 0.12,
                   n_trials: int = 2000, seed: int = 0) -> Dict:
    """Simulate the four-point collisional bound at a known beta_true.

    Returns the bias, the 95% coverage and, at beta_true = 0, the false-MEASUREMENT rate.
    """
    rng = np.random.default_rng(seed)
    betas, covered, called_meas = [], 0, 0
    E = np.full(_NPTS, _SEM)
    for _ in range(n_trials):
        # true line + between-block scatter (common drift-like wander) + within-block noise
        W = _W0 + beta_true * _N \
            + rng.normal(0.0, block_sigma, _NPTS) + rng.normal(0.0, _SEM, _NPTS)
        r = collisional_slope(_N, W, E)
        betas.append(r["beta_eff"])
        if r["bound95_nscale"] >= beta_true:
            covered += 1
        if r["verdict"] == "MEASUREMENT":
            called_meas += 1
    betas = np.array(betas)
    cov = covered / n_trials
    fm = called_meas / n_trials
    return {
        "beta_true": beta_true, "n_trials": n_trials, "block_sigma": block_sigma,
        "bias": float(betas.mean() - beta_true),
        "bias_se": float(betas.std(ddof=1) / np.sqrt(n_trials)),
        "scatter": float(betas.std(ddof=1)),
        "scatter_se": float(betas.std(ddof=1) / np.sqrt(2.0 * (n_trials - 1))),
        "coverage": cov,
        "coverage_se": float(np.sqrt(max(cov * (1.0 - cov), 0.0) / n_trials)),
        "false_measurement_rate": fm,
        "false_measurement_rate_se": float(np.sqrt(max(fm * (1.0 - fm), 0.0) / n_trials)),
    }


def minimum_detectable_beta(targets=(0.5, 0.95), *, grid=None,
                            block_sigma: float = 0.12, n_trials: int = 2000,
                            seed: int = 1) -> Dict[float, float]:
    """Return the minimum detectable effect.

    This is the true beta at which the analysis calls a MEASUREMENT with probability `target`.
    """
    if grid is None:
        grid = (0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20, 0.30)
    xs = np.asarray(grid, dtype=float)
    ys = np.array([coverage_study(b, block_sigma=block_sigma, n_trials=n_trials,
                                  seed=seed)["false_measurement_rate"]
                   for b in xs])
    out = {}
    for t in targets:
        out[float(t)] = float(np.interp(t, ys, xs)) if ys.max() >= t else float("nan")
    return out
