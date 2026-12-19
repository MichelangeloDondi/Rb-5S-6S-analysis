"""Global fit across hyperfine peaks and temperatures, with shared and per-trace parameters."""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

import numpy as np
from scipy.optimize import least_squares

from . import config as C
from .lineshape import composite_profile
from .linefit import (transit_fwhm_at_T, adaptive_halfwidth, joint_condition_profile, joint_table_identity,
                      JOINT_Z_RATIO, JOINT_N_PATH, JOINT_SEED)
from .constants import W0_CENTRAL_M
from .noise import signal_level, sigma_of_v
from .fitutil import cov_from_jac, feasible_p0

OPTIMALITY_CEILING = 1e3


def _grouped_jacobian(fun, lo, hi, nshared: int, lens: List[int]):
    """Finite-difference ('2-point') Jacobian of the residuals of `fit_global`, by column groups.

    Each trace depends on the shared parameters and on its own four parameters only, so the
    columns of different traces can be perturbed together. The sparsity pattern is passed to
    scipy, which reduces the number of residual evaluations per Jacobian.
    """
    from scipy.optimize._numdiff import approx_derivative, group_columns
    from scipy.sparse import lil_matrix
    m, n = int(sum(lens)), nshared + 4 * len(lens)
    S = lil_matrix((m, n), dtype=np.int8)
    S[:, :nshared] = 1
    off = 0
    for i, L in enumerate(lens):
        S[off:off + L, nshared + 4 * i: nshared + 4 * i + 4] = 1
        off += L
    S = S.tocsc()
    groups = group_columns(S)
    lb = np.broadcast_to(np.asarray(lo, float), (n,))
    ub = np.broadcast_to(np.asarray(hi, float), (n,))

    def jac(x):
        return np.asfortranarray(approx_derivative(fun, x, method="2-point", f0=fun(x),
                                                   bounds=(lb, ub), sparsity=(S, groups)).toarray())
    return jac


def fit_global(blocks: List[Dict], *, transit_ref_mhz: float = C.TRANSIT_FWHM_ASSUMED_MHZ,
               fit_transit: bool = False, T_ref_C: float = 110.0,
               transit_kind: str = "exp", sigma_sharing: str = "per_T",
               laser_kind: str = "gaussian", gamma_l: float = 0.0, fit_gamma_l: bool = False,
               p0_shared=None, max_nfev: int = 80000, _jac: str = "grouped",
               model: str = "joint", w0_m: float = W0_CENTRAL_M, m2: float = 1.0,
               z_ratio: float = JOINT_Z_RATIO, joint_n_path: int = JOINT_N_PATH,
               joint_seed: int = JOINT_SEED,
               beam_factory: Optional[Callable[[float], object]] = None) -> Dict:
    """Fit many (peak, T) blocks at once.

    The laser width sigma and the self-broadening coefficient beta are shared across blocks
    (sigma per temperature or per block, beta per isotope). The amplitude, center and linear
    baseline of every trace are free per trace. The transit width is derived from (w0_m, T)
    for model='joint' and free for model='separable'.
    """
    if model not in ("joint", "separable"):
        raise ValueError(f"fit_global: model must be 'joint' or 'separable', got {model!r}")
    if model == "joint" and fit_transit:
        raise ValueError(
            "fit_global: fit_transit=True is incompatible with model='joint': the transit "
            "width is derived from (w0_m, T), never fit. Pass model='separable' to fit a "
            "free transit width.")
    if sigma_sharing not in ("per_T", "per_block"):
        raise ValueError(f"sigma_sharing must be 'per_T'|'per_block', got {sigma_sharing!r}")
    _skey = ((lambda b: b["T_C"]) if sigma_sharing == "per_T"
             else (lambda b: (b["peak"], b["T_C"])))
    sig_keys = sorted({_skey(b) for b in blocks})          # sigma_laser groups
    beta_keys = sorted({b["isotope"] for b in blocks})     # beta per isotope
    nS, nB = len(sig_keys), len(beta_keys)
    nshared = nS + nB + (1 if fit_transit else 0) + (1 if fit_gamma_l else 0)
    _i_gl = nS + nB + (1 if fit_transit else 0)          # gamma_l's slot when it is free

    # N(T) must be unique per temperature, because all peaks at one T see one vapor density.
    # A conflict raises an error instead of silently using the first block.
    N_by_T = {}
    for b in blocks:
        if b["T_C"] in N_by_T and not np.isclose(N_by_T[b["T_C"]], b["N_units"]):
            raise ValueError(f"inconsistent N_units at T={b['T_C']}: "
                             f"{N_by_T[b['T_C']]} vs {b['N_units']}")
        N_by_T[b["T_C"]] = b["N_units"]

    tr = []  # (freqs, volts, sigma_eff, si, bi, N, T_C, c0, amp0, base, tau_b)
    for blk in blocks:
        si = sig_keys.index(_skey(blk)); bi = beta_keys.index(blk["isotope"])
        law = blk.get("law")
        _N = float(blk["N_units"])
        if not (0.01 <= _N <= 500.0):
            raise ValueError(
                f"block {blk.get('peak')!r} at {blk.get('T_C')} C carries N_units={_N:.4g}, outside the "
                f"Rb vapor's physical band [0.01, 500] in 1e12 cm^-3 (0.74 at 70 C, 35.6 at "
                f"130 C on the central law). That is a units defect in the caller (Celsius given "
                f"as Kelvin gives 5.5e4), and a fit on it would not converge.")
        tau_b = max(law.get("tau_int", 1.0), 1.0) if law else 1.0
        for nu, v in zip(blk["freqs"], blk["volts"]):
            lev, base = signal_level(v)
            c0 = float(nu[int(np.argmax(lev))])
            m = np.abs(nu - c0) <= adaptive_halfwidth(nu, v)
            sig = (sigma_of_v(np.maximum(lev, 0.0), law)[m] if law is not None
                   else np.full(int(m.sum()), max(np.std(np.diff(v)) / np.sqrt(2.0), 1e-6)))
            tr.append([nu[m], v[m], sig * np.sqrt(tau_b), si, bi, blk["N_units"],
                       blk["T_C"], c0, float(lev.max()), base, tau_b])
    ntr = len(tr)

    # seeds
    p0 = ([1.5] * nS + [0.1] * nB + ([transit_ref_mhz] if fit_transit else [])
          + ([max(gamma_l, 0.05)] if fit_gamma_l else []))
    for t in tr:
        p0 += [t[8], t[7], t[9], 0.0]
    p0 = np.array(p0, float)
    lo = np.full_like(p0, -np.inf); hi = np.full_like(p0, np.inf)
    lo[:nshared] = 0.0
    if fit_transit:
        lo[nS + nB] = 0.05; hi[nS + nB] = 10.0
    if fit_gamma_l:
        lo[_i_gl] = 0.0; hi[_i_gl] = 50.0        # linefit.fit_condition's own bounds
    for i in range(ntr):
        lo[nshared + 4 * i] = 0.0

    def residuals(p):
        sig_l = p[:nS]; beta = p[nS:nS + nB]
        tref = p[nS + nB] if fit_transit else transit_ref_mhz
        gl = p[_i_gl] if fit_gamma_l else gamma_l
        profs = {}
        for t in tr:
            key = (t[3], t[4], t[6])           # (si, bi, T_C)
            if key not in profs:
                si_, bi_, T_ = key
                gc = beta[bi_] * N_by_T[T_]
                if model == "joint":
                    profs[key] = joint_condition_profile(
                        gc, sig_l[si_], laser_kind, gamma_l=gl, s0=0.0, T_C=T_,
                        w0_m=w0_m, m2=m2, z_ratio=z_ratio, n_path=joint_n_path,
                        seed=joint_seed, beam_factory=beam_factory)
                else:
                    profs[key] = composite_profile(gc, sig_l[si_],
                                                   transit_fwhm_at_T(T_, tref, T_ref_C),
                                                   laser_kind,
                                                   transit_kind=transit_kind,
                                                   gamma_l=gl)
        out = []
        for i, t in enumerate(tr):
            g, prof = profs[(t[3], t[4], t[6])]
            A, c, b0, b1 = p[nshared + 4 * i: nshared + 4 * i + 4]
            pred = A * np.interp(t[0] - c, g, prof, left=0.0, right=0.0) + b0 + b1 * t[0]
            out.append((t[1] - pred) / t[2])
        return np.concatenate(out)

    if p0_shared is not None:
        p0_shared = np.asarray(p0_shared, float)
        if p0_shared.shape != (nshared,):
            raise ValueError(f"p0_shared has shape {p0_shared.shape}; the shared prefix is {nshared} long "
                             f"({nS} sigma, {nB} beta{', 1 transit' if fit_transit else ''}"
                             f"{', 1 gamma_l' if fit_gamma_l else ''})")
        p0[:nshared] = p0_shared
    p0 = feasible_p0(p0, lo, hi)  # project seed into bounds
    cost0 = 0.5 * float(np.sum(residuals(p0) ** 2))
    jac = (_grouped_jacobian(residuals, lo, hi, nshared, [len(t[1]) for t in tr])
           if _jac == "grouped" else "2-point")
    sol = least_squares(residuals, p0, bounds=(lo, hi), max_nfev=max_nfev, jac=jac)
    if not sol.success:
        raise RuntimeError(f"global fit failed: {sol.message}")
    worse = bool(sol.cost > cost0)
    stalled = bool(sol.optimality > OPTIMALITY_CEILING)
    if stalled:
        import sys as _sys
        print(f"fit_global: the solver stopped at first-order optimality {sol.optimality:.3g}, above "
              f"the ceiling {OPTIMALITY_CEILING:g}: it improved on its start but is not at a stationary "
              f"point. Tighten the tolerances or warm-start; this fit is not a result.",
              file=_sys.stderr)
    if worse:
        import sys as _sys
        print(f"fit_global: the solution's cost {sol.cost:.6g} exceeds the cost at its start "
              f"{cost0:.6g}; the minimizer did not reach its own minimum (start dependence). "
              f"Scan the parameter or warm-start it; this fit is not a result.",
              file=_sys.stderr)
    ndata = sum(len(t[1]) for t in tr)
    dof = max(ndata - len(p0), 1)
    # raw chi2 for diagnostics (undo the per-sample sqrt(tau) whitening)
    sqrt_tau = np.concatenate([np.full(len(t[0]), np.sqrt(t[10])) for t in tr])
    chi2_red = float(np.sum((sol.fun * sqrt_tau) ** 2) / dof)
    # tau enters through the whitened Jacobian. max(chi2, 1) is the one-sided conservative
    # rescale of the covariance described in linefit.py.
    cov = cov_from_jac(sol.jac) * max(chi2_red, 1.0)
    err = np.sqrt(np.clip(np.diag(cov), 0, None))

    result = {
        "beta_by_isotope": {iso: float(sol.x[nS + bi]) for bi, iso in enumerate(beta_keys)},
        "beta_err_by_isotope": {iso: float(err[nS + bi]) for bi, iso in enumerate(beta_keys)},
        "sigma_laser": [float(sol.x[i]) for i in range(nS)],
        "sigma_laser_err": [float(err[i]) for i in range(nS)],
        "transit_ref": float(sol.x[nS + nB] if fit_transit else transit_ref_mhz),
        "gamma_l": float(sol.x[_i_gl] if fit_gamma_l else gamma_l),
        "gamma_l_err": float(err[_i_gl]) if fit_gamma_l else float("nan"),
        "gamma_l_fitted": bool(fit_gamma_l),
        "chi2_red": chi2_red, "n_traces": ntr,
        "ndata": ndata, "nparams": len(p0),
        "chi2_whitened": float(2.0 * sol.cost),                      # sum of whitened resid^2
        "ndata_eff": float(sum(len(t[0]) / t[10] for t in tr)),      # sum n_block / tau_block
        "noise_floor_limited": bool(chi2_red < 0.8),
        "cost_at_start": float(cost0), "cost": float(sol.cost),   # 0.5 * sum of whitened resid^2
        "worse_than_start": worse, "not_stationary": stalled,
        "nfev": int(sol.nfev), "optimality": float(sol.optimality),   # how the solver stopped
        "params_at_bound": sorted(
            [f"sigma_{k}" for i, k in enumerate(sig_keys) if sol.x[i] <= 1e-9]
            + [f"beta_{iso}" for bi, iso in enumerate(beta_keys)
               if sol.x[nS + bi] <= 1e-9]),
        "sig_keys": sig_keys, "beta_keys": beta_keys,
        "sigma_sharing": sigma_sharing, "transit_kind": transit_kind, "model": model,
        "joint_table": joint_table_identity(model, joint_n_path, joint_seed, beam_factory),
    }
    if sigma_sharing == "per_T":     # dictionaries keyed by temperature, kept for existing callers
        result["sigma_laser_by_T"] = {T: float(sol.x[i]) for i, T in enumerate(sig_keys)}
        result["sigma_laser_err_by_T"] = {T: float(err[i]) for i, T in enumerate(sig_keys)}
    return result
