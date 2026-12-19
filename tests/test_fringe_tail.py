"""Tests of the fringe-tail Monte Carlo.

The single-block estimator at the reference draw reproduces the direct Monte Carlo to the
digit, and pooling blocks reduces the noise of the third moment to a stable, byte-reproducible
result.
"""

from __future__ import annotations

import numpy as np
import pytest


from rb5s6s.constants import TAU_6S_S
from rb5s6s.fringe_tail import fringe_tail_mc

_RECORD = dict(w0_m=50e-6, s0_mhz=0.6)
_SMALL = dict(w0_m=16e-6, s0_mhz=5.7)


def test_reproduces_reference_direct_mc_at_the_anchor_draw():
    a = fringe_tail_mc(**_RECORD, rho=1.0, seed=7, n_atoms=300_000)
    o = fringe_tail_mc(**_SMALL, rho=1.0, seed=7, n_atoms=300_000)
    assert a["d_skew"] == pytest.approx(+0.0382, abs=1e-3), a
    assert o["d_skew"] == pytest.approx(+0.1429, abs=1e-3), o


def test_mean_pull_preserved_by_the_symmetric_fringe():
    r = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=300_000, n_blocks=4, seed=1)
    assert r["mean_over_s0"] == pytest.approx(r["mean_nofringe_over_s0"],
                                              abs=2e-3), r
    assert r["kappa_path"] == pytest.approx(np.sqrt(2.0 / 3.0), abs=2e-3), r
    assert r["mean_over_s0"] == pytest.approx(+(2.0 / 3.0) * np.sqrt(2.0 / 3.0),
                                              abs=3e-3), r


@pytest.mark.slow
def test_skew_suppressed_and_scales_with_waist():
    a = fringe_tail_mc(**_RECORD, rho=1.0, n_atoms=10 ** 6, n_blocks=8, seed=1)
    o = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=10 ** 6, n_blocks=8, seed=1)
    assert a["d_skew"] > 0.0 and o["d_skew"] > 0.0, (a, o)
    assert o["d_skew"] > a["d_skew"], (a["d_skew"], o["d_skew"])
    # magnitudes independent of the seed: about 0.05 (measured waist), 0.16 (config S)
    assert a["d_skew"] == pytest.approx(+0.052, abs=0.012), a
    assert o["d_skew"] == pytest.approx(+0.156, abs=0.018), o
    # the config-S suppression is a significant fraction of the 0.566 skew of the triangle
    assert abs(o["d_skew"]) > 0.20 * 0.5657, o


@pytest.mark.slow
def test_third_moment_and_variance_coefficients():
    # in the convention f_res = 2 Var(x), the variance increase (as a fraction
    # of the variance of the wedge without fringe) is +4.5 f_res, and the
    # third-moment identity is exact.
    o = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=10 ** 6, n_blocks=8, seed=1)
    f_res = 2.0 * o["f_res_var"]
    exc_over_var0 = (o["var"] - o["var_nofringe"]) / o["var_nofringe"]
    assert exc_over_var0 / f_res == pytest.approx(4.5, abs=0.3), o
    assert 8.0 < o["d_skew"] / f_res < 14.0, o


def test_shorter_coherence_window_resolves_more_fringe():
    # limiting the window to tau_6S (shorter than the config-S transit) leaves more
    # fringe unaveraged, so the resolved fraction and the third-moment change are larger
    trans = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=300_000, n_blocks=4, seed=1)
    tau6s = fringe_tail_mc(**_SMALL, rho=1.0, coherence_s=TAU_6S_S,
                           n_atoms=300_000, n_blocks=4, seed=1)
    assert tau6s["window_frac"] > trans["window_frac"], (trans, tau6s)
    assert tau6s["frac_resolved"] > trans["frac_resolved"], (trans, tau6s)
    assert abs(tau6s["d_mu3"]) > abs(trans["d_mu3"]), (trans, tau6s)


def test_byte_reproducible_at_fixed_seed():
    a = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=50_000, n_blocks=3, seed=7)
    b = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=50_000, n_blocks=3, seed=7)
    assert a["d_skew"] == b["d_skew"] and a["mu3"] == b["mu3"]


