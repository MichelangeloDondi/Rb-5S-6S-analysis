"""Empirical noise law sigma(V) of each condition, with the residual correlation that sets
the fit weights and the error inflation.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from . import config as C
from .qc import boxcar, robust_sigma_from_diff


# ---------------------------------------------------------------------------
# building blocks
# ---------------------------------------------------------------------------

def second_diff(v: np.ndarray) -> np.ndarray:
    """Second-difference noise samples, unit-variance-normalized for white noise."""
    return (v[2:] - 2.0 * v[1:-1] + v[:-2]) / np.sqrt(6.0)


def robust_sigma(x: np.ndarray) -> float:
    """MAD-based sd estimate (outlier-immune)."""
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def signal_level(v: np.ndarray) -> Tuple[np.ndarray, float]:
    """Smoothed signal above robust baseline, aligned with v (same length)."""
    sm = boxcar(v, C.QC_SMOOTH_W)
    base = np.median(np.sort(sm)[: max(1, int(C.QC_BASELINE_LOW_FRACTION * len(sm)))])
    return sm - base, float(base)


def noise_vs_level(v: np.ndarray, nbins: int = None):
    """(levels, sigmas, counts) of second-diff noise binned by signal level."""
    nbins = nbins or C.NOISE_NBINS
    lev_full, _ = signal_level(v)
    lev = lev_full[1:-1]
    e = second_diff(v)
    edges = np.quantile(lev, np.linspace(0.0, 1.0, nbins + 1))
    edges[-1] += 1e-12
    out = []
    for i in range(nbins):
        m = (lev >= edges[i]) & (lev < edges[i + 1])
        if m.sum() >= C.NOISE_MIN_BIN_SAMPLES:
            out.append((float(np.median(lev[m])), robust_sigma(e[m]), int(m.sum())))
    arr = np.array(out)
    return arr[:, 0], arr[:, 1], arr[:, 2].astype(int)


def fit_variance_law(levels: np.ndarray, sigmas: np.ndarray, counts: np.ndarray) -> Dict:
    """Weighted LS fit of sigma^2 = a^2 + b*V (+ c*V^2 if BIC prefers)."""
    y = sigmas ** 2
    w = counts / np.maximum(sigmas, 1e-12) ** 4

    def wls(X):
        Aw = X * w[:, None]
        beta, *_ = np.linalg.lstsq(Aw.T @ X, Aw.T @ y, rcond=None)
        resid = y - X @ beta
        chi2 = float(np.sum(w * resid ** 2) * 0.5)
        return beta, chi2

    X2 = np.column_stack([np.ones_like(levels), levels])
    X3 = np.column_stack([np.ones_like(levels), levels, levels ** 2])
    b2, chi2_2 = wls(X2)
    b3, chi2_3 = wls(X3)
    n = len(levels)
    bic2 = n * np.log(max(chi2_2, 1e-30) / n) + 2 * np.log(n)
    bic3 = n * np.log(max(chi2_3, 1e-30) / n) + 3 * np.log(n)
    if bic3 + C.NOISE_BIC_MARGIN < bic2:
        beta, chi2, used_c = b3, chi2_3, True
    else:
        beta, chi2, used_c = np.append(b2, 0.0), chi2_2, False
    a2 = max(float(beta[0]), 0.0)
    dof = max(n - (3 if used_c else 2), 1)
    return {"a": float(np.sqrt(a2)), "b": float(beta[1]), "c": float(beta[2]),
            "chi2_red": chi2 / dof, "used_c": used_c}


def wing_correlation(v: np.ndarray) -> Dict:
    """Correlation diagnostics on the longest strictly signal-free wing segment: rho1, truncated
    integrated correlation time tau_int, and the whiteness ratio sigma_2nddiff/sigma_direct (1
    for white noise).
    """
    lev, _ = signal_level(v)
    sigma_w = robust_sigma_from_diff(v[lev < 0.1 * lev.max()]) if (lev < 0.1 * lev.max()).sum() > 50 \
        else robust_sigma_from_diff(v)
    strict = lev < C.QC_STEP_WING_NSIGMA * sigma_w
    idx = np.where(strict)[0]
    if len(idx) == 0:
        return {"rho1": np.nan, "tau_int": np.nan, "white_ratio": np.nan, "n_wing": 0}
    breaks = np.where(np.diff(idx) > 5)[0]
    seg = max(np.split(idx, breaks + 1), key=len)
    if len(seg) < 100:
        return {"rho1": np.nan, "tau_int": np.nan, "white_ratio": np.nan, "n_wing": int(len(seg))}
    r = v[seg].astype(float)
    r = r - np.polyval(np.polyfit(np.arange(len(r)), r, 1), np.arange(len(r)))
    r = r - r.mean()
    denom = float(np.dot(r, r))
    tau, rho1 = 1.0, np.nan
    for k in range(1, min(C.NOISE_MAX_LAG, len(r) // 4)):
        rho = float(np.dot(r[:-k], r[k:]) / denom)
        if k == 1:
            rho1 = rho
        if rho < C.NOISE_ACF_TRUNC:
            break
        tau += 2.0 * rho
    white_ratio = robust_sigma(second_diff(r)) / max(np.std(r), 1e-12)
    return {"rho1": rho1, "tau_int": float(tau), "white_ratio": float(white_ratio),
            "n_wing": int(len(seg))}


# ---------------------------------------------------------------------------
# condition-level model
# ---------------------------------------------------------------------------

def integrated_time_sokal(x: np.ndarray, c: float = 5.0, kmax: int = 200) -> Dict:
    """The integrated autocorrelation time of a residual series, tau = 1 + 2 sum_k rho_k, summed
    to the self-consistent window W = the first lag at which W >= c tau(W) (Sokal's rule).
    """
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    n = x.size
    if n < 3 * kmax:
        kmax = max(2, n // 3)
    v = float(np.dot(x, x)) / n
    if not v > 0.0:
        return {"tau": float("nan"), "window": 0, "rho1": float("nan"), "rho_mean": float("nan")}
    tau, W, rhos = 1.0, 0, []
    for k in range(1, kmax + 1):
        rho = float(np.dot(x[:-k], x[k:])) / ((n - k) * v)
        rhos.append(rho)
        tau += 2.0 * rho
        W = k
        if k >= c * tau:
            break
    return {"tau": float(tau), "window": int(W), "rho1": float(rhos[0]), "rho_mean": float(np.mean(rhos))}


_RESID_TAU = None


def residual_tau_table(csv_path=None) -> Dict:
    """Integrated correlation time of the wing residuals of each condition.

    Reads the `tau_resid` rows of `results/residual_resampling.csv`, keyed
    `<peak>_<T>C_<P>mW`, once per process.
    """
    global _RESID_TAU
    if _RESID_TAU is None or csv_path is not None:
        out = {}
        try:
            import csv as _csv
            from pathlib import Path as _P
            p = _P(csv_path) if csv_path else (C.RESULTS_DIR / "residual_resampling.csv")
            with p.open(newline="", encoding="utf-8") as fh:
                for r in _csv.DictReader(fh):
                    if r.get("quantity") == "tau_resid":
                        try:
                            out[r["key"]] = float(r["value"])
                        except (TypeError, ValueError):
                            pass
        except OSError:
            pass
        if csv_path is not None:
            return out
        _RESID_TAU = out
    return _RESID_TAU


def effective_tau(law: Dict, resid_tau: Dict = None, key: str = None) -> float:
    """Correlation time used for whitening.

    It is the correlation time of the fit residuals of the condition when `resid_tau` has it.
    Otherwise it is `tau_int` of the noise model, measured on the wing segments of the traces,
    and a message is printed once per process.
    """
    if resid_tau and key in resid_tau and np.isfinite(resid_tau[key]):
        return max(float(resid_tau[key]), 1.0)
    if not getattr(effective_tau, "_said", False):
        print("noise.effective_tau: no correlation time of the fit residuals for this condition. "
              "The correlation time of the wing segments is used")
        effective_tau._said = True
    return max(float(law.get("tau_int", 1.0)), 1.0) if np.isfinite(float(law.get("tau_int", 1.0))) else 1.0


def condition_key(peak, T_C, P_mW) -> str:
    """Residual-time key of a condition, `<peak>_<T>C_<P>mW` as the resampler writes it.

    Returns None when the condition's numbers are absent (a session outside the 2025 dataset).
    """
    try:
        T = float(T_C)
    except (TypeError, ValueError):
        return None
    try:
        P = float(P_mW)
        if not np.isfinite(P):
            raise ValueError
    except (TypeError, ValueError):
        if P_mW in (None, "", "nan"):
            P = 225.0                                   # the temperature arm of the 2025 dataset
        else:
            return None
    return f"{peak}_{T:.0f}C_{P:.0f}mW"


def condition_noise_model(traces: List[np.ndarray], key: str = None) -> Dict:
    """Pooled noise model for one condition (its 4-5 back-to-back repeats)."""
    levs, es, sig_direct = [], [], []
    cors = []
    for v in traces:
        lev, _ = signal_level(v)
        levs.append(lev[1:-1])
        es.append(second_diff(v))
        wing = lev < 0.1 * lev.max()
        if wing.sum() > 50:
            sig_direct.append(robust_sigma_from_diff(v[wing]))
        cors.append(wing_correlation(v))
    lev = np.concatenate(levs)
    e = np.concatenate(es)

    nb = C.NOISE_NBINS
    edges = np.quantile(lev, np.linspace(0, 1, nb + 1)); edges[-1] += 1e-12
    L, S, N = [], [], []
    for i in range(nb):
        m = (lev >= edges[i]) & (lev < edges[i + 1])
        if m.sum() >= C.NOISE_MIN_BIN_SAMPLES:
            L.append(float(np.median(lev[m]))); S.append(robust_sigma(e[m])); N.append(int(m.sum()))
    law = fit_variance_law(np.array(L), np.array(S), np.array(N))

    # whiteness rescale: second-diff floor -> direct wing sigma
    ratio = np.nanmean([c["white_ratio"] for c in cors])
    scale = 1.0 / ratio if np.isfinite(ratio) and ratio > 0.2 else 1.0
    law["a"] *= scale
    law["b"] *= scale ** 2
    law["c"] *= scale ** 2
    law["white_ratio"] = float(ratio)
    law["tau_int"] = float(np.nanmean([c["tau_int"] for c in cors]))
    law["rho1"] = float(np.nanmean([c["rho1"] for c in cors]))
    law["sigma_wing_direct"] = float(np.mean(sig_direct)) if sig_direct else np.nan
    law["n_traces"] = len(traces)
    law["lev_max"] = float(np.quantile(lev, 0.999))
    law["tau_eff"] = effective_tau(law, residual_tau_table(), key)
    return law


def sigma_of_v(level: np.ndarray, law: Dict) -> np.ndarray:
    """Evaluate the noise law: per-sample sigma at signal level `level` (volts above baseline)."""
    var = law["a"] ** 2 + law["b"] * np.maximum(level, 0.0) + law["c"] * np.maximum(level, 0.0) ** 2
    return np.sqrt(np.maximum(var, law["a"] ** 2))


def load_noise_model(csv_path, *, role: str = None, peak: str = None,
                     temperature_C: float = None, power_mW: float = None,
                     pool: str = None) -> Dict:
    """Noise law read from the committed table `results/noise_model.csv`."""
    import csv as _csv
    from pathlib import Path as _Path
    rows = list(_csv.DictReader(_Path(csv_path).open(encoding="utf-8")))
    if pool is None:
        sel = [r for r in rows
               if (role is None or r["role"] == role)
               and (peak is None or r["peak"] == str(peak))
               and (temperature_C is None
                    or float(r["temperature_C"]) == float(temperature_C))
               and (power_mW is None
                    or float(r["power_mW"]) == float(power_mW))]
        if len(sel) != 1:
            raise ValueError(
                f"load_noise_model: selection matched {len(sel)} rows, "
                "need exactly 1. Name the condition fully, or pool.")
        r = sel[0]
        try:
            _key = f"{r['peak']}_{float(r['temperature_C']):.0f}C_{float(r['power_mW']):.0f}mW"
        except (KeyError, TypeError, ValueError):
            _key = None                      # a pooled row carries no condition
        return {"a": float(r["a_V"]), "b": float(r["b_V"]),
                "c": float(r["c"]), "tau_int": float(r["tau_int"]),
                "tau_eff": effective_tau({"tau_int": float(r["tau_int"])}, residual_tau_table(), _key),
                "rho1": float(r["rho1"]),
                "sigma_wing_direct": float(r["sigma_wing_direct_V"]),
                "n_traces": int(r["n_traces"]),
                "white_ratio": float(r["white_ratio"]),
                "lev_max": float("nan")}
    if pool != "median":
        raise ValueError(f"unknown pool {pool!r}, only 'median'")
    sel = [r for r in rows if role is None or r["role"] == role]
    if not sel:
        raise ValueError(f"load_noise_model: no rows for role {role!r}")
    med = lambda k: float(np.median([float(r[k]) for r in sel]))  # noqa: E731
    return {"a": med("a_V"), "b": med("b_V"), "c": med("c"),
            "tau_int": med("tau_int"), "rho1": med("rho1"),
            "sigma_wing_direct": med("sigma_wing_direct_V"),
            "n_traces": len(sel), "white_ratio": med("white_ratio"),
            "lev_max": float("nan")}
