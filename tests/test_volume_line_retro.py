"""Tests for the retro-reflected return beam in rb5s6s.volume_line."""
from __future__ import annotations

import numpy as np
import pytest

from rb5s6s._compat import trapezoid
from rb5s6s.constants import RHO_RETRO, W0_CENTRAL_M
from rb5s6s.linefit import JOINT_Z_RATIO
from rb5s6s.volume_line import GaussianBeam, ReturnBeam, collection_half_window_m, joint_spectrum

DELTA = np.linspace(-40.0, 40.0, 4001)
N_PATH = 4000
T_C = 130.0
S0_MHZ = 2.0
SEED = 11
FORWARD = GaussianBeam(W0_CENTRAL_M)
HW = collection_half_window_m(FORWARD, JOINT_Z_RATIO)


def _centroid(spec: np.ndarray, delta: np.ndarray = DELTA) -> float:
    return float(np.sum(delta * spec) / np.sum(spec))


def _line(retro, *, n_path: int = N_PATH, **extra) -> np.ndarray:
    kw = dict(S0_mhz=S0_MHZ, gamma_hom_mhz=0.0, beam=FORWARD, T_C=T_C, half_window_m=HW, n_path=n_path, seed=SEED,
              delta_mhz=DELTA)
    kw.update(extra)
    return joint_spectrum(retro=retro, **kw)


def _quadrature_mean(a: float = 1.0, m2: float = 1.0, focus_offset_zr: float = 0.0, rho: float = RHO_RETRO,
                     nz: int = 801, nr: int = 4001) -> float:
    """The rate-weighted volume mean of (u_f + rho u_r) / (1 + rho) over the collected column
    for Gaussian beams. The return beam is `a` times wider at its focus, its Rayleigh range is
    divided by `m2` and its focus is `focus_offset_zr` Rayleigh lengths along the axis. There
    is no transverse offset, so the integral is radial.
    """
    w0, zr = FORWARD.w0_m, FORWARD.z_R_m
    z = np.linspace(-HW, HW, nz)[:, None]
    r = np.linspace(0.0, 6.0 * w0, nr)[None, :]
    wf = w0 * np.sqrt(1.0 + (z / zr) ** 2)
    uf = (w0 / wf) ** 2 * np.exp(-2.0 * r ** 2 / wf ** 2)
    wr0, zrr = a * w0, a ** 2 * zr / m2
    wr = wr0 * np.sqrt(1.0 + ((z - focus_offset_zr * zr) / zrr) ** 2)
    ur = (wr0 / wr) ** 2 * np.exp(-2.0 * r ** 2 / wr ** 2) / a ** 2
    rate = uf * ur * 2.0 * np.pi * r
    shift = (uf + rho * ur) / (1.0 + rho)
    num = trapezoid(trapezoid(rate * shift, r[0], axis=1), z[:, 0])
    den = trapezoid(trapezoid(rate, r[0], axis=1), z[:, 0])
    return float(num / den)


# ------------------------------------------------------------------ the field
def test_a_matched_return_is_the_forward_field():
    """A matched return beam has the field of the forward beam."""
    r = ReturnBeam(FORWARD)
    assert r.matched and r.rho == RHO_RETRO
    assert r.registry_terms() == frozenset()
    x = np.linspace(-3.0, 3.0, 13)[:, None] * W0_CENTRAL_M
    y = np.linspace(-2.0, 2.0, 7)[None, :] * W0_CENTRAL_M
    z = 0.4 * FORWARD.z_R_m
    assert np.array_equal(r.u(x, y, z), FORWARD.u(np.sqrt(x ** 2 + y ** 2), np.broadcast_to(z, (13, 7))))


def test_an_imaged_gaussian_return_is_the_gaussian_of_its_image():
    """For a Gaussian forward beam the imaged return is exactly a Gaussian with waist m w0 and
    Rayleigh range m^2 z_R / m2 about the displaced focus, with the peak lowered by m^2 so
    that the power is conserved.
    """
    m, m2, dz, dx = 1.2, 1.5, 1.1e-3, 9e-6
    r = ReturnBeam(FORWARD, magnification=m, m2=m2, focus_offset_m=dz, offset_m=dx)
    assert not r.matched
    assert r.registry_terms() == {"retro_mismatch", "retro_focus_offset", "retro_offset"}
    x = np.linspace(-3.0, 3.0, 25)[:, None, None] * W0_CENTRAL_M
    y = np.linspace(-2.0, 2.0, 9)[None, :, None] * W0_CENTRAL_M
    z = np.linspace(-1.0, 1.0, 11)[None, None, :] * FORWARD.z_R_m
    wr0, zrr = m * W0_CENTRAL_M, m ** 2 * FORWARD.z_R_m / m2
    wr = wr0 * np.sqrt(1.0 + ((z - dz) / zrr) ** 2)
    want = (wr0 / wr) ** 2 / m ** 2 * np.exp(-2.0 * ((x - dx) ** 2 + y ** 2) / wr ** 2)
    np.testing.assert_allclose(r.u(x, y, z), want, rtol=1e-12, atol=0.0)


@pytest.mark.parametrize("kw, match", [
    (dict(rho=0.0), "rho"), (dict(rho=-0.5), "rho"), (dict(rho=float("nan")), "rho"),
    (dict(magnification=0.0), "magnification"), (dict(m2=0.9), "m2"),
    (dict(focus_offset_m=float("nan")), "focus_offset_m"), (dict(offset_m=float("inf")), "offset_m"),
])
def test_a_return_that_cannot_exist_is_refused(kw, match):
    """A return beam with unphysical parameters raises an error."""
    with pytest.raises(ValueError, match=match):
        ReturnBeam(FORWARD, **kw)


# ------------------------------------------------------------------ the line
def test_a_matched_return_reproduces_the_single_field_line():
    """For a clipped beam both paths draw the same atoms (the mixture of the sampler is used in
    both), so a matched return differs from the single-field line only by rounding: 2.4e-16 of
    the peak.
    """
    from rb5s6s.beam_field import ClippedBeam
    cb = ClippedBeam.at_focus(W0_CENTRAL_M)
    delta = np.linspace(-20.0, 20.0, 801)
    kw = dict(S0_mhz=1.0, gamma_hom_mhz=0.0, beam=cb, T_C=T_C, half_window_m=HW, n_path=300, seed=7, delta_mhz=delta)
    one = joint_spectrum(**kw)
    two = joint_spectrum(retro=ReturnBeam(cb), **kw)
    assert np.max(np.abs(two - one)) <= 1e-12 * np.max(np.abs(one))


def test_the_centroid_is_the_rate_weighted_mean_shift():
    """The centroid of the matched line over S0 equals the quadrature (0.6055 and 0.6055 at
    these settings), and a return beam 1.2 times wider lowers it by the ratio given by the
    quadrature (0.8621 and 0.8602).
    """
    q0 = _quadrature_mean()
    matched = _centroid(_line(ReturnBeam(FORWARD)))
    assert matched / S0_MHZ == pytest.approx(q0, rel=0.01)
    wide = _centroid(_line(ReturnBeam(FORWARD, magnification=1.2)))
    assert wide / matched == pytest.approx(_quadrature_mean(a=1.2) / q0, rel=0.015)


def test_the_sign_of_the_returning_focus_is_invisible_on_a_gaussian_focus():
    """For a Gaussian focus and a collected column symmetric about it, a returning focus toward
    the lens and away from it give the same result (a symmetry of the line); both ratios equal
    the quadrature.
    """
    dz = 0.66 * FORWARD.z_R_m
    matched = _centroid(_line(ReturnBeam(FORWARD)))
    up = _centroid(_line(ReturnBeam(FORWARD, focus_offset_m=dz))) / matched
    down = _centroid(_line(ReturnBeam(FORWARD, focus_offset_m=-dz))) / matched
    want = _quadrature_mean(focus_offset_zr=0.66) / _quadrature_mean()
    assert up == pytest.approx(want, rel=0.015)
    assert down == pytest.approx(want, rel=0.015)
    assert up == pytest.approx(down, rel=0.015)


def test_the_homogeneous_widths_carry_the_return_through():
    """The second pass for the widths recomputes the coherent line on its own grid, so a
    parameter that it dropped would give the matched line. A symmetric kernel keeps the
    centroid (to the truncated Lorentzian wing of the grid, about one percent here), and the
    degraded return stays below the matched one.
    """
    wide_r = ReturnBeam(FORWARD, magnification=1.2)
    coh = _centroid(_line(wide_r, n_path=600))
    wide = _centroid(_line(wide_r, n_path=600, gamma_hom_mhz=1.5, sigma_laser_mhz=0.2))
    matched = _centroid(_line(ReturnBeam(FORWARD), n_path=600, gamma_hom_mhz=1.5, sigma_laser_mhz=0.2))
    assert wide == pytest.approx(coh, rel=0.02)
    assert wide < 0.95 * matched


def test_a_table_built_with_a_return_holds_the_two_field_line():
    """`JointTable.build(retro_factory=...)` tabulates the two-field line at every node, so the
    table of the fit and the joint line of the kernel Monte Carlo can use the same return
    beam; the matched default is unchanged.
    """
    from rb5s6s.volume_line import JointTable
    delta = np.linspace(-20.0, 20.0, 401)
    kw = dict(S0_grid=np.array([0.0, 1.0]), w0_grid=np.array([W0_CENTRAL_M]), delta_mhz=delta, m2=1.0, T_C=T_C,
              n_path=200, seed=3, half_window_m=HW)
    wide = JointTable.build(retro_factory=lambda b: ReturnBeam(b, magnification=1.2), **kw)
    g = GaussianBeam(W0_CENTRAL_M, 1.0)
    want = joint_spectrum(S0_mhz=1.0, gamma_hom_mhz=0.0, beam=g, T_C=T_C, half_window_m=HW, n_path=200, seed=3,
                          delta_mhz=delta, retro=ReturnBeam(g, magnification=1.2))
    assert np.array_equal(wide.table[1, 0], want)
    assert not np.allclose(wide.table[1, 0], JointTable.build(**kw).table[1, 0], rtol=1e-6, atol=0.0)


def test_a_two_field_line_needs_every_chord_direction():
    """`coherent_line_from_atoms`, which the kernel Monte Carlo calls with its own atoms, raises
    an error for a two-field line without one chord direction per atom and does not guess
    them.
    """
    from rb5s6s.volume_line import coherent_line_from_atoms, sample_atoms
    w, v, u_b, flux_len, b, z = sample_atoms(np.random.default_rng(1), 20, FORWARD, T_C, HW, return_geometry=True,
                                             force_mixture=True)
    kw = dict(S0_mhz=1.0, beam=FORWARD, w=w, v=v, u_b=u_b, flux_len=flux_len, b_m=b, z_m=z, delta_mhz=DELTA[::10],
              retro=ReturnBeam(FORWARD))
    with pytest.raises(ValueError, match="phi_c"):
        coherent_line_from_atoms(**kw)
    with pytest.raises(ValueError, match="phi_c"):
        coherent_line_from_atoms(phi_c=np.zeros(3), **kw)
    assert np.all(np.isfinite(coherent_line_from_atoms(phi_c=np.zeros(20), **kw)))
