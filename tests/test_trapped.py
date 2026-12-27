"""The light of the decay that stays in the vapor, the infrared gain, and what the detector sees."""

import math

import numpy as np
import pytest

from rb5s6s.infrared import LIMIT, LINES, amplification, gain_exponent, stimulated
from rb5s6s.model import COMPLETE, Setting, curves
from rb5s6s.trapped import RINGS, absorption_length, follow, pencil, trapped_light, waiting
from rb5s6s.window import seen, slices


def lost(setting):
    """Share of the height that the line loses by the light of the vapor."""
    return 1.0 - np.divide(*(curves(setting.with_(trapped=v))["line"].max() for v in (True, False)))


def test_path_of_a_photon():
    assert 1e6 * absorption_length(130.0) == pytest.approx(24.0, abs=1.0)
    assert absorption_length(70.0) > 40 * absorption_length(130.0)


def test_the_loss_grows_with_density_and_power():
    hot = lost(Setting())
    assert hot == pytest.approx(0.051, abs=0.002)  # 4.5% with the widths of chapter 5
    assert lost(Setting(temperature=110.0)) == pytest.approx(0.37 * hot, rel=0.1)
    weak = [lost(Setting(power=p)) for p in (0.02, 0.04)]
    assert weak[1] / weak[0] == pytest.approx(4.0, rel=0.05)


def test_the_net_loss_is_positive_near_the_beam():
    radii = np.linspace(0.0, 100e-6, 50)
    for component in ((85, 3), (85, 2), (87, 2), (87, 1)):
        gone, stored, gained = (
            trapped_light().profile(component, 110.0, 43e-6, radii, kind) for kind in ("lost", "stored", "gained")
        )
        assert np.all(gone - gained > 0.0)
        assert np.all(stored > gone)  # most atoms return, but they are away for the time in 5P
        assert stored[0] == stored.max()


def test_the_table_holds_the_counts_of_the_photons():
    """The sums of Gaussians describe counts of another seed at a temperature and a waist between the nodes."""
    counts, errors = follow(85, 3, 112.0, 40e-6, 20_000, seed=5)
    near = slice(8, 20)  # rings from 11 to 60 µm
    middle = np.sqrt(0.5 * (RINGS[1:] ** 2 + RINGS[:-1] ** 2))[near]
    for kind, count, error in zip(("lost", "stored", "gained"), counts[:, near], errors[:, near]):
        weight = 1.0 / error**2
        table = trapped_light().profile((85, 3), 112.0, 40e-6, middle, kind)
        assert (weight @ count) / (weight @ table) == pytest.approx(1.0, abs=0.05)


def test_the_infrared_light_of_a_long_pencil():
    """Far away the pencil is a thin line, for which the sum of 1 / (4 pi d^2) is 1 / (4 r)."""
    assert pencil(30.0, 0.3) == pytest.approx(1.0 / (4 * 30.0), rel=1e-3)
    assert pencil(0.0, 0.0) == pytest.approx(0.25 * math.sqrt(math.pi / 2) * math.sqrt(8), rel=1e-12)


def test_atoms_that_wait():
    """The atoms that wait at a place are the sum over all places before, weighted with the time since then."""
    s = np.linspace(-20.0, 0.4, 200_001)
    direct = np.trapezoid(np.exp(-2.0 * (s / 1.6) ** 2 - (0.4 - s) / 0.7), s)
    assert waiting(0.4, 1.6, 0.7) == pytest.approx(direct, rel=1e-7)


def test_the_detector_sees_less_than_the_middle_and_more_than_the_ends():
    z = np.linspace(0.0, 20e-3, 300)
    for temperature in (60.0, 95.0, 130.0):
        share = seen(z, 3.4e-3, temperature)
        assert np.all(np.diff(share) <= 1e-12)
        assert share[0] > 0.85
    # what is lost inside comes back from outside
    assert sum(w for _, w in slices(3.4e-3, 5.8e-3, 110.0)) == pytest.approx(1.0, abs=3e-3)


def test_the_derivative_of_the_size():
    step = 1e-3
    rows = [curves(COMPLETE, trapped=v)["line"] for v in (-step, step)]
    found = curves(COMPLETE)["trapped"]
    np.testing.assert_allclose((rows[1] - rows[0]) / (2 * step), found, atol=1e-6 * np.abs(found).max())


def test_the_infrared_gain_stays_small_in_the_simulated_experiments():
    assert gain_exponent(Setting()) == pytest.approx(13.0, abs=0.5)
    small = COMPLETE.with_(waist=25e-6)
    assert gain_exponent(small) < LIMIT
    assert stimulated(small) < 0.002  # by the light that runs along the beam


def test_diffraction_lowers_the_gain_as_the_formula_says():
    """A Gaussian profile of constant gain g and width w guides a beam that grows with g - 2 sqrt(g / k) / w."""
    g, w, step = 6000.0, 40e-6, 5e-5
    grown = [math.log(amplification(step, np.full(n, g), np.full(n, w / 2))) for n in (200, 300)]
    k = 2.0 * math.pi / LINES[1.5]
    assert (grown[1] - grown[0]) / (100 * step) == pytest.approx(g - 2.0 * math.sqrt(g / k) / w, rel=0.01)
