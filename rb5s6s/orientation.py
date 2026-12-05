"""The sweep direction of a trace as a latent sign, and the likelihood that carries it."""
from __future__ import annotations

import numpy as np

SWEEP_ANSATZ_2025 = "rising"

__all__ = ["mixture_chi2", "posterior_plus", "mirror", "em_fixed_point", "SWEEP_ANSATZ_2025"]


def _check_prior(p_plus: float) -> float:
    p = float(p_plus)
    if not 0.0 < p < 1.0:
        raise ValueError(f"p_plus must lie strictly between 0 and 1, got {p_plus!r}: a prior of 0 or 1 is a "
                         "known direction, which is the ordinary one-sign fit and not this likelihood")
    return p


def mixture_chi2(chi2_plus, chi2_minus, p_plus: float = 0.5):
    """-2 ln[p e^(-chi2_plus/2) + (1 - p) e^(-chi2_minus/2)], per element, stable for any gap."""
    p = _check_prior(p_plus)
    a = np.asarray(chi2_plus, float)
    b = np.asarray(chi2_minus, float)
    m = np.minimum(a, b)
    return m - 2.0 * np.log(p * np.exp(-(a - m) / 2.0) + (1.0 - p) * np.exp(-(b - m) / 2.0))


def posterior_plus(chi2_plus, chi2_minus, p_plus: float = 0.5):
    """P(rising | data) = p e^(-chi2_plus/2) / [p e^(-chi2_plus/2) + (1 - p) e^(-chi2_minus/2)],
    stably.
    """
    p = _check_prior(p_plus)
    z = (np.asarray(chi2_minus, float) - np.asarray(chi2_plus, float)) / 2.0 + np.log(p / (1.0 - p))
    return np.exp(-np.logaddexp(0.0, -z))


def mirror(nu):
    """The detuning axis of the falling orientation, given the axis built as rising."""
    return -np.asarray(nu, float)


def em_fixed_point(chi2_fn, theta0, n_traces: int, p_plus: float = 0.5, minimise=None, tol: float = 1e-9,
                   max_iter: int = 200):
    """The expectation-maximisation loop, for a caller whose model is small enough to hand over
    whole.
    """
    if minimise is None:
        raise ValueError("em_fixed_point needs a minimiser: the M-step is the caller's model")
    theta = theta0
    a0, b0 = chi2_fn(theta)
    w = posterior_plus(a0, b0, p_plus)
    if w.shape != (int(n_traces),):
        raise ValueError(f"chi2_fn returned {w.shape[0] if w.ndim else 1} traces, expected {n_traces}")
    for it in range(1, int(max_iter) + 1):
        w_fixed = w.copy()
        theta_new = minimise(lambda th: float(np.sum(w_fixed * chi2_fn(th)[0] + (1.0 - w_fixed) * chi2_fn(th)[1])),
                             theta)
        a, b = chi2_fn(theta_new)
        w = posterior_plus(a, b, p_plus)
        moved = float(np.max(np.abs(np.atleast_1d(np.asarray(theta_new, float) - np.asarray(theta, float)))))
        theta = theta_new
        if moved < tol:
            return theta, w, it
    return theta, w, int(max_iter)
