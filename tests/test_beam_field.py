"""Closure tests for the clipped, focused beam field (rb5s6s/beam_field.py)."""
from __future__ import annotations

import ast
import math
import textwrap
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import brentq

from rb5s6s import constants as K
from rb5s6s import lineshape as L
from rb5s6s.beam_field import (ClippedBeam, axial_half_intensity_depth_m,
                               clipped_transit_fwhm_mhz, mode_weights_for_m2)
from rb5s6s.fullmodel import transit_collection_factor

ROOT = Path(__file__).resolve().parents[1]

LAM = K.LAMBDA_LASER_M
F = K.DRIVE_LENS_F_M


def _q_out(z_m: float, w_in_m: float, f_m: float = F, lam_m: float = LAM, d_ap_m: float = 0.0) -> complex:
    """Q out."""
    zR_in = math.pi * w_in_m ** 2 / lam_m
    q_in = 1j * zR_in
    A = -z_m / f_m
    B = f_m + z_m * (1.0 - d_ap_m / f_m)
    C = -1.0 / f_m
    D = 1.0 - d_ap_m / f_m
    return (A * q_in + B) / (C * q_in + D)


def _focused_gaussian_reference(w_in_m: float, f_m: float = F, lam_m: float = LAM):
    """(w0, zR, z0): the EXACT focused-Gaussian waist radius, Rayleigh range and shift (z0,
    measured from the paraxial z = f plane) for a collimated input of radius w_in_m. w(z) = w0
    sqrt(1 + ((z - z0)/zR)^2) then holds exactly (standard Gaussian-beam propagation from the
    TRUE waist).
    """
    z0 = brentq(lambda z: _q_out(z, w_in_m, f_m, lam_m).real, -0.2 * f_m, 0.2 * f_m)
    w0 = math.sqrt(-lam_m / (math.pi * (1.0 / _q_out(z0, w_in_m, f_m, lam_m)).imag))
    zR = math.pi * w0 ** 2 / lam_m
    return w0, zR, z0


# ---------------------------------------------------------------------------------------------
# (a) the Gaussian limit: a bore far wider than the beam
# ---------------------------------------------------------------------------------------------

def test_unclipped_limit_matches_the_focused_gaussian_to_1e3():
    """Unclipped limit matches the focused gaussian to 1e3."""
    w_in = 2.0e-3
    a_m = 20e-3
    beam = ClippedBeam(w_in_m=w_in, a_m=a_m, n_z=61, n_xi=140, n_rho=500, z_span_zr=3.0)
    w0, zR, z0 = _focused_gaussian_reference(w_in)

    # the beam's own reading of its focus agrees with the closed-form focused-Gaussian waist
    assert beam.actual_focus_m() == pytest.approx(w0 * math.sqrt(1.0 + (z0 / zR) ** 2), rel=1e-3)

    for z in np.linspace(-3.0 * zR, 3.0 * zR, 25):
        got_w = beam.w(float(z))
        exp_w = w0 * math.sqrt(1.0 + ((z - z0) / zR) ** 2)
        assert got_w == pytest.approx(exp_w, rel=1e-3), f"w(z) at z={z:.4e}"

    for z in np.linspace(-3.0 * zR, 3.0 * zR, 9):
        wz = w0 * math.sqrt(1.0 + ((z - z0) / zR) ** 2)
        for frac in (0.0, 0.4, 0.8, 1.2):
            b = frac * wz
            u_exp = (w0 / wz) ** 2 * math.exp(-2.0 * b ** 2 / wz ** 2)
            u_got = beam.u(float(b), float(z))
            assert u_got == pytest.approx(u_exp, rel=1e-3, abs=1e-8), f"u(b,z) at z={z:.4e}, b={b:.4e}"


def test_unclipped_limit_plant_a_narrowed_bore_breaks_it():
    """Narrowing the SAME beam's bore to something the input actually feels must break the match
    above -- otherwise the test is not sensitive to clipping at all, and the a_m = 20 mm
    choice above would be unverified as 'wide enough' rather than known to be.
    """
    w_in = 2.0e-3
    a_m_tight = 1.0 * w_in  # transmits exp(-2) ~ 13.5% of the power: clipping obviously matters
    beam = ClippedBeam(w_in_m=w_in, a_m=a_m_tight, n_z=21, n_xi=140, n_rho=600, z_span_zr=2.0)
    w0, zR, z0 = _focused_gaussian_reference(w_in)
    rel = abs(beam.actual_focus_m() / (w0 * math.sqrt(1.0 + (z0 / zR) ** 2)) - 1.0)
    assert rel > 1e-2, "a bore of one input radius should visibly widen the focus past the unclipped reading"


# ---------------------------------------------------------------------------------------------
# (b) the on-axis focal factor per recorded watt against lineshape.aperture_onaxis_factor_actual
# ---------------------------------------------------------------------------------------------

def test_onaxis_factor_matches_the_packages_own_closed_form():
    """Onaxis factor matches the packages own closed form."""
    beam = ClippedBeam(w_in_m=2.46e-3, n_z=31, n_xi=140, n_rho=700, z_span_zr=4.0)   # 21 misses the table's bound
    w_act = beam.actual_focus_m()
    assert w_act == pytest.approx(42.42e-6, rel=2e-3)

    ratio = beam.onaxis_per_watt() / (2.0 / (math.pi * w_act ** 2))
    reference = L.aperture_onaxis_factor_actual(w_act)
    assert reference == pytest.approx(0.8897, rel=2e-3)
    assert ratio == pytest.approx(reference, rel=5e-3)


def test_onaxis_factor_plant_the_free_focus_convention_disagrees():
    """Comparing against `aperture_onaxis_factor` (the UNCLIPPED-FOCUS convention, its other
    column, 0.716 at the free focus of a 42.4 um-reading input) must NOT match -- otherwise
    the test above would pass by coincidence rather than by reading the actual-focus
    convention.
    """
    beam = ClippedBeam(w_in_m=2.46e-3, n_z=31, n_xi=140, n_rho=700, z_span_zr=4.0)   # 21 misses the table's bound
    w_act = beam.actual_focus_m()
    ratio = beam.onaxis_per_watt() / (2.0 / (math.pi * w_act ** 2))
    wrong_reference = L.aperture_onaxis_factor(w_act)  # the free-focus convention, the OTHER number
    assert abs(ratio / wrong_reference - 1.0) > 0.1


# ---------------------------------------------------------------------------------------------
# (c) the floor: the actual focus tends to the Airy asymptote as the input radius grows
# ---------------------------------------------------------------------------------------------

def test_actual_focus_tends_to_the_uniform_illumination_floor():
    """The EXACT w_in -> infinity limit (uniform illumination over the bore, `w_in_m=inf`, no
    Gaussian apodisation at all -- a separate code path in `_mode_input_amplitude`, not a
    large but finite w_in) gives the geometric floor this bore, lens and wavelength can make.
    """
    floor_beam = ClippedBeam(w_in_m=math.inf, n_z=11, n_xi=300, n_rho=1200, z_span_zr=2.0, interp_tol=8e-3)
    floor = floor_beam.actual_focus_m()
    assert floor == pytest.approx(40.85e-6, rel=1e-2)

    readings = []
    for w_in in (2.0e-3, 8.0e-3, 20.0e-3, 40.0e-3):
        beam = ClippedBeam(w_in_m=w_in, n_z=11, n_xi=300, n_rho=1200, z_span_zr=2.0, interp_tol=8e-3)
        readings.append(beam.actual_focus_m())
    # monotonically decreasing toward the floor, and every one of them above it
    assert all(a > b for a, b in zip(readings, readings[1:])), readings
    assert all(r > floor for r in readings), readings
    assert readings[-1] == pytest.approx(floor, rel=5e-3)


def test_floor_plant_a_much_wider_bore_lowers_it():
    """A wider bore must permit a tighter focus (a genuinely different floor) -- otherwise 'the
    floor' above could be an artefact fixed by some other constant in the module rather than a
    real function of the aperture.
    """
    a_wide = 2.0 * K.EOM_APERTURE_RADIUS_M
    floor_default = ClippedBeam(w_in_m=math.inf, n_z=11, n_xi=300, n_rho=1200, z_span_zr=2.0,
                                interp_tol=8e-3).actual_focus_m()
    floor_wide = ClippedBeam(w_in_m=math.inf, a_m=a_wide, n_z=11, n_xi=300, n_rho=1200, z_span_zr=2.0,
                             interp_tol=8e-3).actual_focus_m()
    assert floor_wide < 0.6 * floor_default


@pytest.mark.slow
def test_axial_half_intensity_depth_reproduces_the_reviewer_reading():
    """`axial_half_intensity_depth_m` is the ONE-SIDED depth."""
    beam = ClippedBeam(w_in_m=2.46e-3, n_z=81, n_xi=140, n_rho=900, z_span_zr=3.0, interp_tol=8e-3)
    depth_clipped = axial_half_intensity_depth_m(beam, n_scan=800)

    w_act = beam.actual_focus_m()
    w_in_matched = LAM * F / (math.pi * w_act)  # the unclipped input giving this same reading
    beam_gauss = ClippedBeam(w_in_m=w_in_matched, a_m=20e-3, n_z=81, n_xi=140, n_rho=900,
                             z_span_zr=3.0, interp_tol=8e-3)
    depth_gauss = axial_half_intensity_depth_m(beam_gauss, n_scan=800)

    assert depth_gauss == pytest.approx(5.69e-3, rel=5e-3)
    assert depth_gauss == pytest.approx(math.pi * w_act ** 2 / LAM, rel=5e-3)  # = zR at that reading, closed form

    assert depth_clipped == pytest.approx(8.84e-3, rel=3e-2), (
        f"this module's converged reading is {depth_clipped * 1e3:.4f} mm against a "
        f"~8.84 mm; see the report for the "
        f"reading, not a hidden pass/fail")


@pytest.mark.slow
def test_axial_depth_plant_a_much_wider_bore_recovers_the_gaussian_answer():
    """With the bore opened far past where it clips (as in test (a)), the clipped-geometry call
    must reproduce the SAME Gaussian depth as the matched-input Gaussian reference above --
    otherwise `axial_half_intensity_depth_m` could be reading some property of the tabulation
    grid rather than of the beam.
    """
    w_in = 2.0e-3
    a_wide = 20e-3
    beam_open = ClippedBeam(w_in_m=w_in, a_m=a_wide, n_z=81, n_xi=140, n_rho=900, z_span_zr=3.0,
                            interp_tol=8e-3)
    depth_open = axial_half_intensity_depth_m(beam_open, n_scan=800)
    w0, zR, z0 = _focused_gaussian_reference(w_in)
    assert depth_open == pytest.approx(zR, rel=5e-3)


# ---------------------------------------------------------------------------------------------
# (e) M2 > 1 without the bore: the second-moment radius follows the standard embedded-Gaussian law
# ---------------------------------------------------------------------------------------------

def test_m2_mixture_second_moment_follows_the_standard_law():
    """M2 mixture second moment follows the standard law."""
    w_in = 2.0e-3
    a_m = 20e-3
    m2 = 1.4
    beam = ClippedBeam(w_in_m=w_in, a_m=a_m, m2=m2, n_z=31, n_xi=200, n_rho=500, z_span_zr=2.0)

    w0_fund, zR_fund, z0 = _focused_gaussian_reference(w_in)
    w0_mix = w0_fund * math.sqrt(m2)

    assert beam.second_moment_radius_m(z0) == pytest.approx(w0_mix, rel=1e-3)
    for mult in (-2.0, -1.0, -0.5, 0.5, 1.0, 2.0):
        z = z0 + mult * zR_fund
        got = beam.second_moment_radius_m(z)
        exp = w0_mix * math.sqrt(1.0 + ((z - z0) * m2 * LAM / (math.pi * w0_mix ** 2)) ** 2)
        assert got == pytest.approx(exp, rel=1e-3), f"second_moment_radius_m at z={z:.4e}"


def test_m2_one_reduces_to_the_plain_gaussian():
    """M2 one reduces to the plain gaussian."""
    assert mode_weights_for_m2(1.0) == ((0, 1.0),)
    beam = ClippedBeam(w_in_m=2.0e-3, a_m=20e-3, m2=1.0, n_z=21, n_xi=140, n_rho=500, z_span_zr=2.0)
    assert beam.second_moment_radius_m(0.0) == pytest.approx(beam.w(0.0), rel=1e-3)


def test_m2_mixture_weights_hit_the_requested_m2_exactly():
    """PLANT / direct check of `mode_weights_for_m2`: the power-weighted sum of (2p+1) over the
    returned modes equals the requested M2 for a spread of targets, including one exactly on a
    mode boundary (m2 = 3.0, where p1 = 1 and c = 1 -- the pure p=1 mode, no p=0 admixture at
    all).
    """
    for target in (1.0, 1.2, 1.4, 2.0, 3.0, 4.7):
        modes = mode_weights_for_m2(target)
        total_weight = sum(w for _, w in modes)
        total_m2 = sum(w * (2 * p + 1) for p, w in modes)
        assert total_weight == pytest.approx(1.0, abs=1e-9)
        assert total_m2 == pytest.approx(target, abs=1e-9)
    with pytest.raises(ValueError):
        mode_weights_for_m2(0.5)  # M2 below 1 is not a physical beam-quality factor


def test_the_clipped_focus_reproduces_urey_2004_table_2_at_the_benchs_truncation_ratio():
    """5: Urey 2004's Table 2 (Urey 2004; valid for a Fresnel number of at least 5 and f# above
    2, where the bench has 15.1 and 50) gives, at a truncation ratio w/a = 1.64 with the
    aperture in the lens's front focal plane (d = f), a 1/e^2 focal radius of 42.07 um and a
    Strehl-0.5 depth of 8.81 mm.
    """
    kw = dict(n_z=81, n_xi=140, n_rho=900, z_span_zr=3.0, interp_tol=8e-3)
    beam = ClippedBeam(w_in_m=2.46e-3, d_ap_m=F, **kw)
    assert beam.actual_focus_m() == pytest.approx(42.07e-6, rel=1e-2)
    assert axial_half_intensity_depth_m(beam, n_scan=800) == pytest.approx(8.81e-3, rel=1e-2)
    wide = ClippedBeam(w_in_m=2.46e-3, a_m=20e-3, d_ap_m=F, **kw)
    assert wide.actual_focus_m() == pytest.approx(LAM * F / (math.pi * 2.46e-3), rel=1e-2)
    assert wide.actual_focus_m() != pytest.approx(42.07e-6, rel=0.3)
    assert axial_half_intensity_depth_m(wide, n_scan=800) != pytest.approx(8.81e-3, rel=0.3)


# --------------------------------------------------------------------- the chords' fast path and the focus
def test_u_fast_is_u_within_the_tables_tolerance_and_ends_where_the_table_ends():
    """`u_fast` (the Monte Carlo's chords) is `u` inside the table, zero beyond the tabulated
    radius (never the edge value, which along a chord would be a constant tail), and a refusal
    outside the tabulated z window, as `u` refuses.
    """
    b = ClippedBeam(w_in_m=2.46e-3)
    rng = np.random.default_rng(5)
    z = rng.uniform(b._z_nodes[0], b._z_nodes[-1], 300)
    r = rng.uniform(0.0, 0.95 * b.xi_max, 300) * b._r_scale(z)
    assert np.max(np.abs(b.u_fast(r, z) - np.asarray(b.u(r, z)))) < 1e-12
    far = 1.01 * b.xi_max * b._r_scale(np.array([0.0]))
    assert float(b.u_fast(far, np.array([0.0]))[0]) == 0.0
    with pytest.raises(ValueError):
        b.u_fast(np.array([0.0]), np.array([2.0 * b._z_nodes[-1]]))


def test_at_focus_builds_the_beam_that_reads_the_asked_waist():
    """`ClippedBeam.at_focus` finds the input radius whose actual focus is the waist asked for
    (the bench's calculated 42.38 um reads a 2.49 mm input), and refuses a waist below the
    bore's floor.
    """
    b = ClippedBeam.at_focus(K.W0_BORE_CALC_M)   # the 2.49 mm input is the CALCULATION's, not the 43 um ansatz's
    assert b.actual_focus_m() == pytest.approx(K.W0_BORE_CALC_M, rel=1e-4)
    assert 2.3e-3 < b.w_in_m < 2.7e-3
    with pytest.raises(ValueError, match="floor"):
        ClippedBeam.at_focus(39.0e-6)


def test_clipped_transit_fwhm_mhz_with_no_beam_reproduces_the_free_space_formula():
    """`beam=None` (the default) must return exactly the old Gaussian-only number,
    `transit_fwhm_from_w0(...) * transit_collection_factor(...)`, to the bit: a caller who
    never names a beam is unaffected by this function existing.
    """
    w0_m, m2, T_C = 44.0e-6, 1.0, 130.0
    old = K.transit_fwhm_from_w0(w0_m, T_C, isotope=87) * transit_collection_factor(w0_m, m2)
    assert clipped_transit_fwhm_mhz(w0_m, m2, T_C, isotope=87, beam=None) == old
    assert clipped_transit_fwhm_mhz(w0_m, m2, T_C, isotope=87) == old


def test_clipped_transit_fwhm_mhz_applies_f374s_correction_for_a_clipped_beam():
    """Clipped transit fwhm mhz applies f374s correction for a clipped beam."""
    w0_m, m2, T_C = K.W0_CENTRAL_M, 1.0, 130.0
    old = K.transit_fwhm_from_w0(w0_m, T_C, isotope=87) * transit_collection_factor(w0_m, m2)
    beam = ClippedBeam.at_focus(w0_m, m2=m2)
    new = clipped_transit_fwhm_mhz(w0_m, m2, T_C, isotope=87, beam=beam)
    assert new > old
    assert new / old == pytest.approx(1.0, abs=0.1)   # a few per cent, never a large multiple
    assert new / old != pytest.approx(1.0, abs=1e-6)  # but genuinely not one either


@pytest.mark.slow
def test_the_clipped_transit_takes_m2_through_the_beam_alone():
    """Near the bore's floor the aperture erases the input's M2, the clipped beam reads the same
    radius along z at M2 = 1 and 3, and the kernel Monte Carlo's transit is the same at both;
    so is this function's.
    """
    w0_m, T_C = 42.0e-6, 130.0
    got = {m2: clipped_transit_fwhm_mhz(w0_m, m2, T_C, isotope=87, beam=ClippedBeam.at_focus(w0_m, m2=m2))
           for m2 in (1.0, 3.0)}
    assert got[3.0] == pytest.approx(got[1.0], rel=2e-3)
    b3 = ClippedBeam.at_focus(w0_m, m2=3.0)
    from rb5s6s.fullmodel import collection_z_ratio_m2
    zr = collection_z_ratio_m2(w0_m, 3.0)
    hw = zr * math.pi * w0_m ** 2 / (3.0 * K.LAMBDA_LASER_M)
    from rb5s6s.beam_field import _FreeGaussianBeam, effective_transit_radius
    retired = (K.transit_fwhm_from_w0(w0_m, T_C, isotope=87) * transit_collection_factor(w0_m, 3.0)
               * effective_transit_radius(_FreeGaussianBeam(w0_m, 3.0), hw) / effective_transit_radius(b3, hw))
    assert retired < 0.98 * got[1.0]


def _calls_name(source: str, name: str) -> bool:
    """Whether `source` (a function or method body, any indentation) contains a Call to something
    named `name`, bare (`name(...)`, after a `from ... import name`) or through an attribute
    (`BF.name(...)`).
    """
    tree = ast.parse(textwrap.dedent(source))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id == name:
                return True
            if isinstance(f, ast.Attribute) and f.attr == name:
                return True
    return False


