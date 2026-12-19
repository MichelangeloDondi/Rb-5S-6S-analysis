"""Frequency-axis calibration from EOM ruler traces: tooth spacing, comb fit and validity checks."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

import numpy as np
from scipy.optimize import least_squares

from . import config as C
from .noise import signal_level, sigma_of_v
from .qc import boxcar
from .fitutil import cov_from_jac, feasible_p0


# ---------------------------------------------------------------------------
# stage 1: robust initialization
# ---------------------------------------------------------------------------

def estimate_delta_acf(t_ms: np.ndarray, v: np.ndarray) -> Dict:
    """Tooth period from the autocorrelation, restricted to the physical search window."""
    lev, _ = signal_level(v)
    x = boxcar(lev, 5)
    x = x - x.mean()
    n = len(x)
    acf = np.correlate(x, x, mode="full")[n - 1:]
    acf = acf / acf[0] if acf[0] > 0 else acf
    dt = t_ms[1] - t_ms[0]
    lo = int(C.RULER_DELTA_RANGE_MS[0] / dt)
    hi = min(int(C.RULER_DELTA_RANGE_MS[1] / dt), n - 1)
    seg = acf[lo:hi]
    if len(seg) == 0 or np.max(seg) < C.RULER_ACF_MIN_SCORE:
        return {"delta_ms": C.RULER_DELTA_FALLBACK_MS,
                "score": float(np.max(seg)) if len(seg) else 0.0, "fallback": True}
    return {"delta_ms": float((lo + int(np.argmax(seg))) * dt),
            "score": float(np.max(seg)), "fallback": False}


def estimate_t0(t_ms: np.ndarray, v: np.ndarray, delta_ms: float, *,
                fold_rule: Optional[str] = None) -> float:
    """Comb phase, folded onto the tooth that the sideband amplitudes identify as the carrier."""
    return comb_phase_seed(t_ms, v, delta_ms, fold_rule=fold_rule)["t0_ms"]


def comb_phase_seed(t_ms: np.ndarray, v: np.ndarray, delta_ms: float, *,
                    fold_rule: Optional[str] = None) -> Dict:
    """Comb phase and its integer fold, with the evidence each rests on."""
    rule = str(C.RULER_FOLD_SEED if fold_rule is None else fold_rule)
    lev, _ = signal_level(v)
    sm = boxcar(lev, C.QC_SMOOTH_W)
    best_t0, best_score = t_ms[0], -np.inf
    for t0 in np.arange(t_ms[0], t_ms[0] + delta_ms, 2.0):
        pos = t0 + delta_ms * np.array(TEETH)
        inside = (pos >= t_ms[0]) & (pos <= t_ms[-1])
        if not inside.any():
            continue
        score = float(np.sum(np.interp(pos[inside], t_ms, sm)))
        if score > best_score:
            best_score, best_t0 = score, float(t0)
    center = 0.5 * (t_ms[0] + t_ms[-1])
    prox = float(best_t0 + round((center - best_t0) / delta_ms) * delta_ms)
    if rule == "proximity":
        return {"t0_ms": prox, "fold_k": 0, "fold_misfit": float("nan"),
                "fold_prox_t0_ms": prox, "fold_rule": rule}
    if rule != "amplitude":
        raise ValueError(f"unknown fold rule {rule!r}")
    fold = fold_from_amplitudes(t_ms, sm, prox, delta_ms)
    return {"t0_ms": fold["t0_ms"], "fold_k": fold["k"],
            "fold_misfit": fold["misfit"], "fold_prox_t0_ms": prox,
            "fold_rule": rule}


FOLD_EVIDENCE_SLOTS = (-2, -1, 1, 2)
"""Slots the fold seed reads."""


def bessel_tooth_weights(two_beta: float,
                         slots: Sequence[int] = FOLD_EVIDENCE_SLOTS) -> np.ndarray:
    """Relative tooth heights produced by a phase modulation of depth 2 beta."""
    from scipy.special import jv
    return np.array([float(jv(int(k), two_beta)) ** 2 for k in slots])


def fold_amplitude_misfit(amps: Sequence[float], weights: Sequence[float]) -> float:
    """Misfit between an observed slot pattern and the pattern the Bessel law predicts.

    Equals 1 minus the squared cosine of the angle between the two vectors.
    """
    a = np.asarray(amps, dtype=float)
    w = np.asarray(weights, dtype=float)
    na, nw = float(a @ a), float(w @ w)
    if na <= 0.0 or nw <= 0.0:
        return 1.0
    return float(1.0 - (a @ w) ** 2 / (na * nw))


def fold_from_amplitudes(t_ms: np.ndarray, sm: np.ndarray, t0_ms: float,
                         delta_ms: float, *,
                         two_beta: Optional[float] = None) -> Dict:
    """Integer fold whose sideband pattern matches the Bessel law best."""
    two_beta = C.RULER_MOD_DEPTH_2BETA if two_beta is None else float(two_beta)
    w = bessel_tooth_weights(two_beta)
    center = 0.5 * (t_ms[0] + t_ms[-1])
    reach = int(np.ceil((t_ms[-1] - t_ms[0]) / delta_ms)) + 1
    scored = []
    for k in range(-reach, reach + 1):
        c = t0_ms + k * delta_ms
        pos = c + delta_ms * np.asarray(FOLD_EVIDENCE_SLOTS, dtype=float)
        if pos.min() < t_ms[0] or pos.max() > t_ms[-1]:
            continue
        amps = np.clip(np.interp(pos, t_ms, sm), 0.0, None)
        scored.append((fold_amplitude_misfit(amps, w), abs(c - center), k))
    if not scored:
        # No fold puts all four evidence slots inside the window, so there is
        # nothing to read and the phase stays where the scan left it.
        return {"t0_ms": float(t0_ms), "k": 0, "misfit": float("nan"),
                "alt_misfit": float("nan"), "n_candidates": 0}
    scored.sort()
    best = scored[0]
    return {"t0_ms": float(t0_ms + best[2] * delta_ms), "k": int(best[2]),
            "misfit": float(best[0]),
            "alt_misfit": float(scored[1][0]) if len(scored) > 1 else float("nan"),
            "n_candidates": len(scored)}


# ---------------------------------------------------------------------------
# stage 2: constrained simultaneous comb fit
# ---------------------------------------------------------------------------

N_TEETH = 7          # the comb runs to +/-3 orders
TEETH = tuple(range(-(N_TEETH // 2), N_TEETH // 2 + 1))
"""Tooth orders fitted."""


def _comb(t_ms, t0, delta, w, heights, b0, b1):
    out = b0 + b1 * (t_ms - t_ms[0])
    for n, h in zip(TEETH, heights):
        x = 2.0 * (t_ms - (t0 + n * delta)) / w
        out = out + h / (1.0 + x * x)
    return out


_RAIL_ATOL = 1e-9

# Upper bound applied to a pinned height. scipy requires lo < hi strictly, so a
# pinned tooth is capped just above zero and not at zero.
_PIN_CAP = 1e-12


def fit_comb(t_ms: np.ndarray, v: np.ndarray, law: Optional[Dict] = None, *,
             t0_seed: Optional[float] = None,
             mask: Optional[np.ndarray] = None,
             pin_zero: Sequence[int] = (),
             fold_rule: Optional[str] = None) -> Dict:
    """Weighted constrained comb fit of one ruler trace."""
    init = estimate_delta_acf(t_ms, v)
    d0 = init["delta_ms"]
    if t0_seed is None:
        seed = comb_phase_seed(t_ms, v, d0, fold_rule=fold_rule)
    else:
        seed = {"t0_ms": float(t0_seed), "fold_k": 0,
                "fold_misfit": float("nan"),
                "fold_prox_t0_ms": float("nan"), "fold_rule": "seeded"}
    t00 = seed["t0_ms"]

    sel = np.ones(len(v), dtype=bool) if mask is None else np.asarray(mask, dtype=bool)
    if sel.shape != np.shape(v):
        raise ValueError("mask must have the same shape as the trace")
    n_fitted = int(sel.sum())

    lev, base = signal_level(v)
    if law is not None:
        sig = sigma_of_v(np.maximum(lev, 0.0), law)
        tau = max(law.get("tau_int", 1.0), 1.0)
    else:  # flat weights fallback (closure tests may run law-free)
        sig = np.full_like(v, max(np.std(np.diff(v)) / np.sqrt(2.0), 1e-6))
        tau = 1.0

    sm = boxcar(lev, C.QC_SMOOTH_W)
    h0 = np.clip(np.interp(t00 + d0 * np.array(TEETH), t_ms, sm), 1e-4, None)

    h_hi = np.full(N_TEETH, np.inf)
    for k in pin_zero:
        i = TEETH.index(int(k))
        h_hi[i] = _PIN_CAP
        h0[i] = 0.0

    p0 = np.concatenate([[t00, d0, C.RULER_TOOTH_WIDTH_INIT_MS], h0, [base, 0.0]])
    lo = np.concatenate([[t00 - d0 / 2, C.RULER_DELTA_RANGE_MS[0], 15.0],
                         np.zeros(N_TEETH), [-np.inf, -np.inf]])
    hi = np.concatenate([[t00 + d0 / 2, C.RULER_DELTA_RANGE_MS[1], 120.0],
                         h_hi, [np.inf, np.inf]])

    def model(p):
        return _comb(t_ms, p[0], p[1], p[2], p[3:3 + N_TEETH], p[-2], p[-1])

    def resid(p):
        return ((v - model(p)) / sig)[sel]

    p0 = feasible_p0(p0, lo, hi)  # project seed into bounds
    sol = least_squares(resid, p0, bounds=(lo, hi), max_nfev=20000)
    if not sol.success:
        raise RuntimeError(f"comb fit failed: {sol.message}")

    dof = max(n_fitted - len(p0), 1)
    chi2_red = float(2.0 * sol.cost / dof)
    # covariance from the whitened Jacobian (SVD, robust to parameter scale);
    # conservative: inflated by both sqrt(chi2_red) and sqrt(tau)
    cov = cov_from_jac(sol.jac)
    infl = np.sqrt(max(chi2_red, 1.0)) * np.sqrt(tau)
    raw = (v - model(sol.x))[sel]
    return {
        "delta_ms": float(sol.x[1]),
        "delta_err_ms": float(np.sqrt(max(cov[1, 1], 0.0)) * infl),
        "t0_ms": float(sol.x[0]),
        "width_ms": float(sol.x[2]),
        "heights": sol.x[3:3 + N_TEETH].tolist(),
        "b0": float(sol.x[-2]), "b1": float(sol.x[-1]),
        "chi2_red": chi2_red,
        # fit_rms is in signal units (the units of the tooth heights), which is
        # what the top-three tie tolerance and the figure eligibility rule
        # compare heights against. resid_norm is the whitened counterpart.
        "fit_rms": float(np.sqrt(np.mean(raw ** 2))) if n_fitted else float("nan"),
        "resid_norm": float(np.sqrt(2.0 * sol.cost / max(n_fitted, 1))),
        "n_fitted": n_fitted,
        "init_fallback": init["fallback"],
        "acf_score": init["score"],
        "fold_k": seed["fold_k"],
        "fold_misfit": seed["fold_misfit"],
        "fold_prox_t0_ms": seed["fold_prox_t0_ms"],
        "fold_rule": seed["fold_rule"],
    }


EXCLUSION_REASONS = (
    "top_three_unrecoverable",   # the full sequence of trials ran, the rule still fails
    "no_excision_candidate",     # rule fails, no outer slot qualifies as a mirror
    "refit_failed",              # the optimizer failed during the sequence of trials
)
"""Allowed values of the exclusion reason."""

_PHASE_SHIFTS = (-2, -1, 1, 2)
_REQUIRED = (-1, 1)   # the two first-order sidebands

# Free parameters of the constrained comb fit: t0, delta, width, seven heights,
# two background terms. Used only to turn n_fitted into the degrees of freedom
# the acceptance ceiling below is scaled by.
_N_PARAMS = 3 + N_TEETH + 2

REINDEX_CHI2_NSIGMA = 1.0
"""Acceptance ceiling of the re-indexing trials, in standard deviations of the fit's own
reduced chi-squared."""


def top_three_verdict(heights: Sequence[float], fit_rms: float) -> Dict:
    """PASS iff the k = -1 and k = +1 heights both rank third or better."""
    h = np.asarray(heights, dtype=float)
    if h.size != N_TEETH:
        raise ValueError(f"expected {N_TEETH} heights, got {h.size}")
    idx = {k: i for i, k in enumerate(TEETH)}
    order = np.argsort(-h, kind="stable")
    rank = np.empty(h.size, dtype=int)
    rank[order] = np.arange(1, h.size + 1)
    ranks = {k: int(rank[idx[k]]) for k in _REQUIRED}
    third = float(np.sort(h)[::-1][2])

    tol = C.RULER_TOP3_TIE_SIGMA * float(fit_rms)
    ok, marginal = True, False
    for k in _REQUIRED:
        if ranks[k] <= 3:
            continue
        if ranks[k] == 4 and (third - h[idx[k]]) <= tol:
            marginal = True
        else:
            ok = False
    if not ok:
        marginal = False

    verdict = "PASS" if (ok and not marginal) else ("MARGINAL" if ok else "FAIL")
    return {"top3_ok": bool(ok), "marginal": bool(marginal),
            "rank_m1": ranks[-1], "rank_p1": ranks[1],
            "n_railed": int(np.sum(h <= _RAIL_ATOL)),
            "verdict": verdict}


def suspect_outer_slot(heights: Sequence[float]) -> Optional[int]:
    """Outer slot most likely to hold a retrace mirror.

    Among |k| >= 2, the tallest slot whose height exceeds the weaker of the two first-order
    teeth.
    """
    h = np.asarray(heights, dtype=float)
    idx = {k: i for i, k in enumerate(TEETH)}
    floor = min(h[idx[-1]], h[idx[1]])
    cands = [k for k in TEETH if abs(k) >= 2 and h[idx[k]] > floor]
    return max(cands, key=lambda k: h[idx[k]]) if cands else None


def comb_core_indices(t_ms: np.ndarray, fit: Dict) -> tuple:
    """Sample indices bounding the core of a fitted comb, which trimming never removes."""
    dt = float(t_ms[1] - t_ms[0])
    pad = C.TRIM_CORE_GUARD_FWHM_MULT * fit["width_ms"]
    lo_ms = fit["t0_ms"] + min(TEETH) * fit["delta_ms"] - pad
    hi_ms = fit["t0_ms"] + max(TEETH) * fit["delta_ms"] + pad
    n = len(t_ms)
    lo = int(np.clip(round((lo_ms - t_ms[0]) / dt), 0, n - 1))
    hi = int(np.clip(round((hi_ms - t_ms[0]) / dt), 0, n - 1))
    return lo, hi


def comb_residual(t_ms: np.ndarray, v: np.ndarray, fit: Dict) -> np.ndarray:
    """Signed residual of one trace against its own fitted comb."""
    return np.asarray(v, dtype=float) - _comb(
        t_ms, fit["t0_ms"], fit["delta_ms"], fit["width_ms"],
        np.asarray(fit["heights"], dtype=float), fit["b0"], fit["b1"])


def validated_comb_fit(t_ms: np.ndarray, v: np.ndarray, law: Optional[Dict] = None,
                       *, allow_trim: bool = True,
                       gated: Optional[bool] = None,
                       fold_rule: Optional[str] = None) -> Dict:
    """One ruler trace through the fixed sequence of validity checks and re-fits."""
    if gated is None:
        gated = bool(C.RULER_TOP3_GATED)
    rec = {"reindex_action": "none", "reindex_j": 0, "excised_k": "",
           "n_refits": 0, "excluded_advised": False, "excluded_reason": "",
           "trimmed": False, "trim_start_ms": float("nan"),
           "trim_end_ms": float("nan"), "trim_reason": ""}

    fit = fit_comb(t_ms, v, law, fold_rule=fold_rule)              # 1
    rec["fold_k"] = int(fit["fold_k"])
    rec["fold_misfit"] = float(fit["fold_misfit"])
    rec["fold_chi2_nsigma"] = float("nan")
    if rec["fold_k"]:
        try:
            alt = fit_comb(t_ms, v, law, t0_seed=fit["fold_prox_t0_ms"])
        except RuntimeError:
            pass
        else:
            dof = max(fit["n_fitted"] - _N_PARAMS, 1)
            rec["fold_chi2_nsigma"] = float(
                (fit["chi2_red"] - alt["chi2_red"]) / np.sqrt(2.0 / dof))

    if allow_trim:
        from .trim import tail_trim
        lo, hi = comb_core_indices(t_ms, fit)
        tr = tail_trim(t_ms, comb_residual(t_ms, v, fit), lo, hi)
        rec["trim_reason"] = tr["trim_reason"]
        if tr["trimmed"]:
            try:
                fit = fit_comb(t_ms, v, law, t0_seed=fit["t0_ms"], mask=tr["mask"])
            except RuntimeError:
                rec["trim_reason"] = ""          # the untrimmed fit stands
            else:
                rec.update(trimmed=True, trim_start_ms=tr["trim_start_ms"],
                           trim_end_ms=tr["trim_end_ms"])

    first, first_verdict = fit, top_three_verdict(fit["heights"], fit["fit_rms"])
    verdict = first_verdict                                        # 3

    if not verdict["top3_ok"]:
        dof = max(fit["n_fitted"] - _N_PARAMS, 1)
        ceiling = fit["chi2_red"] + max(
            C.RULER_REINDEX_CHI2_TOL * fit["chi2_red"],
            REINDEX_CHI2_NSIGMA * float(np.sqrt(2.0 / dof)))
        best, phase_failures = None, 0
        for j in _PHASE_SHIFTS:                                    # 4
            if rec["n_refits"] >= C.RULER_REINDEX_MAX_TRIALS:
                break
            rec["n_refits"] += 1
            try:
                g = fit_comb(t_ms, v, law,
                             t0_seed=fit["t0_ms"] + j * fit["delta_ms"])
            except RuntimeError:
                phase_failures += 1
                continue
            gv = top_three_verdict(g["heights"], g["fit_rms"])
            if gv["top3_ok"] and g["chi2_red"] <= ceiling:
                if best is None or g["chi2_red"] < best[0]["chi2_red"]:
                    best = (g, gv, j)
        if best is not None:
            fit, verdict, rec["reindex_action"], rec["reindex_j"] = (
                best[0], best[1], "phase_shift", best[2])
        else:
            k = suspect_outer_slot(fit["heights"])                 # 5
            refit_failed = False
            if k is not None and rec["n_refits"] < C.RULER_REINDEX_MAX_TRIALS:
                rec["n_refits"] += 1
                center = fit["t0_ms"] + k * fit["delta_ms"]
                mask = np.abs(t_ms - center) > 0.5 * fit["delta_ms"]
                try:
                    g = fit_comb(t_ms, v, law, t0_seed=fit["t0_ms"],
                                 mask=mask, pin_zero=(k,))
                except RuntimeError:
                    refit_failed = True
                else:
                    gv = top_three_verdict(g["heights"], g["fit_rms"])
                    if gv["top3_ok"] and g["chi2_red"] <= ceiling:
                        fit, verdict = g, gv
                        rec["reindex_action"], rec["excised_k"] = "excision", k
            if not verdict["top3_ok"]:                             # 6
                if refit_failed or (k is None and phase_failures == len(_PHASE_SHIFTS)):
                    reason = "refit_failed"
                elif k is None:
                    reason = "no_excision_candidate"
                else:
                    reason = "top_three_unrecoverable"
                rec["excluded_advised"], rec["excluded_reason"] = True, reason

    rec["delta_advised_ms"] = fit["delta_ms"]
    if gated:
        rec["excluded"] = rec["excluded_advised"]
    else:
        # Advisory only: the sequence of trials ran and its answer is recorded, but the fit
        # used is the first fit and no trace is excluded. The verdict does not
        # reach a block, the campaign rate or the map.
        fit, verdict, rec["excluded"] = first, first_verdict, False
    rec["top3_gated"] = bool(gated)

    out = dict(fit)
    out.update(verdict)
    out.update(rec)
    return out


# ---------------------------------------------------------------------------
# stage 4: free-center diagnostic (feeds the sweep-nonlinearity map)
# ---------------------------------------------------------------------------

def _comb_free(t_ms, centers, w, heights, b0, b1):
    out = b0 + b1 * (t_ms - t_ms[0])
    for c, h in zip(centers, heights):
        x = 2.0 * (t_ms - c) / w
        out = out + h / (1.0 + x * x)
    return out


def fit_comb_free_centers(t_ms: np.ndarray, v: np.ndarray, base_fit: Dict,
                          law: Optional[Dict] = None) -> Dict:
    """Refit with the center of each tooth free (the width stays shared), seeded from the
    constrained fit.
    """
    t0, d, w = base_fit["t0_ms"], base_fit["delta_ms"], base_fit["width_ms"]
    heights = np.array(base_fit["heights"])
    hmax = heights.max() if heights.size else 0.0
    ns, seeds, h0 = [], [], []
    for i, n in enumerate(TEETH):
        c = t0 + n * d
        if t_ms[0] <= c <= t_ms[-1] and heights[i] > C.RULER_FREE_MIN_HEIGHT_FRAC * hmax:
            ns.append(n); seeds.append(c); h0.append(max(heights[i], 1e-4))
    if len(ns) < 2:
        return {"n": [], "centers_ms": [], "center_err_ms": [], "width_ms": w}

    lev, base = signal_level(v)
    if law is not None:
        sig = sigma_of_v(np.maximum(lev, 0.0), law)
        tau = max(law.get("tau_int", 1.0), 1.0)
    else:
        sig = np.full_like(v, max(np.std(np.diff(v)) / np.sqrt(2.0), 1e-6)); tau = 1.0

    nt = len(ns)
    p0 = np.concatenate([seeds, [w], h0, [base_fit["b0"], base_fit["b1"]]])
    lo = np.concatenate([np.array(seeds) - d / 2, [15.0], np.zeros(nt), [-np.inf, -np.inf]])
    hi = np.concatenate([np.array(seeds) + d / 2, [120.0], np.full(nt, np.inf), [np.inf, np.inf]])

    def resid(p):
        return (v - _comb_free(t_ms, p[:nt], p[nt], p[nt + 1:2 * nt + 1],
                               p[2 * nt + 1], p[2 * nt + 2])) / sig

    p0 = feasible_p0(p0, lo, hi)  # project seed into bounds
    sol = least_squares(resid, p0, bounds=(lo, hi), max_nfev=20000)
    if not sol.success:
        raise RuntimeError(f"free-center fit failed: {sol.message}")
    dof = max(len(v) - len(p0), 1)
    chi2_red = float(2.0 * sol.cost / dof)
    cov = cov_from_jac(sol.jac)
    infl = np.sqrt(max(chi2_red, 1.0)) * np.sqrt(tau)
    return {
        "n": ns,
        "centers_ms": sol.x[:nt].tolist(),
        "center_err_ms": [float(np.sqrt(max(cov[i, i], 0.0)) * infl) for i in range(nt)],
        "width_ms": float(sol.x[nt]),
        "chi2_red": chi2_red,
    }


# ---------------------------------------------------------------------------
# stage 6: block combination
# ---------------------------------------------------------------------------

def campaign_rate_relsyst(results_dir=None) -> float:
    """Fractional systematic on the campaign sweep rate, for consumers that apply one
    block-coherent rate error to every width in a block.
    """
    import csv as _csv
    d = C.RESULTS_DIR if results_dir is None else results_dir
    path = d / "ruler_campaign.csv"
    if not path.exists():
        return 0.0
    row = next(iter(_csv.DictReader(open(path))), None)
    if not row or "rate_est_spread" not in row:
        return 0.0
    rate = float(row["rate_laser"])
    spread = float(row["rate_est_spread"]) / rate if rate else 0.0
    return float(np.hypot(spread, float(row.get("position_mismatch_relerr") or 0.0)))


def combine_block(fits: List[Dict]) -> Dict:
    """Inverse-variance mean of per-trace delta with PDG-style scatter inflation: if the block
    chi2_red > 1, the combined error is scaled by sqrt(chi2_red) so genuine trace-to-trace
    inconsistency widens the error instead of being averaged away.
    """
    d = np.array([f["delta_ms"] for f in fits])
    e = np.array([f["delta_err_ms"] for f in fits])
    w = 1.0 / np.maximum(e, 1e-9) ** 2
    mean = float(np.sum(w * d) / np.sum(w))
    err = float(1.0 / np.sqrt(np.sum(w)))
    chi2_red = float(np.sum(w * (d - mean) ** 2) / max(len(d) - 1, 1))
    if chi2_red > 1.0:
        err *= np.sqrt(chi2_red)
    return {"delta_ms": mean, "delta_err_ms": err,
            "block_chi2_red": chi2_red, "n": len(fits)}
