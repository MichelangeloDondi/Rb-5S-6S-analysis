"""Global collisional-self-broadening fit beta_self."""

from __future__ import annotations

from typing import Dict, List

import numpy as np
from scipy.optimize import least_squares
from scipy.stats import t as student_t

from . import config as C
from .density import N_SCALE_FRAC_SYST
from .lineshape import composite_profile
from .linefit import (transit_fwhm_at_T, joint_condition_profile, joint_table_identity, JOINT_Z_RATIO,
                      JOINT_N_PATH, JOINT_SEED)
from .constants import W0_CENTRAL_M
from .noise import signal_level, sigma_of_v
from .fitutil import cov_from_jac, feasible_p0


def collisional_slope(N_units, widths_mhz, width_errs_mhz, snr_measure=3.0):
    """Model-independent collisional slope from raw widths vs density."""
    N = np.asarray(N_units, float)
    W = np.asarray(widths_mhz, float)
    E = np.asarray(width_errs_mhz, float)
    A = np.vstack([np.ones_like(N), N]).T
    Winv = np.diag(1.0 / E ** 2)
    cov = np.linalg.inv(A.T @ Winv @ A)
    coef = cov @ A.T @ Winv @ W
    dof = max(len(N) - 2, 1)  # 2 for the four-point headline (70/90/110/130 C)
    resid_rms = float(np.sqrt(np.sum((W - A @ coef) ** 2) / dof))
    E_sys = np.sqrt(E ** 2 + resid_rms ** 2)
    syst_err = float(np.sqrt(np.linalg.inv(A.T @ np.diag(1.0 / E_sys ** 2) @ A)[1, 1]))
    beta_eff = float(coef[1])
    snr = abs(beta_eff) / syst_err if syst_err > 0 else 0.0
    # one-sided 95% multiplier with the scatter's own dof honoured (see docstring)
    t95 = float(student_t.ppf(0.95, dof))
    bound95 = abs(beta_eff) + t95 * syst_err
    return {
        "beta_eff": beta_eff, "formal_err": float(np.sqrt(cov[1, 1])),
        "syst_err": syst_err, "resid_rms": resid_rms, "snr": float(snr),
        "dof": int(dof), "t95": t95,
        "bound95": bound95,
        "n_frac_syst": N_SCALE_FRAC_SYST,
        "bound95_nscale": bound95 * (1.0 + N_SCALE_FRAC_SYST),
        "verdict": "MEASUREMENT" if snr >= snr_measure else "BOUND",
        "monotonic": bool(np.all(np.diff(W[np.argsort(N)]) > 0)),
    }


# composite kernel now lives in lineshape.composite_profile;
# imported above — the fit machinery below is unchanged.


def fit_beta_self(conditions: List[Dict], *,
                  transit_ref_mhz: float = C.TRANSIT_FWHM_PLACEHOLDER_MHZ,
                  fit_transit: bool = False, T_ref_C: float = 110.0,
                  laser_kind: str = "gaussian", gamma_l: float = 0.0,
                  fit_gamma_l: bool = False,
                  model: str = "joint", w0_m: float = W0_CENTRAL_M, m2: float = 1.0,
                  z_ratio: float = JOINT_Z_RATIO, joint_n_path: int = JOINT_N_PATH,
                  joint_seed: int = JOINT_SEED) -> Dict:
    """Global beta_self fit for one peak across temperatures."""
    if model not in ("joint", "convolution"):
        raise ValueError(f"fit_beta_self: model must be 'joint' or 'convolution', got {model!r}")
    if model == "joint" and fit_transit:
        raise ValueError(
            "fit_beta_self: fit_transit=True is incompatible with model='joint': the "
            "transit width is derived from (w0_m, T_C), never fit. Pass "
            "model='convolution' to fit a free transit width.")
    # index bookkeeping: flatten all traces, remember which condition each
    # belongs to and its (N_units, T_C)
    tr_cond, freqs, volts, sigmas = [], [], [], []
    seeds_A, seeds_c, seeds_b0, tr_tau = [], [], [], []
    for ci, cond in enumerate(conditions):
        law = cond.get("law")
        tau_c = max(law.get("tau_int", 1.0), 1.0) if law else 1.0
        for nu, v in zip(cond["freqs"], cond["volts"]):
            lev, base = signal_level(v)
            ipk = int(np.argmax(lev))
            tr_cond.append(ci); freqs.append(nu); volts.append(v); tr_tau.append(tau_c)
            seeds_A.append(float(lev.max())); seeds_c.append(float(nu[ipk]))
            seeds_b0.append(float(base))
            if law is not None:
                sigmas.append(sigma_of_v(np.maximum(lev, 0.0), law))
            else:
                sigmas.append(np.full_like(v, max(np.std(np.diff(v)) / np.sqrt(2.0), 1e-6)))
    ntr = len(freqs)

    # window each trace about its seed center, excluding off-center-sweep
    # mirror crossings (adaptive half-width; see linefit.adaptive_halfwidth)
    from .linefit import adaptive_halfwidth
    for i in range(ntr):
        m = np.abs(freqs[i] - seeds_c[i]) <= adaptive_halfwidth(freqs[i], volts[i])
        freqs[i] = freqs[i][m]; volts[i] = volts[i][m]; sigmas[i] = sigmas[i][m]

    sigmas = [s * np.sqrt(t) for s, t in zip(sigmas, tr_tau)]

    nshared = 2 + (1 if fit_transit else 0) + (1 if fit_gamma_l else 0)
    _i_gl = 2 + (1 if fit_transit else 0)
    p0 = ([0.1, 1.0] + ([transit_ref_mhz] if fit_transit else [])
          + ([max(gamma_l, 0.05)] if fit_gamma_l else []))
    for i in range(ntr):
        p0 += [seeds_A[i], seeds_c[i], seeds_b0[i], 0.0]
    p0 = np.array(p0, float)
    lo = np.full_like(p0, -np.inf); hi = np.full_like(p0, np.inf)
    lo[0] = 0.0            # beta_self >= 0
    lo[1] = 0.0            # sigma_laser >= 0
    if fit_transit:
        lo[2] = 0.05; hi[2] = 10.0
    if fit_gamma_l:
        lo[_i_gl] = 0.0; hi[_i_gl] = 50.0
    for i in range(ntr):
        lo[nshared + 4 * i] = 0.0  # A_i >= 0

    def residuals(p):
        beta, sl = p[0], p[1]
        tref = p[2] if fit_transit else transit_ref_mhz
        gl = p[_i_gl] if fit_gamma_l else gamma_l
        # one profile per distinct condition (γ_coll, transit depend on T)
        profs = {}
        for ci, cond in enumerate(conditions):
            gc = beta * cond["N_units"]
            if model == "joint":
                profs[ci] = joint_condition_profile(
                    gc, sl, laser_kind, gamma_l=gl, s0=0.0, T_C=cond["T_C"], w0_m=w0_m,
                    m2=m2, z_ratio=z_ratio, n_path=joint_n_path, seed=joint_seed)
            else:
                tr = transit_fwhm_at_T(cond["T_C"], tref, T_ref_C) if fit_transit \
                    else transit_fwhm_at_T(cond["T_C"], transit_ref_mhz, T_ref_C)
                profs[ci] = composite_profile(gc, sl, tr, laser_kind, gamma_l=gl)
        out = []
        for i in range(ntr):
            g, prof = profs[tr_cond[i]]
            A, c, b0, b1 = p[nshared + 4 * i: nshared + 4 * i + 4]
            pred = A * np.interp(freqs[i] - c, g, prof, left=0.0, right=0.0) + b0 + b1 * freqs[i]
            out.append((volts[i] - pred) / sigmas[i])
        return np.concatenate(out)

    p0 = feasible_p0(p0, lo, hi)  # project seed into bounds
    sol = least_squares(residuals, p0, bounds=(lo, hi), max_nfev=60000)
    if not sol.success:
        raise RuntimeError(f"beta_self fit failed: {sol.message}")
    ndata = sum(len(v) for v in volts)
    dof = max(ndata - len(p0), 1)
    # raw chi2 (unscaled sigma) for diagnostics: undo the per-sample sqrt(tau)
    sqrt_tau = np.concatenate([np.full(len(freqs[i]), np.sqrt(tr_tau[i]))
                               for i in range(ntr)])
    chi2_red = float(np.sum((sol.fun * sqrt_tau) ** 2) / dof)
    # tau already lives in the whitened Jacobian; the max(chi2,1) rescale is a
    # documented one-sided conservative choice (see linefit.py).
    cov = cov_from_jac(sol.jac) * max(chi2_red, 1.0)
    err = np.sqrt(np.clip(np.diag(cov), 0, None))
    corr_bl = float(cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])) \
        if cov[0, 0] > 0 and cov[1, 1] > 0 else np.nan
    beta, sl = float(sol.x[0]), float(sol.x[1])
    return {
        "beta_self": beta, "beta_self_err": float(err[0]),
        "sigma_laser": sl, "sigma_laser_err": float(err[1]),
        "transit_ref": float(sol.x[2] if fit_transit else transit_ref_mhz),
        "transit_fitted": bool(fit_transit),
        "chi2_red": chi2_red, "corr_beta_laser": corr_bl, "model": model,
        "joint_table": joint_table_identity(model, joint_n_path, joint_seed),
        "chi2": float(chi2_red * dof), "dof": int(dof), "n_data": int(ndata),
        "n_params": int(len(p0)),
        "noise_floor_limited": bool(chi2_red < 0.8),
        "gamma_l": float(sol.x[_i_gl]) if fit_gamma_l else float(gamma_l),
        "gamma_l_fitted": bool(fit_gamma_l),
        "gamma_l_err": float(err[_i_gl]) if fit_gamma_l else float("nan"),
        "gamma_l_at_bound": bool(fit_gamma_l and sol.x[_i_gl] <= 1e-9),
        "beta_at_bound": bool(sol.x[0] <= 1e-9),
        "sigma_laser_at_bound": bool(sol.x[1] <= 1e-9),
        "gamma_coll_by_cond": [beta * c["N_units"] for c in conditions],
        "T_by_cond": [c["T_C"] for c in conditions],
        "N_units_by_cond": [c["N_units"] for c in conditions],
    }
