"""The full forward model for the ultra-joint maximum-likelihood fit."""
from __future__ import annotations

import math
from typing import Optional

import numpy as np

from . import constants as K
from . import stark
from . import windows as W
from .lineshape import _kernel_widths, local_ramp_density, model_profile, ramp_mixture
from .volume_line import JointTable

__all__ = ["doppler_pedestal_fwhm_mhz", "residual_doppler_fwhm_mhz",
           "saturation_companion_mhz",
           "collection_z_ratio_m2", "transit_collection_factor", "full_profile",
           "convolution_licence", "ultra_joint_covariance"]


def doppler_pedestal_fwhm_mhz(T_C: float, isotope: int = 87,
                              lam_m: float = K.LAMBDA_LASER_M) -> float:
    """FWHM of the co-propagating two-photon Doppler pedestal, MHz."""
    m = K.M_RB87_KG if isotope == 87 else K.M_RB85_KG
    v_th = math.sqrt(2.0 * K.K_B_J_PER_K * (T_C + 273.15) / m)
    sigma_hz = (2.0 / lam_m) * v_th / math.sqrt(2.0)
    return 2.0 * math.sqrt(2.0 * math.log(2.0)) * sigma_hz / 1e6


def residual_doppler_fwhm_mhz(tilt_rad: float, T_C: float, isotope: int = 87,
                              lam_m: float = K.LAMBDA_LASER_M) -> float:
    """Residual Doppler FWHM from an imperfectly retro-reflected beam, MHz."""
    if tilt_rad <= 0.0:
        return 0.0
    m = K.M_RB87_KG if isotope == 87 else K.M_RB85_KG
    sigma_v = math.sqrt(K.K_B_J_PER_K * (T_C + 273.15) / m)
    dk = 2.0 * (2.0 * math.pi / lam_m) * math.sin(0.5 * float(tilt_rad))
    return 2.0 * math.sqrt(2.0 * math.log(2.0)) * dk * sigma_v / (2.0 * math.pi) / 1e6


def saturation_companion_mhz(omega_mhz: float, peak: Optional[str] = None,
                             pump_scale: float = 1.0) -> float:
    """Homogeneous broadening from saturation plus hyperfine pumping, MHz."""
    om = abs(float(omega_mhz))
    if om <= 0.0:
        return 0.0
    g = stark._GAMMA_MHZ
    sat = g * (math.sqrt(1.0 + 2.0 * (om / g) ** 2) - 1.0)
    if peak is None:
        return sat
    return sat * (1.0 + pump_scale * stark.F_PER_LINE[peak])


def collection_z_ratio_m2(w0_m: float, m2: float = 1.0, **kw) -> float:
    """`L / z_R` with the beam quality carried: `z_R = pi w0^2 / (M^2 lambda)`."""
    if not (float(m2) >= 1.0):
        raise ValueError(
            f"m2={m2} is below the diffraction limit: M^2 = 1 IS the ideal "
            "beam and no real beam is better than one, so a value under it is "
            "not a beam this model can carry. A fit that reaches here has "
            "railed through the physics rather than found it; bound the "
            "parameter at one and read the boundary as a one-sided bound.")
    return float(m2) * K.collection_z_ratio(w0_m=w0_m, **kw)


def full_profile(nu: np.ndarray, *, gamma_coll: float, sigma_laser_fwhm: float,
                 transit_fwhm: float, s0: float = 0.0,
                 gamma_nat_mhz: float = K.GAMMA_NAT_HZ / 1e6,
                 laser_kind: str = "gaussian", gamma_l: float = 0.0,
                 peak: Optional[str] = None,
                 omega_mhz: float = 0.0,
                 pump_scale: float = 1.0,
                 pedestal_height_frac: float = 0.0,
                 retro_tilt_rad: float = 0.0,
                 m2: float = 1.0,
                 w0_m: Optional[float] = None,
                 T_C: float = 130.0,
                 isotope: int = 87,
                 volume_table: Optional[JointTable] = None,
                 **model_kw) -> np.ndarray:
    """The composite line with saturation, hyperfine pumping and the pedestal."""
    if volume_table is not None:
        return _add_pedestal(nu, _table_line(nu, volume_table, gamma_coll=gamma_coll,
                                             sigma_laser_fwhm=sigma_laser_fwhm, transit_fwhm=transit_fwhm,
                                             s0=s0, gamma_nat_mhz=gamma_nat_mhz, laser_kind=laser_kind,
                                             gamma_l=gamma_l, peak=peak, omega_mhz=omega_mhz,
                                             pump_scale=pump_scale, retro_tilt_rad=retro_tilt_rad, m2=m2,
                                             w0_m=w0_m, T_C=T_C, isotope=isotope, model_kw=model_kw),
                             pedestal_height_frac, T_C, isotope)
    if transit_fwhm is None:
        raise ValueError("transit_fwhm is None without a volume_table: model_profile needs a transit width "
                         "to convolve, and only a table carries the transit itself")
    if float(m2) != 1.0 and w0_m is None:
        raise ValueError(
            "m2 != 1 needs w0_m as well: beam quality reaches the line only "
            "through the collection ratio L/z_R with z_R = pi w0^2/(M^2 lambda), "
            "so a waist is required. Passing m2 alone would change nothing and "
            "report success.")
    if float(m2) != 1.0 and "profile" not in model_kw:
        z_ratio = collection_z_ratio_m2(float(w0_m), float(m2))
        _xg = np.linspace(0.0, 1.0, 4001)      # BLUE support
        _gx = local_ramp_density(_xg)
        _memo: dict = {}

        def _profile(nu_, s0_, _zr=z_ratio, _xg=_xg, _gx=_gx, _memo=_memo):
            key = (float(s0_), nu_.shape[0], float(nu_[0]), float(nu_[1] - nu_[0]))
            if key not in _memo:
                _memo[key] = ramp_mixture(nu_, s0_, _zr, _xg, _gx)
            return _memo[key]

        model_kw["profile"] = _profile
    companion = saturation_companion_mhz(omega_mhz, peak, pump_scale)
    # the tilt's residual Doppler term is GAUSSIAN, as is the laser kernel, so
    # the two add in quadrature exactly and no second convolution is needed
    sig = sigma_laser_fwhm
    if retro_tilt_rad > 0.0:
        rd = residual_doppler_fwhm_mhz(retro_tilt_rad, T_C, isotope)
        sig = math.hypot(sig, rd)
    narrow = model_profile(nu, gamma_coll=gamma_coll + companion,
                           sigma_laser_fwhm=sig,
                           transit_fwhm=transit_fwhm, s0=s0,
                           gamma_nat_mhz=gamma_nat_mhz, laser_kind=laser_kind,
                           gamma_l=gamma_l, **model_kw)
    return _add_pedestal(nu, narrow, pedestal_height_frac, T_C, isotope)


def _add_pedestal(nu, narrow, pedestal_height_frac, T_C, isotope):
    """The Doppler pedestal, added to either line at its own peak's centre."""
    if pedestal_height_frac <= 0.0:
        return narrow
    fwhm = doppler_pedestal_fwhm_mhz(T_C, isotope)
    nu = np.asarray(nu, float)
    centre = float(nu[int(np.argmax(narrow))])
    ped = np.exp(-4.0 * math.log(2.0) * ((nu - centre) / fwhm) ** 2)
    return narrow + pedestal_height_frac * float(np.max(narrow)) * ped


def _table_line(nu, table, *, gamma_coll, sigma_laser_fwhm, transit_fwhm, s0, gamma_nat_mhz, laser_kind,
                gamma_l, peak, omega_mhz, pump_scale, retro_tilt_rad, m2, w0_m, T_C, isotope, model_kw):
    """`full_profile`'s narrow line through a `JointTable` (its docstring states the contract)."""
    if w0_m is None:
        raise ValueError("volume_table needs w0_m: its line is interpolated in (s0, w0)")
    if float(table.m2) != float(m2):
        raise ValueError(f"volume_table.m2 = {table.m2} and m2 = {m2}: the table's atoms were sampled at one "
                         "beam quality")
    if float(table.T_C) != float(T_C):
        raise ValueError(f"volume_table.T_C = {table.T_C} and T_C = {T_C}: the table's atoms were sampled at "
                         "one temperature")
    if transit_fwhm is not None:
        raise ValueError("transit_fwhm must be None beside a volume_table, which carries the transit itself")
    if "profile" in model_kw:
        raise ValueError("profile must be left out beside a volume_table, which replaces the ramp's convolution")
    if model_kw:
        raise ValueError(f"volume_table takes none of model_profile's grid keywords: {sorted(model_kw)}")
    if laser_kind not in ("gaussian", "lorentzian"):
        raise ValueError(f"laser_kind={laser_kind!r}: a volume_table mirrors model_profile's two kinds only")
    companion = saturation_companion_mhz(omega_mhz, peak, pump_scale)
    sig = sigma_laser_fwhm
    if retro_tilt_rad > 0.0:              # Gaussian like the laser kernel, so the two add in quadrature
        sig = math.hypot(sig, residual_doppler_fwhm_mhz(retro_tilt_rad, T_C, isotope))
    # the transit is the table's, so the helper is asked for the widths alone (its transit argument only
    # sizes model_profile's own grid)
    lorentz_laser, homog, _ = _kernel_widths(gamma_coll + companion, sig, 0.0, gamma_nat_mhz, laser_kind, gamma_l)
    return table.profile(nu, s0_mhz=float(s0), w0_m=float(w0_m), gamma_hom_mhz=float(homog),
                         sigma_laser_mhz=0.0 if lorentz_laser else float(sig))


# ---------------------------------------------------------------------------
# The fringe Monte Carlo, generalised to a real beam and a real retro
# ---------------------------------------------------------------------------

def fringe_survival_mc(*, w0_m: float, rho: float = 1.0, T_C: float = 130.0,
                       m2: float = 1.0, tilt_rad: float = 0.0,
                       offset_m: float = 0.0, half_window_m: float = 3.375e-3,
                       e1_dot_e2: float = 1.0,
                       coherence_s: Optional[float] = None,
                       n_atoms: int = 200_000, b_cut: float = 3.0,
                       seed: Optional[int] = None) -> dict:
    """The standing-wave fringe average with the beam quality and the retro geometry carried,
    which `fringe_tail` does not.
    """
    rng = np.random.default_rng(seed if seed is not None else 12345)
    k = 2.0 * math.pi / K.LAMBDA_LASER_M
    m = K.M_RB87_KG
    sv = math.sqrt(K.K_B_J_PER_K * (T_C + 273.15) / m)

    vx, vy, vz = (rng.normal(0.0, sv, n_atoms) for _ in range(3))
    v_perp = np.maximum(np.hypot(vx, vy), 1e-6)

    # the closest-approach point as a VECTOR, because an offset breaks the
    # rotational symmetry the scalar impact parameter assumes
    ang = rng.uniform(0.0, 2.0 * math.pi, n_atoms)
    b_r = b_cut * w0_m * np.sqrt(rng.uniform(0.0, 1.0, n_atoms))
    bx, by = b_r * np.cos(ang), b_r * np.sin(ang)

    # the axial coordinate over the collected region, which is where M^2 enters
    z0 = rng.uniform(-half_window_m, half_window_m, n_atoms)
    z_R = math.pi * w0_m ** 2 / (float(m2) * K.LAMBDA_LASER_M)
    w_z = w0_m * np.sqrt(1.0 + (z0 / z_R) ** 2)

    # forward and retro envelopes, the retro displaced along x
    i_f = np.exp(-2.0 * (bx ** 2 + by ** 2) / w_z ** 2)
    i_r = rho * np.exp(-2.0 * ((bx - offset_m) ** 2 + by ** 2) / w_z ** 2)
    denom = i_f + i_r
    contrast = np.where(denom > 0.0,
                        float(e1_dot_e2) * 2.0 * np.sqrt(i_f * i_r)
                        / np.maximum(denom, 1e-300), 0.0)

    inv2tau = 0.0 if coherence_s is None else 1.0 / (2.0 * coherence_s ** 2)
    a_num = 6.0 * v_perp ** 2 / w_z ** 2 + inv2tau
    a_den = 4.0 * v_perp ** 2 / w_z ** 2 + inv2tau
    kappa_path = np.sqrt(a_den / a_num)

    # the fringe wave-vector, tilted: K = k1 - k2
    kz = k * (1.0 + math.cos(tilt_rad))
    kx = k * math.sin(tilt_rad)
    omega = kz * vz + kx * vx                      # phase rate along the path
    F = np.exp(-(0.5 * omega) ** 2 / a_num)        # 2 k vz at zero tilt

    W = i_f * i_r * (w0_m / w_z) ** 4              # the CROSS-TERM rate
    w_tot = float(W.sum())
    n_eff = float(w_tot ** 2 / np.sum(W ** 2)) if w_tot > 0 else 0.0
    f_res = float(W[F > 0.5].sum() / w_tot) if w_tot > 0 else 0.0
    se_res = float(math.sqrt(max(f_res * (1.0 - f_res), 0.0) / n_eff)) if n_eff > 0 else float("nan")
    return {
        "n_eff": n_eff,
        "frac_resolved_se": se_res,
        "frac_resolved": f_res,
        "mean_F": float((W * F).sum() / w_tot) if w_tot > 0 else 0.0,
        "mean_contrast": float((W * contrast).sum() / w_tot) if w_tot > 0 else 0.0,
        "fringe_variance_weight": float((W * 0.5 * (contrast * F) ** 2).sum() / w_tot)
        if w_tot > 0 else 0.0,
        "mean_kappa_path": float((W * kappa_path).sum() / w_tot) if w_tot > 0 else 0.0,
        "mean_w_over_w0": float((W * w_z).sum() / w_tot / w0_m) if w_tot > 0 else 1.0,
        "z_R_m": z_R,
        "reduces_to_ideal": bool(m2 == 1.0 and tilt_rad == 0.0
                                 and offset_m == 0.0 and e1_dot_e2 == 1.0
                                 and half_window_m == 0.0),
    }


# ---------------------------------------------------------------------------
# The ultra-joint likelihood over every observable at once
# ---------------------------------------------------------------------------

DEFAULT_WINDOWS = W.LEGACY
DEFAULT_ORDERS = (2, 3, 4, 5, 6, 7, 8, 9)


def ultra_joint_statistics(nu: np.ndarray, *, windows=DEFAULT_WINDOWS,
                           orders=DEFAULT_ORDERS, with_ratios: bool = True,
                           **profile_kw) -> dict:
    """The statistic vector the ultra-joint fit matches, from `full_profile`."""
    from .moments import windowed_moments
    y = full_profile(nu, **profile_kw)
    orders = tuple(orders)
    top = max(orders)
    out: dict = {}
    for w in windows:
        mu, _ = windowed_moments(nu, y, w, orders=tuple(range(1, top + 1)))
        for n in orders:
            out[f"mu{n}@{w:g}"] = float(mu[n])
        if not with_ratios:
            continue
        for lo in orders:
            hi = lo + 2                      # by VALUE, never by tuple position
            if hi in orders and _ratio_admitted(mu, lo, w):
                out[f"mu{hi}/mu{lo}@{w:g}"] = float(mu[hi]) / float(mu[lo])
    return out


RATIO_FLOOR_REL = 1e-9


def _ratio_scale(k: dict, half_width: float) -> float:
    """The width whose powers set the size of a moment at this window."""
    k2 = k.get(2)
    if k2 is not None and np.isfinite(k2) and k2 > 0:
        return float(k2) ** 0.5
    return float(half_width)


def _ratio_admitted(k: dict, lo: int, half_width: float) -> bool:
    """Is `k[lo]` resolved above the numerical floor of its own construction?"""
    v = k.get(lo)
    if v is None or not np.isfinite(v):
        return False
    scale = _ratio_scale(k, half_width)
    return abs(v) > RATIO_FLOOR_REL * scale ** lo


def transit_collection_factor(w0_m: float, m2: float = 1.0, n: int = 4001) -> float:
    """The collected transit kernel's width over the closed form at the waist."""
    from ._compat import trapezoid
    zr = collection_z_ratio_m2(float(w0_m), float(m2))
    z = np.linspace(-1.0, 1.0, int(n)); w = np.sqrt(1.0 + (zr * z) ** 2)
    return float(trapezoid(w ** -3, z) / trapezoid(w ** -2, z))


def convolution_licence(w0_m: float, m2: float = 1.0, **kw) -> dict:
    """Whether `S = f * L` is licensed at this waist and beam quality."""
    zr = collection_z_ratio_m2(float(w0_m), float(m2), **kw)
    return {"z_ratio": float(zr), "threshold": 0.667,
            "licensed": bool(zr <= 0.667),
            "margin": float(0.667 - zr),
            "w0_min_m": 40e-6 * math.sqrt(float(m2))}


def sign_flip_denominators(keys, rows) -> dict:
    """For every ratio statistic, how many replicas put its DENOMINATOR on the minority sign."""
    denom_flips = {}
    for k in keys:
        if "/" not in k:
            continue
        lo_name = k.split("/")[1]                       # "mu3@6" from "diag_k5/mu3@6"
        if not any(lo_name in r for r in rows):
            raise KeyError(
                f"the ratio {k!r} names a denominator {lo_name!r} that no replica row holds, so its "
                "sign-flip admission cannot be evaluated. Fix the emitter's key spelling; do not widen "
                "this parse.")
        vals = [r.get(lo_name, float("nan")) for r in rows]
        pos = sum(1 for v in vals if np.isfinite(v) and v > 0)
        neg = sum(1 for v in vals if np.isfinite(v) and v < 0)
        denom_flips[k] = min(pos, neg)
    return denom_flips


def ultra_joint_covariance(nu: np.ndarray, *, n_real: int = 400,
                           noise_frac: float = 0.004, tau_int: float = 1.0,
                           snr_report_floor: float = 3.0, seed: int = 0,
                           windows=DEFAULT_WINDOWS, orders=DEFAULT_ORDERS,
                           with_ratios: bool = True, residual_source=None,
                           **profile_kw) -> dict:
    """The statistic vector's empirical covariance, and which statistics survive."""
    keys = list(ultra_joint_statistics(nu, windows=windows, orders=orders,
                                       with_ratios=with_ratios, **profile_kw))
    if n_real <= len(keys):
        raise ValueError(
            f"n_real={n_real} is not above the {len(keys)} statistics, so the "
            "covariance is singular by construction and any interval taken "
            "through it is an artefact of the pseudo-inverse, not a result")
    y0 = full_profile(nu, **profile_kw)
    peak = float(np.max(y0))
    a = 0.0 if tau_int <= 1.0 else (tau_int - 1.0) / (tau_int + 1.0)
    root = math.sqrt(1.0 - a * a)
    rows = []
    for r in range(n_real):
        rng = np.random.default_rng(seed + r)
        if residual_source is not None:
            x = np.asarray(residual_source(rng, y0.size), float)
            if x.shape != y0.shape:
                raise ValueError(f"residual_source returned {x.shape}, not {y0.shape}")
        else:
            w = rng.standard_normal(y0.size)
            if a > 0.0:
                x = np.empty_like(w)
                x[0] = w[0]
                for i in range(1, w.size):
                    x[i] = a * x[i - 1] + root * w[i]
            else:
                x = w
        yn = y0 + noise_frac * np.sqrt(np.clip(y0, 0.0, None) * peak) * x
        from .moments import windowed_moments
        row = {}
        for half_width in windows:
            _top = max(orders)
            mm, _ = windowed_moments(nu, yn, half_width, orders=tuple(range(1, _top + 1)))
            for n in orders:
                row[f"mu{n}@{half_width:g}"] = float(mm[n])
            if with_ratios:
                for lo in orders:
                    hi = lo + 2
                    if hi in orders and _ratio_admitted(mm, lo, half_width):
                        row[f"mu{hi}/mu{lo}@{half_width:g}"] = float(mm[hi]) / float(mm[lo])
        rows.append(row)
    # the names every realisation produced, in the reference order
    common = [k for k in keys if all(k in r for r in rows)]
    dropped = [k for k in keys if k not in common]
    if dropped:
        keys = common
    X = np.array([[r[k] for k in keys] for r in rows], float)
    mean = np.nanmean(X, axis=0)
    sd = np.nanstd(X, axis=0, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        snr = np.abs(mean) / np.where(sd > 0, sd, np.nan)
    denom_flips = sign_flip_denominators(keys, rows)    # CRITICAL 1: a missing denominator RAISES
    admitted, refused, why = [], [], {}
    for k, m, d in zip(keys, mean, sd):
        if not (np.isfinite(m) and np.isfinite(d) and d > 0.0):
            refused.append(k); why[k] = "no finite mean and variance over the replicas"
        elif denom_flips.get(k, 0) > 0:
            refused.append(k)
            why[k] = (f"the denominator changes sign in {denom_flips[k]} of {len(rows)} "
                      "replicas, so the ratio has no population moment")
        else:
            admitted.append(k)
    snr_admitted = [k for k, v in zip(keys, snr)
                    if np.isfinite(v) and v >= snr_report_floor]
    snr_refused = [k for k in keys if k not in snr_admitted]
    cov = np.cov(X, rowvar=False)
    corr = np.corrcoef(X, rowvar=False)

    def _eff_rank(m):
        e = np.sort(np.linalg.eigvalsh(m))[::-1]
        return float(e.sum() ** 2 / (e ** 2).sum())

    ai = [keys.index(k) for k in admitted]
    return {
        "keys": keys, "mean": mean, "sd": sd, "snr": snr,
        "admitted": admitted, "refused": refused, "refused_why": why,
        "snr_admitted": snr_admitted, "snr_refused": snr_refused,
        "denominator_sign_flips": denom_flips,
        "cov": cov, "corr": corr,
        "cov_admitted": cov[np.ix_(ai, ai)] if ai else np.zeros((0, 0)),
        "cond": float(np.linalg.cond(cov[np.ix_(ai, ai)])) if ai else float("nan"),
        "cond_all": float(np.linalg.cond(cov)),
        "effective_rank": _eff_rank(corr[np.ix_(ai, ai)]) if len(ai) > 1 else float("nan"),
        "effective_rank_all": _eff_rank(corr),
        "n_real": int(n_real), "tau_int": float(tau_int),
    }


def ultra_joint_nll(observed: dict, sigma: dict, nu: np.ndarray, *,
                    cov: Optional[dict] = None, **profile_kw) -> float:
    """-2 ln L of the statistic vector under a Gaussian error model."""
    model = ultra_joint_statistics(nu, **profile_kw)
    if cov is not None:
        keys = [k for k in cov["keys"] if k in observed and k in model]
        if not keys:
            raise ValueError("no statistic was comparable through the covariance")
        idx = [list(cov["keys"]).index(k) for k in keys]
        C = np.asarray(cov["matrix"], float)[np.ix_(idx, idx)]
        r = np.array([observed[k] - model[k] for k in keys], float)
        evals, evecs = np.linalg.eigh(C)
        if evals[-1] <= 0 or evals[0] < 1e-12 * evals[-1]:
            raise ValueError(f"the covariance over {len(keys)} statistics is singular "
                             f"(eigenvalues {evals[0]:.3g} to {evals[-1]:.3g}); no interval through it")
        z = evecs.T @ r
        return float(np.sum(z * z / evals) + np.sum(np.log(evals)))
    chi2, used = 0.0, 0
    for key, obs in observed.items():
        s = sigma.get(key)
        if s is None or key not in model or not np.isfinite(s) or s <= 0:
            continue
        chi2 += ((obs - model[key]) / s) ** 2
        used += 1
    if used == 0:
        raise ValueError("no statistic was comparable: every key was missing "
                         "from the model or carried a non-positive sigma, and "
                         "a zero chi-squared over an empty set is not a fit")
    return float(chi2)


def aic_bic(chi2: float, n_params: int, n_data: int) -> dict:
    """Model selection for the joint fit, which the record currently SPANS."""
    if n_data <= n_params:
        raise ValueError(f"n_data={n_data} must exceed n_params={n_params}")
    return {
        "aic": chi2 + 2.0 * n_params,
        "bic": chi2 + n_params * math.log(n_data),
        "aic_c": chi2 + 2.0 * n_params
        + 2.0 * n_params * (n_params + 1) / (n_data - n_params - 1),
    }


# ---------------------------------------------------------------------------
# The fitter, so the world and the estimator carry the same term list
# ---------------------------------------------------------------------------

#: Every term `full_profile` can generate, with its bounds and a start. The
#: fitter reads this table, so a term added to the world appears here and the
#: asymmetry between the two is computable instead of hand-maintained in a CSV.
FIT_TERMS = {
    "gamma_coll":           (0.0, 20.0, 0.55),
    "sigma_laser_fwhm":     (0.01, 10.0, 1.60),
    "transit_fwhm":         (0.05, 10.0, 0.96),
    "s0":                   (0.0, 20.0, 0.36),
    "gamma_l":              (0.0, 5.0, 0.40),
    "omega_mhz":            (0.0, 20.0, 0.45),
    "pedestal_height_frac": (0.0, 0.2, 3e-3),
    "retro_tilt_rad":       (0.0, 5e-3, 0.0),
    "centre_mhz":           (-20.0, 20.0, 0.0),
}

UNFITTABLE = {
    "m2": "enters only through the collection ratio, which is degenerate with "
          "the waist at fixed z_ratio: fit z_ratio, not M^2 and w0 separately",
    "e1_dot_e2": "scales the fringe contrast, which the profile model does not "
                 "carry at all; it lives in the Monte Carlo",
    "t_bbr_k": "a centre shift, absorbed exactly by the free per-trace centre",
    "cascade_depletion": "a WIDTH and not an amplitude: depletion removes "
                         "the slow, narrow atoms preferentially, widening "
                         "the surviving transit kernel by 12 per cent at "
                         "three mean cycles. The free "
                         "amplitude absorbs the surviving fraction and not "
                         "the widening. A wider kernel is fitted as a LARGER "
                         "transit and the waist goes as its inverse, so a fit "
                         "that ignores depletion reads the waist too SMALL, "
                         "by about 11 per cent at three mean cycles, the "
                         "inverse of the 12 per cent widening",
    "scope_quantisation": "read as noise by any weighted fit",
    "lock_drift": "absorbed by the free per-trace centre, and the oracle arm "
                  "exists to size what that absorption costs",
    "pump_scale": "scales the saturation companion through the hyperfine F "
                  "weight, so it is exactly degenerate with omega_mhz at a "
                  "fixed peak: fit omega_mhz, which carries the same product",
}


#: What `full_profile` uses when a term is not passed. A pinned term must take
#: THIS and never its fitting start, or the fitter holds the world at a value
#: the world never had.
_GENERATOR_DEFAULTS = {
    "gamma_coll": 0.0, "sigma_laser_fwhm": 0.0, "transit_fwhm": 0.0,
    "s0": 0.0, "gamma_l": 0.0, "omega_mhz": 0.0,
    "pedestal_height_frac": 0.0, "retro_tilt_rad": 0.0,
    "centre_mhz": 0.0,
}


def term_coverage(free: "tuple[str, ...]") -> dict:
    """Which world terms this free set covers, and which it cannot."""
    free = tuple(free)
    unknown = [f for f in free if f not in FIT_TERMS]
    if unknown:
        raise ValueError(f"not fittable terms: {unknown}. Known: {sorted(FIT_TERMS)}")
    return {
        "free": list(free),
        "pinned": sorted(set(FIT_TERMS) - set(free)),
        "unfittable": dict(UNFITTABLE),
        "n_free": len(free),
        "closed_loop_is_symmetric": not UNFITTABLE,
    }


def fit_full(nu: np.ndarray, y: np.ndarray, *, free: "tuple[str, ...]",
             fixed: "Optional[dict]" = None, peak: Optional[str] = None,
             n_starts: int = 3, seed: int = 0) -> dict:
    """Fit `full_profile` to one trace, with the amplitude and offset profiled out."""
    from scipy.optimize import least_squares
    fixed = dict(fixed or {})
    bad = [f for f in free if f in UNFITTABLE]
    if bad:
        raise ValueError(f"{bad} cannot be fitted: " +
                         "; ".join(f"{b}: {UNFITTABLE[b]}" for b in bad))
    cov = term_coverage(tuple(free))
    lo = [FIT_TERMS[f][0] for f in free]
    hi = [FIT_TERMS[f][1] for f in free]
    rng = np.random.default_rng(seed)
    y = np.asarray(y, float)

    def model(p):
        kw = {f: v for f, v in zip(free, p)}
        for k, v in fixed.items():
            kw.setdefault(k, v)
        for k in FIT_TERMS:
            kw.setdefault(k, _GENERATOR_DEFAULTS[k])
        centre = kw.pop("centre_mhz", 0.0)
        m = full_profile(nu - centre, peak=peak, **kw)
        # amplitude and offset are linear: solve them exactly
        A = np.vstack([m, np.ones_like(m)]).T
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        return A @ coef, coef

    def resid(p):
        return model(p)[0] - y

    best, sols = None, []
    for i in range(max(n_starts, 1)):
        p0 = [FIT_TERMS[f][2] for f in free] if i == 0 else [
            float(np.clip(FIT_TERMS[f][2] * rng.uniform(0.4, 2.2),
                          FIT_TERMS[f][0] + 1e-9, FIT_TERMS[f][1]))
            for f in free]
        s = least_squares(resid, p0, bounds=(lo, hi), xtol=1e-12)
        sols.append(s)
        if best is None or s.cost < best.cost:
            best = s
    xs = np.array([s.x for s in sols])
    out = {f: float(v) for f, v in zip(free, best.x)}
    out.update({
        "chi2": float(2.0 * best.cost),
        "n_free": len(free),
        "start_spread": {f: float(xs[:, j].max() - xs[:, j].min())
                         for j, f in enumerate(free)},
        "start_dependent": bool(np.any(
            (xs.max(axis=0) - xs.min(axis=0)) > 0.05 * np.abs(best.x + 1e-30))),
        "coverage": cov,
    })
    return out
