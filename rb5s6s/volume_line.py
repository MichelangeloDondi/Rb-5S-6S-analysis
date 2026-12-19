"""Joint per-path line of the atoms: the atom sampler, the beam interface, the two-time
correlation spectrum, and its fast tabulated form.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Optional, Tuple

import numpy as np
from scipy.signal import fftconvolve

from ._compat import trapezoid
from .constants import K_B_J_PER_K, LAMBDA_LASER_M, M_RB85_KG, M_RB87_KG, RHO_RETRO
from .lineshape import RAMP_SIDE, gaussian, lorentzian

__all__ = [
    "GaussianBeam", "ReturnBeam", "collection_half_window_m", "sample_atoms", "joint_spectrum",
    "coherent_line_from_atoms", "JointTable",
    "B_CUT", "TAU_EDGE", "N_TAU",
]

#: Impact parameters are sampled out to this many beam radii (the same value as `B_CUT` in
#: `scripts/run_kernel_mc.py`).
B_CUT = 3.0
TAIL_FRACTION = 0.20          # the mixture proposal's uniform component
B_CUT_CLIPPED = 8.0           # the rings of a clipped beam fall as a power law, so three radii
                              # truncate 2.4e-4 of the two-photon weight against 2.3e-16
                              # for a Gaussian; 8.0 matches `beam_field.shift_density`

TAU_EDGE = 6.0
N_TAU = 301

HOMOG_STEP_MHZ = 0.01
HOMOG_MARGIN_MHZ = 40.0


class GaussianBeam:
    """Default beam: a diverging Gaussian TEM00 beam, with M2 entering the Rayleigh range."""

    def __init__(self, w0_m: float, m2: float = 1.0, lambda_m: float = LAMBDA_LASER_M):
        if not (float(w0_m) > 0.0):
            raise ValueError(f"GaussianBeam: w0_m must be positive, got {w0_m!r}")
        if not (float(m2) >= 1.0):
            # M^2 >= 1 is a physical limit and not a fit bound (the same limit as in
            # fullmodel.collection_z_ratio_m2): no real beam is better than diffraction limited.
            raise ValueError(
                f"GaussianBeam: m2={m2!r} is below the diffraction limit; M^2 = 1 is the ideal "
                "beam and no real beam is better than one.")
        self.w0_m = float(w0_m)
        self.m2 = float(m2)
        self.lambda_m = float(lambda_m)
        self.z_R_m = math.pi * self.w0_m ** 2 / (self.m2 * self.lambda_m)

    def w(self, z_m):
        """Beam radius at axial position z_m."""
        z_m = np.asarray(z_m, dtype=float)
        return self.w0_m * np.sqrt(1.0 + (z_m / self.z_R_m) ** 2)

    def u(self, b_m, z_m):
        """Intensity at impact parameter b_m and axial position z_m, relative to the peak on axis
        at the waist."""
        w = self.w(z_m)
        b_m = np.asarray(b_m, dtype=float)
        return (self.w0_m / w) ** 2 * np.exp(-2.0 * b_m ** 2 / w ** 2)

    def __repr__(self) -> str:
        return f"GaussianBeam(w0_m={self.w0_m!r}, m2={self.m2!r}, lambda_m={self.lambda_m!r})"


def collection_half_window_m(beam: "GaussianBeam", z_ratio: float) -> float:
    """Half-length of the collected column, `z_ratio * beam.z_R_m`.

    z_ratio is the dimensionless collection ratio Z/z_R (the convention of
    `fullmodel.collection_z_ratio_m2`). The caller supplies it, so this module does not depend
    on the collection-optics constants of the fitter.
    """
    if not hasattr(beam, "z_R_m"):
        raise AttributeError(
            "collection_half_window_m needs a beam exposing z_R_m (GaussianBeam's own "
            f"convenience attribute); {type(beam).__name__} has none, so pass half_window_m "
            "directly instead")
    return float(z_ratio) * float(beam.z_R_m)


class ReturnBeam:
    """Retroreflected (return) beam: the forward field with intensity ratio rho, optionally with a
    magnification, an M2 mismatch and a focus or transverse offset."""

    def __init__(self, forward, *, rho: float = RHO_RETRO, magnification: float = 1.0, m2: float = 1.0,
                 focus_offset_m: float = 0.0, offset_m: float = 0.0):
        if not (float(rho) > 0.0):
            raise ValueError(f"ReturnBeam: rho must be positive, got {rho!r}: with no return there is no Doppler-free "
                             "rate")
        if not (float(magnification) > 0.0):
            raise ValueError(f"ReturnBeam: magnification must be positive, got {magnification!r}")
        if not (float(m2) >= 1.0):
            raise ValueError(f"ReturnBeam: m2={m2!r} is below the diffraction limit")
        for name, val in (("focus_offset_m", focus_offset_m), ("offset_m", offset_m)):
            if not math.isfinite(float(val)):
                raise ValueError(f"ReturnBeam: {name} must be finite, got {val!r}")
        self.forward = forward
        self.rho = float(rho)
        self.magnification = float(magnification)
        self.m2 = float(m2)
        self.focus_offset_m = float(focus_offset_m)
        self.offset_m = float(offset_m)
        self._forward_u = getattr(forward, "u_fast", None) or forward.u

    @property
    def matched(self) -> bool:
        """True when the return is the forward field itself (only rho may differ)."""
        return (self.magnification == 1.0 and self.m2 == 1.0 and self.focus_offset_m == 0.0
                and self.offset_m == 0.0)

    def registry_terms(self) -> frozenset:
        """Model-registry ids that this return adds to the matched one (`results/model_terms.csv`).

        A magnification or an M2 mismatch gives `retro_mismatch`; each displacement has its own id.
        """
        out = set()
        if self.magnification != 1.0 or self.m2 != 1.0:
            out.add("retro_mismatch")
        if self.focus_offset_m != 0.0:
            out.add("retro_focus_offset")
        if self.offset_m != 0.0:
            out.add("retro_offset")
        return frozenset(out)

    def u(self, x_m, y_m, z_m):
        """Intensity of the return at (x, y, z), relative to the peak of the matched return."""
        m = self.magnification
        x = np.asarray(x_m, dtype=float)
        y = np.asarray(y_m, dtype=float)
        r = np.sqrt((x - self.offset_m) ** 2 + y ** 2) / m
        zeta = (np.asarray(z_m, dtype=float) - self.focus_offset_m) * (self.m2 / m ** 2)
        r, zeta = np.broadcast_arrays(r, zeta)
        return np.asarray(self._forward_u(r, zeta), dtype=float) / m ** 2

    def __repr__(self) -> str:
        return (f"ReturnBeam(forward={self.forward!r}, rho={self.rho!r}, magnification={self.magnification!r}, "
                f"m2={self.m2!r}, focus_offset_m={self.focus_offset_m!r}, offset_m={self.offset_m!r})")


def sample_atoms(rng: np.random.Generator, n: int, beam, T_C: float, half_window_m: float, *,
                 isotope: int = 87, b_cut: float = B_CUT, return_geometry: bool = False,
                 force_mixture: bool = False,
                 ) -> Tuple[np.ndarray, ...]:
    """Flux-weighted, axially sampled atom ensemble that a focused two-photon beam sees in steady
    state.

    Returns (w, v, u_b, flux_len), and also (b, z0) when `return_geometry` is True.
    """
    n = int(n)
    m = M_RB87_KG if int(isotope) == 87 else M_RB85_KG
    sv = math.sqrt(K_B_J_PER_K * (float(T_C) + 273.15) / m)
    z0 = rng.uniform(-half_window_m, half_window_m, n) if half_window_m > 0 else np.zeros(n)
    w = np.asarray(beam.w(z0), dtype=float)
    gaussian = isinstance(beam, GaussianBeam) and not force_mixture
    cut = float(b_cut) if gaussian else max(float(b_cut), B_CUT_CLIPPED)
    r_max = cut * w
    if not gaussian:
        table_limit = getattr(beam, "b_table_limit_m", None)
        if table_limit is not None:
            r_max = np.minimum(r_max, np.asarray(table_limit(z0), dtype=float))
    sig_b = w / (2.0 * math.sqrt(2.0))
    if gaussian:
        b = np.minimum(np.abs(rng.normal(0.0, 1.0, n)) * sig_b, r_max)
        imp_b = w * np.exp(4.0 * b ** 2 / w ** 2)
    else:
        pick = rng.random(n) < TAIL_FRACTION
        b = np.where(pick, rng.random(n) * r_max,
                     np.minimum(np.abs(rng.normal(0.0, 1.0, n)) * sig_b, r_max))
        p_core = math.sqrt(2.0 / math.pi) / sig_b * np.exp(-0.5 * (b / sig_b) ** 2)
        imp_b = 1.0 / ((1.0 - TAIL_FRACTION) * p_core + TAIL_FRACTION / r_max)
    v = np.maximum(np.abs(rng.normal(0.0, sv, n)), 1e-9 * sv)
    u_b = np.asarray(beam.u(b, z0), dtype=float)
    flux_len = v * imp_b * v
    if return_geometry:
        return w, v, u_b, flux_len, b, z0
    return w, v, u_b, flux_len


def joint_spectrum(*, S0_mhz: float, gamma_hom_mhz: float, beam, T_C: float,
                   half_window_m: float, n_path: int, seed: int, delta_mhz: np.ndarray,
                   n_tau: int = N_TAU, tau_edge: float = TAU_EDGE,
                   sigma_laser_mhz: float = 0.0, sign: float = RAMP_SIDE,
                   isotope: int = 87, homog_step_mhz: float = HOMOG_STEP_MHZ,
                   homog_margin_mhz: float = HOMOG_MARGIN_MHZ, chord: str = "auto",
                   retro: Optional["ReturnBeam"] = None) -> np.ndarray:
    """Joint per-path line: the two-time correlation with dephasing, atom-sampled over an
    axially divergent beam.

    Homogeneous broadening and the laser width are common to all atoms and are applied to the
    sampled coherent line.
    """
    delta_mhz = np.asarray(delta_mhz, dtype=float)
    if chord == "auto":
        chord = "gaussian" if isinstance(beam, GaussianBeam) else "beam"
    if chord not in ("gaussian", "beam"):
        raise ValueError(f"joint_spectrum: chord must be 'auto', 'gaussian' or 'beam', got {chord!r}")
    gamma_hom_mhz, sigma_laser_mhz = float(gamma_hom_mhz), float(sigma_laser_mhz)
    if gamma_hom_mhz > 0.0 or sigma_laser_mhz > 0.0:
        step = float(homog_step_mhz)
        half = int(np.ceil((float(np.max(np.abs(delta_mhz))) + float(homog_margin_mhz)) / step))
        grid = np.linspace(-half * step, half * step, 2 * half + 1)       # symmetric, so that the kernels are centered
        line = joint_spectrum(S0_mhz=S0_mhz, gamma_hom_mhz=0.0, beam=beam, T_C=T_C,
                              half_window_m=half_window_m, n_path=n_path, seed=seed, delta_mhz=grid,
                              n_tau=n_tau, tau_edge=tau_edge, sigma_laser_mhz=0.0, sign=sign,
                              isotope=isotope, chord=chord, retro=retro)
        dnu = grid[1] - grid[0]
        if gamma_hom_mhz > 0.0:
            line = fftconvolve(line, lorentzian(grid, gamma_hom_mhz), mode="same") * dnu
        if sigma_laser_mhz > 0.0:
            line = fftconvolve(line, gaussian(grid, sigma_laser_mhz), mode="same") * dnu
        return np.interp(delta_mhz, grid, line, left=0.0, right=0.0)
    rng = np.random.default_rng(seed)
    w, v, u_b, flux_len, b_imp, z_ax = sample_atoms(rng, int(n_path), beam, T_C, half_window_m,
                                                    isotope=isotope, return_geometry=True,
                                                    force_mixture=retro is not None)
    phi_c = None if retro is None else rng.uniform(0.0, 2.0 * math.pi, w.shape[0])
    return coherent_line_from_atoms(S0_mhz=S0_mhz, beam=beam, w=w, v=v, u_b=u_b, flux_len=flux_len, b_m=b_imp,
                                    z_m=z_ax, delta_mhz=delta_mhz, n_tau=n_tau, tau_edge=tau_edge, sign=sign,
                                    chord=chord, retro=retro, phi_c=phi_c)


def coherent_line_from_atoms(*, S0_mhz: float, beam, w: np.ndarray, v: np.ndarray, u_b: np.ndarray,
                             flux_len: np.ndarray, b_m: np.ndarray, z_m: np.ndarray, delta_mhz: np.ndarray,
                             n_tau: int = N_TAU, tau_edge: float = TAU_EDGE, sign: float = RAMP_SIDE,
                             chord: str = "auto", retro: Optional["ReturnBeam"] = None,
                             phi_c: Optional[np.ndarray] = None) -> np.ndarray:
    """Coherent (dephasing-free) line of a given atom ensemble.

    The inputs are the arrays of `sample_atoms` with their geometry. `joint_spectrum` draws the
    atoms and calls this function.
    """
    delta_mhz = np.asarray(delta_mhz, dtype=float)
    if chord == "auto":
        chord = "gaussian" if isinstance(beam, GaussianBeam) else "beam"
    if chord not in ("gaussian", "beam"):
        raise ValueError(f"coherent_line_from_atoms: chord must be 'auto', 'gaussian' or 'beam', got {chord!r}")
    tau = np.linspace(-tau_edge, tau_edge, n_tau)
    dtau = tau[1] - tau[0]
    n2 = 1 << int(np.ceil(np.log2(2 * n_tau - 1)) + 1)
    spec = np.zeros_like(delta_mhz)
    if retro is not None:
        if phi_c is None or np.shape(phi_c) != np.shape(w):
            raise ValueError("coherent_line_from_atoms: a two-field line needs one chord direction phi_c per atom")
        u_f = getattr(beam, "u_fast", None) or beam.u
        rho = float(retro.rho)
        for c0 in range(0, w.shape[0], 2048):                # chunked: 2048 x n_tau points a call
            sl = slice(c0, min(c0 + 2048, w.shape[0]))
            along = w[sl, None] * tau[None, :]
            r_f = np.sqrt(b_m[sl, None] ** 2 + along ** 2)
            zz = np.broadcast_to(z_m[sl, None], r_f.shape)
            env_f = np.asarray(u_f(r_f, zz), dtype=float)
            cph, sph = np.cos(phi_c[sl])[:, None], np.sin(phi_c[sl])[:, None]
            env_r = retro.u(b_m[sl, None] * cph - along * sph, b_m[sl, None] * sph + along * cph, zz)
            for k, i in enumerate(range(sl.start, sl.stop)):
                dt = (w[i] / v[i]) * dtau
                shift = (env_f[k] + rho * env_r[k]) / (1.0 + rho)
                phi = sign * 2.0 * math.pi * float(S0_mhz) * 1e6 * np.cumsum(shift) * dt
                f = np.sqrt(env_f[k] * env_r[k]) * np.exp(1j * phi)
                spec += flux_len[i] * _atom_spectrum(f, dt, n_tau, n2, delta_mhz)
        return spec
    genv = np.exp(-2.0 * tau ** 2)
    cs = np.cumsum(genv)
    env_rows = None
    if chord == "beam":
        u_along = getattr(beam, "u_fast", None) or beam.u
        env_rows = np.empty((w.shape[0], n_tau))
        for c0 in range(0, w.shape[0], 2048):              # chunked: 2048 x n_tau points a call
            sl = slice(c0, min(c0 + 2048, w.shape[0]))
            r = np.sqrt(b_m[sl, None] ** 2 + (w[sl, None] * tau[None, :]) ** 2)
            env_rows[sl] = np.asarray(u_along(r, np.broadcast_to(z_m[sl, None], r.shape)), float)
    for i in range(w.shape[0]):
        dt = (w[i] / v[i]) * dtau
        if env_rows is None:
            phi = sign * 2.0 * math.pi * float(S0_mhz) * 1e6 * u_b[i] * cs * dt
            f = u_b[i] * genv * np.exp(1j * phi)
        else:
            env = env_rows[i]
            phi = sign * 2.0 * math.pi * float(S0_mhz) * 1e6 * np.cumsum(env) * dt
            f = env * np.exp(1j * phi)
        spec += flux_len[i] * _atom_spectrum(f, dt, n_tau, n2, delta_mhz)
    return spec


def _atom_spectrum(f: np.ndarray, dt: float, n_tau: int, n2: int, delta_mhz: np.ndarray) -> np.ndarray:
    """Coherent spectrum of one atom on `delta_mhz`, from its amplitude `f` sampled at step `dt`.

    The linear autocorrelation is computed by a zero-padded FFT, transformed onto the frequency
    axis of the atom and then interpolated.
    """
    Fa = np.fft.fft(f, n2)
    C = np.fft.ifft(np.abs(Fa) ** 2)
    Cd = np.concatenate([C[n2 - (n_tau - 1):], C[:n_tau]]) * dt       # linear autocorr, lags -(n_tau-1)..n_tau-1
    buf = np.zeros(n2, dtype=complex)
    buf[:n_tau] = Cd[n_tau - 1:]                 # lags 0 .. n_tau-1
    buf[n2 - (n_tau - 1):] = Cd[:n_tau - 1]       # lags -(n_tau-1) .. -1
    S = np.fft.fft(buf) * dt
    freq_hz = np.fft.fftfreq(n2, d=dt)
    order = np.argsort(freq_hz)
    return np.interp(delta_mhz, freq_hz[order] / 1e6, np.real(S[order]), left=0.0, right=0.0)


class JointTable:
    """Fast form of `joint_spectrum`: a table of the coherent (gamma_hom=0, no laser) line M_coh
    over a (S0, w0) grid at one fixed (M2, T_C).

    The homogeneous Lorentzian and the laser Gaussian are applied at evaluation time and are
    not stored in the table.
    """

    def __init__(self, *, S0_grid: np.ndarray, w0_grid: np.ndarray, table: np.ndarray,
                delta_mhz: np.ndarray, m2: float, T_C: float, n_path: int, seed: int,
                z_ratio: float, half_window_m: float = float("nan"), isotope: int = 87):
        self.S0_grid = np.asarray(S0_grid, dtype=float)
        self.w0_grid = np.asarray(w0_grid, dtype=float)
        self.table = np.asarray(table, dtype=float)
        self.delta_mhz = np.asarray(delta_mhz, dtype=float)
        if self.table.shape != (self.S0_grid.size, self.w0_grid.size, self.delta_mhz.size):
            raise ValueError(
                f"JointTable: table shape {self.table.shape} does not match "
                f"(n_S0={self.S0_grid.size}, n_w0={self.w0_grid.size}, "
                f"n_delta={self.delta_mhz.size})")
        if self.S0_grid.size < 2 or self.w0_grid.size < 1:
            raise ValueError("JointTable: S0_grid needs at least two points and w0_grid at least one")
        if not (np.all(np.diff(self.S0_grid) > 0) and np.all(np.diff(self.w0_grid) > 0)):
            raise ValueError("JointTable: S0_grid and w0_grid must both ascend strictly")
        self.m2 = float(m2)
        self.T_C = float(T_C)
        self.n_path = int(n_path)
        self.seed = int(seed)
        self.z_ratio = float(z_ratio)
        self.half_window_m = float(half_window_m)
        self.isotope = int(isotope)

    @classmethod
    def build(cls, *, S0_grid: np.ndarray, w0_grid: np.ndarray, delta_mhz: np.ndarray,
             m2: float, T_C: float, n_path: int, seed: int = 0, z_ratio: float = 0.6,
             n_tau: int = N_TAU, tau_edge: float = TAU_EDGE,
             beam_factory: Optional[Callable[[float], object]] = None,
             isotope: int = 87, half_window_m: Optional[float] = None,
             retro_factory: Optional[Callable[[object], "ReturnBeam"]] = None) -> "JointTable":
        """Compute the table by running `joint_spectrum` at every (S0, w0) grid point."""
        S0_grid = np.asarray(S0_grid, dtype=float)
        w0_grid = np.asarray(w0_grid, dtype=float)
        delta_mhz = np.asarray(delta_mhz, dtype=float)
        if beam_factory is None:
            beam_factory = lambda w0_m: GaussianBeam(float(w0_m), float(m2))  # noqa: E731
        table = np.empty((S0_grid.size, w0_grid.size, delta_mhz.size), dtype=float)
        for j, w0v in enumerate(w0_grid):
            beam = beam_factory(float(w0v))
            hw = float(half_window_m) if half_window_m is not None else collection_half_window_m(beam, z_ratio)
            retro = None if retro_factory is None else retro_factory(beam)
            for i, s0v in enumerate(S0_grid):
                table[i, j] = joint_spectrum(
                    S0_mhz=float(s0v), gamma_hom_mhz=0.0, beam=beam, T_C=T_C,
                    half_window_m=hw, n_path=n_path, seed=seed, delta_mhz=delta_mhz,
                    n_tau=n_tau, tau_edge=tau_edge, sigma_laser_mhz=0.0, isotope=isotope, retro=retro)
        return cls(S0_grid=S0_grid, w0_grid=w0_grid, table=table, delta_mhz=delta_mhz, m2=m2,
                  T_C=T_C, n_path=n_path, seed=seed, z_ratio=z_ratio,
                  half_window_m=(float("nan") if half_window_m is None else float(half_window_m)),
                  isotope=isotope)

    def _bilinear(self, s0q: float, w0q: float) -> np.ndarray:
        """Bilinear interpolation of the tabulated M_coh curve in (S0, w0).

        An out-of-range query uses the nearest edge cell, so the curve is extrapolated linearly
        from that cell and not held at the edge value.
        """
        S0g, w0g, table = self.S0_grid, self.w0_grid, self.table
        n_s0, n_w0 = S0g.size, w0g.size
        i = int(np.clip(np.searchsorted(S0g, s0q) - 1, 0, n_s0 - 2))
        ts = (s0q - S0g[i]) / (S0g[i + 1] - S0g[i])
        if n_w0 == 1:
            if abs(float(w0q) - float(w0g[0])) > 1e-9 * float(w0g[0]):
                raise ValueError(f"JointTable: a one-waist table holds {w0g[0]:.6e} m and was asked for {w0q:.6e} m")
            return (1 - ts) * table[i, 0] + ts * table[i + 1, 0]
        j = int(np.clip(np.searchsorted(w0g, w0q) - 1, 0, n_w0 - 2))
        tw = (w0q - w0g[j]) / (w0g[j + 1] - w0g[j])
        c00, c10, c01, c11 = table[i, j], table[i + 1, j], table[i, j + 1], table[i + 1, j + 1]
        return (1 - ts) * (1 - tw) * c00 + ts * (1 - tw) * c10 + (1 - ts) * tw * c01 + ts * tw * c11

    def profile(self, nu_mhz: np.ndarray, s0_mhz: float, w0_m: float, gamma_hom_mhz: float,
               sigma_laser_mhz: float = 0.0) -> np.ndarray:
        """Fast model evaluation: interpolate M_coh, then apply the homogeneous Lorentzian and the
        laser Gaussian by FFT.

        Both are applied after the interpolation and are not stored in the table, because they
        are common to all atoms.
        """
        nu_mhz = np.asarray(nu_mhz, dtype=float)
        m_coh = self._bilinear(float(s0_mhz), float(w0_m))
        dnu = self.delta_mhz[1] - self.delta_mhz[0]
        spec = m_coh
        gamma_hom_mhz = float(gamma_hom_mhz)
        sigma_laser_mhz = float(sigma_laser_mhz)
        if gamma_hom_mhz > 0.0:
            spec = fftconvolve(spec, lorentzian(self.delta_mhz, gamma_hom_mhz), mode="same") * dnu
        if sigma_laser_mhz > 0.0:
            spec = fftconvolve(spec, gaussian(self.delta_mhz, sigma_laser_mhz), mode="same") * dnu
        prof = np.interp(nu_mhz, self.delta_mhz, spec, left=0.0, right=0.0)
        area = trapezoid(prof, nu_mhz)
        return prof / area if area > 0 else prof

    @classmethod
    def cached(cls, cache_dir, tag: str = "", **build_kw) -> "JointTable":
        """Load the table cached under a key built from this module, `tag` and the build arguments,
        or build and cache it.

        The write is atomic (a temporary file is renamed into place), so two processes that
        write the same key both end with a complete file.
        """
        import hashlib
        import json
        import os
        import tempfile
        if build_kw.get("beam_factory") is not None and not tag:
            raise ValueError("JointTable.cached: a beam_factory needs a tag naming the beam, since the factory "
                             "itself has no stable text to key the table on")
        h = hashlib.sha256(Path(__file__).read_bytes())
        h.update(("tag:" + tag).encode())
        for k in sorted(build_kw):
            v = build_kw[k]
            if k == "beam_factory":
                continue
            h.update(k.encode())
            h.update(np.asarray(v, dtype=float).tobytes() if isinstance(v, (np.ndarray, list, tuple))
                     else json.dumps(v, default=repr).encode())
        path = Path(cache_dir) / f"joint_table_{h.hexdigest()[:20]}.npz"
        if path.is_file():
            return cls.load(path)
        table = cls.build(**build_kw)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".npz")
        os.close(fd)
        table.save(tmp)
        os.replace(tmp, path)
        return table

    def save(self, path) -> None:
        """Save as a single compressed `.npz`: the grids, the table, the frequency axis, and the
        scalar parameters (`m2`, `T_C`, `n_path`, `seed`, `z_ratio`, `half_window_m`, `isotope`).
        """
        np.savez_compressed(Path(path), S0_grid=self.S0_grid, w0_grid=self.w0_grid,
                            table=self.table, delta_mhz=self.delta_mhz, m2=self.m2, T_C=self.T_C,
                            n_path=self.n_path, seed=self.seed, z_ratio=self.z_ratio,
                            half_window_m=self.half_window_m, isotope=self.isotope)

    @classmethod
    def load(cls, path) -> "JointTable":
        """Read a table written by `save`."""
        with np.load(Path(path)) as d:
            return cls(S0_grid=d["S0_grid"], w0_grid=d["w0_grid"], table=d["table"],
                      delta_mhz=d["delta_mhz"], m2=float(d["m2"]), T_C=float(d["T_C"]),
                      n_path=int(d["n_path"]), seed=int(d["seed"]), z_ratio=float(d["z_ratio"]),
                      half_window_m=float(d["half_window_m"]) if "half_window_m" in d.files else float("nan"),
                      isotope=int(d["isotope"]) if "isotope" in d.files else 87)
