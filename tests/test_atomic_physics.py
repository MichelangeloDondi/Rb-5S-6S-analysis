"""The calculated properties of rubidium against published values that the calculation does not use."""

import math

import pytest
from scipy.optimize import brentq

from rb5s6s.beam import GaussianBeam
from rb5s6s.collisions import C6_GROUND_LITERATURE, c6, self_broadening
from rb5s6s.constants import E_6S_CM, GAMMA_NAT, TAU_6S, TAU_6S_ERR
from rb5s6s.density import density, relative_error, vapor_pressure
from rb5s6s.light_shift import peak_shift, shift
from rb5s6s.matrix_elements import coulomb_element, p_level
from rb5s6s.polarizability import DELTA_ALPHA, ELEMENTS, P_LEVELS, alpha, contributions, delta_alpha, magic_wavelengths
from rb5s6s.tables import read_table


def test_vapor_pressure_and_density():
    assert vapor_pressure(100.0) == pytest.approx(2.3e-4, rel=0.05)  # torr
    assert density(130.0) == pytest.approx(35.6, abs=0.1)
    assert density(130.0) / density(70.0) == pytest.approx(48.1, abs=0.1)
    assert density(130.0, "nesmeyanov") / density(130.0) == pytest.approx(0.8, abs=0.05)
    assert 0.11 < relative_error() < 0.14
    with pytest.raises(ValueError, match="melting point"):
        density(20.0)


def test_static_polarizability_of_the_ground_state():
    """Measured: 318.79 +- 1.42 a.u. (Holmgren et al. 2010)."""
    assert alpha("5S", math.inf) == pytest.approx(318.79, abs=1.42)


def test_tune_out_wavelength():
    """Measured: 790.032326 +- 0.000032 nm (Leonard et al. 2015, erratum 2017)."""
    assert brentq(lambda x: alpha("5S", x), 781.0, 794.0) == pytest.approx(790.0323, abs=0.007)


def test_lifetime_of_6s_from_its_dipole_elements():
    """Measured: 45.57 +- 0.17 ns (Gomez et al. 2005). The rate is 2.02613e18 d^2 / (2 J + 1) lambda^3, in angstrom."""
    rate = sum(
        2.02613e18 / 2.0 * d**2 / (1e8 / (E_6S_CM - e)) ** 3 for e, (d, _) in zip(P_LEVELS[5], ELEMENTS["6S"][5])
    )
    assert 1e9 / rate == pytest.approx(1e9 * TAU_6S, abs=2.0 * 1e9 * TAU_6S_ERR)
    assert GAMMA_NAT == pytest.approx(3.4925, abs=1e-3)


def test_coulomb_elements_reproduce_the_literature_and_the_library():
    for i, j in enumerate((0.5, 1.5)):
        assert coulomb_element(E_6S_CM, P_LEVELS[8][i], j) == pytest.approx(ELEMENTS["6S"][8][i][0], rel=0.08)
        assert p_level(9, j) == pytest.approx(P_LEVELS[9][i], abs=0.1)
    for r in read_table("matrix_elements"):
        if r["n"] <= 12:
            value, error = ELEMENTS["6S"][int(r["n"])][0 if r["j"] == 0.5 else 1]
            assert r["element_au"] == pytest.approx(value, abs=6e-4) and r["error_au"] == pytest.approx(error, abs=6e-4)


def test_differential_polarizability_and_its_sign():
    assert DELTA_ALPHA == pytest.approx(-1132, abs=1)
    assert sum(contributions("6S").values()) == pytest.approx(alpha("6S"))
    # The drive lies between the resonances of 6S with 5P and 6P. The latter wins and makes alpha(6S) negative.
    assert contributions("6S")["6P"] < -contributions("6S")["5P"] < 0 < alpha("5S")
    # A smaller polarizability in the upper level means a higher transition frequency in the light.
    assert shift(1e9) > 0
    assert shift(0.8 * GaussianBeam(63e-6).peak_per_watt) == pytest.approx(0.68, abs=0.01)
    assert peak_shift(0.8, GaussianBeam(63e-6), retro=1.0) == pytest.approx(1.36, abs=0.02)


def test_sign_convention_with_the_measured_shift_at_778_nm():
    """The 5S-5D line shifts to lower frequency at 778.1 nm, by -2.5(2)e-13 per mW/mm^2 (Martin et al. 2019).

    There the ground state dominates. Its negative polarizability raises 5S and thereby lowers the frequency.
    """
    fraction = 1e6 * shift(1e3, delta_alpha=-alpha("5S", 778.1)) / 770.57e12
    assert fraction == pytest.approx(-2.5e-13, rel=0.12)


def test_magic_wavelengths_and_no_shift_there():
    found = magic_wavelengths()
    assert found == pytest.approx([1203.6, 1287.9, 1339.57], abs=0.05)
    assert [delta_alpha(x) for x in found] == pytest.approx([0.0, 0.0, 0.0], abs=1e-2)


def test_van_der_waals_coefficient_of_the_ground_state():
    assert c6("5S") == pytest.approx(C6_GROUND_LITERATURE, rel=0.12)


def test_self_broadening_theory():
    result = self_broadening(130.0)
    assert (result["value"], result["error"]) == pytest.approx((3.50, 0.37), abs=0.005)
    # The impact formula alone, without the measured rate of 5S-7S, agrees with the scaled value.
    assert result["from the impact formula alone"] == pytest.approx(result["value"], rel=0.01)
