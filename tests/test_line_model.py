"""The line that the chapters use: its numbers on the circle of detunings, its derivatives, and the three analyses."""

import numpy as np
import pytest
from scipy.special import voigt_profile

from rb5s6s.experiment import component, coupling, light_shift
from rb5s6s.model import COMPLETE, Copies, Line, Setting, Sized, curves
from rb5s6s.reference import three_ways
from rb5s6s.spectrum import NU, area, at, jitter, nodes, refine, slope, transform

HALF, CENTER = 1.75, 0.8  # MHz


def lorentzian(nu):
    return HALF / np.pi / ((nu - CENTER) ** 2 + HALF**2)


def test_128_numbers_hold_a_line_with_its_wings():
    values, nu = lorentzian(NU), np.linspace(-300, 300, 999)
    assert at(values, nu) == pytest.approx(lorentzian(nu), abs=1e-13)
    assert slope(values) == pytest.approx(-2 * np.pi / HALF * (NU - CENTER) * lorentzian(NU) ** 2, abs=1e-13)
    assert area(values) == pytest.approx(1.0, abs=1e-13)
    assert refine(lorentzian(nodes(64))) == pytest.approx(values, abs=1e-11)


def test_transform_and_jitter_of_a_known_line():
    values, t = lorentzian(NU), np.array([0.01, 0.1, 1.0])
    assert transform(values, t) == pytest.approx(np.exp(2 * np.pi * (1j * CENTER - HALF) * t), abs=1e-13)
    for sigma in (0.1, 0.37, 1.5):
        assert jitter(values, sigma) == pytest.approx(voigt_profile(NU - CENTER, sigma, HALF), abs=1e-9)


def test_the_derivatives_are_those_of_the_line():
    line, nu = Line(COMPLETE), np.linspace(-30, 30, 121)
    point = {"alpha": 1.2, "gain": 0.95, "waist": 1.05, "length": 1.1, "lorentz": 0.2, "sigma2": 0.14}
    point |= {"back": 0.0, "speed": 1.02}
    found = line.evaluate(nu, ["line", *point], **point)
    for name in point:
        up, down = (line.evaluate(nu, ["line"], **(point | {name: point[name] + h}))["line"] for h in (1e-3, -1e-3))
        assert (up - down) / 2e-3 == pytest.approx(found[name], abs=1e-4 * np.abs(found[name]).max()), name


@pytest.mark.parametrize("alpha", (1.1, -1.1))
def test_the_derivatives_are_those_of_the_copies(alpha):
    """Also at a small focus, where every replica shifts its neighbors by up to 60 kHz, and in a hot vapor.

    Until version 7.2.1 the derivative by this shift had the wrong sign for a light shift to lower frequency."""
    line, nu = Copies(COMPLETE.with_(waist=25e-6, temperature=125.0), 40.0), np.linspace(-90, 90, 361)
    point = {"alpha": alpha, "gain": 0.8, "waist": 1.05, "length": 1.1, "lorentz": 0.2, "sigma2": 0.14}
    point |= {"share:1": 1.02, "index": 1.43, "trapped": 0.1}
    found = line.evaluate(nu, ["line", *point], **point)
    for name in point:
        up, down = (line.evaluate(nu, ["line"], **(point | {name: point[name] + h}))["line"] for h in (1e-3, -1e-3))
        limit = 3e-4 if name == "sigma2" else 1e-6
        assert (up - down) / 2e-3 == pytest.approx(found[name], abs=limit * np.abs(found[name]).max()), name


def test_the_size_of_the_strong_drive_goes_from_a_weak_to_the_calculated_line():
    calculated, weak = Line(COMPLETE), Line(COMPLETE.with_(strong=False))
    line, nu = Sized(calculated, weak), np.linspace(-30, 30, 121)
    point = {"alpha": 1.2, "gain": 0.95, "lorentz": 0.2, "sigma2": 0.14}
    for size, same in ((1.0, calculated), (0.0, weak)):
        expected = same.evaluate(nu, ["line", "gain"], **point)
        found = line.evaluate(nu, ["line", "gain"], size=size, **point)
        assert found["line"] == pytest.approx(expected["line"], abs=1e-15)
        assert found["gain"] == pytest.approx(expected["gain"], abs=1e-15)
    point |= {"size": 0.7}
    found = line.evaluate(nu, ["line", *point], **point)
    for name in point:
        up, down = (line.evaluate(nu, ["line"], **(point | {name: point[name] + h}))["line"] for h in (1e-3, -1e-3))
        assert (up - down) / 2e-3 == pytest.approx(found[name], abs=1e-4 * np.abs(found[name]).max()), name


def test_the_signal_of_a_weak_drive_grows_with_the_square_of_the_power():
    low, high = (curves(Setting(power=p, strong=False), alpha=0.0)["line"] for p in (0.01, 0.1))
    assert high == pytest.approx(100 * low, rel=1e-9)
    ratio = curves(Setting(power=1e-3))["line"] / curves(Setting(power=1e-3, strong=False))["line"]
    assert ratio == pytest.approx(1.0, abs=1e-4)


def test_light_shift_over_coupling_does_not_depend_on_the_beam():
    ratios = [light_shift(p, w) / coupling(p, w) for p, w in ((0.025, 43e-6), (0.5, 25e-6))]
    assert ratios == pytest.approx([0.80, 0.80], abs=2e-3)


def test_the_four_components_lose_between_a_fifth_and_two_fifths_of_their_atoms():
    lost = [1 - component(*key).back for key in ((87, 2), (85, 3), (85, 2), (87, 1))]
    assert lost == pytest.approx([0.223, 0.248, 0.348, 0.372], abs=1e-3)


def test_an_analysis_with_the_right_model_returns_the_polarizability():
    found = three_ways(Setting())
    for name in ("usual", "shape", "joint"):
        wrong, error = found[name]
        assert abs(wrong) < 1e-4
        assert 0.01 < error < 0.04
