"""Line-shape kernels (natural, collisional, laser, transit, light shift), the separable
approximation (a composite of independent kernels), and the pieces used by the atom-by-atom line.
"""

from __future__ import annotations

from typing import Callable

import numpy as np

from ._compat import trapezoid
from .constants import (GAMMA_NAT_HZ, DELTA_ALPHA_AU, ATOMIC_POLARIZABILITY_SI,
                        EPS0_F_PER_M, C_M_PER_S, H_PLANCK_JS, LAMBDA_LASER_M)


RAMP_SIDE = +1.0


def ramp_mean_over_s0() -> float:
    """The triangle's mean in units of s0: +2/3 on the blue side, -2/3 on the red."""
    return RAMP_SIDE * 2.0 / 3.0


def ramp_mu3(s0: float) -> float:
    """The triangle's third moment: -s0^3/135 on the blue side and its opposite on the red."""
    return -RAMP_SIDE * float(s0) ** 3 / 135.0


# ---------------------------------------------------------------------------
# elementary profiles (all area-normalized to 1, argument nu in MHz)
# ---------------------------------------------------------------------------

GRID_STEPS_PER_KERNEL = 12.0
"""Grid steps per FWHM of the narrowest component of the numerical line."""

GRID_STEP_FLOOR_MHZ = 1e-3
"""Lower limit of the grid step (MHz), so that a vanishing kernel width cannot enlarge the grid."""


def lorentzian(nu: np.ndarray, fwhm: float) -> np.ndarray:
    """Area-normalized Lorentzian of full width at half maximum `fwhm`."""
    hwhm = 0.5 * fwhm
    return (hwhm / np.pi) / (nu ** 2 + hwhm ** 2)


def gaussian(nu: np.ndarray, fwhm: float) -> np.ndarray:
    """Area-normalized Gaussian of FWHM `fwhm`."""
    sigma = fwhm / (2.0 * np.sqrt(2.0 * np.log(2.0)))
    return np.exp(-0.5 * (nu / sigma) ** 2) / (sigma * np.sqrt(2.0 * np.pi))


def two_sided_exponential(nu: np.ndarray, fwhm: float) -> np.ndarray:
    """Area-normalized symmetric two-sided exponential exp(-|nu|/b), whose FWHM is 2*b*ln2."""
    b = fwhm / (2.0 * np.log(2.0))
    return np.exp(-np.abs(nu) / b) / (2.0 * b)


def stark_ramp(nu: np.ndarray, s0: float) -> np.ndarray:
    """Signal-weighted AC-Stark shift distribution: a triangular ramp with density f(s) proportional
    to s on s in [0, s0] (blue shifts), area-normalized on the grid.
    """
    dnu = nu[1] - nu[0]
    out = np.zeros_like(nu)
    if s0 <= 0:
        out[np.argmin(np.abs(nu))] = 1.0 / dnu
        return out
    # exact integral of f(s) = 2 s / s0^2 over each grid cell intersected with the support
    # [0, s0]:  F([a,b]) = (b^2 - a^2)/s0^2
    lo = np.clip(nu - 0.5 * dnu, 0.0, s0)
    hi = np.clip(nu + 0.5 * dnu, 0.0, s0)
    w = (hi ** 2 - lo ** 2) / s0 ** 2          # >= 0, sums to exactly 1
    # first-moment correction: move a small mass between adjacent nodes so that the discrete
    # mean is exactly +(2/3) s0 (sub-grid shift information)
    mean = float(np.sum(nu * w))
    target = +(2.0 / 3.0) * s0
    j = int(np.argmax(w))
    eps = (mean - target) / dnu   # >0: move eps redward; <0: move |eps| blueward
    if 0.0 <= eps <= w[j] and j >= 1:
        w[j] -= eps
        w[j - 1] += eps
    elif eps < 0.0 and (-eps) <= w[j] and j + 1 < len(w):
        w[j] += eps
        w[j + 1] -= eps
    return w / dnu


def aperture_onaxis_factor(w0_m: float, a_m: float = None, f_m: float = None,
                           lam_m: float = LAMBDA_LASER_M) -> float:
    """On-axis focal intensity per recorded watt of a Gaussian beam clipped by a circular bore of
    radius `a_m` in front of a lens of focal length `f_m`, relative to the unclipped beam.

    The beam has waist `w0_m` at the focus without clipping.
    """
    from .constants import EOM_APERTURE_RADIUS_M, DRIVE_LENS_F_M
    a = EOM_APERTURE_RADIUS_M if a_m is None else float(a_m)
    f = DRIVE_LENS_F_M if f_m is None else float(f_m)
    w0 = np.asarray(w0_m, dtype=float)
    w = float(lam_m) * f / (np.pi * w0)
    x = a * a / (w * w)
    out = (1.0 - np.exp(-x)) ** 2 / (1.0 - np.exp(-2.0 * x))
    return float(out) if out.ndim == 0 else out


_SPREAD_EXACT_MAX = 64
_SPREAD_NODES = 257
_SPREAD_INTERP_TOL = 1e-6


def aperture_spread_factor(w0_m: float, a_m: float = None, f_m: float = None,
                           lam_m: float = LAMBDA_LASER_M,
                           n_r: int = 1200, n_rho: int = 600) -> float:
    """Ratio of the spread of the focal intensity of the clipped beam to that of the open beam.

    The spread is sqrt(m4/m2 - (m3/m2)^2) with m_k the integral of I^k over the focal plane.
    `w0_m` is the focus waist of the unclipped beam (meters); an array is accepted. For large
    arrays the factor is interpolated between nodes, with the interpolation error checked.
    """
    from scipy.special import j0
    if np.ndim(w0_m) > 0:
        w = np.asarray(w0_m, dtype=float)
        if w.size <= _SPREAD_EXACT_MAX:
            return np.array([aperture_spread_factor(float(x), a_m, f_m, lam_m, n_r, n_rho)
                             for x in w])
        lo, hi = float(w.min()), float(w.max())
        if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
            return np.full(w.shape, aperture_spread_factor(lo, a_m, f_m, lam_m, n_r, n_rho))
        nodes = np.linspace(lo, hi, _SPREAD_NODES)
        vals = np.array([aperture_spread_factor(float(x), a_m, f_m, lam_m, n_r, n_rho)
                         for x in nodes])
        for frac in (0.25, 0.5, 0.75):
            x = lo + frac * (hi - lo)
            exact = aperture_spread_factor(x, a_m, f_m, lam_m, n_r, n_rho)
            got = float(np.interp(x, nodes, vals))
            if abs(got - exact) > _SPREAD_INTERP_TOL:
                raise ValueError(
                    f"aperture_spread_factor: interpolation over [{lo:.3e}, {hi:.3e}] missed its "
                    f"tolerance at w0={x:.3e} ({got:.6f} against {exact:.6f}); increase "
                    f"_SPREAD_NODES or call the function for one waist at a time")
        return np.interp(w, nodes, vals)
    from .constants import EOM_APERTURE_RADIUS_M, DRIVE_LENS_F_M
    a = EOM_APERTURE_RADIUS_M if a_m is None else float(a_m)
    f = DRIVE_LENS_F_M if f_m is None else float(f_m)
    w_in = float(lam_m) * f / (np.pi * float(w0_m))
    k = 2.0 * np.pi / float(lam_m)
    rho = np.linspace(0.0, 4.0 * max(float(w0_m), 0.41 * float(lam_m) * f / a), n_rho)

    def _spread(rmax):
        r = np.linspace(0.0, rmax, n_r)
        E = np.array([trapezoid(np.exp(-r * r / w_in ** 2) * j0(k * r * p / f) * r, r) for p in rho])
        I = E * E
        P_T = (f / k) ** 2 * (np.pi * w_in ** 2 / 2.0) * (1.0 - np.exp(-2.0 * rmax ** 2 / w_in ** 2))
        I = I / P_T
        # The on-axis peak is compared with its closed form, (1 - e^-x)^2 / (1 - e^-2x) of the
        # open peak, x = rmax^2 / w_in^2. A quadrature that misses it raises an error.
        x = rmax ** 2 / w_in ** 2
        peak_exact = (w_in ** 2 / 2.0) ** 2 * (1.0 - np.exp(-x)) ** 2 / P_T
        if abs(float(I[0]) / peak_exact - 1.0) > 1e-3:
            raise ValueError(f"aperture_spread_factor: the focal peak {float(I[0]):.6e} misses "
                             f"its closed form {peak_exact:.6e} by more than 1e-3 at "
                             f"w0={float(w0_m):.3e}; increase n_r")
        m2 = trapezoid(I ** 2 * 2.0 * np.pi * rho, rho)
        m3 = trapezoid(I ** 3 * 2.0 * np.pi * rho, rho)
        m4 = trapezoid(I ** 4 * 2.0 * np.pi * rho, rho)
        return float(np.sqrt(m4 / m2 - (m3 / m2) ** 2)), float(I[0])

    s_clip, _ = _spread(a)
    s_open, _ = _spread(6.0 * w_in)
    return s_clip / s_open


#: Input-radius node grid shared with `_actual_spread_table` below. The same nodes serve the
#: table of the spread factor at the actual focus waist and the on-axis table.
_ACTUAL_ONAXIS_W_IN_LO_M = 0.1e-3
_ACTUAL_ONAXIS_W_IN_HI_M = 15e-3
_ACTUAL_ONAXIS_N_NODES = 80
_ACTUAL_ONAXIS_INTERP_TOL = 1e-3


def _actual_focus_quadrature(w_in_m: float, a_m: float, f_m: float, lam_m: float,
                             n_r: int, n_rho: int) -> tuple:
    """Actual 1/e^2 focus radius of the clipped beam and its on-axis intensity ratio.

    The radius is where the focal intensity first falls to 1/e^2 of its on-axis value, found by
    linear interpolation between the bracketing radial samples. Returns the radius and the ratio
    of the on-axis intensity per watt to that of a Gaussian with the same radius.
    """
    from scipy.special import j0
    k = 2.0 * np.pi / lam_m
    w_free = lam_m * f_m / (np.pi * w_in_m)
    rho_max = max(6.0 * w_free, 250e-6)
    r = np.linspace(0.0, a_m, n_r)
    rho = np.linspace(0.0, rho_max, n_rho)
    field = np.array([trapezoid(np.exp(-r * r / w_in_m ** 2) * j0(k * r * p / f_m) * r, r) for p in rho])
    p_transmitted = (f_m / k) ** 2 * (np.pi * w_in_m ** 2 / 2.0) * (1.0 - np.exp(-2.0 * a_m * a_m / w_in_m ** 2))
    inten = field ** 2 / p_transmitted
    i0 = float(inten[0])
    below = np.nonzero(inten <= i0 * np.exp(-2.0))[0]
    if not below.size or below[0] == 0:
        raise ValueError(f"_actual_focus_quadrature: rho_max={rho_max:.3e} did not reach the "
                         f"1/e^2 crossing at w_in={w_in_m:.3e}; increase rho_max")
    j = int(below[0])
    w_act = float(np.interp(i0 * np.exp(-2.0), [inten[j], inten[j - 1]], [rho[j], rho[j - 1]]))
    g_peak_same_reading = 2.0 / (np.pi * w_act ** 2)     # Gaussian peak, same radius
    return w_act, float(i0 / g_peak_same_reading)


_CLIPPED_FOCUS_BOUNDS_CACHE: dict = {}


def _clipped_focus_bounds(a_m: float, f_m: float, lam_m: float, m2: float) -> tuple:
    """Focus floor (m), on-axis ratio at the floor and focus ceiling (m) of the clipped beam.

    A higher M2 raises the diffraction-limited floor: a beam with M2 > 1 cannot be focused as
    tightly as a diffraction-limited one through the same bore. The bounds are therefore cached
    per (a, f, lam, m2).
    """
    key = (float(a_m), float(f_m), float(lam_m), float(m2))
    cached = _CLIPPED_FOCUS_BOUNDS_CACHE.get(key)
    if cached is not None:
        return cached
    from .beam_field import ClippedBeam
    floor_beam = ClippedBeam(w_in_m=3e-2, a_m=a_m, f_m=f_m, lam_m=lam_m, m2=m2)
    ceiling = ClippedBeam(w_in_m=2e-4, a_m=a_m, f_m=f_m, lam_m=lam_m, m2=m2).actual_focus_m()
    floor = floor_beam.actual_focus_m()
    floor_ratio = float(floor_beam.onaxis_per_watt() / (2.0 / (np.pi * floor ** 2)))
    out = (float(floor), floor_ratio, float(ceiling))
    _CLIPPED_FOCUS_BOUNDS_CACHE[key] = out
    return out


def _aperture_onaxis_factor_actual_one(w_act_m: float, a_m: float, f_m: float, lam_m: float,
                                       clamp_floor: bool, m2: float) -> float:
    """On-axis intensity factor of the clipped beam at one actual focus waist `w_act_m`.

    Below the focus floor of the bore a ValueError is raised, or the floor value is returned
    if `clamp_floor` is set. Above the ceiling the factor is 1.
    """
    from .beam_field import ClippedBeam
    floor, floor_ratio, ceiling = _clipped_focus_bounds(a_m, f_m, lam_m, m2)
    w = float(w_act_m)
    if w < floor:
        if not clamp_floor:
            raise ValueError(
                f"aperture_onaxis_factor_actual: {w * 1e6:.3f} um is below this bore's floor at "
                f"m2={m2:g} ({floor * 1e6:.3f} um at a={a_m * 1e3:.2f} mm, f={f_m * 1e3:.0f} mm); no "
                f"input radius through this aperture focuses that tightly")
        return floor_ratio
    if w > ceiling:
        return 1.0
    beam = ClippedBeam.at_focus(w, a_m=a_m, f_m=f_m, lam_m=lam_m, m2=m2)
    return float(beam.onaxis_per_watt() / (2.0 / (np.pi * w ** 2)))


def aperture_onaxis_factor_actual(w_act_m: float, a_m: float = None, f_m: float = None,
                                  lam_m: float = LAMBDA_LASER_M, clamp_floor: bool = False,
                                  m2: float = 1.0) -> float:
    """On-axis focal intensity per recorded watt of the clipped beam relative to a Gaussian of
    the same actual focus waist `w_act_m` (a scalar or an array).

    A waist below the floor of the bore at beam quality `m2` raises ValueError, or returns the
    value at the floor if `clamp_floor` is set.
    """
    from .constants import EOM_APERTURE_RADIUS_M, DRIVE_LENS_F_M
    a = EOM_APERTURE_RADIUS_M if a_m is None else float(a_m)
    f = DRIVE_LENS_F_M if f_m is None else float(f_m)
    lam = float(lam_m)
    m2f = float(m2)
    w_act = np.asarray(w_act_m, dtype=float)
    if w_act.ndim == 0:
        return _aperture_onaxis_factor_actual_one(float(w_act), a, f, lam, clamp_floor, m2f)
    out = np.array([_aperture_onaxis_factor_actual_one(float(w), a, f, lam, clamp_floor, m2f)
                    for w in w_act.ravel()])
    return out.reshape(w_act.shape)


_ACTUAL_SPREAD_TABLE_CACHE: dict = {}
_ACTUAL_SPREAD_INTERP_TOL = 2e-3


def _actual_spread_table(a_m: float, f_m: float, lam_m: float) -> tuple:
    """Table of the spread factor against the actual focus waist, built on the input-radius
    nodes that the on-axis table uses, so that both tables have the same floor.
    """
    key = (float(a_m), float(f_m), float(lam_m))
    cached = _ACTUAL_SPREAD_TABLE_CACHE.get(key)
    if cached is not None:
        return cached
    w_in_nodes = np.geomspace(_ACTUAL_ONAXIS_W_IN_LO_M, _ACTUAL_ONAXIS_W_IN_HI_M, _ACTUAL_ONAXIS_N_NODES)
    w_act = np.empty(_ACTUAL_ONAXIS_N_NODES)
    ratio = np.empty(_ACTUAL_ONAXIS_N_NODES)
    for i, w_in in enumerate(w_in_nodes):
        w_act_i, _ = _actual_focus_quadrature(float(w_in), a_m, f_m, lam_m, n_r=500, n_rho=900)
        w_free = lam_m * f_m / (np.pi * float(w_in))
        ratio_i = float(aperture_spread_factor(w_free, a_m, f_m, lam_m)) * (w_act_i / w_free) ** 2
        w_act[i], ratio[i] = w_act_i, ratio_i
    order = np.argsort(w_act)
    w_act, ratio = w_act[order], ratio[order]
    for frac in (0.15, 0.5, 0.85):
        idx = int(frac * (_ACTUAL_ONAXIS_N_NODES - 1))
        w_in = float(w_in_nodes[idx])
        w_act_exact, _ = _actual_focus_quadrature(w_in, a_m, f_m, lam_m, n_r=1200, n_rho=2000)
        w_free_exact = lam_m * f_m / (np.pi * w_in)
        ratio_exact = (float(aperture_spread_factor(w_free_exact, a_m, f_m, lam_m))
                      * (w_act_exact / w_free_exact) ** 2)
        got = float(np.interp(w_act_exact, w_act, ratio))
        if abs(got - ratio_exact) > _ACTUAL_SPREAD_INTERP_TOL:
            raise ValueError(
                f"aperture_spread_factor_actual: interpolation over [{w_act[0]:.3e}, {w_act[-1]:.3e}] "
                f"missed its tolerance at w_act={w_act_exact:.3e} ({got:.6f} against "
                f"{ratio_exact:.6f}), increase _ACTUAL_ONAXIS_N_NODES")
    _ACTUAL_SPREAD_TABLE_CACHE[key] = (w_act, ratio)
    return w_act, ratio


def aperture_spread_factor_actual(w_act_m: float, a_m: float = None, f_m: float = None,
                                  lam_m: float = LAMBDA_LASER_M, clamp_floor: bool = False) -> float:
    """Spread factor of the clipped beam as a function of its actual focus waist `w_act_m`.

    Interpolated from a table. A waist below the floor of the bore raises ValueError, or is
    raised to the floor if `clamp_floor` is set.
    """
    from .constants import EOM_APERTURE_RADIUS_M, DRIVE_LENS_F_M
    a = EOM_APERTURE_RADIUS_M if a_m is None else float(a_m)
    f = DRIVE_LENS_F_M if f_m is None else float(f_m)
    lam = float(lam_m)
    w_act_nodes, ratio_nodes = _actual_spread_table(a, f, lam)
    w_act = np.asarray(w_act_m, dtype=float)
    floor = w_act_nodes[0]
    if np.any(w_act < floor):
        if clamp_floor:
            w_act = np.clip(w_act, floor, None)
        else:
            bad = float(np.min(w_act))
            raise ValueError(
                f"aperture_spread_factor_actual: {bad * 1e6:.3f} um is below this bore's floor "
                f"({floor * 1e6:.3f} um at a={a * 1e3:.2f} mm, f={f * 1e3:.0f} mm), no input radius "
                f"through this aperture focuses that tightly")
    out = np.interp(w_act, w_act_nodes, ratio_nodes)
    return float(out) if out.ndim == 0 else out


def stark_shift_S0_mhz(power_w: float, w0_m: float, rho: float = 1.0,
                       delta_alpha_au: float = DELTA_ALPHA_AU) -> float:
    """Peak light shift S0 (MHz) of the two-photon line for power `power_w` (W) focused to waist
    `w0_m` (m), with the return beam of relative intensity `rho` and differential polarizability
    `delta_alpha_au` (atomic units).
    """
    i_eff = (1.0 + rho) * 2.0 * power_w / (np.pi * w0_m ** 2)
    d_alpha = abs(delta_alpha_au) * ATOMIC_POLARIZABILITY_SI
    s0_hz = d_alpha * i_eff / (2.0 * EPS0_F_PER_M * C_M_PER_S * H_PLANCK_JS)
    return s0_hz / 1e6


def composite_profile(gamma_coll: float, sigma_laser: float,
                      transit_fwhm: float, laser_kind: str = "gaussian",
                      transit_kind: str = "exp", *, gamma_l: float = 0.0):
    """Composite line without the light shift on a grid sized to the widths.

    It is the Lorentzian of width Gamma_nat + gamma_coll, broadened by the laser kernel and
    the transit kernel, and area-normalized. Returns the grid (MHz) and the profile.
    """
    if laser_kind not in ("gaussian", "lorentzian"):
        raise ValueError(
            f"laser_kind={laser_kind!r} is neither 'gaussian' nor "
            f"'lorentzian'. Any other string would select the Lorentzian "
            f"laser model form without an error.")
    _lorentz_laser = laser_kind != "gaussian"
    homog = (GAMMA_NAT_HZ / 1e6 + max(gamma_coll, 0.0) + max(gamma_l, 0.0)
             + (max(sigma_laser, 0.0) if _lorentz_laser else 0.0))
    widths = ([homog]
              + ([] if (_lorentz_laser or sigma_laser <= 0.0)
                 else [max(sigma_laser, 1e-6)])
              + ([max(transit_fwhm, 1e-6)] if transit_fwhm > 0.0 else []))
    span = 6.0 * (sum(widths) + max(widths)) + 5.0
    dnu = max(min(widths) / GRID_STEPS_PER_KERNEL, GRID_STEP_FLOOR_MHZ)
    n = int(np.ceil(span / dnu))
    g = np.arange(-n, n + 1) * dnu
    prof = lorentzian(g, homog)
    if not _lorentz_laser and sigma_laser > 0.0:
        prof = np.convolve(prof, gaussian(g, sigma_laser), "same") * dnu
    if transit_fwhm > 0.0:
        tk = (two_sided_exponential(g, transit_fwhm) if transit_kind == "exp"
              else gaussian(g, transit_fwhm))
        prof = np.convolve(prof, tk, "same") * dnu
    area = trapezoid(prof, g)
    return g, (prof / area if area > 0 else prof)


def _fft_same(a: np.ndarray, b: np.ndarray, mode: str = "same") -> np.ndarray:
    """The same-length broadening of `a` by `b`, computed by the direct sum or by the FFT, whichever
    scipy predicts to be faster for these sizes.
    """
    from scipy.signal import convolve
    return convolve(a, b, mode=mode, method="auto")


#: Broadening function for `composite_profile`. The direct sum remains available for tests.
_COMPOSITE_BROADEN = _fft_same


def stark_ramp_axial(nu: np.ndarray, s0: float, z_ratio: float,
                     n_photon: int = 2) -> np.ndarray:
    """Light-shift distribution of the ramp for a beam of finite axial extent.

    The shift at axial position z is S0/(1 + z^2) times the radial profile, with z up to
    `z_ratio` in units of the Rayleigh range. The density is integrated over each grid cell
    and area-normalized.
    """
    dnu = nu[1] - nu[0]
    if s0 <= 0:
        out = np.zeros_like(nu)
        out[np.argmin(np.abs(nu))] = 1.0 / dnu
        return out
    # integrate the closed-form density over each grid cell (8-point midpoint sub-sampling;
    # the density is bounded and piecewise smooth)
    lo = np.clip(nu - 0.5 * dnu, 0.0, s0)
    hi = np.clip(nu + 0.5 * dnu, 0.0, s0)
    sub = (np.arange(8) + 0.5) / 8.0
    s_sub = lo[:, None] + (hi - lo)[:, None] * sub[None, :]   # (ncell, 8)
    a = np.abs(s_sub)
    with np.errstate(divide="ignore", invalid="ignore"):
        zm = np.sqrt(np.maximum(s0 / np.where(a > 0, a, np.inf) - 1.0, 0.0))
    zm = np.minimum(zm, z_ratio)
    dens = a ** (n_photon - 1) * (zm + zm ** 3 / 3.0)
    w = dens.mean(axis=1) * (hi - lo)
    total = w.sum()
    if total <= 0:   # s0 far below the grid: degenerate to the spike
        out = np.zeros_like(nu)
        out[np.argmin(np.abs(nu))] = 1.0 / dnu
        return out
    return w / total / dnu


def local_ramp_density(x: np.ndarray, n_photon: int = 2) -> np.ndarray:
    """Transverse density of the dimensionless shift x = s/S: n x^(n-1) on [0, 1], with unit area.

    This is the local density from which every axial mixture starts.
    """
    x = np.asarray(x, float)
    inside = (x >= 0.0) & (x <= 1.0)
    return np.where(inside, n_photon * np.abs(x) ** (n_photon - 1), 0.0)


def trapped_ramp_density(x: np.ndarray, eta: float, n_photon: int = 2) -> np.ndarray:
    """Transverse density of the shift x for atoms trapped by the light that shifts them.

    The density is x^(n-1) exp(eta x) on [0, 1], area-normalized.
    """
    x = np.asarray(x, float)
    eta = float(eta)
    inside = (x >= 0.0) & (x <= 1.0)          # blue shifts, as in local_ramp_density
    u = np.abs(x)
    w = np.where(inside, u ** (n_photon - 1) * np.exp(eta * u), 0.0)
    area = trapezoid(w, x)
    return w / area if area > 0.0 else w


def saturated_ramp_density(x: np.ndarray, power_w: float, w0_m: float, T_C: float,
                           rho: float = 0.94, n_table: int = 240) -> np.ndarray:
    """Transverse density of the shift x including saturation.

    The density is proportional to G(P x) / x on [0, 1], with G the excitation rate.
    """
    import dataclasses
    from .platforms import PLATFORMS, excitation_rate_per_atom
    x = np.asarray(x, float)
    inside = (x > 0.0) & (x <= 1.0)
    plat = dataclasses.replace(PLATFORMS["cell_130C"], w0_m=float(w0_m), temperature_k=float(T_C) + 273.15)
    p_tab = np.exp(np.linspace(np.log(1e-4), 0.0, int(n_table))) * float(power_w)
    g_tab = np.array([excitation_rate_per_atom(float(p), plat, rho=float(rho)) for p in p_tab])
    logp, logg = np.log(p_tab), np.log(np.maximum(g_tab, 1e-300))
    px = float(power_w) * np.where(inside, x, 1.0)
    lp = np.log(px)
    lg = np.interp(lp, logp, logg)
    lg = np.where(lp < logp[0], logg[0] + 2.0 * (lp - logp[0]), lg)      # below the table: G ~ P^2
    g = np.exp(lg)
    w = np.where(inside, g / np.where(inside, x, 1.0), 0.0)
    area = trapezoid(w, x)
    return w / area if area > 0.0 else w


def ramp_mixture_moments(s0: float, z_ratio: float, x_grid: np.ndarray, g_x: np.ndarray,
                         n_photon: int = 2, n_grid: int = 4001) -> dict:
    """Mean, variance and third central moment of `ramp_mixture` on a fine internal grid.

    These are the same quantities that `stark_ramp_axial_moments` returns for the weak-field
    density, here for any local density (the saturated one, the fringe one, the trapped one).
    `scripts/run_kernel_mc.py` compares them with the Monte Carlo of atom trajectories.
    """
    if s0 <= 0:
        return {"mean": 0.0, "var": 0.0, "mu3": 0.0}
    x_hi = float(x_grid[-1])
    s = np.linspace(0.0, x_hi * s0, int(n_grid))
    f = ramp_mixture(s, float(s0), float(z_ratio), x_grid, g_x, n_photon=n_photon)
    a = trapezoid(f, s)
    m = trapezoid(s * f, s) / a
    var = trapezoid((s - m) ** 2 * f, s) / a
    mu3 = trapezoid((s - m) ** 3 * f, s) / a
    return {"mean": float(m), "var": float(var), "mu3": float(mu3)}


def _require_density_grid(x_grid: np.ndarray, g_x: np.ndarray) -> None:
    """Raise ValueError for a local-density grid that `ramp_mixture` would misread."""
    x = np.asarray(x_grid, dtype=float)
    g = np.asarray(g_x, dtype=float)
    if x.ndim != 1 or g.shape != x.shape or x.size < 2:
        raise ValueError("ramp_mixture: x_grid and g_x must be one-dimensional and the same length")
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(g))):
        raise ValueError("ramp_mixture: x_grid and g_x must be finite")
    if not np.all(np.diff(x) > 0):
        raise ValueError(
            "ramp_mixture: x_grid must ascend; the lower edge of the support is read "
            "as x_grid[0], so a descending grid would return a delta at the origin")
    step = float(np.max(np.diff(x)))
    if x[0] < -1e-9 or x[0] > 1.5 * step or x[-1] <= 0.0:
        raise ValueError(
            f"ramp_mixture: x_grid must run from 0 up to the support's positive edge "
            f"(within one grid step), got [{x[0]:.4g}, {x[-1]:.4g}] with step {step:.4g}")
    if np.any(g < 0):
        raise ValueError("ramp_mixture: a density may not be negative")


def ramp_mixture(nu: np.ndarray, s0: float, z_ratio: float,
                 x_grid: np.ndarray, g_x: np.ndarray,
                 n_photon: int = 2, n_zeta: int = 1000) -> np.ndarray:
    """Light-shift distribution of a mixture of ramps over the axial position, on the grid `nu`.

    The local density g_x of the dimensionless shift x is mixed over the axial coordinate
    zeta up to `z_ratio`, where the shift is scaled by 1 + zeta^2. The result is integrated
    over each grid cell and area-normalized.
    """
    _require_density_grid(x_grid, g_x)
    dnu = nu[1] - nu[0]
    out = np.zeros_like(nu, dtype=float)
    if s0 <= 0:
        out[np.argmin(np.abs(nu))] = 1.0 / dnu
        return out
    x_hi = float(x_grid[-1])                         # upper edge of the support in x (blue shifts)
    lo_s, hi_s = 0.0, x_hi * s0
    cells = np.nonzero((nu + 0.5 * dnu > lo_s) & (nu - 0.5 * dnu < hi_s))[0]
    if cells.size == 0:
        out[np.argmin(np.abs(nu))] = 1.0 / dnu
        return out
    lo = np.clip(nu[cells] - 0.5 * dnu, lo_s, hi_s)
    hi = np.clip(nu[cells] + 0.5 * dnu, lo_s, hi_s)
    sub = (np.arange(8) + 0.5) / 8.0
    s_sub = lo[:, None] + (hi - lo)[:, None] * sub[None, :]            # (ncell, 8)
    if z_ratio > 0:
        zeta = (np.arange(n_zeta) + 0.5) / n_zeta * z_ratio             # midpoints
    else:
        zeta = np.zeros(1)
    fac = 1.0 + zeta ** 2
    x = s_sub[:, :, None] * fac[None, None, :] / s0                       # (ncell, 8, nz)
    g = np.interp(x.ravel(), x_grid, g_x, left=0.0, right=0.0).reshape(x.shape)
    dens = (g * fac[None, None, :] ** (2 - n_photon)).mean(axis=2)        # the zeta integral / Z
    w = dens.mean(axis=1) * (hi - lo)
    total = w.sum()
    if total <= 0:
        out[np.argmin(np.abs(nu))] = 1.0 / dnu
        return out
    out[cells] = w / total / dnu
    return out


def stark_ramp_axial_moments(s0: float, z_ratio: float, n_photon: int = 2,
                             n_grid: int = 200_001) -> dict:
    """Mean, variance and standardized skewness g1 = mu3 / var^(3/2) of `stark_ramp_axial`,
    computed on a fine internal grid.
    """
    if s0 <= 0:
        return {"mean": 0.0, "var": 0.0,
                "skew_standardized": float("nan")}
    s = np.linspace(0.0, s0, n_grid)
    a = np.abs(s)
    with np.errstate(divide="ignore", invalid="ignore"):
        zm = np.sqrt(np.maximum(s0 / np.where(a > 0, a, np.inf) - 1.0, 0.0))
    zm = np.minimum(zm, z_ratio)
    f = a ** (n_photon - 1) * (zm + zm ** 3 / 3.0)
    norm = trapezoid(f, s)
    mean = trapezoid(f * s, s) / norm
    var = trapezoid(f * (s - mean) ** 2, s) / norm
    mu3 = trapezoid(f * (s - mean) ** 3, s) / norm
    return {"mean": float(mean), "var": float(var),
            "skew_standardized": float(mu3 / var ** 1.5)}


def ramp_moment_contributions(s0: float, z_ratio: float = 0.0,
                              n_photon: int = 2) -> dict:
    """Mean shift (pull), variance and third central moment of the axial ramp for `z_ratio`."""
    m = stark_ramp_axial_moments(s0, max(z_ratio, 1e-6), n_photon)
    return {"pull": m["mean"], "excess_var": m["var"],
            "mu3": m["skew_standardized"] * m["var"] ** 1.5}


def stark_from_intensity_profile(nu: np.ndarray, s0: float,
                                 intensity: np.ndarray,
                                 measure: np.ndarray,
                                 n_photon: int = 2) -> np.ndarray:
    """Light-shift distribution for any sampled intensity profile, area-normalized on the grid.

    It generalizes `stark_ramp`. Each sample with intensity I and weight `measure` contributes
    the weight measure * I^n_photon at the shift s0 * I / max(I).
    """
    dnu = nu[1] - nu[0]
    out = np.zeros_like(nu, dtype=float)
    if s0 <= 0:
        out[np.argmin(np.abs(nu))] = 1.0 / dnu
        return out
    ii = np.asarray(intensity, float)
    w = np.asarray(measure, float) * np.maximum(ii, 0.0) ** n_photon
    s = +s0 * ii / ii.max()          # blue shift: the differential polarizability is negative
    idx = np.clip(np.round((s - nu[0]) / dnu).astype(int), 0, len(nu) - 1)
    np.add.at(out, idx, w)
    area = out.sum() * dnu
    return out / area if area > 0 else out


# ---------------------------------------------------------------------------
# the composite model
# ---------------------------------------------------------------------------

def _grid(span: float, dnu: float) -> np.ndarray:
    n = int(np.ceil(span / dnu))
    return (np.arange(-n, n + 1)) * dnu


# --------------------------------------------------------------------------
# Permeated gases: a constant Lorentzian width that cannot be excluded from the cell
# --------------------------------------------------------------------------
ATMOSPHERE_TORR = 760.0
"""Total pressure toward which the cell equilibrates, in Torr."""

PERMEATED_GASES = {
    # species: mole fraction of air (permeation ends at the partial pressure in the atmosphere)
    "he": 5.24e-6,
    "ne": 18.2e-6,
    "ar": 9340e-6,
}
"""Atmospheric abundance (mole fraction) by species. No broadening coefficients are included."""


def permeated_gas_width_mhz(coefficients, equilibrated=("he",), fractions=None):
    """Constant Lorentzian width and net shift (MHz) of the permeated gases.

    The coefficients are supplied by the caller as `coefficients[species] = (broadening MHz/Torr,
    shift MHz/Torr)` and are required. Returns the width, the shift and a per-species detail.
    """
    if fractions is None:
        fractions = {k: (1.0 if k in equilibrated else 0.0) for k in PERMEATED_GASES}
    if not coefficients:
        raise ValueError("permeated_gas_width_mhz needs coefficients {species: (MHz/Torr "
                         "broadening, MHz/Torr shift)}: no coefficients for 5S-6S are stored "
                         "here, and a width from coefficients of another transition would only "
                         "be an order-of-magnitude scale")
    width = shift = 0.0
    detail = {}
    for name, x_air in PERMEATED_GASES.items():
        f = float(fractions.get(name, 0.0))
        if f == 0.0:
            detail[name] = {"fraction": 0.0, "p_torr": 0.0, "width_mhz": 0.0, "shift_mhz": 0.0}
            continue
        if name not in coefficients:
            raise ValueError(f"no coefficient for {name!r}; every equilibrated species needs one")
        beta, delta = (float(x) for x in coefficients[name])
        p_torr = x_air * ATMOSPHERE_TORR * f
        w, d = p_torr * beta, p_torr * delta
        width += w
        shift += d
        detail[name] = {"fraction": f, "p_torr": p_torr, "width_mhz": w, "shift_mhz": d}
    return width, shift, detail


def permeated_gas_span_mhz(coefficients):
    """Range of the permeated-gas width: helium only against helium and neon equilibrated, for
    the coefficients of the caller (only an order-of-magnitude scale unless the coefficients
    are those of this line).
    """
    lo, _, _ = permeated_gas_width_mhz(coefficients, equilibrated=("he",))
    hi, _, _ = permeated_gas_width_mhz(coefficients, equilibrated=("he", "ne"))
    return lo, hi


def _kernel_widths(gamma_coll, sigma_laser_fwhm, transit_fwhm, gamma_nat_mhz, laser_kind, gamma_l):
    """Return (Lorentzian laser flag, homogeneous width, kernel widths); widths in MHz."""
    lorentz_laser = laser_kind != "gaussian"
    homog = (gamma_nat_mhz + gamma_coll + max(gamma_l, 0.0)
             + (sigma_laser_fwhm if lorentz_laser else 0.0))
    kernel_widths = ([homog] + ([] if lorentz_laser else [sigma_laser_fwhm])
                     + [transit_fwhm])
    return lorentz_laser, homog, kernel_widths


def model_grid_step_mhz(*, gamma_coll: float, sigma_laser_fwhm: float,
                        transit_fwhm: float, s0: float = 0.0,
                        gamma_nat_mhz: float = GAMMA_NAT_HZ / 1e6,
                        laser_kind: str = "gaussian", gamma_l: float = 0.0,
                        resolve_shift: bool = False,
                        grid_steps_per_kernel: float | None = None) -> float:
    """Grid step (MHz) on which `model_profile` builds the line.

    It is the width of the narrowest kernel divided by the steps per kernel, and not below
    GRID_STEP_FLOOR_MHZ.
    """
    _lorentz_laser, homog, kernel_widths = _kernel_widths(gamma_coll, sigma_laser_fwhm, transit_fwhm,
                                                          gamma_nat_mhz, laser_kind, gamma_l)
    steps = GRID_STEPS_PER_KERNEL if grid_steps_per_kernel is None else float(grid_steps_per_kernel)
    grid_widths = kernel_widths + ([s0] if (resolve_shift and s0 > 0) else [])
    positive = [w for w in grid_widths if w > 0]
    dnu = (min(positive) / steps) if positive else GRID_STEP_FLOOR_MHZ
    return max(dnu, GRID_STEP_FLOOR_MHZ)


def model_profile(nu: np.ndarray, *, gamma_coll: float, sigma_laser_fwhm: float,
                  transit_fwhm: float, s0: float = 0.0,
                  gamma_nat_mhz: float = GAMMA_NAT_HZ / 1e6,
                  laser_kind: str = "gaussian", gamma_l: float = 0.0,
                  profile: Callable[[np.ndarray, float], np.ndarray] = stark_ramp,
                  resolve_shift: bool = False,
                  grid_steps_per_kernel: float | None = None,
                  ) -> np.ndarray:
    """Area-normalized composite line on the transition axis (MHz)."""
    if laser_kind not in ("gaussian", "lorentzian"):
        raise ValueError(
            f"laser_kind={laser_kind!r} is neither 'gaussian' nor "
            f"'lorentzian'. Any other string would select the Lorentzian "
            f"laser model form without an error.")
    _lorentz_laser, homog, kernel_widths = _kernel_widths(gamma_coll, sigma_laser_fwhm, transit_fwhm,
                                                          gamma_nat_mhz, laser_kind, gamma_l)
    span_widths = kernel_widths + ([s0] if s0 > 0 else [])
    span = 6.0 * (sum(span_widths) + max(span_widths)) + 5.0
    dnu = model_grid_step_mhz(gamma_coll=gamma_coll, sigma_laser_fwhm=sigma_laser_fwhm,
                              transit_fwhm=transit_fwhm, s0=s0, gamma_nat_mhz=gamma_nat_mhz,
                              laser_kind=laser_kind, gamma_l=gamma_l,
                              resolve_shift=resolve_shift,
                              grid_steps_per_kernel=grid_steps_per_kernel)
    g = _grid(span, dnu)

    prof = lorentzian(g, homog)
    if not _lorentz_laser:
        prof = _conv(prof, gaussian(g, sigma_laser_fwhm), dnu)
    if transit_fwhm > 0:                 # 0: no transit kernel (nested-model sequence)
        prof = _conv(prof, two_sided_exponential(g, transit_fwhm), dnu)
    if s0 > 0:
        prof = _conv(prof, profile(g, s0), dnu)

    prof = np.interp(nu, g, prof, left=0.0, right=0.0)
    area = trapezoid(prof, nu)
    return prof / area if area > 0 else prof


def _conv(a: np.ndarray, b: np.ndarray, dnu: float) -> np.ndarray:
    """Broadening of `a` by `b`, of the same length as `a`, that preserves the area (`b` is area-normalized)."""
    return np.convolve(a, b, mode="same") * dnu


def total_fwhm_mhz(nu: np.ndarray, *, gamma_coll: float, sigma_laser_fwhm: float,
                   transit_fwhm: float, s0: float = 0.0, **profile_kw) -> float:
    """Full width at half maximum (MHz) of the composite line on the transition axis."""
    y = model_profile(nu, gamma_coll=max(gamma_coll, 0.0),
                      sigma_laser_fwhm=sigma_laser_fwhm,
                      transit_fwhm=transit_fwhm, s0=max(s0, 0.0), **profile_kw)
    ypk = y.max()
    above = np.where(y >= 0.5 * ypk)[0]
    if above.size == 0:
        return float("nan")
    lo, hi = above[0], above[-1]

    def cross(i, j):
        y1, y2 = y[i], y[j]
        return (nu[i] + (0.5 * ypk - y1) * (nu[j] - nu[i]) / (y2 - y1)
                if y2 != y1 else nu[i])

    left = cross(lo - 1, lo) if lo > 0 else nu[lo]
    right = cross(hi, hi + 1) if hi + 1 < len(nu) else nu[hi]
    return float(right - left)


def voigt_fwhm(sigma_g_fwhm: float, gamma_l_fwhm: float) -> float:
    """Olivero-Longbothum approximation of the Voigt FWHM, for quick comparisons and fit seeds.

    The fits use the numerical line above.
    """
    return 0.5346 * gamma_l_fwhm + np.sqrt(0.2166 * gamma_l_fwhm ** 2 + sigma_g_fwhm ** 2)
