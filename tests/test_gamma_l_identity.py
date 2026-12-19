"""Tests of the mixed Gaussian and Lorentzian laser kernel: its limits, its degeneracy and its fitted parameter."""
from __future__ import annotations


import numpy as np
import pytest

from rb5s6s import lineshape as ls
from rb5s6s._compat import trapezoid

_TWIN_STUDY = "unit test of the trace generator, whose result is not reported"

NU = np.linspace(-40.0, 40.0, 4001)


def _on_common_axis(**kw):
    g, p = ls.composite_profile(**kw)
    return np.interp(NU, g, p)


# ---------------------------------------------------------------- 1. a nonzero gamma_l changes the profile
def test_gamma_l_actually_reaches_the_model():
    """A nonzero gamma_l changes the profile."""
    a = _on_common_axis(gamma_coll=1.0, sigma_laser=2.0, transit_fwhm=0.9, gamma_l=0.0)
    b = _on_common_axis(gamma_coll=1.0, sigma_laser=2.0, transit_fwhm=0.9, gamma_l=0.7)
    moved = float(np.max(np.abs(a - b)))
    assert moved > 1e-6, (
        f"gamma_l=0.7 moved the profile by only {moved:.3e}: the parameter is "
        "not reaching the model")


# ---------------------------------------------------------------- 2. exact degeneracy in the sum
@pytest.mark.parametrize("gc,gl,gc_sum", [(1.0, 0.5, 1.5), (0.2, 2.3, 2.5), (3.0, 1.0, 4.0)])
def test_lorentzian_widths_add_exactly(gc, gl, gc_sum):
    """Only gamma_coll + gamma_l matters, exactly to machine precision and not to a tolerance."""
    g1, p1 = ls.composite_profile(gc, 2.0, 0.9, gamma_l=gl)
    g2, p2 = ls.composite_profile(gc_sum, 2.0, 0.9, gamma_l=0.0)
    assert np.array_equal(g1, g2)
    assert np.array_equal(p1, p2), (
        f"splitting {gc_sum} as {gc}+{gl} moved the profile by "
        f"{np.max(np.abs(p1 - p2)):.3e}; the continuum identity says it cannot "
        "change at all, and a profile that depends on the split would "
        "separate two widths along the direction that the kernel inference measures")


def test_gamma_l_is_interchangeable_with_the_lorentzian_arm():
    """The same identity holds for both values of laser_kind."""
    g1, p1 = ls.composite_profile(1.0, 2.0, 0.9, "lorentzian", gamma_l=0.5)
    g2, p2 = ls.composite_profile(1.0, 2.5, 0.9, "lorentzian", gamma_l=0.0)
    assert np.array_equal(g1, g2) and np.array_equal(p1, p2)


# ---------------------------------------------------------------- 3. the limiting cases can be evaluated
def test_pure_lorentzian_submodel_is_finite_and_exact():
    """The limit sigma_G -> 0 is a nested submodel, and it can be evaluated."""
    g, p = ls.composite_profile(1.2, 0.0, 0.9, gamma_l=3.0)
    assert np.all(np.isfinite(p)), "the pure-Lorentzian limit returns nan"
    # trapezoid through the compatibility module: np.trapezoid exists only from
    # numpy 2.0, and a direct call would break the declared minimum version, which
    # tests/test_constants.py checks for the package, the scripts and the tests.
    assert trapezoid(p, g) == pytest.approx(1.0, rel=1e-6)
    g2, p2 = ls.composite_profile(1.2, 3.0, 0.9, "lorentzian")
    assert np.array_equal(g, g2) and np.array_equal(p, p2), (
        "the sigma_G -> 0 limit must equal the lorentzian arm carrying the "
        "same total width")


def test_absent_kernel_does_not_drive_the_grid_to_its_floor():
    """An absent width, set to 1e-6, does not become the minimum that sets the grid step."""
    g, _ = ls.composite_profile(1.2, 0.0, 0.9, gamma_l=3.0)
    assert len(g) < 20000, (
        f"the grid without the kernel has {len(g)} points; the 1e-6 placeholder "
        "sets the step")


# ---------------------------------------------------------------- 4. every entry point has the parameter
def test_all_six_sites_expose_gamma_l():
    """The parameter is available at every fit entry point and not only in the primitives."""
    import inspect
    from rb5s6s import beta, global_fit, linefit
    sites = [
        ls.composite_profile, ls.model_profile, linefit._shared_profile_grid,
        linefit.fit_condition, beta.fit_beta_self, global_fit.fit_global,
    ]
    missing = [f.__qualname__ for f in sites
               if "gamma_l" not in inspect.signature(f).parameters]
    assert not missing, f"gamma_l absent from: {missing}"


def test_fit_global_also_gained_laser_kind():
    """fit_global accepts laser_kind, so the joint fit can use the same kernels as the others."""
    import inspect
    from rb5s6s import global_fit
    assert "laser_kind" in inspect.signature(global_fit.fit_global).parameters


# ---------------------------------------------------------------- 5. the fitted parameter
def test_fitting_gamma_l_is_off_by_default_and_inert():
    """fit_gamma_l defaults to False, and the returned value is then the input value."""
    from rb5s6s.forecast import synthetic_traces
    from rb5s6s.linefit import fit_condition
    rng = np.random.default_rng(1)
    f, v = synthetic_traces(1.2, 3.0, 0.93, n_traces=3, n_points=800, noise=0.004, T_C=130.0, rng=rng, registry=_TWIN_STUDY)
    out = fit_condition(f, v, T_C=130.0, transit_fwhm=0.93)
    assert out["gamma_l"] == 0.0
    assert out["gamma_l_fitted"] is False
    assert np.isnan(out["gamma_l_err"])


def test_at_one_condition_only_the_SUM_of_the_lorentzian_widths_is_identified():
    """The identity of the sum, tested on the estimator and not on the profile."""
    from rb5s6s.forecast import synthetic_traces
    from rb5s6s.linefit import fit_condition
    truth_gc = 1.2
    for gl_true in (0.0, 0.5, 1.5):
        sums = []
        for seed in range(3):
            rng = np.random.default_rng(seed)
            f, v = synthetic_traces(truth_gc, 3.0, 0.93, gamma_l=gl_true,
                                    n_traces=5, n_points=2000, noise=0.004, rng=rng,
                                    model="separable", registry=_TWIN_STUDY)
            o = fit_condition(f, v, T_C=130.0, transit_fwhm=0.93, fit_gamma_l=True,
                              model="separable")
            sums.append(o["gamma_coll"] + o["gamma_l"])
        recovered = float(np.mean(sums))
        true_sum = truth_gc + gl_true
        assert recovered == pytest.approx(true_sum, rel=5e-3), (
            f"the sum must be identified: got {recovered:.4f} for {true_sum:.4f}")


def test_gamma_l_is_appended_not_inserted_in_the_parameter_vector():
    """Freeing gamma_l must not move gamma_coll or sigma_laser off index 0 and 1."""
    from rb5s6s.forecast import synthetic_traces
    from rb5s6s.linefit import fit_condition
    rng = np.random.default_rng(3)
    f, v = synthetic_traces(1.2, 3.0, 0.93, gamma_l=0.4, n_traces=4, T_C=130.0,
                            n_points=1200, noise=0.004, rng=rng, registry=_TWIN_STUDY)
    free = fit_condition(f, v, T_C=130.0, transit_fwhm=0.93, fit_gamma_l=True)
    # gamma_coll and sigma_laser keep their own errors from cov[0,0] and cov[1,1]
    assert np.isfinite(free["gamma_coll_err"]) and free["gamma_coll_err"] > 0
    assert np.isfinite(free["sigma_laser_err"]) and free["sigma_laser_err"] > 0
    assert free["gamma_l_fitted"] is True


# ---------------------------------------------------------------- 6. the density dependence
def test_a_series_of_densities_identifies_gamma_l():
    """A sequence of temperatures identifies gamma_l, which one condition cannot."""
    from rb5s6s import config as C
    from rb5s6s.beta import fit_beta_self
    from rb5s6s.forecast import synthetic_traces
    from rb5s6s.linefit import transit_fwhm_at_T

    beta_true, sigma_l, gl_true = 0.30, 3.0, 0.60
    tref = C.TRANSIT_FWHM_ASSUMED_MHZ
    rng = np.random.default_rng(0)
    conds = []
    for T in (110.0, 120.0, 130.0):          # the narrow temperature range, a factor of 3.2 in density
        n_units = 10 ** ((T - 110.0) / 40.0)
        f, v = synthetic_traces(beta_true * n_units, sigma_l,
                                transit_fwhm_at_T(T, tref, 110.0),
                                gamma_l=gl_true, n_traces=3, n_points=1500, T_C=T,
                                noise=0.004, rng=rng, registry=_TWIN_STUDY)
        conds.append(dict(T_C=T, N_units=n_units, freqs=f, volts=v, law=None))

    out = fit_beta_self(conds, transit_ref_mhz=tref, T_ref_C=110.0,
                        fit_gamma_l=True)
    assert out["gamma_l_fitted"] is True
    assert out["gamma_l"] == pytest.approx(gl_true, abs=0.08), (
        f"the temperature range did not identify Gamma_L: {out['gamma_l']:.3f} for "
        f"{gl_true:.3f}. If this fails while the one-condition degeneracy test "
        "still passes, the density dependence no longer separates them and every "
        "kernel number downstream is a sum and not a component")
    assert out["beta_self"] == pytest.approx(beta_true, abs=0.03), (
        f"beta_self moved to {out['beta_self']:.3f} for {beta_true:.3f} while "
        "Gamma_L was free: the two widths compensate each other")

def test_the_permeated_family_is_exactly_degenerate_with_gamma_l():
    """A permeated-gas width and the Lorentzian width of the laser cannot be distinguished at one
    temperature.
    """
    from rb5s6s.lineshape import model_profile, permeated_gas_width_mhz

    nu = np.linspace(-20.0, 20.0, 2001)
    gas, _shift, _detail = permeated_gas_width_mhz({"he": (1.0, 0.0), "ne": (1.0, 0.0)}, equilibrated=("he", "ne"))
    assert gas > 0.0, "the family must have a nonzero width, otherwise the test shows nothing"

    kw = dict(sigma_laser_fwhm=1.5, transit_fwhm=2.0, s0=0.0)
    in_gamma_l = model_profile(nu, gamma_coll=0.30, gamma_l=gas, **kw)
    in_gamma_coll = model_profile(nu, gamma_coll=0.30 + gas, gamma_l=0.0, **kw)

    assert np.allclose(in_gamma_l, in_gamma_coll, rtol=0, atol=1e-12), (
        "a constant Lorentzian must be indistinguishable whichever width it enters; if this fails the "
        "degeneracy argument is wrong and the family may be a separate term")
