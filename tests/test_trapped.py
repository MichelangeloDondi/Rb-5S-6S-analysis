"""The light of the decay that stays in the vapor, and the infrared gain."""

import math

import numpy as np
import pytest

from rb5s6s.infrared import LIMIT, LINES, amplification, gain_exponent, stimulated
from rb5s6s.model import COMPLETE, Setting, curves
from rb5s6s.trapped import absorption_length, trapped_light


def lost(setting):
    """Share of the height that the line loses by the trapped light."""
    return 1.0 - np.divide(*(curves(setting.with_(trapped=v))["line"].max() for v in (True, False)))


def test_path_of_a_photon():
    assert 1e6 * absorption_length(130.0) == pytest.approx(24.0, abs=1.0)
    assert absorption_length(70.0) > 40 * absorption_length(130.0)


def test_the_loss_grows_with_density_and_power():
    hot = lost(Setting())
    assert hot == pytest.approx(0.0127, abs=0.0005)  # 1.1% with the widths of chapter 5
    assert lost(Setting(temperature=110.0)) == pytest.approx(0.6 * hot, rel=0.15)
    weak = [lost(Setting(power=p)) for p in (0.02, 0.04)]
    assert weak[1] / weak[0] == pytest.approx(4.0, rel=0.05)


def test_the_net_loss_is_positive_near_the_beam():
    radii = np.linspace(0.0, 100e-6, 50)
    for component in ((85, 3), (85, 2), (87, 2), (87, 1)):
        near = trapped_light().profile(component, 110.0, 43e-6, radii)
        assert np.all(near > 0.0)
        assert near[0] == near.max()


def test_the_derivative_of_the_size():
    step = 1e-3
    rows = [curves(COMPLETE, trapped=v)["line"] for v in (-step, step)]
    found = curves(COMPLETE)["trapped"]
    np.testing.assert_allclose((rows[1] - rows[0]) / (2 * step), found, atol=1e-6 * np.abs(found).max())


def test_the_infrared_gain_stays_small_in_the_simulated_experiments():
    assert gain_exponent(Setting()) == pytest.approx(13.0, abs=0.5)
    small = COMPLETE.with_(waist=25e-6)
    assert gain_exponent(small) < LIMIT
    assert stimulated(small) < 0.002


def test_diffraction_lowers_the_gain_as_the_formula_says():
    """A Gaussian profile of constant gain g and width w guides a beam that grows with g - 2 sqrt(g / k) / w."""
    g, w, step = 6000.0, 40e-6, 5e-5
    grown = [math.log(amplification(step, np.full(n, g), np.full(n, w / 2))) for n in (200, 300)]
    k = 2.0 * math.pi / LINES[1.5]
    assert (grown[1] - grown[0]) / (100 * step) == pytest.approx(g - 2.0 * math.sqrt(g / k) / w, rel=0.01)
