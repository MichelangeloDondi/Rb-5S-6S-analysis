#!/usr/bin/env python3
"""`transit_fwhm_at_T` rejects a beam waist given in place of a transit width."""
from __future__ import annotations

import pytest

from rb5s6s import W0_CENTRAL_M, transit_fwhm_from_w0
from rb5s6s.constants import W0_BORE_CALC_M
from rb5s6s.linefit import transit_fwhm_at_T


@pytest.mark.parametrize("bad", [
    W0_CENTRAL_M,        # a waist in meters, not a width in MHz
    1.6e-5,               # a waist of 16 um
    0.0,                  # a width of zero is not physical
    -1.0,
    5e3,                  # far above any width of this type of apparatus
])
def test_a_waist_or_a_nonsense_width_is_refused(bad):
    with pytest.raises(ValueError, match="not a transit width in MHz"):
        transit_fwhm_at_T(130.0, bad)


@pytest.mark.parametrize("good", [0.0026, 0.9575, 3.8, 5.65])
def test_every_transit_width_in_mhz_is_accepted(good):
    """The accepted range separates widths in MHz from waists in meters and does not restrict
    the physics.
    """
    assert transit_fwhm_at_T(130.0, good) > 0.0


def test_the_correct_path_still_gives_the_published_number():
    """The width is 1.4459 MHz at 130 C and the waist calculated from the bore."""
    assert transit_fwhm_from_w0(W0_BORE_CALC_M, 130.0) == pytest.approx(
        1.4459, abs=5e-4)


def test_the_guard_does_not_change_a_valid_call():
    """Scaling from a reference width is unchanged: it goes as sqrt(T) in kelvin."""
    ref, t_ref, t = 0.9575, 110.0, 130.0
    expected = ref * ((t + 273.15) / (t_ref + 273.15)) ** 0.5
    assert transit_fwhm_at_T(t, ref) == pytest.approx(expected, rel=1e-12)
