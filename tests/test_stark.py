"""Tests for the AC-Stark power-sweep bound (rb5s6s/stark.py)."""

from __future__ import annotations

import numpy as np

from rb5s6s.stark import fit_stark_sweep, _fwhm_of
from rb5s6s.linefit import transit_fwhm_at_T
from rb5s6s.config import TRANSIT_FWHM_ASSUMED_MHZ
from rb5s6s.constants import W0_BORE_CALC_M, transit_fwhm_from_w0

# The synthetic forward model uses the same transit width as the fit. Otherwise the
# power-independent core absorbs the mismatch and the closure fails. The value is the
# placeholder, ~1.2 MHz at the 50 um w0 prior.
_TREF = TRANSIT_FWHM_ASSUMED_MHZ

POWERS = (0.025, 0.075, 0.125, 0.175, 0.225)   # W
PEAKS = ("4121", "4154", "4192", "4207")
NU = np.arange(-45.0, 45.0, 0.01)


def _synth_grid(kappa_true, core_by_peak, *, noise=0.0, seed=0, tref=_TREF):
    rng = np.random.default_rng(seed)
    transit = transit_fwhm_at_T(130.0, tref)
    grid = {}
    for peak in PEAKS:
        for P in POWERS:
            f = _fwhm_of(0.6, core_by_peak[peak], transit, kappa_true * P, NU)
            f += noise * rng.standard_normal()
            grid[(peak, P)] = (f, max(noise, 0.02))
    return grid


def test_kappa_zero_is_flat_and_more_kappa_broadens():
    transit = transit_fwhm_at_T(130.0, _TREF)
    f_lo = _fwhm_of(0.6, 1.6, transit, 0.0, NU)
    f_hi = _fwhm_of(0.6, 1.6, transit, 4.0, NU)          # S0 = 4 MHz on-axis
    assert f_hi > f_lo + 0.3                              # the ramp broadens
    # The width increases monotonically with S0.
    ws = [_fwhm_of(0.6, 1.6, transit, s0, NU) for s0 in (0.0, 1.0, 2.0, 4.0)]
    assert all(b >= a - 1e-6 for a, b in zip(ws, ws[1:]))


def test_stark_sweep_recovers_injected_kappa():
    # A strong, clearly detectable kappa makes the closure test meaningful.
    kappa_true = 15.0                                    # MHz/W (S0@225mW = 3.4)
    cores = {"4121": 1.55, "4154": 1.70, "4192": 1.60, "4207": 1.75}
    grid = _synth_grid(kappa_true, cores, noise=0.02, seed=3)
    res = fit_stark_sweep(grid, profile=False)
    assert abs(res["kappa"] - kappa_true) < max(4 * res["kappa_err"], 2.0), res
    # The per-peak cores are recovered close to the injected values.
    for peak in PEAKS:
        assert abs(res["sigma_laser_by_peak"][peak] - cores[peak]) < 0.15


def test_stark_sweep_upper_bound_brackets_zero_signal():
    # For kappa_true = 0 the fit is consistent with zero and returns a finite, positive
    # one-sided upper bound (the situation of the 2025 dataset).
    cores = {p: 1.6 for p in PEAKS}
    grid = _synth_grid(0.0, cores, noise=0.03, seed=7)
    res = fit_stark_sweep(grid, profile=False)
    assert res["kappa_ub95"] > 0.0 and np.isfinite(res["kappa_ub95"])
    assert res["kappa"] < res["kappa_ub95"]
    assert res["S0_225_ub95"] == res["kappa_ub95"] * 0.225


def test_stark_profile_bound_covers_truth_and_zero_case():
    cores = {p: 1.6 for p in PEAKS}
    grid = _synth_grid(15.0, cores, noise=0.02, seed=3)
    res = fit_stark_sweep(grid, profile=True, nu_step=0.1)
    assert np.isfinite(res["kappa_ub95_profile"])
    assert res["kappa_ub95_profile"] > res["kappa"]
    assert res["kappa_ub95_profile"] > 15.0
    assert res["S0_225_ub95_profile"] == res["kappa_ub95_profile"] * 0.225

    tref0 = transit_fwhm_from_w0(W0_BORE_CALC_M, 110.0)
    grid0 = _synth_grid(0.0, cores, noise=0.03, seed=7, tref=tref0)
    res0 = fit_stark_sweep(grid0, profile=True, nu_step=0.1, transit_ref_mhz=tref0, w0_um=W0_BORE_CALC_M * 1e6)
    assert np.isfinite(res0["kappa_ub95_profile"]) and res0["kappa_ub95_profile"] > 0.0
    assert res0["kappa_ub95_profile"] < res0["kappa_ub95"]
