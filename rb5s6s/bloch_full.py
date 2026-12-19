"""Full-model Monte Carlo line shape.

For each atom, a four-level optical Bloch integration is carried out along its chord through
a focused, retro-reflected beam.
"""
from __future__ import annotations

import math
from typing import Dict, Optional, Tuple

import numpy as np

from . import constants as K
from ._compat import trapezoid
from .beam_field import ClippedBeam
from .cascade import BRANCHING_F, DRIVEN_F
from .moments import windowed_moments  # noqa: F401  (re-exported for callers/tests)
from .density import number_density_cm3
from .detection import ir_branching_5p12, mean_5p_lifetime_s
from .hyperpolarizability import two_photon_matrix_element, two_photon_rabi_hz
from .lineshape import RAMP_SIDE, aperture_onaxis_factor_actual, gaussian as _gaussian_kernel, \
    stark_shift_S0_mhz
from .vanderwaals import beta_self_anchored, impact_prefactors
from .volume_line import GaussianBeam, sample_atoms
from . import model_registry as _MR

__all__ = ["full_line", "DEFAULT_TERMS", "TERM_NAMES", "registry_terms"]

# ---------------------------------------------------------------------------------------------
# term names (a plain tuple of names; the model registry is imported as _MR)
# ---------------------------------------------------------------------------------------------
TERM_NAMES = (
    "chirp", "saturation", "cascade_F", "retro_geometry", "collisions_speed",
    "exchange_by_line", "laser", "foreign_gas", "retro_tilt", "kerr_depletion", "kerr_lens",
)

DEFAULT_TERMS: Dict[str, float] = {
    "chirp": 1.0, "saturation": 1.0, "cascade_F": 1.0, "retro_geometry": 1.0,
    "collisions_speed": 1.0, "exchange_by_line": 1.0,
    "laser": 0.0, "foreign_gas": 0.0, "retro_tilt": 0.0,
    "kerr_depletion": 0.0, "kerr_lens": 0.0,
}

_G_ISO = {"87Rb": 8, "85Rb": 12}          # 2*(2I+1): ground-manifold sublevel counts
_SHIFT_OVER_HWHM = impact_prefactors()["shift_over_hwhm"]   # tan(pi/5), derived in vanderwaals.py

_F_TABLE_CACHE: Dict[Tuple[float, float], Tuple[np.ndarray, np.ndarray]] = {}


def _perturber_averaged_f_table(T_K: float, m_kg: float, n_v: int = 48, n_mu: int = 32,
                                vmax_sigma: float = 8.0, n_grid: int = 96
                                ) -> Tuple[np.ndarray, np.ndarray]:
    """Return the speed grid and the relative collisional rate F(v) of the radiator.

    F is averaged over the Maxwell distribution of the perturbers and normalized to its
    ensemble average over the radiator speeds.
    """
    key = (round(float(T_K), 6), round(float(m_kg), 20))
    cached = _F_TABLE_CACHE.get(key)
    if cached is not None:
        return cached
    sigma = math.sqrt(K.K_B_J_PER_K * T_K / m_kg)
    vmax = vmax_sigma * sigma
    v_grid = np.linspace(1e-6 * sigma, vmax, n_grid)
    v2n, v2w = np.polynomial.legendre.leggauss(n_v)
    v2n = 0.5 * vmax * (v2n + 1.0)
    v2w = 0.5 * vmax * v2w
    mun, muw = np.polynomial.legendre.leggauss(n_mu)
    p_v2 = (4.0 * np.pi * v2n ** 2 * (2.0 * np.pi * sigma ** 2) ** -1.5
           * np.exp(-v2n ** 2 / (2.0 * sigma ** 2)))
    V1 = v_grid[:, None, None]
    V2 = v2n[None, :, None]
    MU = mun[None, None, :]
    rel2 = np.clip(V1 ** 2 + V2 ** 2 - 2.0 * V1 * V2 * MU, 0.0, None)
    vrel_pow = rel2 ** 0.3                                   # (v_rel^2)^0.3 = v_rel^0.6
    inner = np.sum(vrel_pow * (muw[None, None, :] / 2.0), axis=2)     # integrate perturber angle
    F_raw = np.sum(inner * (v2w * p_v2)[None, :], axis=1)             # integrate perturber speed
    # Normalize to the density-weighted (Maxwell, not flux-weighted) ensemble average of the
    # radiator, the convention in which `vanderwaals.speed_average_factor` and
    # `beta_self_anchored` calibrate beta_self.
    p_v1 = (4.0 * np.pi * v_grid ** 2 * (2.0 * np.pi * sigma ** 2) ** -1.5
           * np.exp(-v_grid ** 2 / (2.0 * sigma ** 2)))
    dv = np.gradient(v_grid)
    ens_avg = float(np.sum(F_raw * p_v1 * dv) / np.sum(p_v1 * dv))
    F = F_raw / ens_avg
    _F_TABLE_CACHE[key] = (v_grid, F)
    return v_grid, F

#: Atomic unit of electric field, used for the Rabi frequency. The differential
#: polarizability enters only through the light shift.
from .hyperpolarizability import ATOMIC_FIELD_V_PER_M as _ATOMIC_FIELD_V_PER_M  # noqa: E402


def _conv_s_mhz_per_wm2(delta_alpha_au: float) -> float:
    return (abs(float(delta_alpha_au)) * K.ATOMIC_POLARIZABILITY_SI
            / (2.0 * K.EPS0_F_PER_M * K.C_M_PER_S * K.H_PLANCK_JS) / 1e6)


_W_IN_LO_M, _W_IN_HI_M = 0.50e-3, 14.0e-3


class _ClampedClippedBeam:
    """`ClippedBeam` with every call clamped.

    `volume_line.sample_atoms` calls `beam.w` and `beam.u` without the `clamp` keyword. The
    wrapper is defined here so that this module depends only on `rb5s6s`.
    """

    def __init__(self, inner: ClippedBeam):
        self._b = inner

    def w(self, z_m, clamp=False):
        return self._b.w(z_m, clamp=True)

    def u(self, r_m, z_m, clamp=False):
        return np.clip(np.asarray(self._b.u(r_m, z_m, clamp=True), float), 0.0, None)

    def __getattr__(self, name):
        return getattr(self._b, name)


def _beam_for_actual_focus(w0_m: float, m2: float) -> Tuple[object, str]:
    """Return a beam with actual focus `w0_m` and a note describing it.

    The beam is a `ClippedBeam`. If `w0_m` is below the diffraction floor of the bore or above
    what any clipped input produces, a plain `GaussianBeam` is returned with a note.
    """
    try:
        f_lo = float(ClippedBeam(w_in_m=_W_IN_LO_M, m2=m2).actual_focus_m())
        f_hi = float(ClippedBeam(w_in_m=_W_IN_HI_M, m2=m2).actual_focus_m())
    except Exception as exc:  # an M2 that the propagated field cannot describe
        # gaussian-limit: the propagated field fails at this node; the note states it
        return GaussianBeam(w0_m, m2), f"gaussian: the propagated field failed at this node ({exc})"
    if not (f_hi <= w0_m <= f_lo):
        side = "below the bore's floor" if w0_m < f_hi else "wider than any clipped input produces"
        # gaussian-limit: a waist outside the range of the bore; the returned note states it
        return (GaussianBeam(w0_m, m2),
                f"gaussian: {w0_m * 1e6:.2f} um is {side} ({f_hi * 1e6:.2f} to {f_lo * 1e6:.2f} um)")
    lo, hi = _W_IN_LO_M, _W_IN_HI_M
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if float(ClippedBeam(w_in_m=mid, m2=m2).actual_focus_m()) > w0_m:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-9:
            break
    w_in = 0.5 * (lo + hi)
    beam = ClippedBeam(w_in_m=w_in, m2=m2)
    return beam, f"clipped: w_in {w_in * 1e3:.4f} mm gives focus {beam.actual_focus_m() * 1e6:.3f} um"


def _make_beam(w0_m: float, m2: float, window_beam: str) -> Tuple[object, float, str]:
    """Return (beam, aperture_on_axis_factor, note) for the requested waist and beam type."""
    if window_beam == "gaussian":
        # gaussian-limit: the caller requested the ideal beam, for validation against
        # joint_spectrum
        return GaussianBeam(w0_m, m2), 1.0, "gaussian: asked for explicitly"
    if window_beam != "clipped":
        raise ValueError(f"window_beam={window_beam!r} is neither 'clipped' nor 'gaussian'")
    beam, note = _beam_for_actual_focus(w0_m, m2)
    if isinstance(beam, GaussianBeam):
        return beam, 1.0, note
    ap = float(aperture_onaxis_factor_actual(w0_m, clamp_floor=True))
    return _ClampedClippedBeam(beam), ap, note


def _thermal_share(peak: str) -> Tuple[float, int]:
    """Return (f_g, isotope).

    f_g is the thermal population share (2F+1)/(2(2I+1)) of the driven ground level, with
    (isotope, F) taken from `cascade.DRIVEN_F`; the isotope is an int for `sample_atoms`.
    """
    iso_s, F = DRIVEN_F[peak]
    iso = int(iso_s[:2])
    return (2 * F + 1) / _G_ISO[iso_s], iso


def _frozen_means(env_f, env_r, tt):
    """Return the envelope of each arm frozen for the case with `chirp` off.

    It is the average along the chord, weighted by the drive rate.
    """
    def _ratio(num, den):
        out = np.zeros_like(num)
        return np.divide(num, den, out=out, where=den > 0.0)

    ef = np.atleast_2d(np.asarray(env_f, float))
    if env_r is None:
        wgt = ef * ef
        return _ratio(trapezoid(ef * wgt, tt, axis=-1), trapezoid(wgt, tt, axis=-1))[:, None], None
    er = np.atleast_2d(np.asarray(env_r, float))
    wgt = ef * er
    den = trapezoid(wgt, tt, axis=-1)
    return (_ratio(trapezoid(ef * wgt, tt, axis=-1), den)[:, None],
            _ratio(trapezoid(er * wgt, tt, axis=-1), den)[:, None])


def registry_terms(t: Dict[str, float], *, clipped: bool, half_window_m: float, s0_mhz: float,
                   retro_kind: str, retro_axial: str, retro_waist_ratio: float, retro_offset_w0: float,
                   sigma_laser_mhz: float, gamma_laser_l_mhz: float, gamma_foreign_mhz: float,
                   retro_tilt_theta_rad: float, kerr_depletion_frac: float, kerr_lens_frac: float) -> set:
    """Return the registry term ids (`rb5s6s.model_registry`) that a configured `full_line`
    executes, determined from its settings before any atom is drawn.
    """
    on = {k: abs(float(v)) > 0.0 for k, v in t.items()}
    ex = {"natural_width", "transit", "beam_quality_m2"}
    if half_window_m > 0.0:
        ex.add("axial_collection_window")
    if s0_mhz > 0.0:
        ex.add("ac_stark_ramp")
        if on["chirp"]:
            ex.add("transit_chirp")
    if clipped:
        ex.add("bore_clipping")
    if on["saturation"]:
        ex |= {"saturation", "companion_pull_reduction"}
    if on["cascade_F"]:
        ex |= {"depletion_cascade", "hyperfine_pumping"}
    if on["collisions_speed"]:
        ex |= {"self_broadening_vdw", "speed_dependent_collisional_width", "speed_dependent_collisional_shift",
               "collisional_shift"}
    elif on["exchange_by_line"]:
        ex.add("self_broadening_vdw")
    if on["laser"] and (sigma_laser_mhz > 0.0 or gamma_laser_l_mhz > 0.0):
        ex.add("laser_kernel")
    if on["foreign_gas"] and gamma_foreign_mhz > 0.0:
        ex.add("foreign_gas")
    if on["retro_tilt"] and retro_tilt_theta_rad != 0.0:
        ex.add("retro_tilt")
    if on["kerr_depletion"] and kerr_depletion_frac > 0.0:
        ex.add("two_photon_absorption")
    if on["kerr_lens"] and kerr_lens_frac != 0.0:
        ex.add("kerr_lens")
    if on["retro_geometry"]:
        if retro_kind == "gaussian" and retro_waist_ratio != 1.0:
            ex.add("retro_mismatch")
        if retro_offset_w0 != 0.0:
            ex.add("retro_offset")
        if retro_axial == "own_z":
            ex.add("retro_focus_offset")
    return ex


# ---------------------------------------------------------------------------------------------
# the public entry point
# ---------------------------------------------------------------------------------------------
def full_line(delta_mhz, *, peak: str, P_W: float, T_C: float, w0_m: float, M2: float = 1.0,
             rho: float = 0.94, n_path: int = 4000, seed: int = 0,
             terms: Optional[Dict[str, float]] = None, window_beam: str = "clipped",
             intensity_scale: float = 1.0, consumer: Optional[str] = None,
             registry: Optional[str] = None, **numerics):
    """Return the flux-weighted detected 795 nm signal per detuning, and a dict describing the run."""
    t = dict(DEFAULT_TERMS)
    if terms:
        unknown = set(terms) - set(TERM_NAMES)
        if unknown:
            raise ValueError(f"full_line: terms has unknown keys {sorted(unknown)}")
        t.update({k: float(v) for k, v in terms.items()})

    n_tau = int(numerics.get("n_tau", 301))
    tau_edge = float(numerics.get("tau_edge", 4.0))
    batch = int(numerics.get("batch", 256))
    max_sub = int(numerics.get("max_sub", 40))
    delta_alpha_au = float(numerics.get("delta_alpha_au", K.DELTA_ALPHA_AU))
    sigma_laser_mhz = float(numerics.get("sigma_laser_mhz", 0.0))
    gamma_laser_l_mhz = float(numerics.get("gamma_laser_l_mhz", 0.0))
    gamma_foreign_mhz = float(numerics.get("gamma_foreign_mhz", 0.0))
    retro_waist_ratio = float(numerics.get("retro_waist_ratio", 1.0))
    retro_offset_w0 = float(numerics.get("retro_offset_w0", 0.0))
    retro_tilt_theta_rad = float(numerics.get("retro_tilt_theta_rad", 0.0))
    kerr_depletion_frac = float(numerics.get("kerr_depletion_frac", 0.0))
    kerr_lens_frac = float(numerics.get("kerr_lens_frac", 0.0))
    chord = str(numerics.get("chord", "auto"))
    retro_kind = str(numerics.get("retro_kind", "imaged"))
    retro_axial = str(numerics.get("retro_axial", "own_z"))
    retro_focus_offset_m = float(numerics.get("retro_focus_offset_m", 0.0))
    retro_curvature = str(numerics.get("retro_curvature", "on"))
    if retro_curvature not in ("on", "off"):
        raise ValueError(f"full_line: retro_curvature is 'on' or 'off', not {retro_curvature!r}")
    dropped_flux_budget = float(numerics.get("dropped_flux_budget", 1e-3))
    if chord not in ("auto", "gaussian", "beam"):
        raise ValueError(f"full_line: chord={chord!r} is not 'auto', 'gaussian' or 'beam'")
    if retro_kind not in ("imaged", "gaussian"):
        raise ValueError(f"full_line: retro_kind={retro_kind!r} is not 'imaged' or 'gaussian'")
    if retro_axial not in ("own_z", "focal"):
        raise ValueError(f"full_line: retro_axial={retro_axial!r} is not 'own_z' or 'focal'")
    if retro_kind == "imaged" and retro_waist_ratio != 1.0:
        raise ValueError("full_line: an imaged return has the size of the forward beam, so a "
                         f"retro_waist_ratio of {retro_waist_ratio} needs retro_kind='gaussian'")
    if retro_axial == "focal" and (retro_kind != "gaussian" or retro_focus_offset_m != 0.0):
        raise ValueError("full_line: retro_axial='focal' is the Gaussian return read at z = 0, which "
                         "has no displaced focus: it needs retro_kind='gaussian' and retro_focus_offset_m=0")
    if consumer not in ("twin", "mc"):
        raise ValueError("full_line: name the consumer, 'twin' or 'mc', so the registry can check the "
                         "terms this line executes before its first atom")
    # Direct overrides, for a validation that must inject the parameters of a reference rather
    # than recompute them, so that a test isolates the optical Bloch equations from a formula
    # difference elsewhere. None means that the physics of this module is used.
    s0_ref_mhz_override = numerics.get("s0_ref_mhz_override")
    om0_ref_hz_override = numerics.get("om0_ref_hz_override")
    gamma_p_hz_override = numerics.get("gamma_p_hz_override")
    gamma_extra_mhz_override = numerics.get("gamma_extra_mhz_override")

    delta_mhz = np.asarray(delta_mhz, dtype=float)
    n_delta = delta_mhz.size
    P_eff = float(P_W) * float(intensity_scale)

    f_g_thermal, iso_from_peak = _thermal_share(peak)
    isotope = int(numerics.get("isotope", iso_from_peak))

    beam, ap_factor, beam_note = _make_beam(float(w0_m), float(M2), window_beam)

    lam_nm = K.PEAKS[peak]["lambda_nm"]
    S0_ref_mhz = (stark_shift_S0_mhz(P_eff, w0_m, rho, delta_alpha_au=delta_alpha_au) * ap_factor
                 if s0_ref_mhz_override is None else float(s0_ref_mhz_override))
    Om0_ref_hz = (two_photon_rabi_hz(P_eff, w0_m, rho, lam_nm=lam_nm) * ap_factor
                 if om0_ref_hz_override is None else float(om0_ref_hz_override))
    I_arm0_wm2 = ap_factor * 2.0 * P_eff / (math.pi * float(w0_m) ** 2)
    conv_s = _conv_s_mhz_per_wm2(delta_alpha_au)
    T_matrix_au = two_photon_matrix_element(lam_nm=lam_nm)
    HARTREE_HZ = K.HARTREE_J / K.H_PLANCK_JS

    executed: set = set()

    def _on(name: str) -> bool:
        return abs(t[name]) > 0.0

    # -------------------------------------------------------------- population sample (once)
    rng = np.random.default_rng(seed)
    if "half_window_m" in numerics:
        half_window_m = float(numerics["half_window_m"])
    else:
        from .fullmodel import collection_z_ratio_m2
        from .volume_line import collection_half_window_m as _coll_half_window_m
        half_window_m = _coll_half_window_m(beam, collection_z_ratio_m2(w0_m, M2))
    clipped = not isinstance(beam, GaussianBeam)
    chord_mode = ("beam" if clipped else "gaussian") if chord == "auto" else chord
    executes = registry_terms(
        t, clipped=clipped, half_window_m=half_window_m, s0_mhz=float(S0_ref_mhz), retro_kind=retro_kind,
        retro_axial=retro_axial, retro_waist_ratio=retro_waist_ratio, retro_offset_w0=retro_offset_w0,
        sigma_laser_mhz=sigma_laser_mhz, gamma_laser_l_mhz=gamma_laser_l_mhz, gamma_foreign_mhz=gamma_foreign_mhz,
        retro_tilt_theta_rad=retro_tilt_theta_rad, kerr_depletion_frac=kerr_depletion_frac,
        kerr_lens_frac=kerr_lens_frac)
    regime = "2025" if (float(P_W) <= 0.270 + 1e-9 and float(T_C) <= 130.0 + 1e-9) else "campaign"
    if registry is None:
        registry_block = _MR.preflight(consumer, regime, executes)
    else:
        _carried = set(_MR.carried_term_ids(consumer, regime))
        registry_block = _MR.preflight(consumer, regime, executes, scope="study",
                                       gaps={x: str(registry) for x in _carried - executes},
                                       extras={x: str(registry) for x in executes - _carried})
    # The draws are the same when the geometry is returned (see the docstring of
    # `sample_atoms`), so the first four arrays are unchanged.
    w_arr, v_arr, u_b, flux, b_arr, z_arr = sample_atoms(rng, int(n_path), beam, T_C, half_window_m,
                                                         isotope=isotope, return_geometry=True)
    n = w_arr.size

    if _on("collisions_speed") or _on("exchange_by_line"):
        n_cm3 = float(number_density_cm3(T_C))
        beta_mean_khz = beta_self_anchored(T_C + 273.15, n_cm3=1e12)["beta6_khz"]
        beta_mean_khz *= t["exchange_by_line"]
        gamma_self_mean_mhz = beta_mean_khz * 1e-3 * (n_cm3 / 1e12)
    else:
        gamma_self_mean_mhz = 0.0

    if gamma_extra_mhz_override is not None:
        # A homogeneous width injected whole by a validation, with no associated shift of the
        # real detuning.
        gamma_c_mhz = np.full(n, float(gamma_extra_mhz_override))
        shift_c_mhz = np.zeros(n)
    elif _on("collisions_speed"):
        m_kg = K.M_RB87_KG if isotope == 87 else K.M_RB85_KG
        sv_full = math.sqrt(K.K_B_J_PER_K * (float(T_C) + 273.15) / m_kg)
        vz = rng.normal(0.0, sv_full, n)
        v_full = np.sqrt(v_arr ** 2 + vz ** 2)
        v_grid, F_tab = _perturber_averaged_f_table(float(T_C) + 273.15, m_kg)
        f_of_v = np.interp(v_full, v_grid, F_tab)
        gamma_c_mhz = gamma_self_mean_mhz * t["collisions_speed"] * f_of_v
        shift_c_mhz = -gamma_c_mhz * _SHIFT_OVER_HWHM / 2.0
    else:
        gamma_c_mhz = np.full(n, gamma_self_mean_mhz)
        shift_c_mhz = np.zeros(n)

    if _on("retro_tilt"):
        sv = math.sqrt(K.K_B_J_PER_K * (float(T_C) + 273.15)
                       / (K.M_RB87_KG if isotope == 87 else K.M_RB85_KG))
        v_x = rng.normal(0.0, sv, n)
        k_drive = 2.0 * math.pi / K.LAMBDA_LASER_M
        tilt_mhz = (k_drive * retro_tilt_theta_rad * v_x) / (2.0 * math.pi) / 1e6
    else:
        tilt_mhz = np.zeros(n)

    extra_homog_mhz = (gamma_c_mhz + gamma_laser_l_mhz * t["laser"]
                       + gamma_foreign_mhz * t["foreign_gas"])
    gamma_perp_floor_mhz = float(np.min(extra_homog_mhz)) if n else 0.0

    # ---------------------------------------------------- the retro-geometry return-beam factors
    do_retro = _on("retro_geometry")
    ret_own_z = do_retro and retro_axial == "own_z"
    if ret_own_z:
        ret_beam = beam if retro_kind == "imaged" else GaussianBeam(float(w0_m) * retro_waist_ratio, float(M2))
        b_ret_arr = np.abs(b_arr - retro_offset_w0 * float(w0_m))
        z_ret_arr = (retro_focus_offset_m - z_arr) if retro_kind == "imaged" else (z_arr - retro_focus_offset_m)
        u_b_ret = None
        ratio_w = None
        executed.add("retro_geometry")
    elif do_retro:
        # gaussian-limit: the Gaussian return at the focus, kept as the comparison case
        ret_beam = GaussianBeam(float(w0_m) * retro_waist_ratio, float(M2))
        w_z0 = w_arr
        z0 = np.zeros(n)
        with np.errstate(divide="ignore", invalid="ignore"):
            b_est = np.where(u_b > 0.0, w_z0 / math.sqrt(2.0)
                             * np.sqrt(np.maximum(-np.log(np.clip(u_b, 1e-300, 1.0)), 0.0)), 0.0)
        b_ret = np.abs(b_est - retro_offset_w0 * float(w0_m))
        u_b_ret = np.asarray(ret_beam.u(b_ret, z0), float)
        w_ret_z0 = np.asarray(ret_beam.w(z0), float)
        ratio_w = w_z0 / np.maximum(w_ret_z0, 1e-300)
        executed.add("retro_geometry")
    else:
        u_b_ret = None
        ratio_w = None

    curv_arr = np.zeros(n)
    if ret_own_z and retro_kind == "imaged" and retro_focus_offset_m != 0.0 and retro_curvature == "on":
        z_R_fwd = math.pi * float(w0_m) ** 2 / (float(M2) * K.LAMBDA_LASER_M)
        c_z = z_arr / (z_arr ** 2 + z_R_fwd ** 2) + z_ret_arr / (z_ret_arr ** 2 + z_R_fwd ** 2)
        curv_arr = (2.0 * math.pi / K.LAMBDA_LASER_M) * v_arr * w_arr * c_z
        executed.add("retro_curvature")

    def _along(bm, bb, zz):
        """Return a beam read along chords, shape (nb, ntt).

        The clipped table is read through `u_fast`, which gives zero beyond its reach instead of
        repeating the edge value as a clamp would; a Gaussian is read through `u`.
        """
        f = getattr(bm, "u_fast", None) or bm.u
        return np.asarray(f(bb, np.broadcast_to(zz, bb.shape)), float)

    if _on("chirp"):
        executed.add("chirp")
    if _on("saturation"):
        executed.add("saturation")
    b_survival = 1.0
    if _on("cascade_F"):
        b_survival = 1.0 - BRANCHING_F[peak]
        executed.add("cascade_F")
    if _on("exchange_by_line"):
        executed.add("exchange_by_line")
    if _on("collisions_speed"):
        executed.add("collisions_speed")
    if _on("laser"):
        executed.add("laser")
    if _on("foreign_gas"):
        executed.add("foreign_gas")
    if _on("retro_tilt"):
        executed.add("retro_tilt")
    if _on("kerr_depletion"):
        executed.add("kerr_depletion")
    if _on("kerr_lens"):
        executed.add("kerr_lens")

    sat_scale = 1.0 if _on("saturation") else 1e-2
    sat_renorm = 1.0 if _on("saturation") else 1e4

    Gamma_e = 2.0 * math.pi * K.GAMMA_NAT_HZ            # 6S population decay, 1/s
    Gamma_p = (1.0 / mean_5p_lifetime_s() if gamma_p_hz_override is None
              else float(gamma_p_hz_override))          # lumped 5P population decay, 1/s
    ir_branch = ir_branching_5p12()

    tau = np.linspace(-tau_edge, tau_edge, n_tau)
    dtau = tau[1] - tau[0]
    d_ang = 2.0 * math.pi * delta_mhz * 1e6             # (n_delta,) rad/s


    order = np.argsort(w_arr / np.maximum(v_arr, 1e-30))  # slowest chords (largest w/v) last
    step_all = (w_arr / v_arr) * dtau
    (w_s, _v_s, u_b_s, flux_s, step_s, gamma_c_s, shift_c_s, tilt_s) = (
        w_arr[order], v_arr[order], u_b[order], flux[order], step_all[order],
        gamma_c_mhz[order] if np.ndim(gamma_c_mhz) else np.full(n, gamma_c_mhz),
        shift_c_mhz[order], tilt_mhz[order])
    b_s, z_s = b_arr[order], z_arr[order]
    curv_s = curv_arr[order]
    if ret_own_z:
        b_ret_s, z_ret_s = b_ret_arr[order], z_ret_arr[order]
    elif do_retro:
        u_b_ret_s, ratio_w_s = u_b_ret[order], ratio_w[order]

    rate_bound = max(
        float(np.max(np.abs(d_ang))) if n_delta else 0.0,
        2.0 * math.pi * float(np.max(np.abs(S0_ref_mhz))) * 1e6,   # a frozen shift turns the phase too
        2.0 * math.pi * abs(Om0_ref_hz) * sat_scale,
        Gamma_e, Gamma_p,
        float(np.max(np.abs(curv_arr))) * tau_edge if n else 0.0,   # the curvature chirp's reach at the chord's end
    )
    keep = rate_bound * step_s / max_sub <= 0.5
    dropped_flux_frac = float(flux_s[~keep].sum() / max(flux_s.sum(), 1e-300))
    if dropped_flux_frac > dropped_flux_budget:
        raise ValueError(
            f"full_line: {dropped_flux_frac:.2e} of the flux would be dropped for its step count, over the "
            f"{dropped_flux_budget:.0e} budget. The slowest crossings are the tails of both the transit and the "
            f"ramp, so raise max_sub (now {max_sub}) or declare a larger dropped_flux_budget with its reason")
    idx_keep = np.nonzero(keep)[0]

    out = np.zeros(n_delta)
    n_used = 0
    for a in range(0, idx_keep.size, batch):
        sl = idx_keep[a:a + batch]
        nb = sl.size
        n_used += nb
        n_sub = max(1, int(math.ceil(rate_bound * float(step_s[sl].max()) / 0.5)))
        dt = (step_s[sl] / n_sub)[:, None]                      # (nb, 1) s per RK sub-step
        ub = u_b_s[sl][:, None]
        g_extra_mhz = (gamma_c_s[sl][:, None] + gamma_laser_l_mhz * t["laser"]
                      + gamma_foreign_mhz * t["foreign_gas"])
        gamma_perp = Gamma_e / 2.0 + math.pi * g_extra_mhz * 1e6     # (nb, 1) rad/s
        shift_dc_mhz = shift_c_s[sl][:, None] + tilt_s[sl][:, None]  # (nb, 1) real MHz offset
        curv_b = curv_s[sl][:, None]                                 # (nb, 1) rad/s per unit tau
        D_dc = 2.0 * math.pi * shift_dc_mhz * 1e6

        tt = np.linspace(-tau_edge, tau_edge, (n_tau - 1) * n_sub + 1)
        genv = np.exp(-2.0 * tt ** 2)
        # The local intensity factor of each arm along the chord is base * env. The Gaussian
        # chord uses a shared envelope and a peak for each atom; the true chord reads the beam
        # at every step.
        if chord_mode == "gaussian":
            base_f, env_f = ub, genv
        else:
            x_along = w_s[sl][:, None] * tt[None, :]
            env_f = _along(beam, np.sqrt(b_s[sl][:, None] ** 2 + x_along ** 2), z_s[sl][:, None])
            base_f = 1.0
        if ret_own_z:
            x_along = w_s[sl][:, None] * tt[None, :]
            env_r = _along(ret_beam, np.sqrt(b_ret_s[sl][:, None] ** 2 + x_along ** 2), z_ret_s[sl][:, None])
            base_r = 1.0
        elif do_retro:
            rw = ratio_w_s[sl][:, None]
            env_r = np.exp(-2.0 * (tt[None, :] * rw) ** 2)     # (nb, ntt)
            base_r = u_b_ret_s[sl][:, None]
        else:
            env_r = base_r = None
        mean_f, mean_r = (None, None) if _on("chirp") else _frozen_means(env_f, env_r, tt)

        U = np.zeros((nb, n_delta)); V = np.zeros_like(U)
        Ng = np.full((nb, n_delta), f_g_thermal)
        Ne = np.zeros_like(U); Np = np.zeros_like(U)
        Nd = np.full((nb, n_delta), 1.0 - f_g_thermal)
        Np_int = np.zeros_like(U)

        def _local_S_Om(e_fwd, e_ret):
            """Return (S_mhz, Om_hz) at one substep.

            S_mhz has shape (nb, n_delta) or (nb, 1); Om_hz has shape (nb, 1).
            """
            e_fwd_s = e_fwd if _on("chirp") else mean_f
            e_ret_s = e_ret if _on("chirp") else mean_r
            if do_retro:
                u_fwd_t, u_ret_t = base_f * e_fwd, base_r * e_ret
                u_fwd_s, u_ret_s = base_f * e_fwd_s, base_r * e_ret_s
                if _on("kerr_depletion"):
                    corr_t = 1.0 - kerr_depletion_frac * (u_fwd_t + u_ret_t)
                    corr_s = 1.0 - kerr_depletion_frac * (u_fwd_s + u_ret_s)
                    u_fwd_t, u_ret_t = u_fwd_t * corr_t, u_ret_t * corr_t
                    u_fwd_s, u_ret_s = u_fwd_s * corr_s, u_ret_s * corr_s
                I_fwd, I_ret = I_arm0_wm2 * u_fwd_t, (rho * I_arm0_wm2) * u_ret_t
                I_fwd_s, I_ret_s = I_arm0_wm2 * u_fwd_s, (rho * I_arm0_wm2) * u_ret_s
                S_mhz = RAMP_SIDE * conv_s * (I_fwd_s + I_ret_s)
                e0sq_au = (4.0 * np.sqrt(np.maximum(I_fwd * I_ret, 0.0)) / (K.EPS0_F_PER_M * K.C_M_PER_S)
                          / _ATOMIC_FIELD_V_PER_M ** 2)
                M_hz = (e0sq_au / 4.0) * T_matrix_au * HARTREE_HZ
                Om_hz = 2.0 * M_hz * sat_scale
            else:
                u_t, u_s = base_f * e_fwd, base_f * e_fwd_s
                if _on("kerr_depletion"):
                    u_t = u_t * (1.0 - kerr_depletion_frac * u_t)
                    u_s = u_s * (1.0 - kerr_depletion_frac * u_s)
                S_mhz = RAMP_SIDE * S0_ref_mhz * u_s
                Om_hz = Om0_ref_hz * sat_scale * u_t
            return S_mhz, Om_hz

        def rhs(Uc, Vc, Ngc, Nec, Npc, Ndc, e_fwd, e_ret, tau_c=0.0):
            S_mhz, Om_hz = _local_S_Om(e_fwd, e_ret)
            if _on("kerr_lens"):
                S_mhz = S_mhz + kerr_lens_frac * delta_mhz[None, :] * (base_f * e_fwd)
            D = d_ang[None, :] - 2.0 * math.pi * S_mhz * 1e6 - D_dc - curv_b * tau_c
            Om = 2.0 * math.pi * Om_hz
            dU = -gamma_perp * Uc - D * Vc
            dV = D * Uc - gamma_perp * Vc - Om * (Nec - Ngc)
            dNe = 0.5 * Om * Vc - Gamma_e * Nec
            dNg = -0.5 * Om * Vc + b_survival * Gamma_p * Npc
            dNp = Gamma_e * Nec - Gamma_p * Npc
            dNd = (1.0 - b_survival) * Gamma_p * Npc
            return dU, dV, dNg, dNe, dNp, dNd

        for k in range(tt.size - 1):
            if chord_mode == "gaussian":
                e0f, e1f = float(env_f[k]), float(env_f[k + 1])
            else:
                e0f, e1f = env_f[:, k:k + 1], env_f[:, k + 1:k + 2]
            emf = 0.5 * (e0f + e1f)
            if do_retro:
                e0r, e1r = env_r[:, k:k + 1], env_r[:, k + 1:k + 2]
                emr = 0.5 * (e0r + e1r)
            else:
                e0r = e1r = emr = None
            t0c, t1c = float(tt[k]), float(tt[k + 1])
            tmc = 0.5 * (t0c + t1c)
            k1 = rhs(U, V, Ng, Ne, Np, Nd, e0f, e0r, t0c)
            k2 = rhs(U + 0.5 * dt * k1[0], V + 0.5 * dt * k1[1], Ng + 0.5 * dt * k1[2],
                    Ne + 0.5 * dt * k1[3], Np + 0.5 * dt * k1[4], Nd + 0.5 * dt * k1[5], emf, emr, tmc)
            k3 = rhs(U + 0.5 * dt * k2[0], V + 0.5 * dt * k2[1], Ng + 0.5 * dt * k2[2],
                    Ne + 0.5 * dt * k2[3], Np + 0.5 * dt * k2[4], Nd + 0.5 * dt * k2[5], emf, emr, tmc)
            k4 = rhs(U + dt * k3[0], V + dt * k3[1], Ng + dt * k3[2],
                    Ne + dt * k3[3], Np + dt * k3[4], Nd + dt * k3[5], e1f, e1r, t1c)
            Np_new = Np + dt / 6.0 * (k1[4] + 2 * k2[4] + 2 * k3[4] + k4[4])
            U = U + dt / 6.0 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            V = V + dt / 6.0 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
            Ng = Ng + dt / 6.0 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
            Ne = Ne + dt / 6.0 * (k1[3] + 2 * k2[3] + 2 * k3[3] + k4[3])
            Nd = Nd + dt / 6.0 * (k1[5] + 2 * k2[5] + 2 * k3[5] + k4[5])
            Np_int += 0.5 * (Np + Np_new) * dt
            Np = Np_new

        detected = Gamma_p * ir_branch * sat_renorm * Np_int
        out += np.sum(flux_s[sl][:, None] * detected, axis=0)

    if sigma_laser_mhz > 0.0 and _on("laser"):
        dnu = float(delta_mhz[1] - delta_mhz[0]) if n_delta > 1 else 1.0
        from scipy.signal import fftconvolve
        out = fftconvolve(out, _gaussian_kernel(delta_mhz - float(np.mean(delta_mhz)),
                                                sigma_laser_mhz), mode="same") * dnu

    info = dict(
        executed=executed, dropped_flux_frac=dropped_flux_frac, beam_note=beam_note,
        n_atoms_used=int(n_used), n_atoms_kept=int(idx_keep.size), n_atoms_total=int(n),
        S0_ref_mhz=float(S0_ref_mhz), Om0_ref_hz=float(Om0_ref_hz),
        aperture_factor=float(ap_factor), gamma_perp_floor_mhz=float(gamma_perp_floor_mhz),
        b_survival=float(b_survival), f_g_thermal=float(f_g_thermal), isotope=int(isotope),
        rate_bound_rad_s=float(rate_bound), gamma_self_mean_mhz=float(gamma_self_mean_mhz),
        terms=dict(t), numerics=dict(n_tau=n_tau, tau_edge=tau_edge, batch=batch, max_sub=max_sub,
                                     delta_alpha_au=delta_alpha_au, intensity_scale=intensity_scale,
                                     chord=chord_mode, retro_kind=retro_kind, retro_axial=retro_axial,
                                     retro_focus_offset_m=retro_focus_offset_m,
                                     dropped_flux_budget=dropped_flux_budget),
        registry=registry_block,
    )
    return out, info
