"""Intra-scan (within-scan) drift closure test for the drift-immune ramp method."""

from __future__ import annotations

import numpy as np
import pytest
from scipy.optimize import least_squares

from rb5s6s import config
from rb5s6s.constants import (
    DRIFT_RATE_LASER_HZ_PER_MIN, TRACE_DT_S, TRACE_N_POINTS)
from rb5s6s.lineshape import model_profile, ramp_moment_contributions

# Record composite line (transition axis, MHz): natural + a modest collisional
# Lorentzian, a narrow laser kernel, the ~50 um transit cusp, and a record-
# scale AC-Stark ramp (s0 = 0.6 MHz, as in test_fringe_tail).
_TRUE = dict(gamma_coll=0.3, sigma_laser_fwhm=0.2, transit_fwhm=1.2, s0=0.6)
_S0_TRUE = _TRUE["s0"]
_W_MHZ = 15.0                 # +-analysis / acquisition window (a few FWHM)
_N = TRACE_N_POINTS           # 2000 samples across the scan
_SNR = 130.0                  # THEORY_NOTE peak-SNR floor at <=225 mW

_SCAN_S = TRACE_N_POINTS * TRACE_DT_S
_DRIFT_RECORD_MHZ = 2.0 * (DRIFT_RATE_LASER_HZ_PER_MIN / 1e6) * (_SCAN_S / 60.0)


def _peak0() -> float:
    return float(model_profile(np.array([0.0]), **_TRUE)[0])


def _scan(lin_mhz, quad_mhz=0.0, direction=+1, noise=False, seed=0):
    """One synthetic scan."""
    nu = np.linspace(-_W_MHZ, _W_MHZ, _N)
    u = np.linspace(0.0, 1.0, _N)                 # scan-time fraction (linear sweep)
    if direction < 0:
        u = u[::-1]
    delta = lin_mhz * u + quad_mhz * u * u
    y = model_profile(nu + delta, **_TRUE)
    if noise:
        rng = np.random.default_rng(config.RNG_SEED + seed)
        y = y + rng.normal(0.0, _peak0() / _SNR, _N)
    return nu, y


def _fit_s0(nu, y) -> float:
    """Recover the ramp asymmetry as the pipeline does: a free-centre fit with floating widths
    (A, centre, gamma_coll, transit_fwhm, s0, baseline).
    """
    def resid(p):
        amp, cen, gc, tf, s0, base = p
        prof = model_profile(nu - cen, gamma_coll=max(gc, 0.0),
                             sigma_laser_fwhm=_TRUE["sigma_laser_fwhm"],
                             transit_fwhm=max(tf, 1e-3), s0=max(s0, 1e-6))
        return amp * prof + base - y
    amp0 = y.max() / _peak0()
    sol = least_squares(
        resid, x0=[amp0, float(nu[np.argmax(y)]), 0.3, 1.2, 0.5, 0.0],
        bounds=([0.0, -5.0, 0.0, 0.1, 1e-3, -1.0],
                [np.inf, 5.0, 3.0, 5.0, 5.0, 1.0]), max_nfev=400)
    return float(sol.x[4])


def _bias(lin_mhz, quad_mhz=0.0, direction=+1) -> float:
    """Deterministic (noiseless) drift-induced bias on the fitted asymmetry."""
    return _fit_s0(*_scan(lin_mhz, quad_mhz, direction)) - _S0_TRUE


# --------------------------------------------------------------------------- #
# fast                                                                         #
# --------------------------------------------------------------------------- #
def test_clean_fit_recovers_injected_asymmetry():
    """Baseline closure: with no drift and no noise the free-centre fit returns the injected s0
    to numerical precision, and the ramp moments it encodes (pull = +2/3 s0, mu3 = -s0^3/135;
    THEORY_NOTE §3) follow.
    """
    s0 = _fit_s0(*_scan(0.0))
    assert s0 == pytest.approx(_S0_TRUE, abs=1e-4), s0
    m = ramp_moment_contributions(s0)
    assert m["pull"] == pytest.approx(+2.0 / 3.0 * _S0_TRUE, rel=2e-3), m
    assert m["mu3"] == pytest.approx(-(_S0_TRUE ** 3) / 135.0, rel=2e-3), m


def test_record_linear_drift_leaves_asymmetry_unbiased():
    """The dominant record drift is ~linear over 1 s."""
    nu, y = _scan(_DRIFT_RECORD_MHZ)
    # the line centroid HAS moved (drift is active, not a no-op) ...
    centroid = float((nu * y).sum() / y.sum())
    assert abs(centroid) > 0.02, centroid
    # ... yet the recovered asymmetry is essentially unchanged
    assert abs(_fit_s0(nu, y) - _S0_TRUE) < 8e-3, _fit_s0(nu, y)


def test_bias_grows_with_drift_rate():
    """The asymmetry bias grows monotonically with the within-scan drift rate: negligible at the
    record rate, order-s0 only at tens of times it.
    """
    b = {k: abs(_bias(k * _DRIFT_RECORD_MHZ)) for k in (1, 10, 30)}
    assert b[1] < b[10] < b[30], b
    assert b[1] < 8e-3, b            # record: << s0
    assert b[30] > 0.05, b           # 30x stress: a material fraction of s0


def test_byte_reproducible_at_fixed_seed():
    a = _fit_s0(*_scan(_DRIFT_RECORD_MHZ, quad_mhz=_DRIFT_RECORD_MHZ,
                       noise=True, seed=3))
    b = _fit_s0(*_scan(_DRIFT_RECORD_MHZ, quad_mhz=_DRIFT_RECORD_MHZ,
                       noise=True, seed=3))
    assert a == b, (a, b)


# --------------------------------------------------------------------------- #
# slow (high-statistics coverage)                                             #
# --------------------------------------------------------------------------- #
@pytest.mark.slow
def test_record_bias_is_within_the_noise_error():
    """Coverage number."""
    bias = abs(_bias(_DRIFT_RECORD_MHZ, quad_mhz=_DRIFT_RECORD_MHZ))
    draws = np.array([_fit_s0(*_scan(0.0, noise=True, seed=s)) for s in range(60)])
    sigma = float(draws.std(ddof=1))
    assert bias / sigma < 0.25, (bias, sigma)
    # the noise-only estimator is itself unbiased (weakly identified -> wide)
    assert draws.mean() == pytest.approx(_S0_TRUE, abs=0.15), draws.mean()


@pytest.mark.slow
def test_bias_is_scan_direction_dependent_at_stress():
    """THEORY_NOTE §3: within-scan drift smears the line in a scan-direction- dependent way."""
    stress = 30.0 * _DRIFT_RECORD_MHZ
    fwd = _bias(0.0, quad_mhz=stress, direction=+1)
    rev = _bias(0.0, quad_mhz=stress, direction=-1)
    assert abs(fwd - rev) > 0.02, (fwd, rev)
    # at the record rate the direction split is negligible
    a_fwd = _bias(0.0, quad_mhz=_DRIFT_RECORD_MHZ, direction=+1)
    a_rev = _bias(0.0, quad_mhz=_DRIFT_RECORD_MHZ, direction=-1)
    assert abs(a_fwd - a_rev) < 8e-3, (a_fwd, a_rev)


def test_ruler_blocks_stay_excluded_from_that_test():
    """Pooling the RF-on ruler blocks in inflates the apparent intra-block scatter ~7x
    (peak_pos_ms locks onto different comb teeth there, so it measures tooth identification,
    not the laser).
    """
    import pandas as pd
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    if not (root / "results" / "qc_metrics.csv").exists():
        pytest.skip("results/qc_metrics.csv absent (pre-2026-07-27 checkout)")
    d = pd.read_csv(root / "results" / "qc_metrics.csv")
    d = d[d.flag == "canonical"]
    rf_on = d[d.rf_on].groupby(
        ["role", "peak", "temperature_C"], dropna=False).peak_pos_ms.std()
    assert rf_on.median() > 50, (
        "ruler-block position scatter is no longer large; if peak_pos_ms now "
        "tracks a consistent tooth, run_intrablock_trend.py may include them"
    )
