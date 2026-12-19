"""Sign of the differential polarizability at 993 nm and direction of the light shift.

The package defines the polarizability so that a level shifts by -alpha E^2/2. The tests fix the calculated value, the
published value of Orson et al. (2021) and the two readings of the published sign that docs/METHODS.md discusses.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

from rb5s6s import DELTA_ALPHA_AU, alpha_5s, alpha_6s, delta_alpha
from rb5s6s.constants import ATOMIC_POLARIZABILITY_SI, DELTA_ALPHA_AU_ORSON2021, H_PLANCK_JS

LAM_NM = 993.4
CALCULATED = -1131.8            # a.u., results/polarizability_deep.csv
PUBLISHED = 1093.0              # a.u., magnitude printed by Orson et al. (2021)
EPS0 = 8.8541878128e-12         # F/m
C_LIGHT = 299792458.0           # m/s
DEEP = Path(__file__).resolve().parents[1] / "results" / "polarizability_deep.csv"


def _deep(quantity: str, key: str) -> dict:
    with open(DEEP, newline="", encoding="utf-8") as fh:
        return next(r for r in csv.DictReader(fh) if (r["quantity"], r["key"]) == (quantity, key))


def test_the_package_constant_is_the_calculated_value():
    assert DELTA_ALPHA_AU == CALCULATED
    assert float(_deep("delta_alpha", "at_drive")["value"]) == CALCULATED
    gap = DELTA_ALPHA_AU - delta_alpha(LAM_NM)
    assert 1.0 < gap < 5.0, (
        f"the constant lies {gap:.1f} a.u. from the sum of the module. The expected difference is about 2.8 a.u., the "
        f"contribution of 11P and above that results/polarizability_deep.csv sums at the drive frequency")


def test_the_published_value_keeps_its_name():
    assert DELTA_ALPHA_AU_ORSON2021 == PUBLISHED


def test_the_magnitudes_agree_and_the_signs_differ_under_one_definition():
    """With a level shift of -alpha E^2/2 for both values, the signs are opposite and the magnitudes within 6 percent."""
    assert DELTA_ALPHA_AU * DELTA_ALPHA_AU_ORSON2021 < 0
    assert 0.95 < abs(DELTA_ALPHA_AU) / abs(DELTA_ALPHA_AU_ORSON2021) < 1.06


def test_the_module_computes_its_own_definition():
    assert math.isclose(delta_alpha(LAM_NM), alpha_6s(LAM_NM) - alpha_5s(LAM_NM), rel_tol=1e-9)


def test_ground_minus_excited_under_the_sign_of_martin_2019_gives_the_published_numbers():
    """Eq. (2) of Martin et al. (2019) is minus the polarizability of this package, and their Eq. (1) gives the shift
    as +delta_alpha I/(2 c eps0 h). With the difference taken as ground minus excited, the calculated value gives the
    numbers of Orson et al. (2021), alpha(5S) - alpha(6S) = -1093 a.u. and -0.66 MHz at 0.8 W and a waist radius of
    63 um, to 4 percent and with their signs. Eq. (19) of Martin et al. takes the difference as excited minus ground.
    """
    alpha_56 = (-alpha_5s(LAM_NM)) - (-alpha_6s(LAM_NM))
    assert alpha_56 < 0
    assert abs(alpha_56 / -PUBLISHED - 1.0) < 0.04
    intensity = 2.0 * 0.8 / (math.pi * 63e-6 ** 2)                         # W/m^2
    hz_per_au = ATOMIC_POLARIZABILITY_SI * intensity / (2.0 * C_LIGHT * EPS0 * H_PLANCK_JS)
    assert abs(CALCULATED * hz_per_au / 1e6 / -0.66 - 1.0) < 0.04
    # the shift with a level shift of -alpha E^2/2, as tabulated
    row = _deep("light_shift_at_0.8W_63um", "this_work")
    assert math.isclose(float(row["value"]), -CALCULATED * hz_per_au / 1e6, abs_tol=5e-5)
    assert float(row["value"]) > 0
    assert float(_deep("light_shift_at_0.8W_63um", "orson_2021_printed")["value"]) == -0.66


def test_the_definition_gives_the_measured_direction_at_778_nm():
    """The light shift of the 5S to 5D two-photon line at 778.1 nm is to lower frequency (Hilico et al. 1998).

    At 778.1 nm the drive lies above both D lines in frequency, so alpha(5S) is negative and the 5S level rises. Martin
    et al. (2019) measure -2.5(2)e-13 per mW/mm^2 and print the calculated shift of both states as 178.5 Hz per mW/mm^2
    in Table IV, 2.30(4)e-13 of the transition frequency. The ground-state term alone is within 6 percent of that
    magnitude and has the measured sign.
    """
    lam_nm = 778.1055
    a5 = alpha_5s(lam_nm)
    assert a5 < 0
    hz_per_au = ATOMIC_POLARIZABILITY_SI * 1e3 / (2.0 * C_LIGHT * EPS0 * H_PLANCK_JS)     # at 1 mW/mm^2
    fractional = a5 * hz_per_au / (2.0 * C_LIGHT / (lam_nm * 1e-9))
    assert fractional < 0
    assert abs(abs(fractional) / 2.30e-13 - 1.0) < 0.06, fractional
    assert abs(abs(a5 * hz_per_au) / 178.5 - 1.0) < 0.06
    assert abs(fractional / -2.5e-13 - 1.0) < 0.2 / 2.5


def test_the_expression_of_orson_2021_is_the_one_of_this_definition():
    """With a level shift of -alpha E^2/2, the transition shifts by +[alpha(5S) - alpha(6S)] E^2/(2h), the expression
    that Orson et al. (2021) print. In it the published sign requires alpha(6S) = alpha(5S) + 1093 a.u.
    """
    lower, upper = alpha_5s(LAM_NM), alpha_6s(LAM_NM)
    assert math.isclose(-(upper - lower), lower - upper)          # -delta_alpha is alpha(5S) - alpha(6S)
    assert lower - upper > 0
    assert abs((lower + PUBLISHED) - 1925.0) < 5.0


def test_the_unfocused_beams_of_ayachitula_2024_give_the_printed_magnitude():
    """Ayachitula et al. (2024) give a calculated light shift of -0.2 kHz. Their laser power of 160 mW is divided
    between two unfocused beams of 2.5 mm FWHM diameter. The value of this package gives +0.12 kHz at the center.
    """
    peak_intensity = 0.160 * 4.0 * math.log(2.0) / (math.pi * 2.5e-3 ** 2)          # W/m^2, sum of the two beams
    shift_hz = -CALCULATED * ATOMIC_POLARIZABILITY_SI * peak_intensity / (2.0 * C_LIGHT * EPS0 * H_PLANCK_JS)
    assert abs(shift_hz - 120.0) < 2.0
    assert 0.5 < 2.0 * shift_hz / 200.0 < 1.5


def test_the_shift_amplitude_is_a_magnitude_for_either_value():
    """`stark_shift_S0_mhz` returns the magnitude of the shift on the beam axis, so it is positive for both values."""
    from rb5s6s.constants import W0_CENTRAL_M
    from rb5s6s.lineshape import stark_shift_S0_mhz
    calculated = stark_shift_S0_mhz(0.225, W0_CENTRAL_M, rho=0.94)
    published = stark_shift_S0_mhz(0.225, W0_CENTRAL_M, rho=0.94, delta_alpha_au=DELTA_ALPHA_AU_ORSON2021)
    assert calculated > 0 and published > 0
    assert math.isclose(calculated / published, abs(CALCULATED / PUBLISHED), rel_tol=1e-6)
