#!/usr/bin/env python
"""Test for a Lorentzian component of the line beyond the collisional width, and write
results/lorentzian_component.csv.

Each hyperfine peak is fitted across the 70, 90, 110 and 130 C series, once with the additional
Lorentzian width gamma_l fixed at zero (model G, Gaussian residual broadening only) and once with it
free (model G+L). The script writes the fitted widths, the chi2 difference between the two fits, the
self-broadening coefficient beta_self of both fits and the uncertainty of beta_self that follows from
the choice between them.

At a fixed condition gamma_l is exactly degenerate with the collisional width gamma_coll: both are
Lorentzian widths, they add, and the fit recovers their sum. The density separates them, because
gamma_coll is beta_self * N(T) and gamma_l does not depend on the density. The fit therefore uses all
conditions of a peak, whose densities span a factor of 48, and it returns one gamma_l per peak.

Heterogeneity test: the four values of gamma_l are compared with their errors. A width that varies
across peaks is a different result from a common one, so the script does not assume that one value
describes all peaks.

Nested comparison: G is nested inside G+L, with one parameter at its boundary. The statistic is the
chi2 difference between the two fits of the same data. The null hypothesis lies on the boundary, so
the asymptotic reference distribution is an equal mixture of a point mass at zero and a chi2 with one
degree of freedom, and the p-value is half the one-degree-of-freedom value.

A better fit of G+L supports a homogeneous component that the Gaussian does not describe. It does
not attribute the component to the laser.

Usage: python scripts/run_lorentzian_component.py (about 2 min, reads the raw traces).
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rb5s6s import config as C                          # noqa: E402
from rb5s6s.beta import fit_beta_self                   # noqa: E402
from rb5s6s.ingest import load_manifest                 # noqa: E402
from run_beta_self import load_conditions, load_t_rates       # noqa: E402
from rb5s6s.qc import outlier_files                           # noqa: E402

OUT = C.RESULTS_DIR / "lorentzian_component.csv"
PEAKS = ("4121", "4154", "4192", "4207")


def main() -> int:
    rows = load_manifest()
    # The outlier filter of run_beta_self, so that beta_self here is comparable with the value in
    # results/beta_self.csv.
    dropped = outlier_files()
    if dropped:
        rows = [r for r in rows if r["file"] not in dropped]
        print(f"excluding {len(dropped)} outlier trace(s), as run_beta_self does")
    trates, prates = load_t_rates()
    out = []

    def add(scope, quantity, value, unit, note):
        out.append(dict(scope=scope, quantity=quantity, value=value,
                        unit=unit, note=note, status="DIAGNOSTIC"))

    # Every width in the table depends on the waist. fit_beta_self is called with its default
    # arguments, so the transit width is fixed at the value that follows from the adopted waist.
    # The first two rows state this condition.
    add("all", "transit_fwhm_fixed", f"{C.TRANSIT_FWHM_ASSUMED_MHZ:.7f}", "MHz",
        "transit width at 130 C, fixed in every fit. It follows from the adopted waist "
        "(transit_fwhm_from_w0)")
    add("all", "waist_assumed_um", f"{C.W0_CENTRAL_M*1e6:.1f}", "um",
        "waist from which the fixed transit width is computed. Every width in this table is "
        "conditional on it")

    per_peak = {}
    for peak in PEAKS:
        conds = load_conditions(rows, peak, trates, prates)
        if not conds or len(conds) < 3:
            print(f"  [skip] {peak}: {0 if not conds else len(conds)} conditions")
            continue
        try:
            g = fit_beta_self(conds, fit_gamma_l=False)          # G: gamma_l == 0
            gl = fit_beta_self(conds, fit_gamma_l=True)          # G+L: gamma_l free
        except RuntimeError as e:
            print(f"  [warn] {peak}: {e}")
            continue

        d_chi2 = float(g["chi2"] - gl["chi2"])
        # The null hypothesis lies on the boundary, so the p-value is half the tail of a chi2
        # with one degree of freedom.
        p = 0.5 * float(stats.chi2.sf(max(d_chi2, 0.0), 1)) if d_chi2 > 0 else 1.0
        per_peak[peak] = dict(gl=float(gl["gamma_l"]), err=float(gl["gamma_l_err"]),
                              d_chi2=d_chi2, p=p,
                              beta_G=float(g["beta_self"]),
                              beta_GL=float(gl["beta_self"]),
                              beta_err=float(gl["beta_self_err"]),
                              at_bound=bool(gl["gamma_l_at_bound"]))
        add(peak, "n_conditions", f"{len(conds)}", "count",
            "number of conditions of this peak in the fit")
        add(peak, "gamma_l_equiv", f"{gl['gamma_l']:.6f}", "MHz",
            "additional Lorentzian width of the G+L fit, independent of the density. "
            "The fit does not attribute it to the laser")
        add(peak, "gamma_l_equiv_err", f"{gl['gamma_l_err']:.6f}", "MHz",
            "standard error from the covariance of the fit")
        add(peak, "delta_chi2_G_minus_GL", f"{d_chi2:.4f}", "chi2",
            "chi2 of the G fit minus chi2 of the G+L fit. G is the limit gamma_l = 0 of G+L")
        add(peak, "p_boundary", f"{p:.3e}", "p-value",
            "half the tail probability of a chi2 with one degree of freedom, because the null "
            "hypothesis lies on the boundary gamma_l = 0")
        add(peak, "beta_self_G", f"{g['beta_self']:.6f}", "MHz per 1e12 cm^-3",
            "beta_self of the G fit")
        add(peak, "beta_self_GL", f"{gl['beta_self']:.6f}", "MHz per 1e12 cm^-3",
            "beta_self of the G+L fit")
        add(peak, "beta_self_err_GL", f"{gl['beta_self_err']:.6f}",
            "MHz per 1e12 cm^-3", "standard error of beta_self in the G+L fit")

    if not per_peak:
        print("no peak produced both fits")
        return 1

    # ---- Consistency with results/beta_self.csv ---------------------------
    # The G fit must reproduce the beta_self of results/beta_self.csv. Otherwise a difference
    # between the G and G+L fits could come from a difference between two scripts and not from
    # the added width. The check is written to the table.
    tabulated = {}
    with (C.RESULTS_DIR / "beta_self.csv").open() as fh:
        for r in csv.DictReader(fh):
            try:
                tabulated[r["peak"]] = float(r["beta_self"])
            except (KeyError, TypeError, ValueError):
                pass
    worst = 0.0
    for peak, v in per_peak.items():
        if peak in tabulated and tabulated[peak] != 0:
            rel = abs(v["beta_G"] - tabulated[peak]) / abs(tabulated[peak])
            worst = max(worst, rel)
            add(peak, "beta_self_G_vs_table", f"{rel:.2e}", "relative",
                "relative difference between beta_self of the G fit and the value in "
                "results/beta_self.csv")
    add("all", "worst_beta_self_G_vs_table", f"{worst:.2e}", "relative",
        "largest of the four differences above. The comparison of G and G+L is valid only if "
        "it is below about 1e-3")

    # ---- Heterogeneity of gamma_l across peaks ---------------------------
    vals = np.array([v["gl"] for v in per_peak.values()])
    errs = np.array([max(v["err"], 1e-9) for v in per_peak.values()])
    w = 1.0 / errs ** 2
    mean = float(np.sum(w * vals) / np.sum(w))
    chi2_het = float(np.sum(w * (vals - mean) ** 2))
    dof_het = max(len(vals) - 1, 1)
    p_het = float(stats.chi2.sf(chi2_het, dof_het))
    add("all", "gamma_l_weighted_mean", f"{mean:.6f}", "MHz",
        "inverse-variance mean of the four values of gamma_l")
    add("all", "heterogeneity_chi2", f"{chi2_het:.4f}", "chi2",
        f"chi2 of the {len(vals)} values of gamma_l about their weighted mean, with "
        f"{dof_het} degrees of freedom")
    add("all", "heterogeneity_p", f"{p_het:.4e}", "p-value",
        "tail probability of the chi2 above. A small value means that the peaks do not share "
        "one gamma_l")
    add("all", "heterogeneity_verdict",
        "COMMON_WIDTH" if p_het > 0.05 else "HETEROGENEOUS",
        "verdict",
        "COMMON_WIDTH if the p-value above exceeds 0.05, otherwise HETEROGENEOUS")

    # ---- Uncertainty of beta_self from the choice between G and G+L -----
    # U_model is half the mean difference of beta_self between the two fits, which puts it on the
    # same approximate one-sigma basis as U_statistical.
    b_g = np.array([v["beta_G"] for v in per_peak.values()])
    b_gl = np.array([v["beta_GL"] for v in per_peak.values()])
    b_err = np.array([v["beta_err"] for v in per_peak.values()])
    half_range = float(np.mean(np.abs(b_gl - b_g)) / 2.0)
    u_stat = float(np.mean(b_err))
    add("all", "U_statistical", f"{u_stat:.6f}", "MHz per 1e12 cm^-3",
        "mean over the peaks of the standard error of beta_self in the G+L fits")
    add("all", "U_model", f"{half_range:.6f}", "MHz per 1e12 cm^-3",
        "half the mean absolute difference of beta_self between the G and G+L fits")
    add("all", "R_model", f"{half_range / u_stat:.4f}" if u_stat > 0 else "nan",
        "dimensionless",
        "U_model / U_statistical. Above one, the choice between G and G+L changes beta_self "
        "by more than its statistical error")

    with OUT.open("w", newline="") as fh:
        w_ = csv.DictWriter(fh, fieldnames=list(out[0].keys()), lineterminator="\n")
        w_.writeheader(); w_.writerows(out)
    for r in out:
        print(f"  {r['scope']:<5} {r['quantity']:<28} {r['value']:>14} {r['unit']}")
    print(f"\nwrote {OUT}  ({len(out)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
