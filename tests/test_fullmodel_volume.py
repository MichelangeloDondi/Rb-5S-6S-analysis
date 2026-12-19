"""Tests of the `volume_table` branch of `full_profile`.

The branch uses the joint line, which sums the atoms directly, and every other path is
byte-identical to the result without the branch.
"""
from __future__ import annotations

import math
import platform
from pathlib import Path

import numpy as np
import pytest

from rb5s6s import constants as K
from rb5s6s.fullmodel import doppler_pedestal_fwhm_mhz, full_profile, saturation_companion_mhz
from rb5s6s.lineshape import _kernel_widths
from rb5s6s.volume_line import JointTable

# =============================================================================================
# (a) the default path is byte-identical to the reference stored in tests/data
# =============================================================================================

NU = np.linspace(-40.0, 40.0, 4001)
CASES = [
    dict(gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575, s0=0.45,
         gamma_l=0.40, laser_kind="gaussian"),
    dict(gamma_coll=0.30, sigma_laser_fwhm=2.2, transit_fwhm=1.20, s0=0.0,
         gamma_l=0.15, laser_kind="lorentzian"),
    dict(gamma_coll=0.45, sigma_laser_fwhm=1.1, transit_fwhm=0.80, s0=0.60,
         gamma_l=0.0, laser_kind="gaussian", omega_mhz=0.5, peak="4192",
         pedestal_height_frac=3e-3),
    dict(gamma_coll=0.60, sigma_laser_fwhm=1.8, transit_fwhm=1.00, s0=0.35,
         gamma_l=0.25, laser_kind="gaussian", retro_tilt_rad=2.36e-3,
         T_C=110.0),
    dict(gamma_coll=0.50, sigma_laser_fwhm=1.5, transit_fwhm=0.95, s0=0.55,
         gamma_l=0.10, laser_kind="gaussian", omega_mhz=0.3, peak="4121",
         pedestal_height_frac=2e-3, m2=2.0, w0_m=K.W0_BORE_CALC_M),   # reference computed at the calculated waist
]

_REF = np.load(Path(__file__).parent / "data" / "full_profile_reference.npz")
_REF_PLATFORM = platform.system() == "Darwin" and platform.machine() == "arm64"


def test_the_default_path_reproduces_the_precomputed_reference_bit_for_bit():
    """`volume_table=None` (the default) returns the stored reference `full_profile` result for
    each of the five parameter sets above.
    """
    assert np.array_equal(_REF["nu"], NU)
    for i, kw in enumerate(CASES):
        y = full_profile(NU, **kw)
        ref = _REF[f"case{i}"]
        if _REF_PLATFORM:
            assert np.array_equal(y, ref), i
        else:
            np.testing.assert_allclose(y, ref, rtol=1e-8, atol=1e-10 * float(np.max(np.abs(ref))), err_msg=str(i))


# =============================================================================================
# (b) the volume_table branch equals the result of a direct table.profile call
# =============================================================================================

@pytest.fixture(scope="module")
def small_table():
    """A small JointTable that builds in about a second, shared by the tests below.

    It is built as the `small_table` fixture of `tests/test_volume_line.py`.
    """
    S0_grid = np.linspace(0.3, 1.0, 5)
    w0_grid = np.linspace(41e-6, 44e-6, 5)
    delta_mhz = np.linspace(-20.0, 20.0, 301)
    return JointTable.build(S0_grid=S0_grid, w0_grid=w0_grid, delta_mhz=delta_mhz,
                            m2=1.0, T_C=130.0, n_path=300, seed=0, z_ratio=0.6)


#: A grid inside the table's own delta_mhz span, so no evaluation depends on the table's
#: zero-outside-the-span edge behavior.
NU_SMALL = np.linspace(-15.0, 15.0, 601)

BASE_KW = dict(gamma_coll=0.5, sigma_laser_fwhm=1.2, gamma_l=0.2, s0=0.6,
              w0_m=42.5e-6, m2=1.0, T_C=130.0, laser_kind="gaussian",
              omega_mhz=0.0, peak=None, pump_scale=1.0, pedestal_height_frac=0.0, transit_fwhm=None)


def _expected_via_direct_table_call(table, kw):
    """The expected profile from a direct call of the table."""
    companion = saturation_companion_mhz(kw["omega_mhz"], kw["peak"], kw["pump_scale"])
    lorentz_laser, homog, _ = _kernel_widths(kw["gamma_coll"] + companion, kw["sigma_laser_fwhm"],
                                             0.0, K.GAMMA_NAT_HZ / 1e6, kw["laser_kind"],
                                             kw["gamma_l"])
    sig_for_table = 0.0 if lorentz_laser else kw["sigma_laser_fwhm"]
    narrow = table.profile(NU_SMALL, s0_mhz=kw["s0"], w0_m=kw["w0_m"],
                           gamma_hom_mhz=homog, sigma_laser_mhz=sig_for_table)
    pedestal_height_frac = kw["pedestal_height_frac"]
    if pedestal_height_frac <= 0.0:
        return narrow
    fwhm = doppler_pedestal_fwhm_mhz(kw["T_C"])
    center = float(NU_SMALL[int(np.argmax(narrow))])
    ped = np.exp(-4.0 * math.log(2.0) * ((NU_SMALL - center) / fwhm) ** 2)
    return narrow + pedestal_height_frac * float(np.max(narrow)) * ped


@pytest.mark.parametrize("extra", [
    dict(),                                                    # Gaussian laser, no pedestal
    dict(pedestal_height_frac=4e-3),                            # Gaussian laser, with pedestal
    dict(omega_mhz=0.5, peak="4192"),                           # saturation companion on
    dict(laser_kind="lorentzian"),                              # Lorentzian laser, no pedestal
    dict(laser_kind="lorentzian", gamma_l=0.3,
        pedestal_height_frac=2e-3, omega_mhz=0.4, peak="4121"),  # Lorentzian, pedestal, companion
], ids=["gaussian", "gaussian+pedestal", "gaussian+companion", "lorentzian",
        "lorentzian+pedestal+companion"])
def test_the_volume_table_branch_equals_its_own_construction(small_table, extra):
    kw = {**BASE_KW, **extra}
    y = full_profile(NU_SMALL, volume_table=small_table, **kw)
    expected = _expected_via_direct_table_call(small_table, kw)
    rel = float(np.max(np.abs(y - expected)) / np.max(np.abs(expected)))
    assert rel < 1e-12, rel


def test_the_volume_table_branch_reaches_zero_shift_without_raising(small_table):
    """S0 = 0 is not treated as a special case, unlike the delta-spike shortcut of model_profile.

    The table is evaluated at s0 = 0 as at any other s0, because its coherent line already
    reduces to the shift-free transit line there.
    """
    y = full_profile(NU_SMALL, volume_table=small_table, **{**BASE_KW, "s0": 0.0})
    assert np.all(np.isfinite(y))
    assert np.max(y) > 0.0


# =============================================================================================
# (c) every invalid input raises an error
# =============================================================================================

def test_volume_table_needs_w0_m():
    table = object()   # not used: the error is raised before the table is accessed
    with pytest.raises(ValueError, match="needs w0_m"):
        full_profile(NU_SMALL, volume_table=table, gamma_coll=0.5, sigma_laser_fwhm=1.2, transit_fwhm=None, s0=0.6)


def test_volume_table_refuses_an_m2_mismatch(small_table):
    with pytest.raises(ValueError, match="one beam quality"):
        full_profile(NU_SMALL, volume_table=small_table, **{**BASE_KW, "m2": 3.0})


def test_volume_table_refuses_a_T_C_mismatch(small_table):
    with pytest.raises(ValueError, match="one temperature"):
        full_profile(NU_SMALL, volume_table=small_table, **{**BASE_KW, "T_C": 90.0})


def test_volume_table_refuses_a_numeric_transit_fwhm(small_table):
    with pytest.raises(ValueError, match="transit_fwhm must be None"):
        full_profile(NU_SMALL, volume_table=small_table, **{**BASE_KW, "transit_fwhm": 0.9})


def test_volume_table_refuses_a_profile_override(small_table):
    """The error is raised before `model_kw["profile"]` is passed to `table.profile`, whose
    signature has no `profile` argument.
    """
    with pytest.raises(ValueError, match="profile must be left out"):
        full_profile(NU_SMALL, volume_table=small_table, profile=lambda g, s: g, **BASE_KW)


def test_volume_table_refuses_an_unmirrorable_laser_kind(small_table):
    """A laser kind that the table cannot represent raises an error."""
    with pytest.raises(ValueError, match="two kinds only"):
        full_profile(NU_SMALL, volume_table=small_table, **{**BASE_KW, "laser_kind": "voigt"})


def test_a_transit_of_none_needs_a_table():
    """transit_fwhm remains a required keyword, so the signature that every caller and the term
    defaults of `fit_full` use is unchanged.

    A caller with a table passes None. None without a table raises an error with its reason,
    instead of a TypeError several calls deep inside model_profile.
    """
    with pytest.raises(ValueError, match="transit_fwhm is None without a volume_table"):
        full_profile(NU_SMALL, gamma_coll=0.5, sigma_laser_fwhm=1.2, transit_fwhm=None, s0=0.6)
