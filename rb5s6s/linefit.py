"""Joint line-shape fit of the repeated traces of one condition, with the joint line table."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

import numpy as np
from scipy.optimize import least_squares
from scipy.signal import fftconvolve

from . import config as C
from .constants import GAMMA_NAT_HZ, W0_CENTRAL_M, transit_fwhm_from_w0
from ._compat import trapezoid
from .lineshape import lorentzian, gaussian, two_sided_exponential, stark_ramp
from .noise import signal_level, sigma_of_v
from .fitutil import cov_from_jac, feasible_p0
from .volume_line import JointTable, HOMOG_MARGIN_MHZ, HOMOG_STEP_MHZ

GNAT_MHZ = GAMMA_NAT_HZ / 1e6


JOINT_N_PATH = 4000
JOINT_SEED = 0
JOINT_Z_RATIO = 0.6
_JOINT_S0_BRACKET_FRAC = 0.01
_JOINT_S0_BRACKET_FLOOR_MHZ = 0.01
_JOINT_W0_BRACKET_FRAC = 1e-6

_JOINT_TABLE_CACHE: Dict[tuple, "JointTable"] = {}
_JOINT_TABLE_CACHE_MAX = 64


FITTER_BEAM_KIND = "clipped"
_FITTER_BEAM_CACHE: Dict = {}


def fitter_beam(w0_m: float, m2: float = 1.0):
    """Beam on which the joint table of the fit is built.

    It is the beam clipped by the bore whose focus waist is `w0_m`
    (`beam_field.ClippedBeam.at_focus`), which is the beam the apparatus produces and the
    kernel Monte Carlo samples.
    """
    key = (round(float(w0_m), 12), round(float(m2), 6))
    beam = _FITTER_BEAM_CACHE.get(key)
    if beam is None:
        from .beam_field import ClippedBeam
        beam = ClippedBeam.at_focus(float(w0_m), m2=float(m2))
        _FITTER_BEAM_CACHE[key] = beam
    return beam


def joint_table_identity(model: str, n_path: int, seed: int, beam_factory=None):
    """Describe the table a joint fit used: the number of sampled atoms, the seed and the beam."""
    if model != "joint":
        return None
    return {"n_path": int(n_path), "seed": int(seed),
            "beam": FITTER_BEAM_KIND if beam_factory is None else "caller's factory"}


def condition_joint_table(T_C: float, s0_mhz: float, *, w0_m: float = W0_CENTRAL_M,
                          m2: float = 1.0, z_ratio: float = JOINT_Z_RATIO,
                          n_path: int = JOINT_N_PATH, seed: int = JOINT_SEED,
                          beam_factory: Optional[Callable[[float], object]] = None,
                          ) -> "JointTable":
    """Return the `volume_line.JointTable` of this condition; it is built once and cached."""
    key = (round(float(T_C), 6), round(float(s0_mhz), 9), round(float(w0_m), 12),
          round(float(m2), 6), round(float(z_ratio), 6), int(n_path), int(seed),
          id(beam_factory) if beam_factory is not None else FITTER_BEAM_KIND)
    table = _JOINT_TABLE_CACHE.get(key)
    if table is not None:
        return table
    s0 = max(float(s0_mhz), 0.0)
    s0_hi = s0 + max(s0 * _JOINT_S0_BRACKET_FRAC, _JOINT_S0_BRACKET_FLOOR_MHZ)
    w0 = float(w0_m)
    w0_hi = w0 * (1.0 + _JOINT_W0_BRACKET_FRAC)
    half_mhz = HOMOG_MARGIN_MHZ + C.FIT_HALFWIDTH_MAX_MHZ
    delta_mhz = np.arange(-half_mhz, half_mhz + HOMOG_STEP_MHZ, HOMOG_STEP_MHZ)
    m2 = float(m2)
    _factory = beam_factory if beam_factory is not None else (lambda w0v: fitter_beam(float(w0v), m2))
    table = JointTable.build(
        S0_grid=np.array([s0, s0_hi]), w0_grid=np.array([w0, w0_hi]), delta_mhz=delta_mhz,
        m2=m2, T_C=float(T_C), n_path=int(n_path), seed=int(seed), z_ratio=float(z_ratio),
        beam_factory=_factory)
    if len(_JOINT_TABLE_CACHE) >= _JOINT_TABLE_CACHE_MAX:
        _JOINT_TABLE_CACHE.clear()
    _JOINT_TABLE_CACHE[key] = table
    return table


def joint_condition_profile(gamma_coll: float, sigma_laser: float, laser_kind: str, *,
                            gamma_l: float = 0.0, s0: float = 0.0, T_C: float,
                            w0_m: float = W0_CENTRAL_M, m2: float = 1.0,
                            z_ratio: float = JOINT_Z_RATIO, n_path: int = JOINT_N_PATH,
                            seed: int = JOINT_SEED,
                            beam_factory: Optional[Callable[[float], object]] = None):
    """Joint-line profile of one condition, as an alternative to `lineshape.composite_profile`
    and to the transit and shift block of `_shared_profile_grid`.

    The condition's `JointTable` (`condition_joint_table`, cached) is evaluated at the trial
    homogeneous width and laser width.
    """
    if T_C is None:
        raise ValueError("joint_condition_profile needs T_C: the atom-sampled table is "
                         "built at a given temperature, which must be passed explicitly")
    _lorentz_laser = laser_kind != "gaussian"
    homog = (GNAT_MHZ + max(gamma_coll, 0.0) + max(gamma_l, 0.0)
            + (max(sigma_laser, 0.0) if _lorentz_laser else 0.0))
    sigma_for_table = 0.0 if _lorentz_laser else max(sigma_laser, 0.0)
    table = condition_joint_table(T_C, s0, w0_m=w0_m, m2=m2, z_ratio=z_ratio, n_path=n_path,
                                  seed=seed, beam_factory=beam_factory)
    g = table.delta_mhz
    prof = table.profile(g, s0_mhz=s0, w0_m=w0_m, gamma_hom_mhz=homog,
                         sigma_laser_mhz=sigma_for_table)
    return g, prof


def to_frequency(t_ms: np.ndarray, rate_transition_mhz_per_ms: float) -> np.ndarray:
    """Map the raw time axis to the transition frequency (MHz)."""
    return t_ms * rate_transition_mhz_per_ms


def _shared_profile_grid(gamma_coll, sigma_laser, transit_fwhm, s0, laser_kind,
                         gamma_l: float = 0.0,
                         dnu_floor: float = 1e-3,
                         profile: Callable[[np.ndarray, np.ndarray], np.ndarray] = stark_ramp,
                         transit_kind: str = "exp",
                         model: str = "separable", T_C: Optional[float] = None,
                         w0_m: float = W0_CENTRAL_M, m2: float = 1.0,
                         z_ratio: float = JOINT_Z_RATIO, n_path: int = JOINT_N_PATH,
                         seed: int = JOINT_SEED):
    """Build the area-normalized line shape shared by all traces of a condition on a fine grid.

    The fit of each trace interpolates it at (nu - center). With model='joint' the table of the
    joint line is used; with model='separable' the profile is built from the Lorentzian,
    Gaussian, transit and shift components.
    """
    if model == "joint":
        if profile is not stark_ramp:
            raise ValueError(
                "_shared_profile_grid: model='joint' does not accept a custom shift-density "
                "profile (the joint line samples atoms directly instead of using a "
                "density). Pass model='separable' to use an adapted geometry.")
        if transit_kind != "exp":
            raise ValueError(
                "_shared_profile_grid: model='joint' has no transit_kind knob (the transit "
                "comes from the atom-sampled table, not from an analytic kernel). Pass "
                "model='separable' to select a transit kernel form.")
        return joint_condition_profile(gamma_coll, sigma_laser, laser_kind, gamma_l=gamma_l,
                                       s0=s0, T_C=T_C, w0_m=w0_m, m2=m2, z_ratio=z_ratio,
                                       n_path=n_path, seed=seed)
    if model != "separable":
        raise ValueError(f"_shared_profile_grid: model must be 'joint' or 'separable', "
                         f"got {model!r}")
    _lorentz_laser = laser_kind != "gaussian"
    homog = (GNAT_MHZ + max(gamma_coll, 0.0) + max(gamma_l, 0.0)
             + (max(sigma_laser, 0.0) if _lorentz_laser else 0.0))
    widths = ([homog] + ([] if _lorentz_laser else [max(sigma_laser, 1e-6)])
              + [max(transit_fwhm, 1e-6)] + ([s0] if s0 > 0 else []))
    span = 6.0 * (sum(widths) + max(widths)) + 5.0
    dnu = max(min(widths) / 12.0, dnu_floor)
    n = int(np.ceil(span / dnu))
    g = np.arange(-n, n + 1) * dnu
    prof = lorentzian(g, homog)
    if not _lorentz_laser:
        prof = fftconvolve(prof, gaussian(g, sigma_laser), "same") * dnu
    tk = (two_sided_exponential(g, transit_fwhm) if transit_kind == "exp"
          else gaussian(g, transit_fwhm))
    prof = fftconvolve(prof, tk, "same") * dnu
    if s0 > 0:
        prof = fftconvolve(prof, profile(g, s0), "same") * dnu
    area = trapezoid(prof, g)
    return g, (prof / area if area > 0 else prof)


def adaptive_halfwidth(freqs: np.ndarray, volts: np.ndarray) -> float:
    """Fit half-width (MHz) for one trace.

    It is FIT_HALFWIDTH_FWHM_MULT times the model-independent FWHM of the trace, limited to the
    range [FIT_HALFWIDTH_MIN_MHZ, FIT_HALFWIDTH_MAX_MHZ].
    """
    from .qc import contiguous_fwhm_ms
    fwhm = contiguous_fwhm_ms(freqs, volts)  # MHz here (freqs axis)
    hw = C.FIT_HALFWIDTH_FWHM_MULT * fwhm
    return float(min(max(hw, C.FIT_HALFWIDTH_MIN_MHZ), C.FIT_HALFWIDTH_MAX_MHZ))


def transit_fwhm_at_T(T_C: float, transit_ref_mhz: float, T_ref_C: float = 110.0,
                      isotope: int | None = None) -> float:
    """Transit FWHM at temperature T from a reference value, using the sqrt(T) thermal scaling
    (T in kelvin).
    """
    if not (1e-3 <= float(transit_ref_mhz) < 1e3):
        raise ValueError(
            f"transit_ref_mhz={transit_ref_mhz!r} is not a transit width in "
            f"MHz. Values of order 1e-5 are a beam waist in meters passed "
            f"where a width was wanted: use transit_fwhm_from_w0(w0, T_C) "
            f"for that.")
    scaled = transit_ref_mhz * np.sqrt((T_C + 273.15) / (T_ref_C + 273.15))
    if isotope is None:
        return scaled
    from .constants import (ABUNDANCE_RB85, ABUNDANCE_RB87, M_RB85_KG,
                            M_RB87_KG)
    ratio = np.sqrt(M_RB87_KG / M_RB85_KG)          # v(85) / v(87)
    mean = ABUNDANCE_RB85 * ratio + ABUNDANCE_RB87  # keeps the meaning of the shared value
    return scaled * (ratio if int(isotope) == 85 else 1.0) / mean


def _profile_fwhm(g: np.ndarray, prof: np.ndarray) -> float:
    """Full width at half maximum of a profile sampled on a grid."""
    above = np.flatnonzero(prof >= 0.5 * prof.max())
    return float(g[above[-1]] - g[above[0]]) if above.size else 0.0


def fit_condition(freqs: List[np.ndarray], volts: List[np.ndarray], *,
                  T_C: float, law: Optional[Dict] = None, s0: float = 0.0,
                  transit_fwhm: float = C.TRANSIT_FWHM_ASSUMED_MHZ, fit_transit: bool = False,
                  laser_kind: str = "gaussian", trim_tails: bool = False,
                  gamma_l: float = 0.0, fit_gamma_l: bool = False,
                  halfwidth_mult: float = 1.0, fix_sigma_laser: float = None, fix_gamma_coll: float = None,
                  profile: Callable[[np.ndarray, float], np.ndarray] = stark_ramp,
                  model: str = "joint", w0_m: float = W0_CENTRAL_M, m2: float = 1.0,
                  z_ratio: float = JOINT_Z_RATIO, joint_n_path: int = JOINT_N_PATH,
                  joint_seed: int = JOINT_SEED) -> Dict:
    """Fit all repeats of one condition jointly.

    The collisional width, the laser width and optionally the transit width and a Lorentzian
    laser-equivalent width are shared by the traces. Amplitude, center and a linear baseline are
    free per trace. Returns the fitted values and their errors, chi-squared diagnostics and
    the whitened residuals of every trace.
    """
    if model not in ("joint", "separable"):
        raise ValueError(f"fit_condition: model must be 'joint' or 'separable', got {model!r}")
    if model == "joint":
        if fit_transit:
            raise ValueError(
                "fit_condition: fit_transit=True is incompatible with model='joint': the "
                "transit width is derived from (w0_m, T_C) through the atom-sampled table, "
                "never fit. Pass model='separable' to fit a free transit width.")
        if profile is not stark_ramp:
            raise ValueError(
                "fit_condition: model='joint' does not accept a custom shift-density profile "
                "(the joint line samples atoms directly). Pass model='separable' for an "
                "adapted geometry.")
    ntr = len(freqs)
    # per-trace seeds from simple statistics
    centers0, amps0, b0s = [], [], []
    sigmas = []
    for nu, v in zip(freqs, volts):
        lev, base = signal_level(v)
        ipk = int(np.argmax(lev))
        centers0.append(float(nu[ipk])); amps0.append(float(lev.max())); b0s.append(float(base))
        if law is not None:
            sigmas.append(sigma_of_v(np.maximum(lev, 0.0), law))
        else:
            sigmas.append(np.full_like(v, max(np.std(np.diff(v)) / np.sqrt(2.0), 1e-6)))
    # tau is the correlation time of the residuals, when the loader provides it
    tau = max(law.get("tau_eff", law.get("tau_int", 1.0)), 1.0) if law is not None else 1.0

    wf, wv, ws = [], [], []
    for i in range(ntr):
        hw = min(adaptive_halfwidth(freqs[i], volts[i]) * halfwidth_mult,
                 C.FIT_HALFWIDTH_MAX_MHZ)
        m = np.abs(freqs[i] - centers0[i]) <= hw
        wf.append(freqs[i][m]); wv.append(volts[i][m]); ws.append(sigmas[i][m])
    freqs, volts, sigmas = wf, wv, ws

    sigmas_raw = sigmas
    sigmas = [s * np.sqrt(tau) for s in sigmas_raw]

    nshared = 2 + (1 if fit_transit else 0) + (1 if fit_gamma_l else 0)
    p0 = ([0.5, 1.0] + ([transit_fwhm] if fit_transit else [])
          + ([max(gamma_l, 0.05)] if fit_gamma_l else []))
    for i in range(ntr):
        p0 += [amps0[i], centers0[i], b0s[i], 0.0]
    p0 = np.array(p0)
    lo = ([0.0, 0.0] + ([0.05] if fit_transit else [])
          + ([0.0] if fit_gamma_l else []) + [(-np.inf)] * (4 * ntr))
    hi = ([50.0, 50.0] + ([10.0] if fit_transit else [])
          + ([50.0] if fit_gamma_l else []) + [np.inf] * (4 * ntr))
    lo = np.array(lo, float); hi = np.array(hi, float)
    if fix_sigma_laser is not None:
        _v = float(fix_sigma_laser); lo[1] = _v - 1e-9; hi[1] = _v + 1e-9; p0[1] = _v
    if fix_gamma_coll is not None:
        # complementary pass: the collisional width is fixed, the laser width is fitted
        _v = float(fix_gamma_coll); lo[0] = _v - 1e-9; hi[0] = _v + 1e-9; p0[0] = _v
    # amplitudes are non-negative and the widths stay in range
    for i in range(ntr):
        lo[nshared + 4 * i] = 0.0  # A_i >= 0

    _i_gl = 2 + (1 if fit_transit else 0)   # gamma_l's slot when it is free

    def unpack(p):
        gc, sl = p[0], p[1]
        tr = p[2] if fit_transit else transit_fwhm
        gl = p[_i_gl] if fit_gamma_l else gamma_l
        return gc, sl, tr, gl

    def residuals(p):
        gc, sl, tr, gl = unpack(p)
        g, prof = _shared_profile_grid(gc, sl, transit_fwhm_at_T(T_C, tr) if fit_transit else tr,
                                       s0, laser_kind, gl, profile=profile, model=model, T_C=T_C,
                                       w0_m=w0_m, m2=m2, z_ratio=z_ratio, n_path=joint_n_path,
                                       seed=joint_seed)
        out = []
        for i in range(ntr):
            A, c, b0, b1 = p[nshared + 4 * i: nshared + 4 * i + 4]
            pred = A * np.interp(freqs[i] - c, g, prof, left=0.0, right=0.0) + b0 + b1 * freqs[i]
            out.append((volts[i] - pred) / sigmas[i])
        return np.concatenate(out)

    p0 = feasible_p0(p0, lo, hi)  # project seed into bounds
    sol = least_squares(residuals, p0, bounds=(lo, hi), max_nfev=40000)
    if not sol.success:
        raise RuntimeError(f"condition fit failed: {sol.message}")

    # Second pass: cut sustained residual tails, once.
    trim_records = [{"trimmed": False, "trim_start_ms": float("nan"),
                     "trim_end_ms": float("nan"), "trim_reason": "",
                     "n_trimmed": 0} for _ in range(ntr)]
    if trim_tails:
        from .trim import tail_trim
        gc0, sl0, tr0, gl0 = unpack(sol.x)
        g, prof = _shared_profile_grid(
            gc0, sl0, transit_fwhm_at_T(T_C, tr0) if fit_transit else tr0,
            s0, laser_kind, gl0, profile=profile, model=model, T_C=T_C, w0_m=w0_m, m2=m2,
            z_ratio=z_ratio, n_path=joint_n_path, seed=joint_seed)
        guard = C.TRIM_CORE_GUARD_FWHM_MULT * _profile_fwhm(g, prof)
        any_trim = False
        for i in range(ntr):
            A, c, b0, b1 = sol.x[nshared + 4 * i: nshared + 4 * i + 4]
            pred = A * np.interp(freqs[i] - c, g, prof, left=0.0, right=0.0) + b0 + b1 * freqs[i]
            inside = np.flatnonzero(np.abs(freqs[i] - c) <= guard)
            if inside.size == 0:
                continue
            rec = tail_trim(freqs[i], volts[i] - pred,
                            int(inside[0]), int(inside[-1]))
            trim_records[i] = {k: rec[k] for k in
                               ("trimmed", "trim_start_ms", "trim_end_ms",
                                "trim_reason", "n_trimmed")}
            if rec["trimmed"]:
                any_trim = True
                keep = rec["mask"]
                freqs[i], volts[i] = freqs[i][keep], volts[i][keep]
                sigmas[i], sigmas_raw[i] = sigmas[i][keep], sigmas_raw[i][keep]
        if any_trim:
            sol = least_squares(residuals, p0, bounds=(lo, hi), max_nfev=40000)
            if not sol.success:
                raise RuntimeError(f"condition refit after trim failed: {sol.message}")

    ndata = sum(len(v) for v in volts)
    dof = max(ndata - len(p0), 1)
    # The raw chi2 (unscaled sigma) is the goodness-of-fit diagnostic. With the uniform
    # per-condition tau it equals tau times the fitted chi2.
    chi2_red = float(2.0 * sol.cost / dof) * tau
    if fix_sigma_laser is not None or fix_gamma_coll is not None:
        _drop = 1 if fix_sigma_laser is not None else 0
        _J = np.delete(sol.jac, _drop, axis=1)
        _c = cov_from_jac(_J) * max(chi2_red, 1.0)
        cov = np.zeros((sol.jac.shape[1], sol.jac.shape[1])); _keep = [k for k in range(sol.jac.shape[1]) if k != _drop]
        cov[np.ix_(_keep, _keep)] = _c
        # the full inverse, kept for the Schur-complement check
        _cov_marginal = cov_from_jac(sol.jac) * max(chi2_red, 1.0)
    else:
        cov = cov_from_jac(sol.jac) * max(chi2_red, 1.0)
        _cov_marginal = cov

    diag = []
    for i in range(ntr):
        gc0, sl0, tr0, gl0 = unpack(sol.x)
        g, prof = _shared_profile_grid(gc0, sl0,
                                       transit_fwhm_at_T(T_C, tr0) if fit_transit else tr0,
                                       s0, laser_kind, gl0, profile=profile, model=model, T_C=T_C,
                                       w0_m=w0_m, m2=m2, z_ratio=z_ratio, n_path=joint_n_path,
                                       seed=joint_seed)
        A, c, b0, b1 = sol.x[nshared + 4 * i: nshared + 4 * i + 4]
        pred = A * np.interp(freqs[i] - c, g, prof, left=0.0, right=0.0) + b0 + b1 * freqs[i]
        r = (volts[i] - pred) / sigmas_raw[i]   # diagnostics use the unscaled sigma
        r0 = r - r.mean()
        lag1 = float(np.dot(r0[:-1], r0[1:]) / max(np.dot(r0, r0), 1e-12))
        diag.append({"chi2_red": float(np.mean(r ** 2)),
                     "lag1": lag1,
                     "skew": float(np.mean(r0 ** 3) / max(np.std(r0) ** 3, 1e-12))})

    gc, sl, tr, gl = unpack(sol.x)
    err = np.sqrt(np.clip(np.diag(cov), 0, None))
    corr_gs = float(cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])) if cov[0, 0] > 0 and cov[1, 1] > 0 else np.nan
    _gc_f, _sl_f, _tr_f, _gl_f = unpack(sol.x)
    _g_final, _prof_final = _shared_profile_grid(_gc_f, _sl_f, transit_fwhm_at_T(T_C, _tr_f) if fit_transit else _tr_f,
                                                 s0, laser_kind, _gl_f, profile=profile, model=model,
                                                 T_C=T_C, w0_m=w0_m, m2=m2, z_ratio=z_ratio,
                                                 n_path=joint_n_path, seed=joint_seed)
    _half = 0.5 * float(np.max(_prof_final)); _idx = np.where(_prof_final >= _half)[0]
    _fwhm_final = float(_g_final[_idx[-1]] - _g_final[_idx[0]]) if _idx.size else float("nan")
    _transit_fwhm_reported = (transit_fwhm_from_w0(w0_m, T_C) if model == "joint"
                              else float(transit_fwhm_at_T(T_C, tr) if fit_transit else tr))
    return {
        "gamma_coll": float(gc), "gamma_coll_err": float(err[0]),
        "sigma_laser": float(sl), "sigma_laser_err": float(err[1]),
        "transit_fwhm": float(_transit_fwhm_reported),
        "transit_fitted": bool(fit_transit),
        "model": model,
        "joint_table": joint_table_identity(model, joint_n_path, joint_seed),
        # Gamma_L,equiv is the Lorentzian-equivalent width. It is not f_L and not the laser
        # linewidth; attributing it to the laser requires an independent test, which this fit
        # does not provide.
        "gamma_l": float(gl), "gamma_l_fitted": bool(fit_gamma_l),
        "gamma_l_err": float(err[_i_gl]) if fit_gamma_l else float("nan"),
        "gamma_l_at_bound": bool(fit_gamma_l and gl <= 1e-9),
        "chi2_red": chi2_red, "n_traces": ntr,
        "noise_floor_limited": bool(chi2_red < 0.8),  # errors set by the noise model, not the fit
        "gamma_coll_at_bound": bool(gc <= 1e-9),
        "sigma_laser_at_bound": bool(sl <= 1e-9),
        "corr_laser_coll": corr_gs,
        "centers": [float(sol.x[nshared + 4 * i + 1]) for i in range(ntr)],
        "amps_err": [float(np.sqrt(max(cov[nshared + 4 * i, nshared + 4 * i], 0.0))) if cov.shape[0] > nshared + 4 * i else float("nan") for i in range(ntr)],
        "centers_err": [float(np.sqrt(max(cov[nshared + 4 * i + 1, nshared + 4 * i + 1], 0.0))) if cov.shape[0] > nshared + 4 * i + 1 else float("nan") for i in range(ntr)],
        "amps": [float(sol.x[nshared + 4 * i]) for i in range(ntr)],
        "gamma_coll_err_marginal": float(np.sqrt(max(_cov_marginal[0, 0], 0.0))), "sigma_laser_err_marginal": float(np.sqrt(max(_cov_marginal[1, 1], 0.0))),
        "corr_marginal": float(_cov_marginal[0, 1] / np.sqrt(_cov_marginal[0, 0] * _cov_marginal[1, 1])) if _cov_marginal[0, 0] > 0 and _cov_marginal[1, 1] > 0 else float("nan"),
        "whitened_residuals": [np.asarray((volts[i] - (sol.x[nshared + 4 * i] * np.interp(freqs[i] - sol.x[nshared + 4 * i + 1], _g_final, _prof_final, left=0.0, right=0.0) + sol.x[nshared + 4 * i + 2] + sol.x[nshared + 4 * i + 3] * freqs[i])) / sigmas[i]) for i in range(ntr)],
        "core_masks": [np.abs(freqs[i] - sol.x[nshared + 4 * i + 1]) <= _fwhm_final for i in range(ntr)],
        "baselines": [(float(sol.x[nshared + 4 * i + 2]),
                       float(sol.x[nshared + 4 * i + 3])) for i in range(ntr)],
        "per_trace_diag": diag,
        # one record per input trace, in input order, whether or not trimming ran; the caller
        # writes these into results/trim_report.csv
        "trim_records": trim_records,
    }
