"""Tests of the digital twin: trace generation, forecasting, and the rule that no data are used."""
from __future__ import annotations

import math

import numpy as np
import pytest

from rb5s6s.forecast import (external_constraint_gain, forecast_precision,
                             n_eff, synthetic_traces)
from rb5s6s.linefit import fit_condition

TRUTH = {"gamma_coll": 0.5, "sigma_laser": 1.5, "transit_fwhm": 1.8}


def test_n_eff_definition_and_guards():
    assert n_eff(2000, 4.0) == pytest.approx(500.0)
    assert n_eff(100, 1.0) == pytest.approx(100.0)
    with pytest.raises(ValueError):
        n_eff(0, 2.0)
    with pytest.raises(ValueError):
        n_eff(100, 0.5)


def test_traces_have_the_promised_shape():
    f, v = synthetic_traces(**TRUTH, n_traces=4, n_points=600, T_C=110.0,
                            rng=np.random.default_rng(0), registry=_TWIN_STUDY)
    assert len(f) == len(v) == 4
    assert all(len(x) == 600 for x in f)
    # the amplitude spread between traces makes the repeats differ
    peaks = [x.max() for x in v]
    assert peaks == sorted(peaks) and peaks[-1] > peaks[0]


def test_fraction_of_peak_noise_scales_with_amplitude():
    """The simple noise mode is a fraction of the peak of the same trace, so doubling the
    amplitude doubles the absolute noise and keeps the signal-to-noise ratio.
    """
    rng = np.random.default_rng(3)
    _, v1 = synthetic_traces(**TRUTH, n_traces=1, noise=0.01, amp=1.0, T_C=110.0, rng=rng, registry=_TWIN_STUDY)
    rng = np.random.default_rng(3)
    _, v2 = synthetic_traces(**TRUTH, n_traces=1, noise=0.01, amp=2.0, T_C=110.0, rng=rng, registry=_TWIN_STUDY)
    wing1 = np.std(v1[0][:100])
    wing2 = np.std(v2[0][:100])
    assert wing2 == pytest.approx(2.0 * wing1, rel=1e-9)


def test_measured_law_mode_is_signal_dependent():
    """With a noise-law dictionary the wings are quieter than the peak, which the
    fraction-of-peak mode cannot produce.
    """
    law = {"a": 0.001, "b": 0.004, "c": 0.0}
    f, v = synthetic_traces(**TRUTH, n_traces=1, noise=law, n_points=4000, T_C=110.0,
                            rng=np.random.default_rng(7), registry=_TWIN_STUDY)
    clean_wing = np.std(v[0][:400])
    # scatter near the peak, with the trend removed by differencing
    core = v[0][1800:2200]
    core_sig = np.std(np.diff(core)) / math.sqrt(2)
    assert core_sig > 1.5 * clean_wing


def test_known_widths_are_recovered_within_three_standard_errors():
    """The public API recovers every injected width within three standard errors of the fit."""
    f, v = synthetic_traces(**TRUTH, n_traces=5, noise=0.004, T_C=130.0,
                            rng=np.random.default_rng(20260819), model="separable", registry=_TWIN_STUDY)
    res = fit_condition(f, v, T_C=130.0, transit_fwhm=TRUTH["transit_fwhm"], model="separable")
    for name in ("gamma_coll", "sigma_laser"):
        pull = abs(res[name] - TRUTH[name]) / res[f"{name}_err"]
        assert pull < 3.0, (name, res[name], res[f"{name}_err"])


def test_forecast_reports_the_degeneracy():
    """The anticorrelation of the two widths is a property of the physics, so the simulation must
    show it on synthetic data.
    """
    r = forecast_precision(TRUTH, {"n_traces": 3, "n_points": 800},
                           n_trials=3, scalings=False, registry=_TWIN_STUDY)
    assert r["corr_laser_coll"] < -0.7


def test_forecast_carries_its_assumptions():
    r = forecast_precision(TRUTH, {"n_traces": 3, "n_points": 600},
                           n_trials=2, scalings=False, registry=_TWIN_STUDY)
    assert "assumptions" in r and "noise model as stated" in r["assumptions"]


@pytest.mark.slow
def test_scalings_move_the_right_way():
    """Doubling the power, the repeats or the points does not worsen the forecast."""
    r = forecast_precision(TRUTH, {"n_traces": 4, "n_points": 800,
                                   "noise": 0.006},
                           n_trials=6, seed=2, registry=_TWIN_STUDY)
    ratios = r["gamma_coll_err_ratio"]
    for label, ratio in ratios.items():
        assert ratio < 1.1, (label, ratio)
    assert ratios["power_x2"] < ratios["repeats_x2"] + 0.15


def test_external_constraint_gain_is_the_conditional_factor():
    """The gain is sqrt(1 - rho^2), the factor by which fixing one width constrains the other."""
    assert external_constraint_gain(0.0) == pytest.approx(1.0)
    assert external_constraint_gain(-0.918) == pytest.approx(0.3968, abs=1e-3)
    assert external_constraint_gain(0.918) == pytest.approx(0.3968, abs=1e-3)
    with pytest.raises(ValueError):
        external_constraint_gain(1.0)


def test_more_data_does_not_break_the_width_degeneracy():
    """A larger span and more traces reduce the uncertainties but leave the correlation almost
    unchanged, because the degeneracy is a property of the line shape.
    """
    truth = (TRUTH["gamma_coll"], TRUTH["sigma_laser"], TRUTH["transit_fwhm"])
    corrs = []
    for kw in ({}, {"span_mhz": 300.0, "n_points": 9000}):
        f, v = synthetic_traces(*truth, n_traces=5, noise=0.004, T_C=130.0,
                                rng=np.random.default_rng(5), **kw, registry=_TWIN_STUDY)
        r = fit_condition(f, v, T_C=130.0, transit_fwhm=truth[2])
        corrs.append(r["corr_laser_coll"])
    assert abs(corrs[0] - corrs[1]) < 0.05, corrs
    assert all(c < -0.8 for c in corrs), corrs

from scipy.special import jv  # noqa: E402
from rb5s6s.forecast import comb_tooth_weights  # noqa: E402

_TWIN_STUDY = "unit test of the trace generator, whose result is not reported"

def test_pathway_identity():
    """The averaged model equals the explicit sum over pathways."""
    b, phi = 1.1, 1.7
    for s in range(4):
        coh = sum(jv(n, b) * jv(s - n, b) * np.exp(1j * (s - n) * phi)
                  for n in range(-30, 31))
        eff = jv(s, 2 * b * np.cos(phi / 2))
        assert abs(abs(coh) - abs(eff)) < 1e-10


def test_normalization_both_limits():
    for kw in ({}, {"drive_hz": 579.634e6, "retro_delay_s": (0.5e-9, 1.17e-9)}):
        w = comb_tooth_weights(5.32, n_orders=40, **kw)
        assert abs(w[0] + 2 * w[1:].sum() - 1.0) < 1e-6


def test_campaign_drive_is_the_zero_delay_limit():
    """At 12.5 MHz the correction on the teeth that are used is 2e-3."""
    p = comb_tooth_weights(1.569, 3)
    a = comb_tooth_weights(1.569, 3, drive_hz=12.5e6,
                           retro_delay_s=(0.5e-9, 1.17e-9))
    assert np.all(np.abs(a - p) / p < 3e-3)


def test_smeared_carrier_never_nulls():
    w = comb_tooth_weights(2.405, 3, drive_hz=579.634e6,
                           retro_delay_s=(0.5e-9, 1.17e-9))
    assert w[0] > 0.5                      # against 0.0 in the pristine limit


def test_coincidence_tooth_dies_on_the_common_path():
    p = comb_tooth_weights(5.32, 5)
    a = comb_tooth_weights(5.32, 5, drive_hz=579.634e6,
                           retro_delay_s=(0.5e-9, 1.17e-9))
    assert p[4] > 0.15 and a[4] < 0.01     # the weight collapses by a factor of 50


def test_the_trajectory_resolved_simulation_takes_its_temperature_from_the_caller():
    """The joint-line simulation takes its temperature from the caller."""
    with pytest.raises(ValueError, match="needs T_C"):
        synthetic_traces(**TRUTH, n_traces=1, n_points=200, rng=np.random.default_rng(0), registry=_TWIN_STUDY)
    f, v = synthetic_traces(**TRUTH, n_traces=1, n_points=200, T_C=130.0, rng=np.random.default_rng(0),
                            registry=_TWIN_STUDY)
    assert len(f) == 1 and len(v[0]) == 200
    f, v = synthetic_traces(**TRUTH, n_traces=1, n_points=200, model="separable", rng=np.random.default_rng(0),
                            registry=_TWIN_STUDY)
    assert len(v[0]) == 200

