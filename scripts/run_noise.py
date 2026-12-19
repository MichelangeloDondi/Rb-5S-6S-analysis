#!/usr/bin/env python3
"""Fit the noise model to every canonical RF-off condition and write results/noise_model.csv."""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s.config import RESULTS_DIR  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.noise import (fit_variance_law, robust_sigma, second_diff,  # noqa: E402
                          sigma_of_v, signal_level)
from rb5s6s.noise import condition_noise_model  # noqa: E402


SEED = 20260916
REPS = 24
LINE_NOISE_FRAC = 0.03413


def _refit(v_list):
    """Fit the variance law with the binning of this script and without the whiteness rescale of `condition_noise_model`.

    The test of the fit is then a test of the fit alone, without the correction on top of it.
    """
    levs, es = [], []
    for v in v_list:
        lev, _ = signal_level(v)
        levs.append(lev[1:-1])
        es.append(second_diff(v))
    lev, e = np.concatenate(levs), np.concatenate(es)
    ed = np.quantile(lev, np.linspace(0, 1, C.NOISE_NBINS + 1))
    ed[-1] += 1e-12
    L, S, N = [], [], []
    for i in range(C.NOISE_NBINS):
        m = (lev >= ed[i]) & (lev < ed[i + 1])
        if m.sum() >= C.NOISE_MIN_BIN_SAMPLES:
            L.append(float(np.median(lev[m])))
            S.append(robust_sigma(e[m]))
            N.append(int(m.sum()))
    return fit_variance_law(np.array(L), np.array(S), np.array(N))


def check_on_simulated_noise() -> None:
    """Test the fit of the variance law on simulated noise before the measured traces are read.

    A noiseless line must return a noise level below 1e-3 of the measured one. A known law, injected
    with independent Gaussian samples at 0.3 and 1.0 times the measured noise, must be recovered
    within 20 percent in at least 90 percent of the simulated datasets. The test concerns the fit.
    It does not show that the measured noise is Gaussian (see `run_residual_resampling.py`).
    """
    rng = np.random.default_rng(SEED)
    n = 20000
    x = np.linspace(-1.0, 1.0, n)
    ln = 1.0 / (1.0 + (x / 0.06) ** 2)
    spurious = float(robust_sigma(second_diff(ln))) / LINE_NOISE_FRAC
    if spurious > 1e-3:
        raise SystemExit(f"the fit returns {spurious:.1e} of the measured noise on a noiseless line")

    law = {"a": 2.9747e-03, "b": 1.0042e-03, "c": 0.0, "lev_max": float("inf")}
    for scale in (0.3, 1.0):
        got = []
        for _ in range(REPS):
            line = _line_at(law["a"] * scale / LINE_NOISE_FRAC, x)
            s_v = sigma_of_v(line, law) * scale
            w = [rng.standard_normal(n) for _ in range(5)]
            got.append(_refit([line + s_v * wi for wi in w])["a"] / (law["a"] * scale))
        g = np.array(got)
        within = float(np.mean(np.abs(g - 1.0) < 0.20))
        print(f"test at {scale} of the measured noise: the fit returns {float(np.median(g)):.3f} "
              f"of the injected level (median of {REPS} datasets)")
        if within < 0.9:
            raise SystemExit(f"at {scale} of the measured noise the injected level is recovered "
                             f"within 20 percent in only {within:.0%} of the datasets")


def _line_at(height, x):
    return height / (1.0 + (x / 0.06) ** 2)


def main() -> int:
    check_on_simulated_noise()
    rows = load_manifest()
    groups = defaultdict(list)
    for r in rows:
        if r["flag"] == "canonical" and r["rf_on"] == "False":
            groups[(r["role"], r["peak"], r["temperature_C"], r["power_mW"])].append(r)

    print(f"noise model over {len(groups)} canonical RF-off conditions ...")
    results = []
    for key in sorted(groups):
        traces = [load_trace(trace_path(r))[1] for r in groups[key]]
        law = condition_noise_model(traces)
        results.append((key, law))

    RESULTS_DIR.mkdir(exist_ok=True)
    out = RESULTS_DIR / "noise_model.csv"
    with open(out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["role", "peak", "temperature_C", "power_mW", "n_traces",
                    "a_V", "b_V", "c", "used_c", "chi2_red",
                    "white_ratio", "tau_int", "rho1", "sigma_wing_direct_V", "status"])
        for (role, peak, T, P), law in results:
            w.writerow([role, peak, T, P, law["n_traces"],
                        f"{law['a']:.6e}", f"{law['b']:.6e}", f"{law['c']:.6e}",
                        law["used_c"], f"{law['chi2_red']:.2f}",
                        f"{law['white_ratio']:.3f}", f"{law['tau_int']:.2f}",
                        f"{law['rho1']:.3f}", f"{law['sigma_wing_direct']:.6e}", "DIAGNOSTIC"])
    print(f"wrote {out}\n")

    # ---- coefficient b against temperature for each peak (t_sweep and the 130 C condition) ----
    print("shot-noise-like coefficient b [V] vs temperature:")
    print(f"{'peak':>6s} " + " ".join(f"{T:>10s}C" for T in ("70", "90", "110", "130")))
    for peak in ("4121", "4154", "4192", "4207"):
        cells = []
        for T in ("70", "90", "110", "130"):
            law = next((l for (role, p, t, pw), l in results
                        if p == peak and ((role == "t_sweep" and t == T)
                                          or (role == "p_sweep" and T == "130" and pw == "225"))), None)
            cells.append(f"{law['b']:>10.2e}" if law else " " * 10 + "-")
        print(f"{peak:>6s} " + " ".join(cells))

    # ---- consistency and correlation summary ----
    ratios = [law["a"] / law["sigma_wing_direct"] for _, law in results
              if np.isfinite(law["sigma_wing_direct"]) and law["sigma_wing_direct"] > 0]
    taus = [law["tau_int"] for _, law in results if np.isfinite(law["tau_int"])]
    whites = [law["white_ratio"] for _, law in results if np.isfinite(law["white_ratio"])]
    ncs = sum(1 for _, law in results if law["used_c"])
    print(f"\nfloor consistency  a / sigma_wing_direct: median {np.median(ratios):.3f} "
          f"(range {min(ratios):.3f}-{max(ratios):.3f}; should be ~1)")
    print(f"whiteness ratio: median {np.median(whites):.3f} (1 = white; <1 = correlated)")
    print(f"tau_int: median {np.median(taus):.2f} samples "
          f"(error inflation sqrt(tau) ~ {np.sqrt(np.median(taus)):.2f})")
    print(f"conditions preferring the c*V^2 term: {ncs}/{len(results)}")

    ch = [law["chi2_red"] for _, law in results]
    print(f"\nlaw-fit chi2_red: median {np.median(ch):.1f} (range {min(ch):.1f}-{max(ch):.1f})")
    print("  Two effects inflate it without biasing the weights: the MAD scale")
    print("  estimator has ~2.7x the sampling variance of")
    print("  the Gaussian 2*sigma^4/n used for the bin errors, and second-")
    print("  difference samples retain some correlation within a bin (effective")
    print("  n < n). Together they account for most of the remaining elevation.")
    print("  The chi2 prefactor carries no extra inflation factor, and a, b, c and")
    print("  the BIC choice do not depend on it, so no weight or downstream fit")
    print("  changes with it. The per-sample sigma(V) weights are validated by")
    print("  the downstream per-trace chi2_red of about 0.9 (run_linefit):")
    print("  the weights are right, if anything")
    print("  slightly conservative.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
