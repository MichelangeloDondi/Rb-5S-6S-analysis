"""The band of the adopted waist and the explored range."""
import pytest

from rb5s6s import constants as K


def test_the_band_is_the_ansatz_center_and_error():
    """The band is the adopted center plus and minus its error."""
    lo, hi = K.W0_BAND_M
    assert lo == pytest.approx(K.W0_CENTRAL_M - K.W0_ERR_M, rel=1e-12)
    assert hi == pytest.approx(K.W0_CENTRAL_M + K.W0_ERR_M, rel=1e-12)


def test_the_ansatz_contains_the_bore_calculation_and_sits_above_the_floor():
    """The band contains the waist calculated from the bore and is above the bore floor."""
    lo, hi = K.W0_BAND_M
    assert lo <= K.W0_BORE_CALC_M <= hi
    assert lo > 40.85e-6          # the Airy asymptote of the bore, below which no input focuses


def test_the_explored_range_contains_the_band():
    """The explored range contains the band."""
    elo, ehi = K.W0_EXPLORE_BAND_M
    lo, hi = K.W0_BAND_M
    assert elo <= lo and hi <= ehi
