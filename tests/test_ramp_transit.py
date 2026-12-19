"""The moments of the ramp are unchanged by atomic motion across the beam."""

import numpy as np
import pytest

from rb5s6s.ramp_transit import (
    moving_atom_moments,
    TRIANGLE_MEAN_OVER_S0,
    TRIANGLE_EXCESS_VAR_OVER_MEAN_SQ,
)
from rb5s6s.lineshape import ramp_moment_contributions


def test_transit_scale_is_the_expected_fraction_of_the_beam():
    """Unit check: with w = v = 1 the pure-transit FWHM is ~0.53, so the s0 values below
    straddle it.
    """
    m = moving_atom_moments(0.2, n_b=201, n_t=20001)
    assert 0.4 < m["transit_fwhm"] < 0.7


@pytest.mark.parametrize("s0", [0.05, 0.5, 2.0])
def test_moving_atoms_reproduce_the_static_ramp_moments(s0):
    """A moving atom gives the mean and excess variance of the static ramp."""
    m = moving_atom_moments(s0, n_b=301, n_t=40001)
    assert m["mean_over_s0"] == pytest.approx(TRIANGLE_MEAN_OVER_S0, rel=0.01)
    assert m["excess_var_over_mean_sq"] == pytest.approx(
        TRIANGLE_EXCESS_VAR_OVER_MEAN_SQ, rel=0.02)


@pytest.mark.slow
def test_invariance_holds_across_the_whole_adiabaticity_range():
    """The moments stay constant as s0 varies by a factor of about 40."""
    means, variances = [], []
    for s0 in (0.05, 0.2, 0.5, 1.0, 2.0):
        m = moving_atom_moments(s0, n_b=401, n_t=60001)
        means.append(m["mean_over_s0"])
        variances.append(m["excess_var_over_mean_sq"])
    assert np.ptp(means) < 0.005, f"mean drifts with adiabaticity: {means}"
    assert np.ptp(variances) < 0.005, f"variance drifts: {variances}"
    assert np.mean(means) == pytest.approx(TRIANGLE_MEAN_OVER_S0, rel=0.01)


def test_agrees_with_the_ramp_moment_predictions_of_the_package():
    """Compare with the functions the fit calls, and not with the hard-coded triangle
    constants.
    """
    s0_mhz = 0.5
    pred = ramp_moment_contributions(s0_mhz, z_ratio=1e-6)
    assert pred["pull"] / s0_mhz == pytest.approx(TRIANGLE_MEAN_OVER_S0, rel=1e-3)
    assert pred["excess_var"] / pred["pull"] ** 2 == pytest.approx(
        TRIANGLE_EXCESS_VAR_OVER_MEAN_SQ, rel=1e-3)


def test_excess_variance_is_quadratic_in_the_shift():
    """The excess variance, after subtracting the transit, scales as the square of s0."""
    lo = moving_atom_moments(0.25, n_b=201, n_t=20001, nu_window=6.0)
    hi = moving_atom_moments(1.00, n_b=201, n_t=20001, nu_window=6.0)
    assert hi["excess_var"] / lo["excess_var"] == pytest.approx(16.0, rel=0.05)


def test_standing_wave_fringes_do_not_move_the_pull():
    """The retro-reflected geometry is a standing wave; its fringes leave the mean pull
    unchanged, for swept and for frozen fringe phases.
    """
    swept = moving_atom_moments(0.5, n_b=121, n_t=60001, t_max=6.0,
                                fringe_per_transit=113.0)
    frozen = moving_atom_moments(0.5, n_b=121, n_t=30001,
                                 frozen_fringe_phases=16)
    for m in (swept, frozen):
        assert m["mean_over_s0"] == pytest.approx(TRIANGLE_MEAN_OVER_S0, rel=0.01)


def test_fringe_on_the_coupling_would_be_detected():
    """A fringe on the coupling would move the mean by more than 0.2, which this test detects."""
    m = moving_atom_moments(0.5, n_b=121, n_t=30001, frozen_fringe_phases=16)
    wrong = TRIANGLE_MEAN_OVER_S0 * 5.0 / 3.0
    assert abs(m["mean_over_s0"] - wrong) > 0.2


def test_maxwell_boltzmann_speed_mixture_inherits_the_moments():
    """Atoms have a thermal spread of transverse speeds, and the moments are unchanged."""
    rng = np.random.default_rng(11)
    v = np.hypot(rng.normal(0, 1, 4000), rng.normal(0, 1, 4000))
    sel = rng.choice(v, size=10, p=v / v.sum())      # crossing-flux weighted
    m = moving_atom_moments(0.5, n_b=101, n_t=30001, speeds=sel)
    assert m["mean_over_s0"] == pytest.approx(TRIANGLE_MEAN_OVER_S0, rel=0.015)
    assert m["excess_var_over_mean_sq"] == pytest.approx(
        TRIANGLE_EXCESS_VAR_OVER_MEAN_SQ, rel=0.03)
