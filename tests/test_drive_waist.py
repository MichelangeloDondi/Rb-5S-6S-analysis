"""Tests that the focused waist depends on the drive wavelength."""
from __future__ import annotations

import math
from pathlib import Path

import pytest

from rb5s6s import constants as K

ROOT = Path(__file__).resolve().parents[1]

REF = K.W0_REFERENCE_LAMBDA_NM
DRIVES = (993.418, 778.104, 760.126)


# --------------------------------------------------------------------------
# cases that must pass
# --------------------------------------------------------------------------
@pytest.mark.parametrize("regime", ["aperture", "resonator"])
def test_the_reference_wavelength_returns_the_measured_waist(regime):
    """Both regimes are anchored on the same measurement, so neither changes it."""
    assert K.waist_at_drive(REF, input_beam=regime) == pytest.approx(
        K.W0_CENTRAL_M, rel=1e-12)


@pytest.mark.parametrize("regime", ["aperture", "resonator"])
def test_the_waist_rises_with_the_wavelength(regime):
    """Diffraction sets the sign: a longer drive focuses to a larger spot through the same lens."""
    waists = [K.waist_at_drive(lam, input_beam=regime)
              for lam in sorted(DRIVES)]
    assert waists == sorted(waists)
    assert waists[0] < waists[-1]


def test_the_closed_form_is_reproduced_independently():
    """Recompute w0 = lambda f / (pi w_in) from the reference instead of calling the function
    again, so that the test checks the physics and not the implementation.
    """
    w_in = REF * 1e-9 * K.DRIVE_LENS_F_M / (math.pi * K.W0_CENTRAL_M)
    for lam in DRIVES:
        f = K.drive_lens_focal_m(lam)
        expected = lam * 1e-9 * f / (math.pi * w_in)
        assert K.waist_at_drive(lam, input_beam="aperture") == pytest.approx(
            expected, rel=1e-9)


def test_the_two_regimes_bracket_and_the_aperture_branch_moves_further():
    """The input beam is not fixed by the measurements, so the pair of values is the result."""
    for lam in (760.126, 778.104):
        a = K.waist_at_drive(lam, input_beam="aperture")
        r = K.waist_at_drive(lam, input_beam="resonator")
        assert a < r < K.W0_CENTRAL_M
        assert abs(K.W0_CENTRAL_M - a) > abs(K.W0_CENTRAL_M - r)


def test_the_light_shift_at_760_nm_is_larger_by_the_ratio_of_the_focal_areas():
    """The on-axis shift goes as 1/w0^2, so at 760 nm it is larger by a factor between 1.32 and
    1.74 at equal power.
    """
    lo = (K.W0_CENTRAL_M / K.waist_at_drive(760.126, input_beam="resonator")) ** 2
    hi = (K.W0_CENTRAL_M / K.waist_at_drive(760.126, input_beam="aperture")) ** 2
    assert lo == pytest.approx(1.328, abs=0.005)
    assert hi == pytest.approx(1.735, abs=0.005)


# --------------------------------------------------------------------------
# tolerance cases: the glass matters much less than the wavelength
# --------------------------------------------------------------------------
def _n_bk7(lam_nm: float) -> float:
    l2 = (lam_nm / 1e3) ** 2
    return math.sqrt(1.0
                     + 1.03961212 * l2 / (l2 - 0.00600069867)
                     + 0.231792344 * l2 / (l2 - 0.0200179144)
                     + 1.01046945 * l2 / (l2 - 103.560653))


def test_the_singlet_dispersion_is_insensitive_to_the_glass():
    """The glass of lens L1 is not known, only that it is plano-convex."""
    n_ref_bk7, n_bk7 = _n_bk7(REF), _n_bk7(760.126)
    f_bk7 = K.DRIVE_LENS_F_M * (n_ref_bk7 - 1.0) / (n_bk7 - 1.0)
    assert abs(f_bk7 - K.drive_lens_focal_m(760.126)) < 2e-5   # under 0.02 mm


def test_the_focal_shift_is_small_against_the_wavelength_factor():
    """Dispersion is the small term: the focal length changes by less than one percent while the
    waist changes by a quarter.
    """
    f_frac = abs(K.drive_lens_focal_m(760.126) / K.DRIVE_LENS_F_M - 1.0)
    w_frac = abs(K.waist_at_drive(760.126, input_beam="aperture")
                 / K.W0_CENTRAL_M - 1.0)
    assert f_frac < 0.01
    assert w_frac > 0.20


def test_an_achromat_holds_the_focal_length():
    """If the lens is an achromat, the focal length does not depend on the wavelength."""
    assert K.drive_lens_focal_m(760.126, singlet=False) == K.DRIVE_LENS_F_M


# --------------------------------------------------------------------------
# cases that must raise an error
# --------------------------------------------------------------------------
def test_an_unnamed_input_beam_regime_is_refused():
    """The caller must state the regime of the quoted number; a default would hide it."""
    with pytest.raises(ValueError, match="input_beam"):
        K.waist_at_drive(760.126, input_beam="fiber")
    with pytest.raises(TypeError):
        K.waist_at_drive(760.126)


@pytest.mark.parametrize("lam", [100.0, 8000.0])
def test_the_sellmeier_range_is_guarded(lam):
    """Outside the fitted range the form gives a number from the wrong side of a pole, which would
    look like a plausible refractive index, so an error is raised.
    """
    with pytest.raises(ValueError, match="Sellmeier"):
        K.refractive_index_fused_silica(lam)


# --------------------------------------------------------------------------
# (no further cases)
# --------------------------------------------------------------------------


