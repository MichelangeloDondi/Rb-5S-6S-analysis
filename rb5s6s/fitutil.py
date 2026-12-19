"""Shared fit utilities."""

from __future__ import annotations

import numpy as np


def feasible_p0(p0, lo, hi):
    """Project a seed vector into [lo, hi] before calling least_squares."""
    p0 = np.asarray(p0, float)
    lo = np.asarray(lo, float)
    hi = np.asarray(hi, float)
    span = np.where(np.isfinite(hi - lo), hi - lo, 0.0)
    eps = np.where(span > 0, 1e-9 * span, 0.0)
    return np.minimum(np.maximum(p0, lo + eps), hi - eps)


def cov_from_jac(jac: np.ndarray) -> np.ndarray:
    """Return the covariance (J^T J)^-1 from an SVD, without forming J^T J."""
    _, s, VT = np.linalg.svd(jac, full_matrices=False)
    thresh = np.finfo(float).eps * max(jac.shape) * (s[0] if s.size else 0.0)
    # Divide only the safe singular values; np.where would also evaluate 1/s for
    # the zero entries and raise a divide warning.
    s_inv2 = np.zeros_like(s)
    good = s > thresh
    s_inv2[good] = 1.0 / s[good] ** 2
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        cov = (VT.T * s_inv2) @ VT
    return cov
