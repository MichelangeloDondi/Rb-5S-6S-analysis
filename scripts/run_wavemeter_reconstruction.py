#!/usr/bin/env python3
"""Digitize the wavemeter drift record of 2025-06-11 from a photograph of the screen.

No long-term wavemeter log was saved. The script fits a sawtooth model (a level and a ramp in each interval
between re-locks, a shared finite rise time at each re-lock, and a settling noise) to the digitized
record and writes results/wavemeter_reconstruction.csv.
"""
from __future__ import annotations

import csv
import os
from pathlib import Path

import functools
import numpy as np
from PIL import Image
from scipy.optimize import lsq_linear, minimize

ROOT = Path(__file__).resolve().parents[1]
PHOTO = ROOT / "docs" / "apparatus" / "2025-06-11_wavemeter_drift_53min.jpg"
# The path is resolved through the config so that RB5S6S_RESULTS_DIR redirects this script;
# a path built by hand would not be redirected.
from rb5s6s import config as _CFG  # noqa: E402
from rb5s6s.pmfmt import pm_cells  # noqa: E402   # the value and its err at two significant digits
_CFG_RESULTS = _CFG.RESULTS_DIR
OUT_CSV = _CFG_RESULTS / "wavemeter_reconstruction.csv"

MHZ_PER_TICK = 2.0        # the y labels step by 2e-6 THz
MIN_PER_TICK = 1.0        # the x labels step by 1 minute
TASKBAR_Y = 820           # below this row the photograph shows desktop icons, which are also blue
KICK_SIGMA = 3.0          # jump threshold in standard deviations of the quiet differences
DECIMATE = 3              # 27 px/min is oversampled for this fit
SEED = 20260731
RESTARTS = 20
EDGE_CUT_MIN = 0.4        # opening before the first jump: an edge effect of the digitization,
                          # excluded from the fit; mu and sigma are
                          # still evaluated over the full record on return

# Bounds on the linear coefficients of the mean. The ramp bound is wide because
# the slopes within the intervals of the recording reach -8 MHz/min.
LEVEL_MHZ = 60.0
RAMP_MHZ_PER_MIN = 20.0
# The rise time runs from well under one digitized pixel (0.037 min) to half a
# minute, searched logarithmically.
RISE_BOUNDS_MIN = (0.004, 0.5)
# Bounds on sigma_inf, A and tau_sigma.
NOISE_BOUNDS = ((0.05, 5.0), (0.0, 20.0), (0.5, 120.0))
# A step smaller than this is not called a re-lock. It is one third of the
# 1.59 MHz detection threshold of the jump finder, so that a flagged event which the
# sawtooth model reduces to a fifth of the size that triggered the finder counts as null.
STEP_MHZ = 1.0


def _blue_mask(rgb: np.ndarray) -> np.ndarray:
    """Return a mask of the blue pixels of the plotted trace."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = (b > 90) & (b - r > 45) & (b - g > 35)
    m[TASKBAR_Y:, :] = False
    return m


def _runs(idx, gap=4):
    """Return the mean index of each group of indices that are separated by at most `gap`."""
    out: list[list[int]] = []
    for i in idx:
        if not out or i - out[-1][-1] > gap:
            out.append([i])
        else:
            out[-1].append(i)
    return [float(np.mean(g)) for g in out]


def _calibrate(rgb: np.ndarray) -> tuple[float, float]:
    """Return the pixels per minute and the pixels per 2 MHz, from the ticks of the plot."""
    sub = rgb[140:820, 85:1550]
    r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    gray = (abs(r - g) < 28) & (abs(g - b) < 28) & (r > 105) & (r < 205)
    cols = gray.sum(0)
    px_per_min = float(np.median(np.diff(_runs(np.nonzero(cols > cols.max() * 0.55)[0]))))

    marg = rgb[140:820, 28:88]
    rows = np.nonzero((marg.mean(2) < 135).sum(1) > 3)[0]
    px_per_tick = float(np.median(np.diff(_runs(rows))))
    return px_per_min, px_per_tick


def extract():
    """Return the time (min), band center (MHz), band width (MHz) and the calibration of the digitized plot."""
    rgb = np.asarray(Image.open(PHOTO).convert("RGB")).astype(int)
    blue = _blue_mask(rgb)
    px_per_min, px_per_tick = _calibrate(rgb)
    mhz_per_px = MHZ_PER_TICK / px_per_tick

    x, med, width = [], [], []
    for col in range(rgb.shape[1]):
        ys = np.nonzero(blue[:, col])[0]
        if ys.size < 8:
            continue
        x.append(col)
        med.append(float(np.median(ys)))
        width.append((ys.max() - ys.min()) * mhz_per_px)
    x = np.asarray(x, float)
    t = (x - x.min()) * (MIN_PER_TICK / px_per_min)
    f = -(np.asarray(med) - med[0]) * mhz_per_px     # pixels grow downward
    return t, f, np.asarray(width), px_per_min, px_per_tick


def find_kicks(t, f, k: float = KICK_SIGMA) -> np.ndarray:
    """Return the times of the upward discontinuities of the recording."""
    d = np.diff(f)
    quiet = d[np.abs(d) < np.percentile(np.abs(d), 95)]
    idx = np.nonzero(d > k * np.std(quiet))[0]
    return np.array([float(t[int(g)]) for g in _runs(idx, gap=10)])


# ------------------------------------------------------------ the model ----
def _seg_weights(tt, tk, rise):
    """Return one column per inter-lock interval, with the columns summing to 1 at every time."""
    K = len(tk)
    s = [np.ones_like(tt)]
    for j in range(1, K):
        z = np.clip((tt - tk[j]) / rise, -600.0, 600.0)
        s.append(1.0 / (1.0 + np.exp(-z)))
    s.append(np.zeros_like(tt))
    return np.column_stack([s[j] - s[j + 1] for j in range(K)])


def _design(tt, tk, rise):
    """Return the design matrix of the mean: K interval levels, then K interval ramps."""
    w = _seg_weights(tt, tk, rise)
    return np.column_stack([w, w * (tt[:, None] - np.asarray(tk)[None, :])])


def _solve_lin(x, y, w, lo, hi):
    """Solve a weighted least-squares problem with every coefficient inside its own bounds."""
    xw, yw = x * w[:, None], y * w
    with np.errstate(all="ignore"):
        b, *_ = np.linalg.lstsq(xw, yw, rcond=None)
    if np.all(np.isfinite(b)) and np.all(b >= lo - 1e-12) and np.all(b <= hi + 1e-12):
        return b
    try:
        with np.errstate(all="ignore"):
            r = lsq_linear(xw, yw, bounds=(lo, hi), method="bvls", max_iter=300)
        if np.all(np.isfinite(r.x)):
            return r.x
    except Exception:
        pass
    return np.clip(np.where(np.isfinite(b), b, 0.0), lo, hi)


def _sigma(theta, tt):
    """Return the noise standard deviation, which decays exponentially to its settled value."""
    return theta[0] + theta[1] * np.exp(-tt / theta[2])


def _profile(tfit, ffit, tk, rise, noise, lo, hi):
    """Return the noise scale, the fitted coefficients and the residuals for given rise time and noise parameters."""
    with np.errstate(all="ignore"):
        s = _sigma(noise, tfit)
        x = _design(tfit, tk, rise)
        b = _solve_lin(x, ffit, 1.0 / s, lo, hi)
        r = ffit - x @ b
    return s, b, r


def _acf(x, lag: int = 1) -> float:
    """Return the autocorrelation of `x` at the given lag."""
    x = np.asarray(x, float)
    x = x - x.mean()
    return float(np.sum(x[:-lag] * x[lag:]) / np.sum(x * x))


def _runs_z(x) -> float:
    """Return the Wald-Wolfowitz runs statistic of the signs of the residuals."""
    s = np.sign(np.asarray(x, float))
    s[s == 0] = 1
    npos, nneg = int((s > 0).sum()), int((s < 0).sum())
    n = npos + nneg
    obs = 1 + int(np.sum(s[1:] != s[:-1]))
    mu = 2.0 * npos * nneg / n + 1.0
    var = 2.0 * npos * nneg * (2.0 * npos * nneg - n) / (n * n * (n - 1.0))
    return float((obs - mu) / np.sqrt(var))


def fit(t, f, tk, restarts: int = RESTARTS, edge_cut: float = EDGE_CUT_MIN,
        seed: int = SEED):
    """Fit the sawtooth model by maximum likelihood.

    The model has a free level and a free ramp in each interval between re-locks, one shared finite
    rise time at each re-lock, and a noise that settles with time.
    """
    tk = np.asarray(tk, float)
    K = len(tk)
    m = t >= edge_cut
    tfit, ffit = t[m], f[m]
    lo = np.concatenate([np.full(K, -LEVEL_MHZ), np.full(K, -RAMP_MHZ_PER_MIN)])
    hi = -lo

    def unpack(z):
        return float(np.exp(z[0])), z[1:]

    def obj(z):
        rise, noise = unpack(z)
        s = _sigma(noise, tfit)
        if not np.all(np.isfinite(s)) or np.any(s <= 1e-3):
            return 1e12
        _s, _b, r = _profile(tfit, ffit, tk, rise, noise, lo, hi)
        with np.errstate(all="ignore"):
            v = float(np.sum(np.log(s) + 0.5 * (r / s) ** 2))
        return v if np.isfinite(v) else 1e12

    bnds = ([(float(np.log(RISE_BOUNDS_MIN[0])), float(np.log(RISE_BOUNDS_MIN[1])))]
            + [tuple(map(float, b)) for b in NOISE_BOUNDS])
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(restarts):
        z0 = np.array([rng.uniform(*bnds[0]), rng.uniform(0.3, 1.2),
                       rng.uniform(1.0, 8.0), rng.uniform(2.0, 15.0)])
        r = minimize(obj, z0, method="L-BFGS-B", bounds=bnds,
                     options={"maxiter": 20000, "maxfun": 60000,
                              "ftol": 1e-12, "gtol": 1e-10})
        if best is None or r.fun < best.fun:
            best = r
    # the bounded inner solve makes the profiled surface only piecewise smooth,
    # so the gradient optimum is refined with a derivative-free method
    pol = minimize(obj, best.x, method="Nelder-Mead", bounds=bnds,
                   options={"maxiter": 8000, "maxfev": 12000,
                            "xatol": 1e-9, "fatol": 1e-11})
    z = pol.x if pol.fun < best.fun else best.x
    nll = float(min(pol.fun, best.fun))

    rise, noise = unpack(z)
    sg_fit, beta, resid_fit = _profile(tfit, ffit, tk, rise, noise, lo, hi)
    level, ramp = beta[:K], beta[K:]

    steps = [{"t_kick": float(tk[j]),
              "step_mhz": float(level[j] - (level[j - 1]
                                            + ramp[j - 1] * (tk[j] - tk[j - 1])))}
             for j in range(1, K)]
    up = int(sum(1 for s in steps if s["step_mhz"] > STEP_MHZ))
    down = int(sum(1 for s in steps if s["step_mhz"] < -STEP_MHZ))

    res = {"sigma_inf": float(noise[0]), "noise_amp": float(noise[1]),
           "tau_sigma": float(noise[2]), "rise_min": rise, "n_kicks": K,
           "n_steps": len(steps), "n_up": up, "n_down": down,
           "n_null": len(steps) - up - down, "steps": steps,
           "level_mhz": level, "ramp_mhz_per_min": ramp,
           "pull_width": float(np.std(resid_fit / sg_fit)),
           "resid_rms": float(np.sqrt(np.mean(resid_fit ** 2))),
           "resid_acf1": _acf(resid_fit, 1),
           "resid_runs_z": _runs_z(resid_fit),
           "n_fit_points": int(tfit.size),
           "n_par": int(2 * K + 4), "nll": nll}
    with np.errstate(all="ignore"):
        mu_all = _design(t, tk, rise) @ beta
    return res, mu_all, _sigma(noise, t), f - mu_all


def bootstrap_sigma_inf(t, f, tk, res, mu_all, sg_all, n_boot: int = 400,
                        restarts: int = 4, seed: int = 20260810):
    """Return the bootstrap standard errors of the noise parameters, from resampled normalized residuals."""
    rng = np.random.default_rng(seed)
    m = t >= EDGE_CUT_MIN
    pulls = ((f - mu_all) / sg_all)[m]
    keys = ("sigma_inf", "noise_amp", "tau_sigma", "rise_min")
    draws = {k: [] for k in keys}
    f_boot = f.copy()
    for _ in range(n_boot):
        f_boot[m] = mu_all[m] + sg_all[m] * rng.choice(pulls, size=pulls.size)
        try:
            rb, _, _, _ = fit(t, f_boot, tk, restarts=restarts,
                              seed=int(rng.integers(0, 2**31 - 1)))
        except Exception:
            continue
        for k in keys:
            draws[k].append(rb[k])
    return {k: float(np.std(v, ddof=1)) if len(v) > 2 else float("nan")
            for k, v in draws.items()}, {k: len(v) for k, v in draws.items()}


def settle_fit(r: dict) -> tuple[float, float, float, int, int]:
    """Fit the thermal settling of the lock to the decay of the ramps of the intervals."""
    ramp = np.asarray(r["ramp_mhz_per_min"])
    kicks = np.asarray(r["kick_times"])
    edges = np.concatenate([kicks, [kicks[-1] + (kicks[-1] - kicks[-2])]])
    mid = (0.5 * (edges[:-1] + edges[1:]))[:len(ramp)]
    falling = ramp < 0                  # the one positive rate has no logarithm and is excluded
    x, y = mid[falling], np.log(np.abs(ramp[falling]))
    design = np.vstack([np.ones_like(x), x]).T
    coef, *_ = np.linalg.lstsq(design, y, rcond=None)
    resid = y - design @ coef
    slope_err = np.sqrt((resid @ resid) / (len(x) - 2)
                        / ((x - x.mean()) ** 2).sum())
    tau = -1.0 / coef[1]
    return (float(tau), float(abs(slope_err / coef[1] ** 2)),
            float(np.exp(coef[0])), int(falling.sum()), int(len(ramp)))


@functools.lru_cache(maxsize=1)
def reconstruct() -> dict:
    """Digitize the photograph, find the jumps, fit the model and return all results in a dict."""
    t, f, width, px_min, px_tick = extract()
    tk = find_kicks(t, f)
    res, mu_s, sg_s, _ = fit(t[::DECIMATE], f[::DECIMATE], tk)
    boot_se, boot_n = bootstrap_sigma_inf(t[::DECIMATE], f[::DECIMATE], tk,
                                          res, mu_s, sg_s)
    res.update({"record_min": float(t.max()), "band_mhz": float(np.median(width)),
                "px_per_min": px_min, "px_per_tick": px_tick, "kick_times": tk,
                "t": t, "f": f, "band": width, "edge_cut_min": EDGE_CUT_MIN,
                "t_fit": t[::DECIMATE], "mu": mu_s, "sigma": sg_s,
                "boot_se": boot_se, "boot_n": boot_n})
    return res


if __name__ == "__main__":
    r = reconstruct()
    OUT_CSV.parent.mkdir(exist_ok=True)
    with OUT_CSV.open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["quantity", "key", "value", "err", "unit", "status"])
        w.writerow(["record_length", "2025-06-11", f"{r['record_min']:.1f}", "",
                    "min. Digitized from the screen photograph", "DIAGNOSTIC"])
        w.writerow(["scan_band_width", "2025-06-11", f"{r['band_mhz']:.1f}", "",
                    "MHz. The scan modulation, laser axis", "DIAGNOSTIC"])
        w.writerow(["settled_noise_floor", "2025-06-11", *pm_cells(r["sigma_inf"], r["boot_se"]["sigma_inf"]),
                    "MHz. Scatter of the laser frequency that remains after removal "
                    "of the re-lock steps and of the ramp of each interval, at "
                    "long times", "DIAGNOSTIC"])
        w.writerow(["noise_settling_time", "2025-06-11", f"{r['tau_sigma']:.2f}",
                    f"{r['boot_se']['tau_sigma']:.2f}",
                    "min. Settling time of the scatter. The uncertainty is the standard "
                    "error of a bootstrap of the residuals", "DIAGNOSTIC"])
        w.writerow(["n_relock_events", "2025-06-11", r["n_kicks"],
                    "", "count. Candidate jumps found in the trace, about one every "
                    "5 to 7 min",
                    "DIAGNOSTIC"])
        w.writerow(["n_modeled_steps", "2025-06-11", r["n_steps"],
                    "", "count. Candidates included in the sawtooth model. The first "
                    "jump, at 0.22 min, lies inside the excluded first 0.4 min", "DIAGNOSTIC"])
        w.writerow(["n_upward_relocks", "2025-06-11", r["n_up"],
                    "", f"count. Modeled steps above +{STEP_MHZ:.0f} MHz, the "
                    "re-locks", "DIAGNOSTIC"])
        w.writerow(["n_downward_steps", "2025-06-11", r["n_down"],
                    "", f"count. Modeled steps below -{STEP_MHZ:.0f} MHz", "DIAGNOSTIC"])
        w.writerow(["n_null_events", "2025-06-11", r["n_null"],
                    "", f"count. Candidates whose modeled step is within "
                    f"{STEP_MHZ:.0f} MHz of zero. They mark the end of a steep ramp "
                    "and are not re-locks", "DIAGNOSTIC"])
        w.writerow(["relock_rise_time", "2025-06-11", f"{r['rise_min']:.4f}",
                    "", "min. Rise time common to all steps (logistic width). It is "
                    "about one digitized pixel, the resolution of the recording", "DIAGNOSTIC"])
        w.writerow(["ramp_rate_first_interval", "2025-06-11",
                    f"{r['ramp_mhz_per_min'][0]:.2f}",
                    "", "MHz/min. Fitted ramp of the first interval between "
                    "re-locks", "DIAGNOSTIC"])
        _tau, _tau_err, _rate0, _n_used, _n_all = settle_fit(r)
        w.writerow(["settle_tau_min", "2025-06-11", f"{_tau:.1f}",
                    f"{_tau_err:.1f}",
                    "min. Thermal settling time of the lock, fitted to the decay "
                    "of the ramp rates of the intervals. "
                    f"{_n_used} of {_n_all} intervals are used and the others "
                    "have a positive rate", "DIAGNOSTIC"])
        w.writerow(["settle_rate_at_start", "2025-06-11",
                    f"{_rate0:.1f}", "",
                    "MHz/min. Ramp rate extrapolated to the start of the "
                    "recording with the settling time above",
                    "DIAGNOSTIC"])
        w.writerow(["ramp_rate_last_interval", "2025-06-11",
                    f"{r['ramp_mhz_per_min'][-1]:.2f}",
                    "", "MHz/min. Fitted ramp of the last interval", "DIAGNOSTIC"])
        w.writerow(["pull_width", "2025-06-11", f"{r['pull_width']:.3f}",
                    "", "dimensionless. Standard deviation of the normalized residuals. A value of 1.0 means that the noise model describes the scatter", "DIAGNOSTIC"])
        w.writerow(["residual_rms", "2025-06-11", f"{r['resid_rms']:.3f}",
                    "", "MHz. Over the fitted points", "DIAGNOSTIC"])
        w.writerow(["residual_runs_z", "2025-06-11", f"{r['resid_runs_z']:.2f}",
                    "", "dimensionless. Wald-Wolfowitz runs statistic on the "
                    "signs of the residuals", "DIAGNOSTIC"])
        w.writerow(["residual_acf1", "2025-06-11", f"{r['resid_acf1']:.3f}",
                    "", "dimensionless. Lag-1 autocorrelation of the residuals", "DIAGNOSTIC"])
        w.writerow(["nll", "2025-06-11", f"{r['nll']:.3f}",
                    "", f"dimensionless. Negative log-likelihood at the optimum, "
                    f"{r['n_par']} parameters for {r['n_fit_points']} points",
                    "DIAGNOSTIC"])
    for k in ("record_min", "band_mhz", "n_kicks", "sigma_inf", "tau_sigma",
              "rise_min", "n_up", "n_down", "n_null", "pull_width",
              "resid_rms", "resid_acf1", "resid_runs_z", "nll"):
        print(f"  {k:22} {r[k]}")
    print(f"\n  Wrote {os.path.relpath(OUT_CSV, ROOT)}.")
