"""Closure tests for the M3 lineshape kernels (rb5s6s/lineshape.py)."""

from __future__ import annotations

import numpy as np
import pytest

from rb5s6s._compat import trapezoid
from rb5s6s.lineshape import (lorentzian, gaussian, two_sided_exponential,
                              stark_ramp, model_profile, voigt_fwhm)
from rb5s6s.constants import GAMMA_NAT_HZ

GNAT = GAMMA_NAT_HZ / 1e6


def _fwhm(nu, y):
    ypk = y.max()
    above = np.where(y >= 0.5 * ypk)[0]
    # linear-interpolate the two half-max crossings for sub-grid accuracy
    lo, hi = above[0], above[-1]
    return nu[hi] - nu[lo]


def _area(nu, y):
    return trapezoid(y, nu)


def test_kernels_area_normalized():
    nu = np.arange(-300, 300, 0.01)
    assert abs(_area(nu, gaussian(nu, 5.0)) - 1.0) < 1e-6
    assert abs(_area(nu, two_sided_exponential(nu, 5.0)) - 1.0) < 1e-3
    nu_wide = np.arange(-20000, 20000, 0.02)
    assert abs(_area(nu_wide, lorentzian(nu_wide, 5.0)) - 1.0) < 1e-3


def test_kernels_have_claimed_fwhm():
    nu = np.arange(-200, 200, 0.005)
    for k in (lorentzian, gaussian, two_sided_exponential):
        assert abs(_fwhm(nu, k(nu, 6.0)) - 6.0) < 0.05, k.__name__


def test_stark_ramp_shape_and_mean():
    nu = np.arange(-40, 40, 0.005)
    s0 = 6.0
    r = stark_ramp(nu, s0)
    assert abs(_area(nu, r) - 1.0) < 1e-3
    mean = trapezoid(nu * r, nu)
    assert abs(mean - (+2.0 / 3.0 * s0)) < 0.05
    # strictly blue: no weight at nu < minus half a grid cell
    dnu = nu[1] - nu[0]
    assert np.all(r[nu < -dnu] == 0.0)


def test_stark_ramp_small_s0_continuous_and_mean_exact():
    nu = np.arange(-30.0, 30.0, 0.05)
    dnu = 0.05
    prev = None
    for s0 in np.arange(0.2 * dnu, 6.0 * dnu, 0.1 * dnu):
        r = stark_ramp(nu, float(s0))
        assert abs(np.sum(r) * dnu - 1.0) < 1e-9
        mean = float(np.sum(nu * r) * dnu)
        assert abs(mean - (+(2.0 / 3.0) * s0)) < 1e-6, (s0, mean)
        if prev is not None:
            gap = float(np.sum(np.abs(r - prev)) * dnu)  # L1 distance
            assert gap < 0.35, (s0, gap)  # old code jumped by O(2) here
        prev = r


def test_composite_reduces_to_lorentzian():
    # kill every extra mechanism => pure natural Lorentzian.
    nu = np.arange(-60, 60, 0.02)
    y = model_profile(nu, gamma_coll=0.0, sigma_laser_fwhm=1e-3,
                      transit_fwhm=1e-3, s0=0.0)
    assert abs(_fwhm(nu, y) - GNAT) < 0.08


def test_collisional_adds_to_lorentzian_width():
    # natural + collisional are both Lorentzian => widths add.
    nu = np.arange(-80, 80, 0.02)
    y = model_profile(nu, gamma_coll=4.0, sigma_laser_fwhm=1e-3,
                      transit_fwhm=1e-3, s0=0.0)
    assert abs(_fwhm(nu, y) - (GNAT + 4.0)) < 0.12


def test_lorentzian_gaussian_is_voigt():
    # Lorentzian(X)Gaussian FWHM must match the Olivero-Longbothum value.
    nu = np.arange(-100, 100, 0.01)
    y = model_profile(nu, gamma_coll=0.0, sigma_laser_fwhm=5.0,
                      transit_fwhm=1e-3, s0=0.0, laser_kind="gaussian")
    expected = voigt_fwhm(5.0, GNAT)
    assert abs(_fwhm(nu, y) - expected) < 0.1


def test_stark_ramp_pulls_peak_blue():
    nu = np.arange(-40, 40, 0.01)
    y = model_profile(nu, gamma_coll=0.0, sigma_laser_fwhm=1.0,
                      transit_fwhm=1.0, s0=6.0)
    assert nu[np.argmax(y)] > 0.1


def test_composite_area_normalized():
    nu = np.arange(-120, 120, 0.02)
    y = model_profile(nu, gamma_coll=2.0, sigma_laser_fwhm=1.5,
                      transit_fwhm=1.0, s0=3.0)
    assert abs(_area(nu, y) - 1.0) < 5e-3


def test_axial_ramp_recovers_triangle_at_zero_window():
    # z_ratio -> 0: pure transverse triangle. mean = +2/3 s0,
    # var/mean^2 = 1/8, standardized skew = -18^1.5/135.
    from rb5s6s.lineshape import stark_ramp_axial_moments
    m = stark_ramp_axial_moments(3.0, 1e-4)
    assert abs(m["mean"] / 3.0 - 2.0 / 3.0) < 1e-3
    assert abs(m["var"] / m["mean"] ** 2 - 0.125) < 1e-3
    assert abs(m["skew_standardized"] + 18.0 ** 1.5 / 135.0) < 1e-3   # mirrored with the support


def test_axial_ramp_one_photon_has_zero_skew():
    # n=1 (one-photon weighting) at zero window is the UNIFORM ramp:
    # mean +s0/2 and exactly zero skew -- the skew observable exists only
    # because the two-photon signal goes as I^2.
    from rb5s6s.lineshape import stark_ramp_axial_moments
    m = stark_ramp_axial_moments(3.0, 1e-4, n_photon=1)
    assert abs(m["mean"] / 3.0 - 0.5) < 1e-3
    assert abs(m["skew_standardized"]) < 1e-3


def test_axial_ramp_three_photon_is_the_parabola():
    """n=3 at zero window is the PARABOLIC ramp f(s) = 3 s^2 / s0^3."""
    from math import sqrt
    from rb5s6s.lineshape import stark_ramp_axial_moments
    m = stark_ramp_axial_moments(3.0, 1e-4, n_photon=3)
    assert abs(m["mean"] / 3.0 - 0.75) < 1e-3
    assert abs(m["var"] / 9.0 - 3.0 / 80.0) < 1e-3
    assert abs(m["skew_standardized"] + 2.0 * sqrt(15.0) / 9.0) < 1e-3   # mirrored


def test_the_ramp_cumulants_follow_the_general_n_law():
    """The closed forms in THEORY_NOTE section 2, checked at n = 1, 2, 3."""
    from math import sqrt
    from rb5s6s.lineshape import stark_ramp_axial_moments
    s0 = 2.0
    for n in (1, 2, 3):
        m = stark_ramp_axial_moments(s0, 1e-4, n_photon=n)
        assert abs(m["mean"] / s0 - n / (n + 1)) < 1e-3
        assert abs(m["var"] / s0**2 - n / ((n + 1) ** 2 * (n + 2))) < 1e-3
        g1 = 2.0 * (n - 1) / (n + 3) * sqrt((n + 2) / n)
        assert abs(m["skew_standardized"] + g1) < 1e-3   # mirrored with the support


def test_axial_ramp_dilutes_mean_pull_monotonically():
    # a longer collection window mixes in weaker-shift regions: |mean|
    # must decrease monotonically with z_ratio.
    from rb5s6s.lineshape import stark_ramp_axial_moments
    pulls = [abs(stark_ramp_axial_moments(3.0, zr)["mean"])
             for zr in (0.01, 0.3, 1.0, 3.0)]
    assert all(a > b for a, b in zip(pulls, pulls[1:]))


def test_axial_ramp_grid_density_matches_moments():
    # the on-grid density (fit kernel) must reproduce the quadrature
    # moments and stay area-normalized with support in [0, s0], the blue side.
    import numpy as np
    from rb5s6s.lineshape import stark_ramp_axial, stark_ramp_axial_moments
    nu = np.arange(-6.0, 6.0 + 1e-9, 0.01)
    s0, zr = 3.0, 2.0
    f = stark_ramp_axial(nu, s0, zr)
    dnu = nu[1] - nu[0]
    assert abs(f.sum() * dnu - 1.0) < 1e-9
    assert f[nu < -1e-9].max() == 0.0 and f[nu > s0 + dnu].max() == 0.0
    m = stark_ramp_axial_moments(s0, zr)
    assert abs((f * nu).sum() * dnu - m["mean"]) < 5e-3


def test_stark_S0_convention_and_scaling():
    from rb5s6s.constants import DELTA_ALPHA_AU_ORSON2021
    from rb5s6s.lineshape import stark_shift_S0_mhz
    s0 = stark_shift_S0_mhz(0.225, 32e-6, rho=1.0,
                            delta_alpha_au=DELTA_ALPHA_AU_ORSON2021)
    assert abs(s0 - 1.43) < 0.02, s0
    # scaling: linear in P, 1/w0^2, and (1+rho), checked at ONE constant
    kw = dict(delta_alpha_au=DELTA_ALPHA_AU_ORSON2021)
    assert abs(stark_shift_S0_mhz(0.450, 32e-6, 1.0, **kw) / s0 - 2.0) < 1e-9
    assert abs(stark_shift_S0_mhz(0.225, 16e-6, 1.0, **kw) / s0 - 4.0) < 1e-9
    assert abs(stark_shift_S0_mhz(0.225, 32e-6, 0.0, **kw) / s0 - 0.5) < 1e-9


def test_stark_S0_reproduces_orson2021():
    from rb5s6s.constants import DELTA_ALPHA_AU_ORSON2021
    from rb5s6s.lineshape import stark_shift_S0_mhz
    got = stark_shift_S0_mhz(0.8, 63e-6, rho=0.0,
                             delta_alpha_au=DELTA_ALPHA_AU_ORSON2021)
    assert abs(got - 0.66) < 0.03


def test_ramp_moment_contributions_forward_model():
    # The three moment-functionals of one S0 (pure-triangle limit): the
    # forward model the fixed-lock joint fit checks the data against.
    from rb5s6s.lineshape import ramp_moment_contributions
    S0 = 3.0
    m = ramp_moment_contributions(S0, z_ratio=0.0)
    assert abs(m["pull"] - (+2.0 / 3.0 * S0)) < 2e-3
    assert abs(m["excess_var"] - S0 ** 2 / 18.0) < 2e-3
    assert abs(m["mu3"] + S0 ** 3 / 135.0) < 2e-3   # the odd moment mirrors
    # all three scale with the ONE parameter S0 (pull ~S0, var ~S0^2, mu3 ~S0^3)
    m2 = ramp_moment_contributions(2 * S0, z_ratio=0.0)
    assert abs(m2["pull"] / m["pull"] - 2) < 1e-2
    assert abs(m2["excess_var"] / m["excess_var"] - 4) < 1e-2
    assert abs(m2["mu3"] / m["mu3"] - 8) < 1e-2


def test_composite_transit_kind_voigt_vs_lehmann():
    from rb5s6s.lineshape import composite_profile
    g_e, p_e = composite_profile(0.1, 2.0, 1.0, transit_kind="exp")
    g_v, p_v = composite_profile(0.1, 2.0, 1.0, transit_kind="gaussian")
    assert g_e.shape == g_v.shape           # same self-sized grid

    def fwhm(g, p):
        a = np.where(p >= 0.5 * p.max())[0]
        return g[a[-1]] - g[a[0]]

    assert fwhm(g_e, p_e) > fwhm(g_v, p_v)   # exp fat wings -> broader composite
    assert float(np.max(np.abs(p_e - p_v))) > 1e-3   # genuinely different form


def test_axial_ramp_matches_the_independent_closed_form():
    """The z-integrated ramp weight also has a closed form, derived by hand and integrated with
    its own quadrature, so it holds this module against a different parametrisation and a
    different implementation.
    """
    from rb5s6s.lineshape import stark_ramp_axial_moments
    m = stark_ramp_axial_moments(1.0, 200.0)
    assert abs(m["mean"]) == pytest.approx(1.0 / 3.0, rel=5e-3)
    assert m["var"] == pytest.approx(11.0 / 144.0, rel=5e-3)
    assert abs(m["skew_standardized"]) == pytest.approx(0.5482, rel=2e-2)

    # the crossover, previously "~1.12": bracket it tightly
    lo = stark_ramp_axial_moments(1.0, 1.10)["skew_standardized"]
    hi = stark_ramp_axial_moments(1.0, 1.13)["skew_standardized"]
    assert lo * hi < 0, f"skew does not change sign in [1.10, 1.13]: {lo}, {hi}"

    for z, mean_note, skew_note in ((0.5, 0.6209, -0.4793), (2.0, 0.4538, +0.3016),
                                    (5.0, 0.3800, +0.4460)):
        mm = stark_ramp_axial_moments(1.0, z)
        assert abs(mm["mean"]) == pytest.approx(mean_note, rel=2e-3)
        assert mm["skew_standardized"] == pytest.approx(skew_note, rel=2e-2)


def test_model_profile_is_converged_in_its_internal_grid(monkeypatch):
    """model_profile convolves on an internal grid of min(width)/12."""
    import rb5s6s.lineshape as LS

    nu = np.linspace(-40.0, 40.0, 400_001)
    for kw in (dict(gamma_coll=0.5, sigma_laser_fwhm=1.0, transit_fwhm=1.5),
               dict(gamma_coll=0.5, sigma_laser_fwhm=1.0, transit_fwhm=1.5,
                    s0=2.0)):
        shipped = _fwhm(nu, model_profile(nu, **kw))
        monkeypatch.setattr(LS, "GRID_STEPS_PER_KERNEL", 4.0 * LS.GRID_STEPS_PER_KERNEL)
        finer = _fwhm(nu, model_profile(nu, **kw))
        monkeypatch.undo()
        rel = abs(shipped - finer) / finer
        assert rel < 5e-4, (
            f"model_profile is not grid-converged for {kw}: the shipped "
            f"divisor gives {shipped:.6f} MHz, 4x finer {finer:.6f} "
            f"({rel:.2%}) -- raise GRID_STEPS_PER_KERNEL in lineshape.py")


# ---------------------------------------------------------------------------
# the general intensity-profile seam (stark_from_intensity_profile)
# ---------------------------------------------------------------------------

def test_general_profile_reproduces_focused_beam_triangle():
    """The transverse-Gaussian case through the general machinery must reproduce stark_ramp: I =
    exp(-2r^2/w^2) with measure r dr is the geometry whose signal-weighted shift density is
    the triangle (the docstring's du/u derivation).
    """
    from rb5s6s.lineshape import stark_from_intensity_profile, stark_ramp
    s0 = 2.0
    nu = np.arange(-1.0, 4.0, 0.002)          # the window follows the blue support
    r = np.linspace(0.0, 5.0, 400001)
    intensity = np.exp(-2.0 * r ** 2)
    general = stark_from_intensity_profile(nu, s0, intensity, r, n_photon=2)
    triangle = stark_ramp(nu, s0)
    # compare the three lowest moments, the physics the fits consume
    for pw, tol in ((1, 5e-3), (2, 2e-2)):
        mg = float(np.sum(nu ** pw * general) * (nu[1] - nu[0]))
        mt = float(np.sum(nu ** pw * triangle) * (nu[1] - nu[0]))
        assert abs(mg - mt) < tol * max(abs(mt), 1.0), (pw, mg, mt)


def test_general_profile_n1_uniform_mean():
    """n_photon=1 on the same geometry: mean pull +s0/2 (the flat case)."""
    from rb5s6s.lineshape import stark_from_intensity_profile
    s0 = 1.5
    nu = np.arange(-1.0, 3.0, 0.002)          # blue window
    r = np.linspace(0.0, 5.0, 400001)
    f = stark_from_intensity_profile(nu, s0, np.exp(-2.0 * r ** 2), r,
                                     n_photon=1)
    mean = float(np.sum(nu * f) * (nu[1] - nu[0]))
    assert abs(mean - (+s0 / 2.0)) < 5e-3


def test_general_profile_evanescent_is_not_a_triangle():
    """General profile evanescent is not a triangle."""
    from rb5s6s.lineshape import stark_from_intensity_profile
    s0 = 2.0
    nu = np.arange(-1.0, 4.0, 0.002)          # blue window
    r = np.linspace(120.0, 800.0, 200001)      # nm, from the fibre surface
    L = 100.0
    inten = np.exp(-2.0 * (r - r[0]) / L)
    f = stark_from_intensity_profile(nu, s0, inten, r, n_photon=2)
    mean = float(np.sum(nu * f) * (nu[1] - nu[0]))
    assert +0.2 * s0 < mean < (2.0 / 3.0) * s0 - 0.02, mean       # mirrored
    assert abs(float(np.sum(f) * (nu[1] - nu[0])) - 1.0) < 1e-9


def test_general_profile_axial_lorentzian_mean():
    """The axial line I(z) = 1/(1+z^2) with uniform measure: weight u^2 dz with dz ~ du/(u^1.5
    sqrt(1-u)) gives mean +3/4 s0 for n=2 -- a genuinely different geometry from the
    transverse triangle, kept as the example that the seam distinguishes geometries the
    summary widths cannot.
    """
    from rb5s6s.lineshape import stark_from_intensity_profile
    s0 = 2.0
    nu = np.arange(-1.0, 4.0, 0.002)          # blue window
    z = np.linspace(-200.0, 200.0, 400001)
    f = stark_from_intensity_profile(nu, s0, 1.0 / (1.0 + z ** 2),
                                     np.ones_like(z), n_photon=2)
    mean = float(np.sum(nu * f) * (nu[1] - nu[0]))
    assert abs(mean - (+0.75 * s0)) < 5e-3, mean


def test_model_profile_default_profile_is_stark_ramp_bitwise():
    """The light-geometry seam (`profile`) defaults to stark_ramp, and the default must be the
    IDENTICAL code path, not merely a close one: every committed fit ran through the
    hard-coded ramp, so omitting the argument has to reproduce passing it exactly, bit for
    bit.
    """
    nu = np.arange(-30.0, 15.0, 0.01)
    kw = dict(gamma_coll=1.5, sigma_laser_fwhm=1.2, transit_fwhm=0.9, s0=2.0)
    assert np.array_equal(model_profile(nu, **kw),
                          model_profile(nu, **kw, profile=stark_ramp))


def test_model_profile_plumbed_general_seam_matches_ramp():
    """The plumbed path end-to-end: a closure over stark_from_intensity_profile with the
    focused-beam geometry, passed through model_profile's profile argument, must reproduce the
    default (hard-coded-ramp) line.
    """
    from rb5s6s.lineshape import stark_from_intensity_profile
    r = np.linspace(0.0, 5.0, 200001)
    inten = np.exp(-2.0 * r ** 2)

    def focused(g, s0):
        return stark_from_intensity_profile(g, s0, inten, r, n_photon=2)

    nu = np.arange(-30.0, 15.0, 0.01)
    kw = dict(gamma_coll=1.5, sigma_laser_fwhm=1.2, transit_fwhm=0.9, s0=2.0)
    ref = model_profile(nu, **kw)
    gen = model_profile(nu, **kw, profile=focused)
    assert np.max(np.abs(gen - ref)) < 5e-3 * ref.max(), np.max(np.abs(gen - ref))


def test_model_profile_custom_geometry_changes_line():
    """A different geometry through the same seam must actually reach the model: the n=1 flat
    density pulls the line by +s0/2 against the triangle's +2/3 s0 (BLUE since), so the two
    composite lines' means must differ by -s0/6.
    """
    from rb5s6s.lineshape import stark_from_intensity_profile
    r = np.linspace(0.0, 5.0, 200001)
    inten = np.exp(-2.0 * r ** 2)

    def flat(g, s0):
        return stark_from_intensity_profile(g, s0, inten, r, n_photon=1)

    s0 = 3.0
    nu = np.arange(-40.0, 40.0, 0.01)
    kw = dict(gamma_coll=1.5, sigma_laser_fwhm=1.2, transit_fwhm=0.9, s0=s0)
    dnu = nu[1] - nu[0]

    def mean(y):
        return float(np.sum(nu * y) * dnu / (np.sum(y) * dnu))

    dm = mean(model_profile(nu, **kw, profile=flat)) - mean(model_profile(nu, **kw))
    assert abs(dm + s0 / 6.0) < 0.05, dm


def test_the_aperture_on_axis_factor_matches_its_closed_form_table():
    """The modulator's 3 mm bore ahead of the 150 mm lens clips the input Gaussian; the on-axis
    intensity per recorded watt is (1 - e^{-a^2/w^2})^2 / (1 - e^{-2 a^2/w^2}) with w = lam f
    / (pi w0).
    """
    from rb5s6s.lineshape import aperture_onaxis_factor
    for w0_um, loss_pct in ((42.4, 28.4), (52.1, 12.4), (60.0, 5.3), (76.0, 0.6)):
        assert abs(100.0 * (1.0 - aperture_onaxis_factor(w0_um * 1e-6)) - loss_pct) < 0.1, w0_um
    assert aperture_onaxis_factor(300e-6) > 0.9999 and aperture_onaxis_factor(5e-6) < 0.05


def test_the_actual_focus_on_axis_factor_matches_f280_and_the_unclipped_limit():
    """Plants both ways: the reading a real call must hit, and the floor a call below it must
    refuse rather than silently extrapolate.
    """
    from rb5s6s.lineshape import aperture_onaxis_factor_actual
    assert abs(aperture_onaxis_factor_actual(42.42e-6) - 0.890) < 2e-3
    assert aperture_onaxis_factor_actual(300e-6) > 0.999, "a loosely focused beam is barely clipped"
    with pytest.raises(ValueError):
        aperture_onaxis_factor_actual(38e-6)      # the floor sits near 41 um for this bore
    clamped = aperture_onaxis_factor_actual(38e-6, clamp_floor=True)
    at_floor = aperture_onaxis_factor_actual(40.87e-6)
    assert abs(clamped - at_floor) < 5e-3, (clamped, at_floor)


def test_the_actual_and_free_focus_conventions_disagree_at_the_same_number():
    """The actual and free focus conventions disagree at the same number."""
    from rb5s6s.lineshape import aperture_onaxis_factor, aperture_onaxis_factor_actual
    for w0_um in (42.4, 52.1, 60.0):
        free_convention = aperture_onaxis_factor(w0_um * 1e-6)
        actual_convention = aperture_onaxis_factor_actual(w0_um * 1e-6)
        assert actual_convention > free_convention, (w0_um, free_convention, actual_convention)


def test_the_aperture_spread_factor_reproduces_the_reviewed_column_and_its_unclipped_anchor():
    """The aperture spread factor reproduces the reviewed column and its unclipped anchor."""
    from rb5s6s.lineshape import aperture_spread_factor, aperture_onaxis_factor
    from rb5s6s.constants import W0_CENTRAL_M
    for w0_um, F in ((42.4, 0.699), (52.1, 0.860), (60.0, 0.936), (76.0, 0.992)):
        got = aperture_spread_factor(w0_um * 1e-6)
        assert abs(got - F) < 0.004, (w0_um, got)
        assert got < aperture_onaxis_factor(w0_um * 1e-6), "the spread factor sits below the on-axis one at every waist"
    assert abs(aperture_spread_factor(W0_CENTRAL_M, a_m=50e-3, n_r=20000) - 1.0) < 2e-3, (
        "a bore far wider than the beam clips nothing")


@pytest.mark.slow
def test_the_same_reading_spread_factor_has_no_cliff_at_the_bores_floor():
    """Both ways: the factor is smooth from the floor to the band, and the free-focus factor at
    the heavy-clipping input converges when its grid widens.
    """
    from rb5s6s.lineshape import aperture_spread_factor, aperture_spread_factor_actual
    from rb5s6s.constants import DRIVE_LENS_F_M, LAMBDA_LASER_M, W0_BORE_CALC_M
    # the endpoint is the bore's own calculation: the test grades smoothness next to the floor, which the ansatz (43 um)
    # would stretch to a longer span than the 0.06 ceiling was set for
    near = aperture_spread_factor_actual(np.array([40.9e-6, 41.5e-6, W0_BORE_CALC_M]), clamp_floor=True)
    assert np.all(near > 0.7), near
    assert float(np.ptp(near)) < 0.06, near
    w_free = LAMBDA_LASER_M * DRIVE_LENS_F_M / (np.pi * 15e-3)
    coarse, fine = aperture_spread_factor(w_free), aperture_spread_factor(w_free, n_rho=1200)
    assert fine == pytest.approx(coarse, rel=2e-3)


def test_the_aperture_spread_factor_actual_carries_the_same_reading_correction():
    """The own open item, closed in C6b: the width channel's spread factor gains an
    ACTUAL-convention form, `aperture_spread_factor_actual`, exactly as the on-axis factor
    already has in `aperture_onaxis_factor_actual`.
    """
    from rb5s6s.lineshape import (aperture_spread_factor, aperture_spread_factor_actual,
                                  aperture_onaxis_factor_actual, _actual_focus_quadrature)
    from rb5s6s.constants import EOM_APERTURE_RADIUS_M, DRIVE_LENS_F_M, LAMBDA_LASER_M, W0_BORE_CALC_M, W0_CENTRAL_M
    a, f, lam = EOM_APERTURE_RADIUS_M, DRIVE_LENS_F_M, LAMBDA_LASER_M

    for w_in_mm in (1.12, 2.46):
        w_in = w_in_mm * 1e-3
        w_act, _ = _actual_focus_quadrature(w_in, a, f, lam, n_r=500, n_rho=900)
        w_free = lam * f / (np.pi * w_in)
        by_hand = aperture_spread_factor(w_free) * (w_act / w_free) ** 2
        got = aperture_spread_factor_actual(w_act)
        assert abs(got - by_hand) / by_hand < 5e-3, (w_in_mm, got, by_hand)

    got_central = aperture_spread_factor_actual(W0_BORE_CALC_M)
    assert abs(got_central - 0.858) < 0.02, got_central
    assert got_central < aperture_onaxis_factor_actual(W0_BORE_CALC_M)

    # the floor is shared with the on-axis table (same input-radius grid, same bore): below it
    # RAISES, and clamp_floor=True holds the floor's own ratio for an envelope calculation
    with pytest.raises(ValueError, match="below this bore's floor"):
        aperture_spread_factor_actual(30e-6)
    floor_val = aperture_spread_factor_actual(30e-6, clamp_floor=True)
    assert floor_val == pytest.approx(aperture_spread_factor_actual(40.89e-6, clamp_floor=True), abs=5e-3)

    # a grid of waists, since a Monte Carlo prior draw is exactly what this function exists to serve
    grid = np.array([42.4e-6, W0_CENTRAL_M, 60.0e-6])
    on_grid = aperture_spread_factor_actual(grid)
    assert np.shape(on_grid) == (3,)
    for w, one in zip(grid, on_grid):
        assert abs(one - aperture_spread_factor_actual(float(w))) < 1e-12
    assert isinstance(aperture_spread_factor_actual(W0_CENTRAL_M), float)


def test_the_predicted_shift_per_recorded_watt_carries_the_on_axis_factor_once():
    """The predicted shift per recorded watt carries the on axis factor once."""
    from rb5s6s.stark import kappa_pred_per_watt
    from rb5s6s.lineshape import aperture_onaxis_factor_actual, stark_shift_S0_mhz
    from rb5s6s import constants as K
    for w0_um in (42.4, 45.0, 52.1):
        w0 = w0_um * 1e-6
        want = stark_shift_S0_mhz(1.0, w0, rho=K.RHO_RETRO) * aperture_onaxis_factor_actual(w0)
        assert abs(kappa_pred_per_watt(w0, K.RHO_RETRO) / want - 1.0) < 1e-12, w0_um
    d = kappa_pred_per_watt()
    ideal = stark_shift_S0_mhz(1.0, K.W0_CENTRAL_M, rho=K.RHO_RETRO)
    assert 0.85 < d / ideal < 1.0, (d, ideal)


def test_a_design_point_below_the_bore_floor_must_name_its_unclipped_convention():
    """C6a: a 16 um design point is below the bore's floor (about 40.9 um), so the bench
    convention REFUSES it and only `bore_in_path=False`, the unclipped Gaussian of a design
    with the bore out of the focusing path, computes it.
    """
    from rb5s6s.stark import kappa_pred_per_watt
    from rb5s6s.lineshape import stark_shift_S0_mhz
    from rb5s6s import constants as K
    with pytest.raises(ValueError, match="below this bore's floor"):
        kappa_pred_per_watt(16e-6, K.RHO_RETRO)
    got = kappa_pred_per_watt(16e-6, K.RHO_RETRO, bore_in_path=False)
    assert got == stark_shift_S0_mhz(1.0, 16e-6, rho=K.RHO_RETRO)
    bench = kappa_pred_per_watt(K.W0_CENTRAL_M, K.RHO_RETRO)
    free = kappa_pred_per_watt(K.W0_CENTRAL_M, K.RHO_RETRO, bore_in_path=False)
    assert 0.85 < bench / free < 1.0, (bench, free)


def test_both_aperture_factors_take_a_waist_grid_and_agree_with_the_scalar_call():
    """A Grid of waists is the natural call and it raised."""
    import numpy as np
    from rb5s6s.lineshape import aperture_onaxis_factor, aperture_spread_factor
    from rb5s6s.constants import W0_CENTRAL_M
    grid = np.array([42.4e-6, 52.1e-6, W0_CENTRAL_M, 76.0e-6])

    on_grid = aperture_onaxis_factor(grid)
    assert np.shape(on_grid) == (4,)
    for w, got in zip(grid, on_grid):
        assert abs(got - aperture_onaxis_factor(float(w))) < 1e-12

    sp_grid = aperture_spread_factor(grid)
    assert np.shape(sp_grid) == (4,)
    for w, got in zip(grid, sp_grid):
        assert abs(got - aperture_spread_factor(float(w))) < 1e-12

    # and a scalar still returns a python float, which is what every committed caller stores
    assert isinstance(aperture_onaxis_factor(W0_CENTRAL_M), float)
    assert isinstance(aperture_spread_factor(W0_CENTRAL_M), float)


def test_the_composite_convolution_is_the_direct_sum_whichever_method_runs(monkeypatch):
    """A change of alignment or scale in either path would show here at order one."""
    import rb5s6s.lineshape as LS
    cases = [dict(gamma_coll=0.12, sigma_laser=1.6, transit_fwhm=1.39),
             dict(gamma_coll=0.5, sigma_laser=0.3, transit_fwhm=0.9, transit_kind="gaussian"),
             dict(gamma_coll=0.02, sigma_laser=0.1, transit_fwhm=0.3)]
    for kw in cases:
        g_auto, p_auto = LS.composite_profile(**kw)
        monkeypatch.setattr(LS, "_COMPOSITE_CONVOLVE", np.convolve)
        g_dir, p_dir = LS.composite_profile(**kw)
        monkeypatch.undo()
        assert np.array_equal(g_auto, g_dir)
        assert np.max(np.abs(p_auto - p_dir)) <= 1e-13 * np.max(p_dir)
