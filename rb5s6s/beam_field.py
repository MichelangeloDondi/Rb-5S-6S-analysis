"""Field of the drive beam near the focus.

The input is a Gaussian of radius w_in, hard-clipped by the bore of the EOM, focused by the
drive lens and, for M2 > 1, an incoherent mixture of modes. The field is propagated with the
paraxial Fresnel (Collins) diffraction integral into the whole focal region, not only the
focal plane.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Tuple, Union

import numpy as np
from scipy.interpolate import PchipInterpolator, RectBivariateSpline
from scipy.optimize import brentq
from scipy.special import eval_genlaguerre, j0

from ._compat import trapezoid
from .constants import DRIVE_LENS_F_M, EOM_APERTURE_RADIUS_M, LAMBDA_LASER_M

__all__ = ["ClippedBeam", "mode_weights_for_m2", "axial_half_intensity_depth_m",
          "effective_transit_radius", "clipped_transit_fwhm_mhz"]

ArrayLike = Union[float, np.ndarray]


def mode_weights_for_m2(m2: float) -> Tuple[Tuple[int, float], ...]:
    """Return the two-mode LG(p, 0) mixture (radial index p, power weight) with beam quality `m2`."""
    m2 = float(m2)
    if not math.isfinite(m2) or m2 < 1.0 - 1e-9:
        raise ValueError(f"mode_weights_for_m2: m2={m2!r} must be finite and >= 1")
    if abs(m2 - 1.0) <= 1e-12:
        return ((0, 1.0),)
    p1 = max(1, int(math.ceil((m2 - 1.0) / 2.0 - 1e-12)))
    c = (m2 - 1.0) / (2.0 * p1)
    c = min(max(c, 0.0), 1.0)
    return ((0, 1.0 - c), (p1, c))


def _ray_matrix_AB(z_m: ArrayLike, f_m: float, d_ap_m: float) -> Tuple[ArrayLike, ArrayLike]:
    """Return A(z), B(z) of the composed ray matrix [free d_ap][lens f][free f + z].

    The matrix maps the aperture plane to a point z from the paraxial focus (z > 0 beyond the
    lens).
    """
    z = np.asarray(z_m, dtype=float)
    A = -z / f_m
    B = f_m + z * (1.0 - d_ap_m / f_m)
    return A, B


@dataclass
class ClippedBeam:
    """Clipped, focused beam; the module docstring gives the geometry convention, the family of
    M2 modes and the radius that `w()` reports.
    """

    w_in_m: float
    a_m: float = EOM_APERTURE_RADIUS_M
    f_m: float = DRIVE_LENS_F_M
    lam_m: float = LAMBDA_LASER_M
    m2: float = 1.0
    d_ap_m: float = 0.0
    z_span_zr: float = 4.0
    n_z: int = 31
    n_xi: int = 140
    n_rho: int = 500
    xi_max: float = 6.0
    interp_tol: float = 5e-3

    _MIN_POINTS_PER_CYCLE = 64

    def __post_init__(self) -> None:
        if self.n_z % 2 == 0:
            self.n_z += 1  # force an exact z = 0 node (odd count, symmetric span)
        self._k = 2.0 * math.pi / self.lam_m
        self._modes = mode_weights_for_m2(self.m2)
        p_max = max(p for p, _ in self._modes)
        w_in_eff = self.w_in_m if math.isfinite(self.w_in_m) else self.a_m
        self._rho_hi = min(self.a_m, 6.0 * math.sqrt(2 * p_max + 1) * w_in_eff)
        self._rho = np.linspace(0.0, self._rho_hi, self.n_rho)
        self._amp_in = {p: self._mode_input_amplitude(p, self._rho) for p, _ in self._modes}
        self._p_transmitted = {p: self._transmitted_power(p) for p, _ in self._modes}
        self._check_p0_closed_form()

        w0_probe = self._w1e2_at_z(0.0, self._radial_grid(0.0))
        zR = math.pi * w0_probe ** 2 / self.lam_m
        self.z_R_m = zR
        span = self.z_span_zr * zR
        self._z_nodes = np.linspace(-span, span, self.n_z)
        mid = self.n_z // 2
        assert abs(self._z_nodes[mid]) < 1e-6 * span, \
            f"z=0 landed {self._z_nodes[mid]:.3e} from the middle node, far more than float rounding"
        self._z_nodes[mid] = 0.0

        z_worst = float(max(abs(self._z_nodes[0]), abs(self._z_nodes[-1])))
        n_rho_needed = self._min_n_rho_for_oscillation(z_worst)
        if n_rho_needed > self.n_rho:
            self.n_rho = n_rho_needed
            self._rho = np.linspace(0.0, self._rho_hi, self.n_rho)
            self._amp_in = {p: self._mode_input_amplitude(p, self._rho) for p, _ in self._modes}
            self._p_transmitted = {p: self._transmitted_power(p) for p, _ in self._modes}
            self._check_p0_closed_form()

        self._xi_nodes = np.linspace(0.0, self.xi_max, self.n_xi)
        I_table = np.empty((self.n_z, self.n_xi))
        w1e2 = np.empty(self.n_z)
        for i, z in enumerate(self._z_nodes):
            r_grid = self._xi_nodes * self._r_scale(z)
            row = self._mixture_intensity(z, r_grid)
            I_table[i, :] = row
            w1e2[i] = self._w1e2_from_profile(r_grid, row)
        self._I_table = I_table
        self._w1e2_of_z = w1e2
        self._i_peak = float(I_table[mid, 0])          # I(0, 0), an exact tabulated node
        self._spline = RectBivariateSpline(self._z_nodes, self._xi_nodes, self._I_table, kx=3, ky=3, s=0)
        self._w_interp = PchipInterpolator(self._z_nodes, self._w1e2_of_z)
        self._self_check()

    # ------------------------------------------------------------------ construction internals

    def _mode_input_amplitude(self, p: int, rho: np.ndarray) -> np.ndarray:
        """Return L_p(2 rho^2 / w_in^2) exp(-rho^2 / w_in^2), real, on the aperture grid [0, a_m]."""
        if math.isfinite(self.w_in_m):
            x = 2.0 * rho ** 2 / self.w_in_m ** 2
            return eval_genlaguerre(p, 0, x) * np.exp(-(rho / self.w_in_m) ** 2)
        return np.ones_like(rho)          # L_p(0) = 1 for every p: uniform illumination, exactly

    def _transmitted_power(self, p: int) -> float:
        """Return the power of mode p transmitted by the aperture, int_0^a [amp_p(rho)]^2 2 pi rho drho."""
        amp = self._amp_in[p]
        return float(trapezoid(amp ** 2 * 2.0 * math.pi * self._rho, self._rho))

    def _check_p0_closed_form(self) -> None:
        if not math.isfinite(self.w_in_m):
            return  # the uniform-illumination limit has no Gaussian closed form to check against
        exact = (math.pi * self.w_in_m ** 2 / 2.0) * (1.0 - math.exp(-2.0 * self.a_m ** 2 / self.w_in_m ** 2))
        got = self._p_transmitted[0]
        if exact <= 0 or abs(got / exact - 1.0) > 1e-3:
            raise ValueError(
                f"ClippedBeam: p=0 transmitted power {got:.6e} misses its closed form {exact:.6e} "
                f"by more than 1e-3 at w_in={self.w_in_m:.3e}; raise n_rho")

    def _kernel_and_AB(self, z: float, r_grid: np.ndarray) -> Tuple[float, float, np.ndarray]:
        A, B = _ray_matrix_AB(z, self.f_m, self.d_ap_m)
        A, B = float(A), float(B)
        if abs(B) < 1e-9:
            raise ValueError(f"ClippedBeam: |B(z={z:.4e})|={abs(B):.3e} is degenerate; narrow z_span_zr")
        arg = self._k * np.outer(r_grid, self._rho) / B
        return A, B, j0(arg)

    def _mixture_intensity(self, z: float, r_grid: np.ndarray) -> np.ndarray:
        """Return the intensity of the mode mixture at the radii `r_grid` for the axial position z."""
        A, B, kernel = self._kernel_and_AB(z, r_grid)
        out = np.zeros_like(r_grid)
        for p, weight in self._modes:
            if weight <= 0.0:
                continue
            phase = np.exp(1j * self._k * A * self._rho ** 2 / (2.0 * B))
            integrand = self._amp_in[p] * phase * self._rho
            field = trapezoid(integrand[None, :] * kernel, self._rho, axis=1)
            I_true = (self._k / B) ** 2 * np.abs(field) ** 2
            out += weight * I_true / self._p_transmitted[p]
        return out

    def _r_scale(self, z_m: ArrayLike) -> ArrayLike:
        """Return the radial scale of the beam at z: the 1/e^2 radius of a Gaussian beam propagated
        through the same optics, with the input radius or the bore radius, whichever is smaller.
        """
        w_eff = min(self.w_in_m, self.a_m) if math.isfinite(self.w_in_m) else self.a_m
        zR_in = math.pi * w_eff ** 2 / self.lam_m
        q_in = 1j * zR_in
        A, B = _ray_matrix_AB(z_m, self.f_m, self.d_ap_m)
        C = -1.0 / self.f_m
        D = 1.0 - self.d_ap_m / self.f_m
        q_out = (A * q_in + B) / (C * q_in + D)
        w2 = -self.lam_m / (math.pi * np.imag(1.0 / q_out))
        return np.sqrt(np.abs(w2))

    def _radial_grid(self, z: float) -> np.ndarray:
        return np.linspace(0.0, self.xi_max, self.n_xi) * float(self._r_scale(z))

    def _min_n_rho_for_oscillation(self, z_worst: float) -> int:
        """Return the number of radial samples needed to resolve the oscillation of the integrand.

        The defocus phase and the phase of the Bessel kernel are evaluated at their steepest
        point (rho = `self._rho_hi`) and their phase rates are added, which is a conservative
        bound. The result keeps at least `_MIN_POINTS_PER_CYCLE` samples per cycle of the
        combined rate.
        """
        A, B = _ray_matrix_AB(z_worst, self.f_m, self.d_ap_m)
        A, B = float(A), float(B)
        r_max = self.xi_max * float(self._r_scale(z_worst))
        rate_defocus = self._k * abs(A) * self._rho_hi / abs(B)         # d/drho of the defocus phase at rho_hi
        rate_bessel = self._k * r_max / abs(B)                          # d/drho of the Bessel's own phase
        total_phase = (rate_defocus + rate_bessel) * self._rho_hi
        n_cycles = total_phase / (2.0 * math.pi)
        return int(math.ceil(self._MIN_POINTS_PER_CYCLE * max(n_cycles, 1.0))) + 50

    @staticmethod
    def _w1e2_from_profile(r_grid: np.ndarray, I_row: np.ndarray) -> float:
        i0 = float(I_row[0])
        target = i0 * math.exp(-2.0)
        below = np.nonzero(I_row <= target)[0]
        if not below.size or below[0] == 0:
            raise ValueError(
                "ClippedBeam: the tabulated radial grid does not reach the 1/e^2 crossing; "
                "widen xi_max")
        j = int(below[0])
        return float(np.interp(target, [I_row[j], I_row[j - 1]], [r_grid[j], r_grid[j - 1]]))

    def _w1e2_at_z(self, z: float, r_grid: np.ndarray) -> float:
        return self._w1e2_from_profile(r_grid, self._mixture_intensity(z, r_grid))

    def _self_check(self) -> None:
        """Compare interior (z, xi) probes with a fresh direct quadrature at the same point.

        The comparison is made against a new quadrature and not against neighboring table
        entries, as for `lineshape._actual_onaxis_table` and the node caches of
        `aperture_spread_factor`.
        """
        z_lo, z_hi = float(self._z_nodes[0]), float(self._z_nodes[-1])
        rng = np.random.default_rng(20260922)
        probes = [(0.3, 0.25), (0.5, 0.5), (0.7, 0.75)] + [tuple(p) for p in rng.uniform(0.0, 1.0, (24, 2))]
        for fz, fxi in probes:
            z = z_lo + fz * (z_hi - z_lo)
            xi = fxi * self.xi_max
            r = xi * self._r_scale(z)
            exact = float(self._mixture_intensity(z, np.array([r]))[0])
            got = max(float(np.ravel(self._spline.ev(z, xi))[0]), 0.0)
            scale = max(self._i_peak, 1e-300)
            err = abs(got - exact) / scale
            if err > self.interp_tol:
                raise ValueError(
                    f"ClippedBeam: interpolation missed its bound at z={z:.4e}, xi={xi:.3f} "
                    f"({got:.6e} against {exact:.6e}, err/peak={err:.2e} > {self.interp_tol:.2e}); "
                    f"raise n_z/n_xi or widen interp_tol")
        # The same check for the separate w(z) curve (PCHIP over z_nodes): three interior
        # probes against a fresh direct search for the crossing.
        for fz in (0.3, 0.5, 0.7):
            z = z_lo + fz * (z_hi - z_lo)
            exact_w = self._w1e2_at_z(z, self._radial_grid(z))
            got_w = float(self._w_interp(z))
            err_w = abs(got_w - exact_w) / exact_w
            if err_w > self.interp_tol:
                raise ValueError(
                    f"ClippedBeam: w(z) interpolation missed its bound at z={z:.4e} "
                    f"({got_w:.6e} against {exact_w:.6e}, rel err={err_w:.2e} > {self.interp_tol:.2e}); "
                    f"raise n_z or widen interp_tol")

    # ---------------------------------------------------------------------------- bounds handling

    def _bounds_check_z(self, z: np.ndarray, clamp: bool) -> np.ndarray:
        lo, hi = float(self._z_nodes[0]), float(self._z_nodes[-1])
        bad = (z < lo) | (z > hi)
        if np.any(bad):
            if clamp:
                return np.clip(z, lo, hi)
            raise ValueError(
                f"ClippedBeam: z outside the tabulated window [{lo:.4e}, {hi:.4e}] m "
                f"(min/max asked {float(np.min(z)):.4e}/{float(np.max(z)):.4e}); pass clamp=True "
                f"or widen z_span_zr")
        return z

    def _to_table_coords(self, z: np.ndarray, b: np.ndarray, clamp: bool) -> Tuple[np.ndarray, np.ndarray]:
        z = self._bounds_check_z(z, clamp)
        r_scale = self._r_scale(z)          # vectorized: no per-point Python loop on the hot path
        xi = np.abs(b) / r_scale
        bad = xi > self.xi_max
        if np.any(bad):
            if clamp:
                xi = np.clip(xi, 0.0, self.xi_max)
            else:
                raise ValueError(
                    f"ClippedBeam: b outside the tabulated radial window at some z "
                    f"(max xi asked {float(np.max(xi)):.3f} > xi_max={self.xi_max}); pass "
                    f"clamp=True or widen xi_max")
        return z, xi

    # --------------------------------------------------------------------------------- public API

    def u(self, b_m: ArrayLike, z_m: ArrayLike, clamp: bool = False) -> ArrayLike:
        """Return I(b, z) / I_peak_focus, dimensionless, with I_peak_focus = I(0, 0).

        I(0, 0) is a tabulated node, so the normalization involves no interpolation.
        """
        b = np.asarray(b_m, dtype=float)
        z = np.asarray(z_m, dtype=float)
        bb, zz = np.broadcast_arrays(b, z)
        shape = bb.shape
        zc, xi = self._to_table_coords(zz.reshape(-1), bb.reshape(-1), clamp=clamp)
        val = np.maximum(self._spline.ev(zc, xi), 0.0).reshape(shape)
        out = val / self._i_peak
        return float(out) if shape == () else out

    def b_table_limit_m(self, z_m: ArrayLike) -> np.ndarray:
        """Return the largest impact parameter, `xi_max * _r_scale(z)` in meters, that `u(b, z)`
        accepts at this z without raising an error.
        """
        z = np.asarray(z_m, dtype=float)
        return self.xi_max * np.abs(np.asarray(self._r_scale(z), dtype=float))

    def u_fast(self, b_m: ArrayLike, z_m: ArrayLike) -> np.ndarray:
        """Return `u` for the chords of the atom Monte Carlo (`volume_line.joint_spectrum(chord="beam")`).

        The chords read the beam at every point of the path of every atom. The spline is the
        same as for `u`; outside the tabulated radial window the value is zero.
        """
        b = np.asarray(b_m, dtype=float)
        z = np.asarray(z_m, dtype=float)
        bb, zz = np.broadcast_arrays(b, z)
        shape = bb.shape
        zf = self._bounds_check_z(zz.reshape(-1), clamp=False)
        xi = np.abs(bb.reshape(-1)) / self._r_scale(zf)
        out = np.zeros(zf.shape)
        inside = xi <= self.xi_max
        if np.any(inside):
            out[inside] = np.maximum(self._spline.ev(zf[inside], xi[inside]), 0.0) / self._i_peak
        return out.reshape(shape)

    LOOSE_INPUT_M = 2e-4
    FLOOR_INPUT_M = 3e-2

    @classmethod
    def focus_floor_m(cls, *, m2: float = 1.0, d_ap_m: float = 0.0, **kw) -> float:
        """Return the tightest actual focus in m that this bore and lens make at this M2.

        It is the focus at `FLOOR_INPUT_M`, the lower bound for `at_focus`.
        """
        return cls(w_in_m=cls.FLOOR_INPUT_M, m2=m2, d_ap_m=d_ap_m, **kw).actual_focus_m()

    @classmethod
    def at_focus(cls, w_act_m: float, *, m2: float = 1.0, d_ap_m: float = 0.0, rtol: float = 1e-5,
                 **kw) -> "ClippedBeam":
        """Return the clipped beam whose actual focus `actual_focus_m()` equals `w_act_m`.

        The input radius is found by a root search on the construction itself, which takes about
        twenty builds of a fifth of a second each.
        """
        w_act_m = float(w_act_m)

        def focus(w_in: float) -> float:
            return cls(w_in_m=float(w_in), m2=m2, d_ap_m=d_ap_m, **kw).actual_focus_m()

        lo, hi = cls.LOOSE_INPUT_M, cls.FLOOR_INPUT_M
        f_lo, f_hi = focus(lo), focus(hi)
        if not (f_hi < w_act_m < f_lo):
            raise ValueError(
                f"ClippedBeam.at_focus: {w_act_m * 1e6:.3f} um is outside what this bore and lens "
                f"make ({f_hi * 1e6:.3f} um at a {hi * 1e3:.0f} mm input, the floor, to "
                f"{f_lo * 1e6:.3f} um at {lo * 1e3:.1f} mm)")
        w_in = brentq(lambda x: focus(x) - w_act_m, lo, hi, rtol=rtol)
        beam = cls(w_in_m=float(w_in), m2=m2, d_ap_m=d_ap_m, **kw)
        if abs(beam.actual_focus_m() - w_act_m) > 10.0 * rtol * w_act_m + 1e-12:
            raise ValueError(
                f"ClippedBeam.at_focus: the root-find returned a focus of {beam.actual_focus_m() * 1e6:.4f} um "
                f"for {w_act_m * 1e6:.4f} um asked")
        return beam

    def w(self, z_m: ArrayLike, clamp: bool = False) -> ArrayLike:
        """Return the 1/e^2 radius of the profile at z.

        The radius is defined relative to the on-axis value at that z, not the global peak.
        """
        z = np.asarray(z_m, dtype=float)
        shape = z.shape
        zc = self._bounds_check_z(z.reshape(-1), clamp=clamp)
        out = self._w_interp(zc).reshape(shape)
        return float(out) if shape == () else out

    def actual_focus_m(self) -> float:
        """Return `w(0.0)`, an exact tabulated node (no interpolation).

        This is the actual 1/e^2 focal radius of the beam, the quantity that
        `constants.W0_CENTRAL_M` names and that `lineshape.aperture_onaxis_factor_actual` takes
        as its argument.
        """
        return float(self._w1e2_of_z[self.n_z // 2])

    def onaxis_per_watt(self) -> float:
        """Return I(0, 0) per recorded (transmitted) watt, the convention of
        `lineshape.aperture_onaxis_factor_actual`.

        Dividing by the Gaussian value 2/(pi w^2) at `actual_focus_m()` gives that factor back.
        """
        return self._i_peak

    def second_moment_radius_m(self, z_m: float) -> float:
        """Return sqrt(2 <r^2>(z)).

        For a pure Gaussian (m2=1, no clipping) this equals `w(z)`, since <r^2> = w^2/2 for I
        proportional to exp(-2 r^2/w^2).
        """
        z = float(z_m)
        r_grid = self._radial_grid(z)
        I_row = self._mixture_intensity(z, r_grid)
        num = trapezoid(I_row * r_grid ** 3, r_grid)
        den = trapezoid(I_row * r_grid, r_grid)
        return math.sqrt(2.0 * num / den)

    def on_axis_exact(self, z_m: ArrayLike) -> ArrayLike:
        """Return I(0, z) / I_peak_focus from a new quadrature at each z, without the table.

        It serves to validate the table and for a root search (`axial_half_intensity_depth_m`)
        that should not include the interpolation error of the table.
        """
        z = np.asarray(z_m, dtype=float)
        shape = z.shape
        zf = z.reshape(-1)
        out = np.array([self._mixture_intensity(float(zi), np.array([0.0]))[0] for zi in zf])
        out = (out / self._i_peak).reshape(shape)
        return float(out) if shape == () else out


def axial_half_intensity_depth_m(beam: ClippedBeam, n_scan: int = 400) -> float:
    """Return the axial half-intensity depth in m: the distance between the two points on the
    axis where the intensity falls to half of its value at the focus.
    """
    from scipy.optimize import brentq

    z_lo, z_hi = float(beam._z_nodes[0]), float(beam._z_nodes[-1])
    z_scan = np.linspace(z_lo, z_hi, n_scan)
    u_scan = beam.on_axis_exact(z_scan)
    i_peak = int(np.argmax(u_scan))

    def f(z: float) -> float:
        return float(beam.on_axis_exact(z)) - 0.5

    # left crossing: walk left from the peak until u drops below 0.5
    left = None
    for j in range(i_peak, 0, -1):
        if u_scan[j] >= 0.5 > u_scan[j - 1]:
            left = brentq(f, z_scan[j - 1], z_scan[j])
            break
    right = None
    for j in range(i_peak, len(z_scan) - 1):
        if u_scan[j] >= 0.5 > u_scan[j + 1]:
            right = brentq(f, z_scan[j], z_scan[j + 1])
            break
    if left is None or right is None:
        raise ValueError(
            "axial_half_intensity_depth_m: the half-intensity crossing was not bracketed inside "
            "the tabulated window; widen z_span_zr")
    return 0.5 * (right - left)


def shift_density(beam, half_window_m: float, x_grid: ArrayLike, n_photon: int = 2,
                  n_z: int = 161, n_r: int = 3001, r_cut_w: float = 8.0,
                  rate=None) -> np.ndarray:
    """Return the shift density over the collected volume for any beam that provides `u` and `w`."""
    x = np.asarray(x_grid, float)
    z = (np.linspace(-half_window_m, half_window_m, int(n_z)) if half_window_m > 0
         else np.zeros(1))
    edges = np.concatenate([[0.0], 0.5 * (x[1:] + x[:-1]), [max(1.0, float(x[-1]))]])
    acc = np.zeros(x.size)
    for zi in z:
        w_loc = float(beam.w(zi, clamp=True))
        r = np.linspace(0.0, r_cut_w * w_loc, int(n_r))
        u = np.clip(np.asarray(beam.u(r, np.full_like(r, zi), clamp=True), float), 0.0, None)
        # `rate` is the saturated excitation rate when the caller provides one, so saturation
        # is part of the beam weighting; u ** n_photon is its weak-field limit.
        wt = (np.asarray(rate(u), float) if rate is not None else u ** int(n_photon)) * r
        # trapezoidal mass per radial cell, deposited in the bin its own u falls in
        cell = 0.5 * (wt[1:] + wt[:-1]) * np.diff(r)
        idx = np.clip(np.searchsorted(edges, 0.5 * (u[1:] + u[:-1]), side="right") - 1, 0, x.size - 1)
        np.add.at(acc, idx, cell)
    width = np.gradient(x)
    dens = acc / np.where(width > 0, width, 1.0)
    area = float(trapezoid(dens, x))
    if not (area > 0):
        raise ValueError("shift_density: the beam deposited no weight; check half_window_m and the grid")
    return dens / area


def shift_moments(beam, half_window_m: float, n_photon: int = 2,
                  n_z: int = 401, n_r: int = 6001, r_cut_w: float = 8.0,
                  rate=None) -> dict:
    """Return the mean, variance and third central moment of the shift density.

    They are computed by direct quadrature without binning, so the density above can be checked
    against them; the two agree to the rounding of the grid.
    """
    z = (np.linspace(-half_window_m, half_window_m, int(n_z)) if half_window_m > 0
         else np.zeros(1))
    n = s1 = 0.0
    rows = []
    for zi in z:
        w_loc = float(beam.w(zi, clamp=True))
        r = np.linspace(0.0, r_cut_w * w_loc, int(n_r))
        u = np.clip(np.asarray(beam.u(r, np.full_like(r, zi), clamp=True), float), 0.0, None)
        wt = (np.asarray(rate(u), float) if rate is not None else u ** int(n_photon)) * r
        rows.append((r, u, wt))
        n += float(trapezoid(wt, r)); s1 += float(trapezoid(wt * u, r))
    m = s1 / n
    var = mu3 = 0.0
    for r, u, wt in rows:
        var += float(trapezoid(wt * (u - m) ** 2, r))
        mu3 += float(trapezoid(wt * (u - m) ** 3, r))
    return {"mean": m, "var": var / n, "mu3": mu3 / n}


def effective_transit_radius(beam, half_window_m: float, rate=None, n_photon: int = 2,
                             n_z: int = 401) -> float:
    """Return the beam radius for the transit kernel, rate-weighted over the collection window."""
    z = (np.linspace(-half_window_m, half_window_m, int(n_z)) if half_window_m > 0
         else np.zeros(1))
    num = den = 0.0
    for zi in z:
        w_loc = float(beam.w(zi, clamp=True))
        u0 = float(np.asarray(beam.u(np.zeros(1), np.array([zi]), clamp=True), float)[0])
        wt = float(rate(np.array([u0]))[0]) if rate is not None else u0 ** int(n_photon)
        num += wt
        den += wt / w_loc
    return float(num / den)


class _FreeGaussianBeam:
    """Free-space diverging Gaussian beam, as assumed in closed form by
    `fullmodel.transit_collection_factor`.

    It has the same interface as `ClippedBeam`, so `effective_transit_radius` accepts both.
    """

    def __init__(self, w0_m: float, m2: float):
        self.w0_m, self.m2 = float(w0_m), float(m2)
        self.z_R_m = math.pi * self.w0_m ** 2 / (self.m2 * LAMBDA_LASER_M)

    def w(self, z_m, clamp: bool = False):
        return self.w0_m * np.sqrt(1.0 + (np.asarray(z_m, dtype=float) / self.z_R_m) ** 2)

    def u(self, b_m, z_m, clamp: bool = False):
        w = self.w(z_m)
        return (self.w0_m / w) ** 2 * np.exp(-2.0 * np.asarray(b_m, dtype=float) ** 2 / w ** 2)


def clipped_transit_fwhm_mhz(w0_m: float, m2: float, T_C: float, *, isotope: int = 87,
                             beam=None, z_ratio: Optional[float] = None,
                             half_window_m: Optional[float] = None, rate=None) -> float:
    """Return the transit FWHM in MHz, transition axis, for the clipped beam.

    The free-space value at waist `w0_m` is corrected for the collection window and for the
    profile of the beam.
    """
    from .constants import transit_fwhm_from_w0
    from .fullmodel import collection_z_ratio_m2, transit_collection_factor
    zr = collection_z_ratio_m2(float(w0_m), float(m2)) if z_ratio is None else float(z_ratio)
    ref_bare = transit_fwhm_from_w0(float(w0_m), float(T_C), isotope=isotope)
    if zr <= 0.0:
        return ref_bare
    corr = 1.0
    m2_free = float(m2)
    if beam is not None and not isinstance(beam, _FreeGaussianBeam):
        hw = half_window_m
        if hw is None:
            z_R = math.pi * float(w0_m) ** 2 / (float(m2) * LAMBDA_LASER_M)
            hw = zr * z_R
        m2_free = 1.0                      # the beam carries M2; the free-space terms only normalize
        ref_beam = _FreeGaussianBeam(float(w0_m), 1.0)
        corr = (effective_transit_radius(ref_beam, hw, rate=rate)
               / effective_transit_radius(beam, hw, rate=rate))
    # The product is grouped as ref_bare * (collection_factor * corr) so that results are
    # reproduced bit for bit.
    return ref_bare * (transit_collection_factor(float(w0_m), m2_free) * corr)
