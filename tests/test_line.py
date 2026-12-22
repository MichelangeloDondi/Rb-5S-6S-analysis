import math

import numpy as np
import pytest

from rb5s6s.constants import GAMMA_NAT, transit_fwhm
from rb5s6s.line import (
    GRID,
    STEP,
    Line,
    atomic_line,
    broaden,
    fwhm,
    gaussian,
    lorentzian,
    sampled_line,
    shift_distribution,
)


def test_thin_slice_of_a_gaussian_beam_gives_the_published_transit_width(gaussian):
    """Biraben et al. (1979): a two-sided exponential of FWHM ln2 v / (pi w0)."""
    line = atomic_line(gaussian, 130.0, 85, half_length=0.0)
    assert fwhm(line) == pytest.approx(transit_fwhm(43e-6, 130.0, 85), rel=0.01)
    wing = np.interp([2.0, 4.0], GRID, line)
    v = math.log(2.0) / transit_fwhm(43e-6, 130.0, 85) * 2.0
    assert math.log(wing[0] / wing[1]) == pytest.approx(2.0 * v, rel=0.02)


def test_quadrature_agrees_with_atoms_drawn_at_random(lines):
    """The two calculations share only the beam. A light shift is included."""
    width = []
    for atoms in (
        atomic_line(lines.beam, 130.0, 85, light_shift=0.8),
        sampled_line(lines.beam, 130.0, 85, np.random.default_rng(3), n_atoms=12000, light_shift=0.8),
    ):
        width.append(fwhm(Line(atoms).profile(0.2, 0.4)))
    assert width[0] == pytest.approx(width[1], abs=0.025)


def test_mean_shift_of_a_thin_slice_is_two_thirds_of_the_largest_shift(gaussian):
    line = atomic_line(gaussian, 130.0, 85, light_shift=1.5, half_length=0.0)
    assert np.sum(GRID * line) * STEP == pytest.approx(1.0, abs=0.01)


def test_central_moments_of_a_thin_slice(gaussian):
    """In a Gaussian beam: variance s^2 + S0^2 / 18 and third central moment (2/9) S0 s^2 - S0^3 / 135, with the
    variance s^2 of the transit broadening. The first term of the third moment exists only because the light shift and
    the excitation follow the same path."""

    def moments(shift):
        p = atomic_line(gaussian, 130.0, 85, shift, half_length=0.0, n_x=1024) * STEP
        mean = GRID @ p
        return (GRID - mean) ** 2 @ p, (GRID - mean) ** 3 @ p

    transit = moments(0.0)[0]
    for shift in (1.0, 2.5):
        variance, third = moments(shift)
        assert variance == pytest.approx(transit + shift**2 / 18.0, rel=0.005)
        assert third == pytest.approx(2.0 / 9.0 * shift * transit - shift**3 / 135.0, rel=0.01)


def test_shift_distribution_of_a_thin_slice_is_a_ramp(gaussian):
    x = np.linspace(0.0, 1.0, 11)
    middle = 0.5 * (x[1:] + x[:-1])
    assert shift_distribution(gaussian, x, half_length=0.0) == pytest.approx(2.0 * middle, rel=0.02)


def test_light_shift_makes_the_line_asymmetric_on_the_side_of_the_shift(lines):
    line = lines(130, 85, light_shift=2.0).profile()
    peak = GRID[np.argmax(line)]
    assert 0.0 < peak < 2.0
    assert lines(130, 85).profile()[::-1] == pytest.approx(lines(130, 85).profile(), abs=1e-9)


def test_common_broadening_adds_widths_as_expected():
    narrow = lorentzian(GRID, 1.0)
    assert fwhm(broaden(narrow, lorentzian(GRID, 2.0))) == pytest.approx(3.0, rel=0.01)  # Lorentzian widths add
    assert fwhm(broaden(gaussian(GRID, 3.0), gaussian(GRID, 4.0))) == pytest.approx(
        5.0, rel=1e-4
    )  # Gaussian ones in quadrature


def test_heavier_atoms_and_colder_vapor_give_a_narrower_line(lines):
    assert fwhm(lines(130, 87).atoms) < fwhm(lines(130, 85).atoms)
    assert fwhm(lines(70, 85).atoms) < fwhm(lines(130, 85).atoms)
    assert fwhm(lines(130, 85).profile()) > GAMMA_NAT


def test_derivatives_match_finite_differences(lines):
    line = lines(130, 85)
    for laser2 in (0.005, 0.5):  # below and above the limit of the expansion
        _, d_width, d_laser2, d_nu = line.derivatives(0.2, laser2)
        h = 1e-3
        numeric = (line.derivatives(0.2 + h, laser2)[0] - line.derivatives(0.2 - h, laser2)[0]) / (2 * h)
        assert np.abs(numeric - d_width).max() < 1e-3 * np.abs(d_width).max()
        numeric = (line.derivatives(0.2, laser2 + h)[0] - line.derivatives(0.2, laser2 - h)[0]) / (2 * h)
        assert np.abs(numeric - d_laser2).max() < 1e-2 * np.abs(d_laser2).max()
        profile = line.derivatives(0.2, laser2)[0]
        assert np.abs(np.gradient(profile, STEP) - d_nu).max() == 0.0
