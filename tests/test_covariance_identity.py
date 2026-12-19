"""Numerical check of the identity mu3 = mu3(c) + 3 Cov(c, V) for a mixture of Gaussian kernels (docs/wiki/the-light-shift-distribution.md)."""
from __future__ import annotations

import numpy as np
import pytest

from rb5s6s._compat import trapezoid


def _mixture_moments(u, w, var_of_u, grid, sigma_floor=0.0):
    """Third moment of a mixture, exact and with a fixed kernel, on one grid."""
    w = np.asarray(w, float)
    w = w / w.sum()
    v = np.array([var_of_u(x) for x in u], float) + sigma_floor
    vbar = float((w * v).sum())

    def build(variances):
        out = np.zeros_like(grid)
        for x, wi, vi in zip(u, w, variances):
            s = np.sqrt(vi)
            out += wi * np.exp(-0.5 * ((grid + x) / s) ** 2) / (s * np.sqrt(2 * np.pi))
        return out / trapezoid(out, grid)

    def mu3(p):
        m = trapezoid(grid * p, grid)
        return float(trapezoid(((grid - m) ** 3) * p, grid))

    return mu3(build(v)), mu3(build(np.full_like(v, vbar))), w, v


def test_the_identity_is_exact_for_a_kernel_whose_variance_exists():
    """The third moment with one fixed kernel minus the exact one equals 3 Cov(u, V)."""
    rng = np.random.default_rng(0)
    u = np.linspace(0.0, 3.0, 60)
    w = rng.uniform(0.5, 1.5, u.size)
    grid = np.linspace(-60.0, 60.0, 400001)
    mu_e, mu_f, wn, v = _mixture_moments(u, w, lambda x: 1.0 + 0.35 * x, grid)

    cov = float((wn * u * v).sum() - (wn * u).sum() * (wn * v).sum())
    assert cov > 0.0

    # the kernels are displaced by -u, so the identity reads mu3_fixed - mu3_exact = 3 Cov(u, V)
    assert (mu_f - mu_e) == pytest.approx(3.0 * cov, rel=2e-3), (
        f"mu3_fixed - mu3_exact is {mu_f - mu_e:.8g} against 3 Cov = {3 * cov:.8g}")


def test_a_kernel_that_does_not_vary_contributes_no_third_moment():
    """With a kernel of constant variance the covariance term vanishes."""
    u = np.linspace(0.0, 3.0, 60)
    w = np.ones_like(u)
    grid = np.linspace(-60.0, 60.0, 400001)
    mu_e, mu_f, wn, v = _mixture_moments(u, w, lambda x: 4.0, grid)
    assert float(v.max() - v.min()) == 0.0
    assert (mu_f - mu_e) == pytest.approx(0.0, abs=1e-6 * max(abs(mu_e), 1.0))
