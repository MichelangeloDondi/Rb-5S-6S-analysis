"""The fluorescence collection window, and the one-sided bias it puts on a pure-transverse-ramp
fit.
"""
import math

import numpy as np
import pytest
from scipy.integrate import quad

from rb5s6s import constants as K
from rb5s6s.lineshape import ramp_moment_contributions

PURE = {"pull": +2.0 / 3.0, "excess_var": 1.0 / 18.0, "mu3": -1.0 / 135.0}


def _independent_moments(z_ratio: float) -> tuple[float, float, float]:
    """Second implementation, in u = |s|/s0 rather than on a grid in s."""
    gate = 2 * (z_ratio + z_ratio ** 3 / 3)
    u_c = 1 / (1 + z_ratio ** 2)
    def integral(h):
        below = gate * quad(lambda u: h(u) * u, 0, u_c, limit=200)[0]
        above = quad(lambda t: h(1 / (1 + t * t)) * 4 * t * t * (1 + t * t / 3)
                     / (1 + t * t) ** 3, 0, z_ratio, limit=200)[0]
        return below + above
    norm = integral(lambda u: 1.0)
    mean = integral(lambda u: u) / norm
    var = integral(lambda u: (u - mean) ** 2) / norm
    mu3 = integral(lambda u: (u - mean) ** 3) / norm
    return +mean, var, +mu3
                                     # odd moments keep the sign of this u-integral


def test_the_window_comes_from_the_apparatus_and_not_from_a_literal():
    """z_ratio is (cathode/2)/M over the Rayleigh range, with M from the lens."""
    z = K.collection_z_ratio()
    magnification = (K.COLLECTION_IMAGE_DIST_M - K.COLLECTION_LENS_F_M) / K.COLLECTION_LENS_F_M
    half = 0.5 * K.PMT_CATHODE_ALONG_BEAM_M / magnification
    rayleigh = math.pi * K.W0_CENTRAL_M ** 2 / K.LAMBDA_LASER_M
    assert z == pytest.approx(half / rayleigh, rel=1e-12)
    assert 0.1 < z < 0.65, f"z_ratio {z} is outside the regime the record's ramp is quoted in"


def test_no_real_image_raises_instead_of_inverting_the_window():
    """Image distance at or inside the focal length gives a negative magnification, which would
    silently flip the window rather than fail.
    """
    with pytest.raises(ValueError, match="no real image"):
        K.collection_z_ratio(image_dist_m=K.COLLECTION_LENS_F_M * 0.5)
    with pytest.raises(ValueError, match="no real image"):
        K.collection_z_ratio(image_dist_m=K.COLLECTION_LENS_F_M)


@pytest.mark.parametrize("z_ratio", [1e-6, 0.05, 0.2605, 0.5, 1.117])
def test_an_independent_quadrature_reproduces_the_axial_moments(z_ratio):
    """The repository integrates the density on a grid in s; this integrates it in u with the
    window split out analytically.
    """
    got = ramp_moment_contributions(1.0, z_ratio=z_ratio)
    pull, var, mu3 = _independent_moments(max(z_ratio, 1e-6))
    # 5e-6 is the repository grid's own discretisation at n_grid=200_001, not
    # slack: the two implementations agree to six digits everywhere else.
    assert got["pull"] == pytest.approx(pull, abs=5e-6)
    assert got["excess_var"] == pytest.approx(var, abs=5e-6)
    assert got["mu3"] == pytest.approx(mu3, abs=1e-7)


def test_the_zero_window_limit_is_the_pure_transverse_ramp():
    got = ramp_moment_contributions(1.0, z_ratio=1e-6)
    for key, want in PURE.items():
        assert got[key] == pytest.approx(want, rel=2e-5), key


def test_the_window_correction_is_one_sided_only_below_a_stated_window():
    """The third moment falls monotonically with the window, so its bias is one-sided everywhere."""
    ref = ramp_moment_contributions(1.0, z_ratio=1e-6)
    assert K.collection_z_ratio() < 1.0, "the bench must sit well inside the one-sided region"

    previous = ref["mu3"]
    for z_ratio in np.linspace(0.01, 3.0, 120):
        got = ramp_moment_contributions(1.0, z_ratio=float(z_ratio))
        assert got["mu3"] >= previous - 1e-12, f"the third moment fell at {z_ratio}"
        previous = got["mu3"]

    for z_ratio in np.linspace(0.01, 1.60, 40):
        got = ramp_moment_contributions(1.0, z_ratio=float(z_ratio))
        assert got["excess_var"] <= ref["excess_var"] + 1e-12, \
            f"the variance exceeded the pure ramp's at {z_ratio}, below the stated crossing"

    # and the crossing is real, so the bound above is not vacuous
    assert ramp_moment_contributions(1.0, z_ratio=1.8)["excess_var"] > ref["excess_var"]


def test_the_third_moment_has_a_null_beyond_the_operating_point():
    """Mu3 vanishes and reverses at a finite window, which is a design limit on the collection
    path rather than a curiosity: past it the asymmetry the shift is read from comes back with
    the wrong sign.
    """
    assert ramp_moment_contributions(1.0, z_ratio=1.0)["mu3"] < 0
    assert ramp_moment_contributions(1.0, z_ratio=1.5)["mu3"] > 0
    assert K.collection_z_ratio() < 1.0, "the bench must sit well clear of the null"
