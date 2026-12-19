"""Closure tests for the transit-broadening Monte Carlo (rb5s6s/transit_mc.py)."""

from __future__ import annotations

import numpy as np
import pytest

from rb5s6s._compat import trapezoid  # np.trapezoid is numpy 2.0+; shim for 1.24
from rb5s6s.constants import transit_fwhm_from_w0
from rb5s6s.transit_mc import transit_added_fwhm_mc, transit_lineshape_mc

THIN = dict(z_half_range_m=0.3e-3, n_atoms=200_000)  # much shorter than the Rayleigh range, so the waist is w0 throughout
_U_KG = 1.660_539_066_60e-27


def _bare_fwhm(*, n_atoms=200_000, seed=0, **kw) -> float:
    """Bare transit-kernel FWHM (MHz) in the thin-column limit (w ~ w0)."""
    nu = np.arange(-8.0, 8.0, 0.005)
    y = transit_lineshape_mc(nu, z_half_range_m=1e-5, n_atoms=n_atoms, seed=seed, **kw)
    y = y / y.max()
    above = nu[y >= 0.5]
    return float(above[-1] - above[0])


def test_reproduces_lehmann_nno():
    """The half width of the bare transit kernel for N2O agrees with the value of Lehmann."""
    hwhm_khz = _bare_fwhm(w0_m=0.9e-3, T_C=26.85, mass_kg=44 * _U_KG,
                          n_atoms=300_000) / 2 * 1e3
    assert 33.0 < hwhm_khz < 50.0, hwhm_khz


def test_bare_fwhm_finite_and_matches_analytic():
    # The FWHM of the bare kernel is finite and equals the closed form transit_fwhm_from_w0
    # (~1.87 MHz at 32 um, 110 C) within the Monte Carlo and grid tolerance.
    ana = transit_fwhm_from_w0(32e-6, 110.0)      # ~1.867 MHz
    mc = _bare_fwhm(w0_m=32e-6, T_C=110, n_atoms=300_000)
    assert abs(mc - ana) / ana < 0.12, (mc, ana)


@pytest.mark.slow
def test_bare_fwhm_converges_in_n_atoms():
    # The peak is finite, so the FWHM converges with n_atoms. A logarithmically divergent
    # cusp would shrink without bound as n_atoms grows.
    a = _bare_fwhm(w0_m=32e-6, T_C=110, n_atoms=80_000, seed=1)
    b = _bare_fwhm(w0_m=32e-6, T_C=110, n_atoms=320_000, seed=1)
    assert abs(a - b) / b < 0.08, (a, b)


@pytest.mark.slow
def test_inverse_w0_scaling():
    # In a thin slice the added FWHM goes as 1/w0, so halving w0 doubles it.
    f_narrow = transit_added_fwhm_mc(w0_m=16e-6, T_C=110, **THIN)
    f_wide = transit_added_fwhm_mc(w0_m=32e-6, T_C=110, **THIN)
    assert 1.7 < f_narrow / f_wide < 2.4, (f_narrow, f_wide)


@pytest.mark.slow
def test_sqrtT_scaling():
    fa = transit_added_fwhm_mc(w0_m=32e-6, T_C=70, **THIN)
    fb = transit_added_fwhm_mc(w0_m=32e-6, T_C=130, **THIN)
    assert abs(fb / fa - np.sqrt((130 + 273.15) / (70 + 273.15))) < 0.15, (fa, fb)


def test_magnitude_order_mhz():
    # At a waist of 32 um (excluded by the data) the transit adds ~2 MHz to the observed
    # line. The natural width (3.49 MHz) combined with this transit already exceeds the
    # observed ~5.25 MHz line, so w0 must be larger (~50 um).
    assert 1.7 < transit_added_fwhm_mc(w0_m=32e-6, T_C=110, **THIN) < 2.6


@pytest.mark.slow
def test_broadened_metric_converges_in_n_atoms():
    # The added width of the broadened profile converges with n_atoms, as does the bare FWHM.
    a = transit_added_fwhm_mc(w0_m=32e-6, T_C=110, z_half_range_m=0.3e-3, n_atoms=100_000)
    b = transit_added_fwhm_mc(w0_m=32e-6, T_C=110, z_half_range_m=0.3e-3, n_atoms=300_000)
    assert abs(a - b) < 0.1, (a, b)


def test_lineshape_is_cusped():
    # The transit kernel is a two-sided exponential. It is more peaked than a Gaussian
    # (strongly positive excess kurtosis) and its peak is finite.
    nu = np.arange(-12, 12, 0.01)
    L = transit_lineshape_mc(nu, w0_m=32e-6, T_C=110, **THIN)
    Ln = L / trapezoid(L, nu)
    m2 = trapezoid(nu ** 2 * Ln, nu)
    m4 = trapezoid(nu ** 4 * Ln, nu)
    assert m4 / m2 ** 2 - 3.0 > 1.0, m4 / m2 ** 2 - 3.0  # Gaussian = 0


@pytest.mark.slow
def test_collection_range_matters():
    # Collecting the light from the diverging far field changes the transit width at the
    # level of tens of percent. The effect is real and not dominant.
    tight = transit_added_fwhm_mc(w0_m=32e-6, T_C=110, z_half_range_m=0.3e-3, n_atoms=200_000)
    longcol = transit_added_fwhm_mc(w0_m=32e-6, T_C=110, z_half_range_m=6e-3, n_atoms=200_000)
    assert abs(longcol - tight) > 0.05 and longcol != tight


@pytest.mark.slow
def test_wide_beam_limit_transit_collapses_toward_a_delta():
    """For w0 -> infinity the crossing time diverges, so the transit kernel collapses toward
    delta(nu).
    """
    wide = _bare_fwhm(w0_m=4000e-6, T_C=110)
    ref = _bare_fwhm(w0_m=50e-6, T_C=110)
    # An 80 times larger waist gives ~80 times narrower kernel (with a generous Monte Carlo
    # tolerance).
    assert wide < ref / 40, (wide, ref)
    # The width is small compared with every other kernel in the width budget.
    assert wide < 0.05, wide          # MHz, vs Gamma_nat = 3.49


@pytest.mark.slow
def test_transit_width_is_bounded_by_the_analytic_form_at_both_ends():
    """The Monte Carlo width follows the closed form constants.transit_fwhm_from_w0 for a wide
    beam (long crossing time) and for a tight beam (short crossing time), and not only at one
    waist.
    """
    for w0 in (16e-6, 50e-6, 200e-6):
        mc = _bare_fwhm(w0_m=w0, T_C=110)
        analytic = transit_fwhm_from_w0(w0, T_C=110)
        assert abs(mc / analytic - 1.0) < 0.25, (w0, mc, analytic)
