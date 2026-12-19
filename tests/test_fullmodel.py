"""Tests that the full model adds terms without changing the default result."""
from __future__ import annotations

import re

import numpy as np
import pytest

from rb5s6s import constants as K
from rb5s6s import stark
from rb5s6s.lineshape import model_profile
from rb5s6s.fullmodel import (doppler_pedestal_fwhm_mhz, saturation_companion_mhz,
                              collection_z_ratio_m2, full_profile)

_TWIN_STUDY = "unit test of the trace generator, whose result is not reported"

NU = np.linspace(-40, 40, 8001)
S0 = stark.kappa_pred_per_watt(K.W0_BORE_CALC_M, K.RHO_RETRO) * 0.225
B = dict(gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575, gamma_l=0.40, s0=S0)


def test_the_default_path_is_byte_identical_to_model_profile():
    a = model_profile(NU, **B)
    b = full_profile(NU, **B)
    assert np.array_equal(a, b)


@pytest.mark.parametrize("kw", [
    dict(omega_mhz=0.45),
    dict(pedestal_height_frac=3e-3),
    dict(omega_mhz=0.45, peak="4121"),
])
def test_every_added_term_changes_the_trace(kw):
    """Each added term changes the trace, so the switch has an effect."""
    a = full_profile(NU, **B)
    b = full_profile(NU, **B, **kw)
    assert not np.array_equal(a, b)


def test_the_pumping_term_is_the_only_F_dependent_one():
    """Saturation is F-independent; pumping carries the per-line branching."""
    plain = saturation_companion_mhz(0.45)
    per_peak = {p: saturation_companion_mhz(0.45, p) for p in stark.F_PER_LINE}
    assert all(v > plain for v in per_peak.values())
    lo, hi = min(per_peak.values()), max(per_peak.values())
    # the branching spans 0.2235 to 0.3725, so the companion spans (1+f) over that
    assert hi / lo == pytest.approx(
        (1 + max(stark.F_PER_LINE.values())) / (1 + min(stark.F_PER_LINE.values())))


def test_saturation_survives_a_zero_light_shift():
    """The saturation term remains at s0 = 0, because Omega is a separate parameter.

    stark.companion_gamma_mhz vanishes at s0 = 0 and the saturation companion does not.
    """
    assert stark.companion_gamma_mhz(0.0, "4121") == 0.0
    assert saturation_companion_mhz(0.45, "4121") > 0.0
    a = full_profile(NU, **{**B, "s0": 0.0})
    b = full_profile(NU, **{**B, "s0": 0.0}, omega_mhz=0.45, peak="4121")
    assert not np.array_equal(a, b)


def test_the_pedestal_width_is_the_two_photon_doppler_width():
    w = doppler_pedestal_fwhm_mhz(130.0)
    assert 900.0 < w < 960.0, w                      # the measured traces give about 942
    assert doppler_pedestal_fwhm_mhz(70.0) < w       # narrower when colder
    assert doppler_pedestal_fwhm_mhz(130.0, isotope=85) > w   # the lighter isotope is faster


def test_the_pedestal_moves_a_wide_window_moment_and_a_narrow_one_barely():
    """The pedestal is invisible at 6 MHz but is a large fraction of the third moment of the 40 MHz
    window, so wide-window moments must include it.
    """
    from rb5s6s.moments import windowed_moments
    grid = np.linspace(-200, 200, 200001)
    a = full_profile(grid, **B)
    b = full_profile(grid, **B, pedestal_height_frac=3e-3)
    mu_a6, _ = windowed_moments(grid, a, 6.0, orders=(3,))
    mu_b6, _ = windowed_moments(grid, b, 6.0, orders=(3,))
    mu_a40, _ = windowed_moments(grid, a, 40.0, orders=(3,))
    mu_b40, _ = windowed_moments(grid, b, 40.0, orders=(3,))
    near = abs(mu_b6[3] / mu_a6[3] - 1.0)
    far = abs(mu_b40[3] / mu_a40[3] - 1.0)
    assert near < 0.05, near
    assert far > 0.2, far
    assert far > 50 * near, (far, near)


def test_m2_enters_the_collection_ratio_and_refuses_to_be_a_no_op():
    """full_profile has an m2 argument, and m2 > 1 requires w0_m and changes the line.

    Otherwise the beam quality would reach the line only through the `profile` argument, and a
    caller that omitted it would obtain a diffraction-limited beam without an error.
    """
    base = collection_z_ratio_m2(K.W0_CENTRAL_M, 1.0)
    assert collection_z_ratio_m2(K.W0_CENTRAL_M, 2.0) == pytest.approx(2.0 * base)
    import inspect
    assert "m2" in inspect.signature(full_profile).parameters
    with pytest.raises(ValueError, match="needs w0_m"):
        full_profile(NU, m2=2.0, **B)
    ideal = full_profile(NU, **B)
    assert np.array_equal(ideal, full_profile(NU, m2=1.0, w0_m=K.W0_CENTRAL_M, **B))
    worse = full_profile(NU, m2=3.0, w0_m=K.W0_CENTRAL_M, **B)
    assert not np.array_equal(ideal, worse)
    assert np.max(np.abs(worse - ideal)) / np.max(ideal) > 1e-3


def test_the_twin_carries_the_two_campaign_terms_in_both_directions():
    """build_simulated_trace uses full_profile only when a new term is requested, so the default
    result is byte-identical and each term changes the trace.
    """
    from rb5s6s.forecast import build_simulated_trace
    L = {"cascade": True, "saturation": True, "stark": True, "bbr": True,
         "drift": False, "quantize": True, "randomize": False}
    kw = dict(positions={"4192": 0.0}, shares={"4192": 1.0}, gamma_coll=0.55,
              sigma_laser_fwhm=1.6, transit_fwhm=0.9575, power_max_w=1.0,
              cycles_at_max=1.0, drift_mhz_total=0.0, noise_frac_bright=0.004,
              adc_levels=4096)
    base = build_simulated_trace(1.0, S0, 130.0, 0, 1, np.random.default_rng(7), L, **kw, registry=_TWIN_STUDY)[1]
    same = build_simulated_trace(1.0, S0, 130.0, 0, 1, np.random.default_rng(7), L,
                             pedestal_height_frac=0.0, retro_tilt_rad=0.0, **kw, registry=_TWIN_STUDY)[1]
    assert np.array_equal(base, same)
    for extra in (dict(pedestal_height_frac=3e-3), dict(retro_tilt_rad=2.36e-3)):
        moved = build_simulated_trace(1.0, S0, 130.0, 0, 1, np.random.default_rng(7),
                                  L, **extra, **kw, registry=_TWIN_STUDY)[1]
        assert not np.array_equal(base, moved), extra


def test_the_retro_tilt_broadens_without_shifting():
    """The retro tilt broadens the line without shifting it.

    Every other broadening here changes with the intensity and therefore also appears in the
    light shift.
    """
    from rb5s6s.fullmodel import residual_doppler_fwhm_mhz
    assert residual_doppler_fwhm_mhz(0.0, 110.0) == 0.0
    w = residual_doppler_fwhm_mhz(2.36e-3, 110.0)
    assert 1.0 < w < 1.15, w                      # the difference between the central waist and the earlier waist convention
    assert residual_doppler_fwhm_mhz(4.72e-3, 110.0) == pytest.approx(2 * w, rel=1e-3)
    # broadens the line and leaves its centroid alone
    a = full_profile(NU, **B)
    b = full_profile(NU, **B, retro_tilt_rad=2.36e-3, T_C=110.0)
    c = lambda y: float(np.sum(NU * y) / np.sum(y))
    assert np.std(b) < np.std(a)                  # flatter, because it is wider
    assert c(b) == pytest.approx(c(a), abs=2e-3)  # same centroid


def test_the_generalized_fringe_mc_reproduces_fringe_tails_own_answer():
    """The generalized fringe Monte Carlo reproduces the result of the fringe-tail Monte Carlo."""
    from rb5s6s.fringe_tail import fringe_tail_mc
    from rb5s6s.fullmodel import fringe_survival_mc
    a, b = [], []
    for s in range(6):
        a.append(fringe_tail_mc(w0_m=K.W0_CENTRAL_M, s0_mhz=S0, rho=0.94, T_C=130.0,
                                n_atoms=120_000, seed=s)["frac_resolved"])
        b.append(fringe_survival_mc(w0_m=K.W0_CENTRAL_M, rho=0.94, T_C=130.0,
                                    n_atoms=120_000, seed=s,
                                    half_window_m=0.0)["frac_resolved"])
    a, b = np.array(a), np.array(b)
    err = np.hypot(a.std(ddof=1), b.std(ddof=1)) / np.sqrt(len(a))
    assert abs(b.mean() - a.mean()) < 3.0 * err, (a.mean(), b.mean(), err)


def test_frac_resolved_reports_an_effective_sample_size_far_below_the_draw():
    """The quantity is a weighted tail, so the number of atoms drawn overstates the effective
    sample size by more than an order of magnitude.
    """
    from rb5s6s.fullmodel import fringe_survival_mc
    r = fringe_survival_mc(w0_m=K.W0_CENTRAL_M, rho=0.94, n_atoms=200_000, seed=7)
    assert 0.0 < r["n_eff"] < 0.2 * 200_000, r["n_eff"]
    assert r["frac_resolved_se"] > 0.05 * r["frac_resolved"]


def test_the_contrast_carries_the_polarization_overlap():
    """Only rank 0 contributes for J = 1/2, and rank 0 goes as e1.e2, so a standing wave
    interferes only to the extent that the two fields share a polarization.
    """
    from rb5s6s.fullmodel import fringe_survival_mc
    base = dict(w0_m=K.W0_CENTRAL_M, rho=0.94, n_atoms=120_000, seed=7)
    par = fringe_survival_mc(**base)["mean_contrast"]
    for f in (0.8, 0.5, 0.0):
        got = fringe_survival_mc(**base, e1_dot_e2=f)["mean_contrast"]
        assert got == pytest.approx(f * par, rel=1e-9), (f, got, par)
    assert not fringe_survival_mc(**base, e1_dot_e2=0.8,
                                  half_window_m=0.0)["reduces_to_ideal"]


@pytest.mark.parametrize("kw,key,direction", [
    (dict(m2=3.0), "mean_w_over_w0", "up"),      # a beam of lower quality diverges faster
    (dict(m2=3.0), "mean_F", "down"),            # and therefore washes out the fringes more
    (dict(offset_m=50e-6), "mean_contrast", "down"),   # a displaced retro mirror (an arbitrary
                                                        # offset, unrelated to the beam waist)
])
def test_each_new_axis_moves_the_right_quantity_the_right_way(kw, key, direction):
    from rb5s6s.fullmodel import fringe_survival_mc
    base = dict(w0_m=K.W0_CENTRAL_M, rho=0.94, n_atoms=200_000, seed=7)
    a = fringe_survival_mc(**base)[key]
    b = fringe_survival_mc(**base, **kw)[key]
    assert (b > a) if direction == "up" else (b < a), (a, b)


def test_the_tilt_angle_alone_is_negligible_and_the_offset_is_not():
    """The transverse fringe wave vector k sin(theta) is four orders of magnitude below the axial
    2k, so the tilt angle barely washes out the fringes.
    """
    from rb5s6s.fullmodel import fringe_survival_mc
    base = dict(w0_m=K.W0_CENTRAL_M, rho=0.94, n_atoms=200_000, seed=7)
    ideal = fringe_survival_mc(**base)["mean_F"]
    tilted = fringe_survival_mc(**base, tilt_rad=5e-4)["mean_F"]
    offset = fringe_survival_mc(**base, offset_m=50e-6)["mean_contrast"]
    assert abs(tilted / ideal - 1.0) < 0.02, (ideal, tilted)
    assert offset < 0.9 * fringe_survival_mc(**base)["mean_contrast"]


def test_the_ultra_joint_statistics_carry_the_same_parity_ratios():
    """The joint statistics contain the ratios of odd and of even order."""
    from rb5s6s.fullmodel import ultra_joint_statistics
    grid = np.linspace(-60, 60, 120001)
    s = ultra_joint_statistics(grid, **B)
    assert not any(k.startswith("diag_") for k in s)      # no key carries the diagnostic prefix
    assert any(k.startswith("mu5/mu3@") for k in s)
    assert any(k.startswith("mu7/mu5@") for k in s)


def test_the_joint_likelihood_refuses_an_empty_comparison():
    """A comparison of no statistics raises, since a chi-squared summed over none is zero."""
    from rb5s6s.fullmodel import ultra_joint_nll
    grid = np.linspace(-40, 40, 8001)
    with pytest.raises(ValueError, match="no statistic was comparable"):
        ultra_joint_nll({"mu3@6": 1.0}, {"mu3@6": 0.0}, grid, **B)
    obs = {"mu3@6": 1e-4}
    assert ultra_joint_nll(obs, {"mu3@6": 1e-5}, grid, **B) >= 0.0


def test_aic_bic_reproduce_the_grids_own_preference_for_the_cusp():
    """For the committed grid, cusp chi2_red is 0.857 and Voigt 0.863, with five parameters each."""
    from rb5s6s.fullmodel import aic_bic
    n = 4000
    cusp = aic_bic(0.857 * (n - 5), 5, n)
    voigt = aic_bic(0.863 * (n - 5), 5, n)
    assert voigt["aic"] - cusp["aic"] > 10.0
    assert voigt["bic"] - cusp["bic"] > 10.0
    with pytest.raises(ValueError):
        aic_bic(10.0, 20, 5)


def test_the_twin_carries_beam_quality_and_the_rabi_parameterization():
    """Beam quality and the Rabi parameterization change the trace, each tested on and off."""
    from rb5s6s.forecast import build_simulated_trace
    L = {"cascade": True, "saturation": True, "stark": True, "bbr": True,
         "drift": False, "quantize": True, "randomize": False}
    kw = dict(positions={"4192": 0.0}, shares={"4192": 1.0}, gamma_coll=0.55,
              sigma_laser_fwhm=1.6, transit_fwhm=0.9575, power_max_w=1.0,
              cycles_at_max=1.0, drift_mhz_total=0.0, noise_frac_bright=0.004,
              adc_levels=4096)
    g = lambda **e: build_simulated_trace(1.0, S0, 130.0, 0, 1,
                                      np.random.default_rng(3), L, **e, **kw, registry=_TWIN_STUDY)[1]
    base = g()
    assert np.array_equal(base, g(m2=1.0))
    for m2 in (2.0, 3.0):
        v = g(m2=m2, w0_m=K.W0_CENTRAL_M)
        assert not np.array_equal(base, v), m2
        assert np.max(np.abs(v - base)) / np.max(base) > 1e-3, m2
    with pytest.raises(ValueError, match="needs w0_m"):
        g(m2=3.0)
    with pytest.raises(ValueError, match="double counts"):
        g(omega_mhz=0.45)
    L_off = dict(L, saturation=False)
    h = lambda **e: build_simulated_trace(1.0, S0, 130.0, 0, 1,
                                      np.random.default_rng(3), L_off, **e, **kw, registry=_TWIN_STUDY)[1]
    assert not np.array_equal(h(), h(omega_mhz=0.45))


def test_the_fitter_recovers_the_injected_values_when_the_terms_match():
    """Closed loop with the same list of terms in the simulation and in the fit.

    The fit recovers the injected parameters because both sides use the same model.
    """
    from rb5s6s.fullmodel import fit_full
    truth = dict(gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575,
                 gamma_l=0.40, s0=S0)
    y = full_profile(NU, peak="4192", **truth)
    y = 2.5 * y / y.max() + 0.01                      # amplitude and offset of the trace
    for free in (("transit_fwhm",), ("transit_fwhm", "gamma_l")):
        r = fit_full(NU, y, free=free, peak="4192",
                     fixed={k: v for k, v in truth.items() if k not in free})
        for f in free:
            assert r[f] == pytest.approx(truth[f], rel=1e-6), (free, f, r[f])
        assert not r["start_dependent"], free


def test_the_fitter_flags_a_start_dependent_degeneracy_instead_of_hiding_it():
    """Freeing the Rabi frequency together with the Lorentzian component puts two terms into one
    measurable homogeneous sum, and the fit reports the start dependence.
    """
    from rb5s6s.fullmodel import fit_full
    truth = dict(gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575,
                 gamma_l=0.40, s0=S0, omega_mhz=0.45)
    y = full_profile(NU, peak="4192", **truth)
    y = 2.5 * y / y.max() + 0.01
    r = fit_full(NU, y, free=("transit_fwhm", "gamma_l", "omega_mhz"),
                 peak="4192", fixed={"gamma_coll": 0.55, "sigma_laser_fwhm": 1.6,
                                     "s0": S0}, n_starts=4)
    assert r["start_dependent"], r["start_spread"]


def test_an_unfittable_term_raises_instead_of_being_silently_pinned():
    """Freeing a term that cannot be fitted raises an error.

    A pinned term that the caller assumes to be free would make a recovery test appear to
    succeed.
    """
    from rb5s6s.fullmodel import fit_full, term_coverage
    y = full_profile(NU, **B)
    for bad in ("m2", "t_bbr_k", "e1_dot_e2"):
        with pytest.raises(ValueError, match="cannot be fitted"):
            fit_full(NU, y, free=("transit_fwhm", bad))
    with pytest.raises(ValueError, match="not fittable"):
        term_coverage(("no_such_term",))


def test_the_asymmetry_is_computed_and_not_kept_by_hand():
    """The asymmetry between the simulation and the fit is computed from the term lists."""
    from rb5s6s.fullmodel import term_coverage, FIT_TERMS, UNFITTABLE
    c = term_coverage(("transit_fwhm", "gamma_l"))
    assert set(c["free"]) | set(c["pinned"]) == set(FIT_TERMS)
    assert not set(c["free"]) & set(UNFITTABLE)
    assert c["closed_loop_is_symmetric"] is False    # as long as UNFITTABLE is not empty
    for why in UNFITTABLE.values():
        assert len(why) > 30, why                    # a reason and not only a label


def test_a_pinned_term_takes_the_generators_default_and_not_its_fitting_start():
    """A term that is neither free nor fixed takes the default of the generator and not the
    starting value of the fit.

    Otherwise the fit carries `omega_mhz = 0.45` against a simulation built without it, and a
    one-parameter recovery of the transit width is wrong by six percent.
    """
    import inspect
    from rb5s6s.fullmodel import _GENERATOR_DEFAULTS, FIT_TERMS
    sig = inspect.signature(full_profile)
    assert set(_GENERATOR_DEFAULTS) == set(FIT_TERMS)
    for k, v in _GENERATOR_DEFAULTS.items():
        if k in sig.parameters and sig.parameters[k].default is not inspect.Parameter.empty:
            assert sig.parameters[k].default == v, (k, sig.parameters[k].default, v)
    # at least one starting value differs from its default, otherwise the test is vacuous
    assert any(FIT_TERMS[k][2] != _GENERATOR_DEFAULTS[k] for k in FIT_TERMS)


def test_a_free_center_absorbs_the_first_order_shift_and_the_fit_says_so():
    """The asymmetry is a quantity of the forward model and is not a free shape."""
    from rb5s6s.fullmodel import fit_full
    truth = dict(gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575,
                 gamma_l=0.40, s0=S0)
    y = full_profile(NU, peak="4192", **truth)
    y = 2.5 * y / y.max() + 0.01
    fixed = {k: v for k, v in truth.items() if k != "s0"}
    pinned = fit_full(NU, y, free=("s0",), fixed=fixed, peak="4192", n_starts=4)
    freed = fit_full(NU, y, free=("s0", "center_mhz"), fixed=fixed,
                     peak="4192", n_starts=4)
    assert pinned["s0"] == pytest.approx(S0, rel=1e-6)
    assert not pinned["start_dependent"]
    assert freed["start_spread"]["center_mhz"] > 15 * abs(freed["center_mhz"])
    assert freed["start_dependent"]


def test_the_default_orders_reproduce_the_orders_2_3_5_7_exactly():
    """The widened set of orders reproduces the earlier set of orders (2, 3, 5, 7) exactly."""
    from rb5s6s.fullmodel import ultra_joint_statistics, DEFAULT_ORDERS
    grid = np.linspace(-25.0, 25.0, 1501)
    B = dict(gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575,
             gamma_l=0.40, s0=S0, peak="4192", T_C=110.0)
    assert set(DEFAULT_ORDERS) == {2, 3, 4, 5, 6, 7, 8, 9}
    old = ultra_joint_statistics(grid, orders=(2, 3, 5, 7), **B)
    wide = ultra_joint_statistics(grid, **B)
    # the earlier set still gives its two shift-free ratios at every window
    for w in ("3.25", "6", "12"):
        assert f"mu5/mu3@{w}" in old and f"mu7/mu5@{w}" in old
    # every key it returns is also in the widened set, bit for bit
    assert set(old) <= set(wide)
    for k, v in old.items():
        assert wide[k] == v, k
    # the widening adds the even-order ratios
    assert {"mu4/mu2@6", "mu6/mu4@6", "mu8/mu6@6"} <= set(wide)
    wide_v = {k for k in wide if not k.startswith("diag_")}
    old_v = {k for k in old if not k.startswith("diag_")}
    assert len(wide_v) == 42 and len(old_v) == 18


def test_the_likelihood_admits_the_odd_moments_and_rejects_a_statistic_without_a_moment():
    """A statistic is admitted by its distribution over the replicas, not by its signal-to-noise."""
    from rb5s6s.fullmodel import ultra_joint_covariance
    grid = np.linspace(-25.0, 25.0, 1501)
    B = dict(gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575,
             gamma_l=0.40, s0=S0, peak="4192", T_C=110.0)
    r = ultra_joint_covariance(grid, n_real=120, tau_int=2.515, **B)
    order_of = lambda k: int(re.match(r"[a-z]+(\d+)@", k).group(1))   # noqa: E731

    # every moment of both parities is in the likelihood
    in_like = {order_of(k) for k in r["admitted"] if "/" not in k}
    assert in_like == {2, 3, 4, 5, 6, 7, 8, 9}, in_like
    # only ratios can be refused; no bare moment is
    assert all("/" in k for k in r["refused"]), r["refused"]
    # a refused ratio has a stated reason from its distribution
    for k in r["refused"]:
        assert r["denominator_sign_flips"].get(k, 0) > 0, (k, r["refused_why"][k])
        assert "no population moment" in r["refused_why"][k]
    # the split by parity remains as a diagnostic
    snr_hi = {order_of(k) for k in r["snr_admitted"] if "/" not in k}
    snr_lo = {order_of(k) for k in r["keys"]
              if "/" not in k and k not in set(r["snr_admitted"])}
    assert snr_hi == {2, 4, 6, 8}, snr_hi
    assert snr_lo == {3, 5, 7, 9}, snr_lo
    # including the odd orders adds information: the earlier admitted set had an
    # effective rank between 2 and 4.5, and this one must exceed 4.5
    assert r["effective_rank"] > 4.5, r["effective_rank"]
    assert r["effective_rank_all"] > r["effective_rank"]


def test_the_covariance_refuses_too_few_realizations():
    """A singular covariance raises an error and is not inverted."""
    from rb5s6s.fullmodel import ultra_joint_covariance
    grid = np.linspace(-25.0, 25.0, 801)
    B = dict(gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575,
             gamma_l=0.40, s0=S0, peak="4192", T_C=110.0)
    with pytest.raises(ValueError, match="singular by construction"):
        ultra_joint_covariance(grid, n_real=10, **B)


def test_the_separability_check_is_a_bound_on_z_ratio_and_not_on_the_waist():
    """The separability check depends on w0 and M^2 only through z_ratio.

    A range of waists is therefore meaningful only together with a beam quality.
    """
    from rb5s6s.fullmodel import separability_check
    assert separability_check(K.W0_BORE_CALC_M, 1.0)["licensed"] is True
    assert separability_check(55e-6, 1.9)["licensed"] is False
    assert separability_check(70e-6, 1.9)["licensed"] is True
    assert separability_check(85e-6, 3.0)["licensed"] is True
    # z_ratio is exactly linear in M^2, so the bound is a bound on z_ratio
    a = separability_check(K.W0_BORE_CALC_M, 1.0)["z_ratio"]
    b = separability_check(K.W0_BORE_CALC_M, 2.0)["z_ratio"]
    assert b == pytest.approx(2.0 * a, rel=1e-12)
    # the joint form w0 >= 40 um sqrt(M^2) reproduces the 55 um edge
    assert separability_check(55e-6, 1.9)["w0_min_m"] == pytest.approx(55.1e-6, rel=2e-3)

    assert separability_check(K.W0_BORE_CALC_M, 1.10)["licensed"] is True
    assert separability_check(K.W0_BORE_CALC_M, 1.15)["licensed"] is False
    assert separability_check(55e-6, 1.85)["licensed"] is True
    assert separability_check(70e-6, 3.0)["licensed"] is True
    assert separability_check(70e-6, 3.1)["licensed"] is False
    # the threshold itself, from both sides, so that a shift in either direction fails
    assert separability_check(K.W0_BORE_CALC_M, 1.0)["z_ratio"] == pytest.approx(0.5942, rel=1e-3)
    edge = separability_check(K.W0_BORE_CALC_M, 1.1225)
    assert 0.660 < edge["z_ratio"] < 0.670, edge["z_ratio"]


def test_a_beam_better_than_diffraction_limited_is_refused():
    """A beam better than diffraction limited raises an error."""
    from rb5s6s.fullmodel import collection_z_ratio_m2, separability_check

    assert collection_z_ratio_m2(K.W0_BORE_CALC_M, 1.0) == pytest.approx(0.5942, rel=1e-3)
    assert collection_z_ratio_m2(K.W0_BORE_CALC_M, 3.0) == pytest.approx(1.7826, rel=1e-3)
    # values below the limit, including the zero and negative cases
    for bad in (0.999, 0.5, 0.0, -1.0):
        with pytest.raises(ValueError, match="below the diffraction limit"):
            collection_z_ratio_m2(K.W0_CENTRAL_M, bad)
    # the license function raises the same error
    with pytest.raises(ValueError, match="below the diffraction limit"):
        separability_check(K.W0_CENTRAL_M, 0.5)


def test_the_covariance_keys_and_columns_cannot_misalign():
    """The keys and the columns of the covariance have the same length and order."""
    from rb5s6s.fullmodel import ultra_joint_covariance

    grid = np.linspace(-25.0, 25.0, 801)
    base = dict(gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575,
                gamma_l=0.40, peak="4192", T_C=110.0)
    for s0 in (S0, 0.0):
        r = ultra_joint_covariance(grid, n_real=60, s0=s0, **base)
        assert len(r["keys"]) == len(r["mean"]) == len(r["sd"]) == len(r["snr"])
        assert r["cov"].shape[0] == len(r["keys"])
        assert set(r["admitted"]) <= set(r["keys"])
    n_full = len(ultra_joint_covariance(grid, n_real=60, s0=S0, **base)["keys"])
    n_zero = len(ultra_joint_covariance(grid, n_real=60, s0=0.0, **base)["keys"])
    assert n_zero < n_full, (n_zero, n_full)


def test_a_ratio_is_admitted_against_a_floor_and_not_against_exact_zero():
    """A ratio is admitted if its denominator exceeds a floor, not only if it is nonzero."""
    from rb5s6s.fullmodel import _ratio_admitted, RATIO_FLOOR_REL

    mu2 = 6.6019                    # the w = 6 window with the parameters of the 2025 dataset
    sigma = mu2 ** 0.5

    # refused: exact zero, 1e-18, and the largest numerical zero observed
    for dead in (0.0, 1e-18, 2.4e-14):
        assert not _ratio_admitted({2: mu2, 3: dead}, 3, 6.0), dead
    # admitted: the physical values, including the smallest one measured
    for live in (1.012e-4, 1.827e-5):
        assert _ratio_admitted({2: mu2, 3: live}, 3, 6.0), live
    # a NaN denominator is refused and not propagated
    assert not _ratio_admitted({2: mu2, 3: float("nan")}, 3, 6.0)
    assert abs(2.4e-14) / sigma ** 3 < RATIO_FLOOR_REL / 1e4     # >= 4 decades below
    assert abs(1.827e-5) / sigma ** 3 > RATIO_FLOOR_REL * 1e3    # >= 3 decades above
    # without order 2 the window half-width is the scale, which is nonzero
    assert not _ratio_admitted({3: 1e-18}, 3, 6.0)
    assert _ratio_admitted({3: 1.0}, 3, 6.0)


def test_a_ratio_whose_denominator_no_row_holds_is_refused_by_name():
    """A ratio whose denominator is in no row raises an error that names the denominator."""
    import inspect
    from rb5s6s.fullmodel import sign_flip_denominators, ultra_joint_covariance
    rows = [{"mu3@6": 1.0, "mu5@6": 2.0}, {"mu3@6": 1.1, "mu5@6": 2.2}, {"mu3@6": 0.9, "mu5@6": 1.8}]
    with pytest.raises(KeyError, match=r"names a denominator 'k3@6' that no replica row holds"):
        sign_flip_denominators(["diag_k5/k3@6"], rows)                     # a denominator absent from every row
    assert sign_flip_denominators(["diag_k5/mu3@6", "mu5@6"], rows) == {"diag_k5/mu3@6": 0}
    flipped = [dict(r) for r in rows]
    flipped[1]["mu3@6"] = -1.0
    assert sign_flip_denominators(["diag_k5/mu3@6"], flipped) == {"diag_k5/mu3@6": 1}
    assert "sign_flip_denominators(keys, rows)" in inspect.getsource(ultra_joint_covariance)


def test_the_default_windows_are_those_of_the_windows_module():
    """`fullmodel.DEFAULT_WINDOWS` is `windows.FULL_MODEL`."""
    from rb5s6s import windows as W
    from rb5s6s.fullmodel import DEFAULT_WINDOWS
    assert DEFAULT_WINDOWS == W.FULL_MODEL == (3.25, 6.0, 12.0)
