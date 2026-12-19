"""Closure tests of the joint condition fit (rb5s6s/linefit.py)."""

from __future__ import annotations

import numpy as np

from rb5s6s import config as C
from rb5s6s.constants import GAMMA_NAT_HZ
from rb5s6s.lineshape import model_profile
from rb5s6s.linefit import fit_condition, to_frequency

GNAT = GAMMA_NAT_HZ / 1e6
RATE_T = 0.08514  # transition MHz/ms (value of the 2025 campaign)
T_MS = np.arange(2000) * 0.5 - 500.0
NU = to_frequency(T_MS, RATE_T)  # transition-frequency axis, MHz


def synth_condition(gamma_coll, sigma_laser, transit=0.9, s0=0.0,
                    amp=1.0, drift_mhz=1.0, noise_a=3e-3, noise_b=2e-5,
                    ntr=5, seed=C.RNG_SEED):
    """Five repeats of one condition: shared shape, per-trace drift and gain, and signal-dependent
    noise, as in the measured conditions.
    """
    rng = np.random.default_rng(seed)
    freqs, volts = [], []
    for i in range(ntr):
        c = rng.normal(0.0, drift_mhz)      # drifted center
        g = amp * (1.0 + rng.normal(0.0, 0.03))  # 3% gain scatter
        prof = model_profile(NU - c, gamma_coll=gamma_coll, sigma_laser_fwhm=sigma_laser,
                             transit_fwhm=transit, s0=s0)
        v = g * prof / prof.max()
        sig = np.sqrt(noise_a ** 2 + noise_b * np.maximum(v, 0.0))
        volts.append(v + rng.normal(0.0, 1.0, len(v)) * sig)
        freqs.append(NU.copy())
    return freqs, volts


def test_recovers_injected_widths():
    # Bright, warm condition: recover gamma_coll and sigma_laser.
    freqs, volts = synth_condition(gamma_coll=1.5, sigma_laser=1.2, transit=0.9)
    fit = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, model="separable")
    assert abs(fit["gamma_coll"] - 1.5) < 3 * fit["gamma_coll_err"] + 0.15, fit
    assert abs(fit["sigma_laser"] - 1.2) < 3 * fit["sigma_laser_err"] + 0.2, fit


def test_zero_collision_recovered_near_zero():
    freqs, volts = synth_condition(gamma_coll=0.0, sigma_laser=1.0, transit=0.9)
    fit = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, model="separable")
    assert fit["gamma_coll"] < 0.5, fit  # consistent with ~0


def test_center_drift_absorbed_not_biasing_width():
    # A large per-trace drift does not inflate the recovered widths, because each trace has
    # a free center.
    freqs, volts = synth_condition(gamma_coll=1.5, sigma_laser=1.0, drift_mhz=3.0)
    fit = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, model="separable")
    assert abs(fit["gamma_coll"] - 1.5) < 0.4, fit
    # the recovered centers span the injected drift
    assert np.std(fit["centers"]) > 0.5


def test_laser_collision_degeneracy_quantified():
    freqs, volts = synth_condition(gamma_coll=1.5, sigma_laser=1.5, transit=0.9)
    both_free = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, model="separable")
    assert both_free["corr_laser_coll"] < -0.3, both_free["corr_laser_coll"]
    # the errors are finite (not collapsed to machine zero) and the recovery is consistent
    assert both_free["gamma_coll_err"] > 1e-3
    assert abs(both_free["gamma_coll"] - 1.5) < 5 * both_free["gamma_coll_err"] + 0.3


def test_dim_cold_condition_wider_errors():
    # Cold, dim condition (small amplitude): the fit runs and reports larger errors than a
    # bright one.
    bright = fit_condition(*synth_condition(gamma_coll=1.0, sigma_laser=1.0, amp=1.0),
                           T_C=110.0, transit_fwhm=0.9, model="separable")
    dim = fit_condition(*synth_condition(gamma_coll=1.0, sigma_laser=1.0, amp=0.05,
                                         noise_a=3e-3),
                        T_C=70.0, transit_fwhm=0.78, model="separable")
    assert dim["gamma_coll_err"] > bright["gamma_coll_err"], (dim, bright)


def test_fit_window_excludes_mirror_crossing():
    # Inject a mirror from an off-center sweep: a second copy of the line about 40 MHz from
    # the center (like the down-ramp crossing at 79% of the peak in trace 4207). The windowed
    # fit recovers the true width without bias from the mirror.
    freqs, volts = synth_condition(gamma_coll=1.5, sigma_laser=1.2, drift_mhz=0.5)
    for i in range(len(volts)):
        # add a 60%-tall mirror line at +40 MHz (well outside the 18 MHz window)
        mir = model_profile(NU - 40.0, gamma_coll=1.5, sigma_laser_fwhm=1.2, transit_fwhm=0.9)
        volts[i] = volts[i] + 0.6 * mir / mir.max()
    fit = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, model="separable")
    assert abs(fit["gamma_coll"] - 1.5) < 0.4, fit          # not biased by the mirror
    for d in fit["per_trace_diag"]:
        assert d["chi2_red"] < 1.5, d                        # mirror is outside the window


def test_per_trace_residual_diagnostics():
    freqs, volts = synth_condition(gamma_coll=1.5, sigma_laser=1.2)
    fit = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, model="separable")
    for d in fit["per_trace_diag"]:
        assert 0.7 < d["chi2_red"] < 1.4, d
        assert abs(d["lag1"]) < 0.15, d
        assert abs(d["skew"]) < 0.5, d
    # Inject a localized bump on the flank (inside the fit window, near but off the center).
    # A linear baseline cannot absorb it, so the per-trace diagnostics single out this trace.
    ipk = int(np.argmax(volts[2]))
    bump = 0.15 * np.exp(-0.5 * ((np.arange(len(volts[2])) - (ipk + 40)) / 6.0) ** 2)
    volts[2] = volts[2] + bump
    fit2 = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, model="separable")
    d_bad = fit2["per_trace_diag"][2]
    others = [d for i, d in enumerate(fit2["per_trace_diag"]) if i != 2]
    assert d_bad["chi2_red"] > 2.0 * max(o["chi2_red"] for o in others), fit2["per_trace_diag"]


def test_recovery_across_seeds_unbiased():
    # The mean recovered gamma_coll over seeds lies within about one combined sigma of the
    # true value (no systematic bias from the analysis).
    vals, errs = [], []
    for s in range(1, 9):
        fit = fit_condition(*synth_condition(gamma_coll=2.0, sigma_laser=1.0, seed=s),
                            T_C=110.0, transit_fwhm=0.9, model="separable")
        vals.append(fit["gamma_coll"]); errs.append(fit["gamma_coll_err"])
    mean = np.mean(vals); sem = np.std(vals) / np.sqrt(len(vals))
    assert abs(mean - 2.0) < 3 * sem + 0.15, (mean, sem, vals)


def _law(tau):
    # matches synth_condition's noise: sig^2 = a^2 + b*V (c = 0)
    return {"a": 3e-3, "b": 2e-5, "c": 0.0, "tau_int": tau}


def test_tau_inflation_scales_shared_errors_sqrt_tau():
    freqs, volts = synth_condition(gamma_coll=1.5, sigma_laser=1.2)
    f1 = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, law=_law(1.0), model="separable")
    f4 = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, law=_law(4.0), model="separable")
    for p in ("gamma_coll", "sigma_laser"):
        assert abs(f1[p] - f4[p]) < 1e-6, (p, f1[p], f4[p])   # values unchanged
        ratio = f4[p + "_err"] / f1[p + "_err"]
        assert 1.9 < ratio < 2.1, (p, ratio)
    assert abs(f4["chi2_red"] - f1["chi2_red"]) < 1e-6        # diagnostic invariant


def test_tau_inflation_covers_ar1_noise():
    rho, tau_true = 0.6, 4.0
    rng = np.random.default_rng(11)
    gamma_true, sigma_true = 1.5, 1.2
    freqs, volts = [], []
    for i in range(5):
        c = rng.normal(0.0, 1.0)
        prof = model_profile(NU - c, gamma_coll=gamma_true,
                             sigma_laser_fwhm=sigma_true, transit_fwhm=0.9, s0=0.0)
        v = prof / prof.max()
        sig = np.sqrt((3e-3) ** 2 + 2e-5 * np.maximum(v, 0.0))
        e = np.empty(len(v))
        e[0] = rng.standard_normal()
        w = rng.standard_normal(len(v))
        for k in range(1, len(v)):
            e[k] = rho * e[k - 1] + np.sqrt(1 - rho ** 2) * w[k]
        volts.append(v + sig * e)
        freqs.append(NU.copy())
    fit = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, law=_law(tau_true), model="separable")
    white = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, law=_law(1.0), model="separable")
    assert abs(fit["gamma_coll"] - gamma_true) < 3 * fit["gamma_coll_err"] + 0.15, fit
    assert abs(fit["sigma_laser"] - sigma_true) < 3 * fit["sigma_laser_err"] + 0.2, fit
    for p in ("gamma_coll_err", "sigma_laser_err"):
        assert fit[p] > 1.5 * white[p], (p, fit[p], white[p])


def test_fit_condition_profile_default_bitwise():
    from rb5s6s.lineshape import stark_ramp
    freqs, volts = synth_condition(gamma_coll=1.5, sigma_laser=1.2, s0=2.0)
    base = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, s0=2.0, model="separable")
    same = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, s0=2.0,
                         profile=stark_ramp, model="separable")
    for k in ("gamma_coll", "sigma_laser", "gamma_coll_err", "chi2_red"):
        assert base[k] == same[k], (k, base[k], same[k])
    assert base["centers"] == same["centers"]


def test_fit_condition_adapted_geometry_closure():
    from rb5s6s.lineshape import stark_from_intensity_profile
    r = np.linspace(0.0, 5.0, 20001)
    inten = np.exp(-2.0 * r ** 2)

    def flat(g, s0):
        return stark_from_intensity_profile(g, s0, inten, r, n_photon=1)

    rng = np.random.default_rng(C.RNG_SEED)
    freqs, volts = [], []
    for i in range(5):
        c = rng.normal(0.0, 1.0)
        prof = model_profile(NU - c, gamma_coll=1.5, sigma_laser_fwhm=1.2,
                             transit_fwhm=0.9, s0=2.0, profile=flat)
        v = prof / prof.max()
        sig = np.sqrt((3e-3) ** 2 + 2e-5 * np.maximum(v, 0.0))
        volts.append(v + rng.normal(0.0, 1.0, len(v)) * sig)
        freqs.append(NU.copy())
    fit = fit_condition(freqs, volts, T_C=110.0, transit_fwhm=0.9, s0=2.0,
                        profile=flat, model="separable")
    assert abs(fit["gamma_coll"] - 1.5) < 3 * fit["gamma_coll_err"] + 0.15, fit
    assert abs(fit["sigma_laser"] - 1.2) < 3 * fit["sigma_laser_err"] + 0.2, fit


def test_transit_isotope_split_is_neutral_by_default_and_correct_when_asked():
    """The isotope split of the transit width is off by default and, when requested, preserves
    the abundance-weighted mean and scales with the square root of the mass ratio.
    """
    from rb5s6s.constants import ABUNDANCE_RB85, ABUNDANCE_RB87, M_RB85_KG, M_RB87_KG
    from rb5s6s.linefit import transit_fwhm_at_T

    shared = transit_fwhm_at_T(130.0, 0.96)
    assert transit_fwhm_at_T(130.0, 0.96, isotope=None) == shared

    w85 = transit_fwhm_at_T(130.0, 0.96, isotope=85)
    w87 = transit_fwhm_at_T(130.0, 0.96, isotope=87)
    assert w85 > w87, "85Rb is lighter, so faster, so its transit kernel is wider"
    assert abs(ABUNDANCE_RB85 * w85 + ABUNDANCE_RB87 * w87 - shared) < 1e-12

    # the ratio is set by the masses alone
    assert abs(w85 / w87 - np.sqrt(M_RB87_KG / M_RB85_KG)) < 1e-12
