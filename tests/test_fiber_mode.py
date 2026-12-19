"""Tests of the HE11 mode solution against numbers that were not used in its construction."""
from __future__ import annotations

import math
import pathlib

import pytest

from rb5s6s.fiber import (HE11Field, evanescent_intensity, n_silica_malitson,
                          solve_he11)

_ROOT = pathlib.Path(__file__).resolve().parents[1]


LITERATURE_NEFF = [
    (400.0, 780.0, 1.10),
    (400.0, 852.0, 1.065),
]


@pytest.mark.parametrize("diameter_nm, lambda_nm, expected", LITERATURE_NEFF)
def test_neff_reproduces_the_standard_values(diameter_nm, lambda_nm, expected):
    mode = solve_he11(diameter_nm, lambda_nm)
    assert mode.neff == pytest.approx(expected, rel=0.01)


@pytest.mark.parametrize("diameter_nm", [350.0, 370.0, 400.0])
def test_the_groups_fibers_are_single_mode_at_the_probe(diameter_nm):
    """Every fiber considered here guides only HE11 at 993 nm."""
    mode = solve_he11(diameter_nm, 993.4181)
    assert mode.single_mode
    assert 1.0 < mode.neff < n_silica_malitson(993.4181)


def test_neff_rises_with_diameter_and_falls_with_wavelength():
    """Monotonicity of the solution, which a single point cannot check."""
    a = solve_he11(350.0, 993.4181).neff
    b = solve_he11(370.0, 993.4181).neff
    c = solve_he11(400.0, 993.4181).neff
    assert a < b < c
    assert solve_he11(400.0, 993.4181).neff < solve_he11(400.0, 780.0).neff


def test_thick_fiber_approaches_the_core_index():
    """The far limit, which fixes the other end of the solver range."""
    assert solve_he11(4000.0, 993.4181).neff == pytest.approx(1.44, abs=0.02)


def test_the_two_decay_conventions_differ_by_exactly_two():
    """The amplitude and intensity decay lengths differ by a factor of exactly two."""
    mode = solve_he11(370.0, 993.4181)
    assert mode.amplitude_decay_nm == pytest.approx(
        2.0 * mode.intensity_decay_nm, rel=1e-12)


def test_evanescent_intensity_is_not_the_exponential_where_the_atoms_are():
    """The evanescent intensity differs from the exponential by a factor of about 2.4 at 400 nm."""
    mode = solve_he11(370.0, 993.4181)
    exponential = math.exp(-400.0 / mode.intensity_decay_nm)
    true_profile = evanescent_intensity(400.0, 370.0, 993.4181)
    assert 2.0 < exponential / true_profile < 3.0
    assert 0.0 < true_profile < 1.0


def test_evanescent_intensity_agrees_with_the_validated_field_solution():
    """The function delegates to the field solution, so the two agree."""
    fld = HE11Field(370.0, 993.4181)
    assert evanescent_intensity(400.0, 370.0, 993.4181) == pytest.approx(
        fld.intensity_at(400e-9), rel=1e-9)


def test_ez_is_continuous_across_the_glass_boundary():
    m = HE11Field(400.0, 993.4181)
    inside = m.E(m.a * (1 - 1e-9))[2]
    outside = m.E(m.a * (1 + 1e-9))[2]
    assert abs(inside - outside) / abs(inside) < 1e-6


def test_hphi_is_continuous_across_the_glass_boundary():
    """H_phi is continuous across the glass boundary; one `s` in both regions would fail."""
    m = HE11Field(400.0, 993.4181)
    inside = m.H(m.a * (1 - 1e-9))[1]
    outside = m.H(m.a * (1 + 1e-9))[1]
    assert abs(inside - outside) / abs(inside) < 1e-6


def test_power_fraction_inside_the_glass_matches_an_independent_value():
    """The power fraction inside the glass is 23.3 percent; an independent value is 23."""
    m = HE11Field(400.0, 993.4181)
    total, inner, _ = m.power()
    assert 0.20 < inner / total < 0.26


def test_the_shell_approximation_is_refuted_by_the_field_solution():
    """The shell approximation gives 1.98 um^2, which the field solution does not reproduce."""
    m = HE11Field(400.0, 993.4181)
    assert m.effective_area_m2("azimuthal_mean") * 1e12 < 1.98 / 2.5


def test_the_peak_area_is_smaller_than_the_mean_area():
    """A_eff = P/I, so the peak intensity gives the smaller area."""
    m = HE11Field(400.0, 993.4181)
    assert m.effective_area_m2("peak") < m.effective_area_m2("azimuthal_mean")


@pytest.mark.parametrize("d", [350.0, 370.0, 400.0])
def test_the_flux_peaks_on_the_polarization_axis(d):
    """The flux peaks on the polarization axis, which the boundary conditions alone do not check."""
    m = HE11Field(d, 993.4181)
    r = m.a * 1.000001
    azimuths = [i * math.pi / 180.0 for i in range(0, 181, 5)]
    fluxes = [m.Sz(r, p) for p in azimuths]
    assert azimuths[fluxes.index(max(fluxes))] == pytest.approx(0.0, abs=1e-9)
    assert m.Sz(r, 0.0) > m.Sz_azimuthal_mean(r)


def test_tangential_continuity_is_checked_AWAY_from_the_polarization_axis():
    """E_phi carries sin(phi), so it is not evaluated at phi=0."""
    m = HE11Field(400.0, 993.4181)
    phi = math.pi / 4
    inside, outside = m.E(m.a * (1 - 1e-9), phi), m.E(m.a * (1 + 1e-9), phi)
    assert abs(inside[1]) > 1e-12, "the check must not be evaluated where E_phi vanishes"
    assert abs(inside[1] - outside[1]) / abs(inside[1]) < 1e-6
    hin, hout = m.H(m.a * (1 - 1e-9), phi), m.H(m.a * (1 + 1e-9), phi)
    assert abs(hin[1]) > 1e-12
    assert abs(hin[1] - hout[1]) / abs(hin[1]) < 1e-6


def test_every_transit_kernel_branch_is_reachable_and_ordered():
    from rb5s6s.fiber import TRANSIT_KERNEL_FACTOR, transit_fwhm
    widths = {k: transit_fwhm(150e-6, 397e-9, kernel=k).fwhm_hz
              for k in TRANSIT_KERNEL_FACTOR}
    assert (widths["amplitude_lorentzian"] > widths["single_velocity"]
            > widths["ensemble_flux"] > widths["ensemble_speed"])


def test_the_squared_lorentzian_factor_is_the_analytic_one():
    """The factor 0.6436 equals sqrt(sqrt(2)-1) and is not fitted."""
    from rb5s6s.fiber import TRANSIT_KERNEL_FACTOR
    analytic = math.sqrt(math.sqrt(2.0) - 1.0)
    assert TRANSIT_KERNEL_FACTOR["single_velocity"] == pytest.approx(
        analytic, rel=1e-3)


def test_the_amplitude_lorentzian_transit_form_is_available_by_name_and_is_not_the_default():
    """The form v/(pi*Lambda) overstates the width, so it is available by name, not by default."""
    from rb5s6s.fiber import TRANSIT_KERNEL_FACTOR, transit_fwhm
    assert TRANSIT_KERNEL_FACTOR["amplitude_lorentzian"] == 1.0
    default = transit_fwhm(150e-6, 397e-9).fwhm_hz
    alternative = transit_fwhm(150e-6, 397e-9, kernel="amplitude_lorentzian").fwhm_hz
    assert alternative / default > 2.0


def test_an_unknown_transit_kernel_is_refused():
    from rb5s6s.fiber import transit_fwhm
    with pytest.raises(ValueError, match="unknown transit kernel"):
        transit_fwhm(150e-6, 397e-9, kernel="lorentzian")


def test_an_ensemble_kernel_refuses_a_non_mean_velocity_convention():
    """The two options interact and their combination counts the effect twice."""
    from rb5s6s.fiber import transit_fwhm
    with pytest.raises(ValueError, match="normalized to the mean speed"):
        transit_fwhm(150e-6, 397e-9, convention="rms", kernel="ensemble_flux")
    # a single-velocity kernel carries no such assumption
    assert transit_fwhm(150e-6, 397e-9, convention="rms",
                        kernel="single_velocity").fwhm_hz > 0


@pytest.mark.parametrize("weight,key",
                         [("flux", "ensemble_flux"), ("speed", "ensemble_speed")])
def test_the_cached_ensemble_factors_match_their_quadrature(weight, key):
    """The cached ensemble factors equal their quadrature values."""
    from rb5s6s.fiber import TRANSIT_KERNEL_FACTOR, transit_kernel_factor
    assert transit_kernel_factor(weight) == pytest.approx(
        TRANSIT_KERNEL_FACTOR[key], abs=5e-4)


def test_the_speed_weighted_factor_is_not_cutoff_limited():
    """A lower integration limit would bias this branch, so the factor is not cutoff-limited."""
    from rb5s6s.fiber import transit_kernel_factor
    assert transit_kernel_factor("speed") == pytest.approx(0.2422, abs=5e-4)
    assert transit_kernel_factor("speed") < 0.245
