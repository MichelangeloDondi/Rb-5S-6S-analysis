"""AC-Stark power-sweep analysis."""

from __future__ import annotations

from typing import Dict, Tuple

import math

import numpy as np
from scipy.optimize import least_squares

from .lineshape import aperture_onaxis_factor_actual, stark_shift_S0_mhz, total_fwhm_mhz
from .linefit import transit_fwhm_at_T
from .constants import (GAMMA_NAT_HZ, RHO_RETRO, RHO_RETRO_ERR, W0_BAND_M,
                        W0_CENTRAL_M)
from .cascade import BRANCHING_F as F_PER_LINE
from .config import TRANSIT_FWHM_PLACEHOLDER_MHZ


def kappa_pred_per_watt(w0_m: float = None, rho: float = None, bore_in_path: bool = True) -> float:
    """The predicted light shift per RECORDED watt, MHz per W on the transition axis."""
    w0 = W0_CENTRAL_M if w0_m is None else float(w0_m)
    r = RHO_RETRO if rho is None else float(rho)
    factor = aperture_onaxis_factor_actual(w0) if bore_in_path else 1.0
    return stark_shift_S0_mhz(1.0, w0, rho=r) * factor


COMPANIONS: dict | None = None


# The natural width on the transition axis. Was a private literal carrying no
# uncertainty while the record quotes 3.493 +/- 0.013 MHz from a cited
# lifetime; taken from the constant so the two cannot diverge again.
_GAMMA_MHZ = GAMMA_NAT_HZ / 1e6


def companion_gamma_mhz(s0: float, peak: str) -> float:
    """Extra HOMOGENEOUS width from saturation and hyperfine pumping, in MHz."""
    if COMPANIONS is None:
        return 0.0
    om = COMPANIONS.get("ratio", 1.2511) * max(s0, 0.0)
    sat = _GAMMA_MHZ * (math.sqrt(1.0 + 2.0 * (om / _GAMMA_MHZ) ** 2) - 1.0)
    return sat * (1.0 + COMPANIONS.get("scale", 1.0) * F_PER_LINE[peak])


def companion_transit_mhz(transit: float, s0: float, peak: str) -> float:
    """Transit width after depletion, in MHz."""
    if COMPANIONS is None or not COMPANIONS.get("deplete"):
        return transit
    om = COMPANIONS.get("ratio", 1.2511) * max(s0, 0.0)
    s = 2.0 * (om / _GAMMA_MHZ) ** 2
    lost = F_PER_LINE[peak] * (s / 2.0) / (1.0 + s) * COMPANIONS.get("cycles", 1.0)
    return transit / max(1.0 - lost, 0.05)


def _fwhm_of(gamma_coll: float, sigma_laser: float, transit: float, s0: float,
             nu: np.ndarray) -> float:
    """Positional shim over `lineshape.total_fwhm_mhz`, which is the public name since v4.4."""
    return total_fwhm_mhz(nu, gamma_coll=gamma_coll, sigma_laser_fwhm=sigma_laser,
                          transit_fwhm=transit, s0=s0)


def fit_stark_sweep(grid: Dict[Tuple[str, float], Tuple[float, float]], *,
                    T_C: float = 130.0,
                    transit_ref_mhz: float = TRANSIT_FWHM_PLACEHOLDER_MHZ,
                    gamma_coll: float = 0.6, w0_um: float = W0_CENTRAL_M * 1e6,
                    rho: float = RHO_RETRO, profile: bool = True,
                    nu_step: float = 0.01) -> Dict:
    """Bound the AC-Stark coefficient kappa from FWHM-vs-power at fixed T."""
    peaks = sorted({p for p, _ in grid})
    items = sorted(grid.items())
    transit = transit_fwhm_at_T(T_C, transit_ref_mhz)
    nu = np.arange(-45.0, 45.0, nu_step)
    npk = len(peaks)

    # seeds: per-peak sigma_laser ~1.6, kappa ~ predicted
    kpred = kappa_pred_per_watt(w0_um * 1e-6, rho)           # MHz per W (S0 at 1 W)
    p0 = np.array([1.6] * npk + [kpred], float)
    _w0_lo_m, _w0_hi_m = W0_BAND_M
    s0_225_pred_hi = (stark_shift_S0_mhz(0.225, _w0_lo_m, rho=rho + RHO_RETRO_ERR)
                      * aperture_onaxis_factor_actual(_w0_lo_m, clamp_floor=True))
    s0_225_pred_lo = (stark_shift_S0_mhz(0.225, _w0_hi_m, rho=rho - RHO_RETRO_ERR)
                      * aperture_onaxis_factor_actual(_w0_hi_m, clamp_floor=True))
    lo = np.array([0.0] * npk + [0.0], float)
    hi = np.array([np.inf] * (npk + 1), float)

    def resid(p):
        sl = p[:npk]; kappa = p[npk]
        out = []
        for (peak, P), (f, ferr) in items:
            si = peaks.index(peak)
            fm = _fwhm_of(gamma_coll + companion_gamma_mhz(kappa * P, peak),
                          sl[si],
                          companion_transit_mhz(transit, kappa * P, peak),
                          kappa * P, nu)
            out.append((fm - f) / ferr)
        return np.array(out)

    sol = least_squares(resid, p0, bounds=(lo, hi), max_nfev=4000)
    ndata = len(items)
    dof = max(ndata - len(p0), 1)
    chi2_red = float(np.sum(sol.fun ** 2) / dof)
    infl = float(max(chi2_red, 1.0) ** 0.5)
    J = sol.jac
    try:
        cov_raw = np.linalg.inv(J.T @ J)
        kerr_raw = float(np.sqrt(max(cov_raw[npk, npk], 0.0)))
    except np.linalg.LinAlgError:
        kerr_raw = float("inf")
    kerr = kerr_raw * infl
    kappa = float(sol.x[npk])

    kappa_ub95_prof = float("nan")
    profile_thresh = float("nan")
    if profile:
        chi2_min = float(np.sum(sol.fun ** 2))
        profile_thresh = 2.706 * max(chi2_red, 1.0)
        idx = {p: i for i, p in enumerate(peaks)}

        def chi2_at(kappa_fixed: float, sl_seed: np.ndarray):
            def r(sl):
                out = []
                for (peak, P), (f, ferr) in items:
                    fm = _fwhm_of(
                        gamma_coll + companion_gamma_mhz(kappa_fixed * P, peak),
                        sl[idx[peak]],
                        companion_transit_mhz(transit, kappa_fixed * P, peak),
                        kappa_fixed * P, nu)
                    out.append((fm - f) / ferr)
                return np.array(out)
            s = least_squares(r, sl_seed, bounds=(np.zeros(npk),
                                                  np.full(npk, np.inf)),
                              max_nfev=2000)
            return float(np.sum(s.fun ** 2)), s.x

        # bracket the crossing: expand upward from the minimum
        sl_seed = sol.x[:npk].copy()
        k_lo = kappa
        step = max(kpred, 1.0)
        k_hi = kappa + step
        c_hi, sl_seed = chi2_at(k_hi, sl_seed)
        n_exp = 0
        while c_hi - chi2_min < profile_thresh and n_exp < 40:
            k_lo = k_hi
            k_hi = kappa + (k_hi - kappa) * 2.0
            c_hi, sl_seed = chi2_at(k_hi, sl_seed)
            n_exp += 1
        # bisect to the threshold crossing
        for _ in range(60):
            if k_hi - k_lo <= 1e-3 * max(k_hi, 1.0):
                break
            k_mid = 0.5 * (k_lo + k_hi)
            c_mid, sl_seed = chi2_at(k_mid, sl_seed)
            if c_mid - chi2_min < profile_thresh:
                k_lo = k_mid
            else:
                k_hi = k_mid
        kappa_ub95_prof = 0.5 * (k_lo + k_hi)

    return {
        "peaks": peaks,
        "sigma_laser_by_peak": {p: float(sol.x[i]) for i, p in enumerate(peaks)},
        "kappa": kappa, "kappa_err": kerr, "kappa_err_raw": kerr_raw,
        "chi2_inflation": infl,
        "kappa_ub95": max(kappa + 1.645 * kerr, 0.0),
        "kappa_ub95_profile": kappa_ub95_prof,
        "profile_delta_chi2": profile_thresh,
        "S0_225_fit": kappa * 0.225, "S0_225_ub95": max(kappa + 1.645 * kerr, 0.0) * 0.225,
        "S0_225_ub95_raw": max(kappa + 1.645 * kerr_raw, 0.0) * 0.225,
        "S0_225_ub95_profile": kappa_ub95_prof * 0.225,
        "kappa_pred": float(kpred), "S0_225_pred": float(kpred) * 0.225,
        "S0_225_pred_lo": float(s0_225_pred_lo), "S0_225_pred_hi": float(s0_225_pred_hi),
        "chi2_red": chi2_red, "n": ndata,
    }
