import math

import numpy as np
import pytest

from rb5s6s.beam import ClippedBeam, GaussianBeam
from rb5s6s.beams import oval_line
from rb5s6s.constants import LENS_F, WAVELENGTH


def power(beam, z=0.0, r_max=4.9e-4):
    """Power in the plane z for 1 W, out to r_max."""
    r = np.linspace(0.0, r_max, 4001)
    return np.trapezoid(beam.peak_per_watt * beam.intensity(r, np.full_like(r, z)) * 2.0 * np.pi * r, r)


def test_gaussian_beam_carries_its_power_and_spreads(gaussian):
    assert power(gaussian) == pytest.approx(1.0, abs=1e-5)
    assert power(gaussian, z=5e-3) == pytest.approx(1.0, abs=1e-5)
    assert gaussian.radius(gaussian.rayleigh) == pytest.approx(math.sqrt(2.0) * gaussian.waist)


def test_wide_bore_gives_the_gaussian_focus():
    """Without clipping the waist is wavelength * f / (pi * input radius)."""
    beam = ClippedBeam(input_radius=0.5e-3, bore=4e-3)
    assert beam.waist == pytest.approx(WAVELENGTH * LENS_F / (math.pi * 0.5e-3), rel=1e-4)


def test_clipped_beam_has_the_requested_waist_and_keeps_its_power():
    beam = ClippedBeam.with_waist(43e-6)
    assert beam.waist == pytest.approx(43e-6, rel=1e-6)
    assert 0.9 < power(beam) < 1.0  # the rings of the focus reach beyond the table


def test_clipped_beam_spreads_less_than_a_gaussian_beam_of_the_same_waist():
    """This difference changes the line, because the detector sees 3.4 mm of the beam on each side of the focus."""
    clipped, ideal = ClippedBeam.with_waist(43e-6), GaussianBeam(43e-6)
    for z in (-3e-3, 3e-3):
        assert clipped.radius(z) < 0.95 * ideal.radius(z)
        assert clipped.intensity(0.0, z) > 1.1 * ideal.intensity(0.0, z)


def test_waist_below_the_diffraction_limit_is_refused():
    with pytest.raises(ValueError, match="below the focus"):
        ClippedBeam.with_waist(35e-6)


def test_an_oval_focus_keeps_the_area_and_widens_the_line():
    """Without decay and in the weak-field limit the line of a round focus is exp(-|nu| / b), with the area of the
    focus."""
    nu = np.linspace(-80.0, 80.0, 64001)
    round_ = oval_line(lambda b: np.exp(-np.abs(nu) / b) / b**2, 1.0, 1.0)
    oval = oval_line(lambda b: np.exp(-np.abs(nu) / b) / b**2, 1.0, 1.5)
    assert oval.sum() == pytest.approx(round_.sum(), rel=1e-4)
    # the variance follows the mean of 1 / width^2 over the two axes
    grown = (oval @ nu**2) / (round_ @ nu**2)
    assert grown == pytest.approx(0.5 * (1.5 + 1 / 1.5), rel=1e-3)
