"""Tests of `rb5s6s.moments`: windowed moments about a self-determined center, with the
convergence reported and the pedestal removed.
"""
import numpy as np
import pytest

from rb5s6s._compat import trapezoid
from rb5s6s.moments import linear_baseline, windowed_moments, wing_baseline
from rb5s6s.lineshape import RAMP_SIDE, lorentzian, ramp_mean_over_s0, ramp_mu3

GRID = np.linspace(-60.0, 60.0, 6001)


def _ramp_line(s0: float, sigma: float, amplitude: float = 1.0, pedestal: float = 0.0) -> np.ndarray:
    """A line made of the AC-Stark ramp broadened by a Gaussian of width sigma, on GRID."""
    s = RAMP_SIDE * np.linspace(0.0, s0, 2001)
    f = 2.0 * np.abs(s) / s0 ** 2
    line = np.zeros_like(GRID)
    for si, fi in zip(s, f):
        line += fi * np.exp(-0.5 * ((GRID - si) / sigma) ** 2)
    line *= (s[1] - s[0]) / (sigma * np.sqrt(2 * np.pi))
    return amplitude * line + pedestal


def test_a_symmetric_line_has_no_third_moment():
    """A centering or normalization error would give a nonzero skew for a Gaussian."""
    y = np.exp(-0.5 * (GRID / 2.0) ** 2)
    mu, info = windowed_moments(GRID, y, 8.0, (3,))
    assert info["converged"] == 1.0
    assert abs(mu[3]) < 1e-6


def test_the_ramp_third_moment_is_s0_cubed_over_135():
    """Where the window truncates nothing, the estimator equals the analytic value s0^3/135."""
    s0 = 0.5
    y = _ramp_line(s0, 1.0)
    mu, info = windowed_moments(GRID, y, 12.0, (3,), baseline=None)
    assert info["converged"] == 1.0
    assert mu[3] == pytest.approx(ramp_mu3(s0), rel=0.02)
    assert info["center"] == pytest.approx(ramp_mean_over_s0() * s0, abs=0.01)


def test_the_pedestal_does_not_move_the_converged_estimate_and_moved_the_old_one():
    """A dim line (a twentieth of the bright one) on a pedestal a third of its height: the
    converged, baseline-subtracted estimator agrees with the pedestal-free line, whereas a
    form with twenty passes, no baseline and clipping does not.
    """
    s0 = 0.5
    clean = _ramp_line(s0, 1.0, amplitude=0.05)
    dim = _ramp_line(s0, 1.0, amplitude=0.05, pedestal=0.01)
    mu_clean, _ = windowed_moments(GRID, clean, 24.0, (3,), baseline=None)
    mu_dim, info = windowed_moments(GRID, dim, 24.0, (3,))
    assert info["converged"] == 1.0
    assert mu_dim[3] == pytest.approx(mu_clean[3], rel=0.02)
    # the comparison case: twenty centering passes, no baseline subtraction, clipping
    c = 0.0
    for _ in range(20):
        g = np.linspace(c - 24.0, c + 24.0, 4001)
        yy = np.clip(np.interp(g, GRID, dim), 0, None)
        yy = yy / trapezoid(yy, g)
        c = trapezoid(g * yy, g)
    g = np.linspace(c - 24.0, c + 24.0, 4001)
    yy = np.clip(np.interp(g, GRID, dim), 0, None); yy = yy / trapezoid(yy, g)
    m1 = trapezoid(g * yy, g)
    mu_old = float(trapezoid((g - m1) ** 3 * yy, g))
    assert abs(mu_old - mu_clean[3]) > 5 * abs(mu_clean[3]), "the form without baseline must fail here, otherwise the test is not meaningful"


def test_an_unreached_tolerance_is_reported_not_hidden():
    """The convergence flag is 0 when the pass limit is reached."""
    dim = _ramp_line(0.5, 1.0, amplitude=0.05, pedestal=0.01)
    _, info = windowed_moments(GRID, dim, 24.0, (3,), baseline=None, max_passes=3)
    assert info["converged"] == 0.0 and info["passes"] == 3.0
    _, info = windowed_moments(GRID, dim, 24.0, (3,), baseline=None)
    assert info["converged"] == 1.0 and info["passes"] < 400


def test_the_wing_baseline_ignores_the_line_and_a_tooth():
    """The pedestal estimate depends only on the wings, not on the line or a comb tooth."""
    y = 0.02 + np.exp(-0.5 * (GRID / 2.0) ** 2) + 0.3 * np.exp(-0.5 * ((GRID - 40.0) / 2.0) ** 2)
    assert wing_baseline(GRID, y) == pytest.approx(0.02, abs=1e-6)


def test_a_window_with_no_positive_mass_returns_nan():
    """A window without positive mass returns NaN instead of dividing by a non-positive integral."""
    y = -np.ones_like(GRID)
    v, info = windowed_moments(GRID, y, 5.0, (3,), baseline=None)
    assert np.isnan(v[3]) and info["converged"] == 0.0


def test_several_orders_from_one_centering_agree_with_the_single_order_call():
    """The multi-order path agrees with the single-order path, and the fifth and seventh moments
    of a Gaussian vanish on a wide window.
    """
    y = _ramp_line(0.5, 1.0, pedestal=0.01)
    many, info = windowed_moments(GRID, y, 12.0, (3, 5, 7))
    one3, info3 = windowed_moments(GRID, y, 12.0, (3,))
    assert many[3] == one3[3] and info["center"] == info3["center"] and info["converged"] == 1.0
    g = np.exp(-0.5 * (GRID / 2.0) ** 2)
    mg, _ = windowed_moments(GRID, g, 16.0, (3, 5, 7))
    assert abs(mg[3]) < 1e-6 and abs(mg[5]) < 1e-4 and abs(mg[7]) < 1e-2


def test_a_fractional_order_raises_and_an_integer_order_still_passes():
    """A fractional order raises an error; rounding it to the nearest integer would return a
    different statistic under the requested key (order 4.5 would become mu_4).
    """
    y = _ramp_line(0.5, 1.0, pedestal=0.01)
    values, info = windowed_moments(GRID, y, 12.0, (3, 5))
    assert info["converged"] == 1.0 and 3 in values and 5 in values
    with pytest.raises(ValueError, match="not an integer"):
        windowed_moments(GRID, y, 12.0, (1.5,))
    with pytest.raises(ValueError, match="not an integer"):
        windowed_moments(GRID, y, 12.0, (3, 4.5))
    # a float with a whole-number value is not fractional and does not raise
    values2, _ = windowed_moments(GRID, y, 12.0, (3.0, 5.0))
    assert values2[3] == values[3] and values2[5] == values[5]


def test_a_tilted_pedestal_is_a_fake_third_moment_that_the_linear_baseline_removes():
    """A symmetric line on a tilted pedestal has zero skew once the tilt is removed through two
    clear strips. With the level-only wing baseline the skew is not zero, which shows that
    the tilt matters.
    """
    line = np.exp(-0.5 * (GRID / 2.7) ** 2)
    tilt = 0.01 + 0.0005 * GRID / 12.0              # a tenth of a percent of the peak across a 12 MHz window
    y = line + tilt
    mu_wings, _ = windowed_moments(GRID, y, 6.0, (3,))
    mu_lin, info = windowed_moments(GRID, y, 6.0, (3,), baseline=("linear", (-28.0, -12.0), (12.0, 28.0)))
    assert info["converged"] == 1.0
    assert abs(mu_lin[3]) < 1e-4, mu_lin[3]
    assert abs(mu_wings[3]) > 20 * abs(mu_lin[3]), (mu_wings[3], mu_lin[3])
    b = linear_baseline(GRID, y, (-28.0, -12.0), (12.0, 28.0))
    assert np.allclose(b, tilt, atol=1e-6)


def test_a_window_wider_than_the_trace_is_refused_not_clamped():
    """A window wider than the trace returns NaN; the estimator does not extend the trace."""
    import numpy as np
    from rb5s6s.moments import windowed_moments
    from rb5s6s.lineshape import model_profile
    from rb5s6s import constants as K

    nu = np.linspace(-60.0, 60.0, 32001)
    y = model_profile(nu, gamma_coll=2.0, sigma_laser_fwhm=2.0,
                      transit_fwhm=0.93, s0=5.0,
                      gamma_nat_mhz=K.GAMMA_NAT_HZ / 1e6)
    for half in (62.0, 80.0, 120.0):
        mu, info = windowed_moments(nu, y, half_width=half)
        assert np.isnan(mu[3]), f"half_width {half} past the grid returned a number"
        assert info["in_span"] == 0.0
        assert info["converged"] == 0.0


def test_windows_inside_the_trace_are_untouched_by_that_guard():
    """Windows inside the trace are accepted (the positive case of the check above)."""
    import numpy as np
    from rb5s6s.moments import windowed_moments
    from rb5s6s.lineshape import model_profile
    from rb5s6s import constants as K

    nu = np.linspace(-40.0, 40.0, 32001)
    y = model_profile(nu, gamma_coll=2.0, sigma_laser_fwhm=2.0,
                      transit_fwhm=0.93, s0=2.0,
                      gamma_nat_mhz=K.GAMMA_NAT_HZ / 1e6)
    for half in (3.25, 4.0, 6.0, 8.0, 12.0, 16.0):
        mu, info = windowed_moments(nu, y, half_width=half)
        assert np.isfinite(mu[3]), f"half_width {half} inside the grid was refused"
        assert info["in_span"] == 1.0


def test_mu4_is_positive_everywhere_while_the_excess_fourth_moment_of_a_lorentzian_changes_sign():
    """For a Lorentzian, mu4 is positive at every window, while the excess fourth
    moment mu4 - 3 mu2^2 changes sign.
    """
    y = lorentzian(GRID, 2.0)
    windows = (1.0, 2.0, 3.0, 5.0, 8.0, 13.0, 21.0)
    excess, mu4s = [], []
    for w in windows:
        mu, _ = windowed_moments(GRID, y, w, (2, 4), baseline=None, center0=0.0)
        excess.append(mu[4] - 3.0 * mu[2] ** 2)
        mu4s.append(mu[4])
    assert any(v < 0.0 for v in excess) and any(v > 0.0 for v in excess), excess
    assert all(v > 0.0 for v in mu4s), mu4s
