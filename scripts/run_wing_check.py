#!/usr/bin/env python3
"""Test for a one-sided wing of the line that grows with the vapor density, and write
results/wing_check.csv.

A collisional satellite on the red side of the line would be an effect of atom pairs, so its
fraction of the peak would grow with the density. The temperature series spans a factor of 48 in
density (vapor-pressure law of Alcock, the default of density.py) at a fixed power of 225 mW, at
which the distribution of light shifts and any instrumental asymmetry stay constant.

Method. For each line and temperature a wing is added to the symmetric line model. The wing starts
2 MHz from the line center and decays over 6 MHz. It is fitted on each side separately, so the side
is measured and not assumed. Its amplitude f_w, a fraction of the peak, is fitted jointly with the
widths of the condition, and every trace keeps its own center. The same fit runs across the power
series at 130 C, where the density is fixed and a physical wing would be a constant fraction.

A symmetric misfit of the line core raises the fitted wing on both sides equally and is not an
asymmetry. The quantity of interest is therefore the difference of the two sides, red minus blue.

Result. The difference is compatible with zero at every temperature. At 130 C, where a collisional
satellite would be 48 times larger than at 70 C, it is -0.0008 +/- 0.0013 of the peak. The mean red
fraction does not grow with the density either: 0.0099 +/- 0.0076 at 70 C and 0.00025 +/- 0.00093
at 130 C. The 2025 data therefore show no collisional satellite at the level of 0.1 percent of the
peak.

Convergence. On the conditions with the largest signal the wing amplitude has a second local
minimum with a much larger chi2, and a fit started at f_w = 0 converges to it. The fit therefore
starts from several values of f_w and keeps the lowest chi2 (see fit_wing).

Reads the raw traces and the sweep rates of run_beta_self.load_t_rates. Run time about 18 min on
one process.

    python scripts/run_wing_check.py
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
from _script_lock import take_script_lock     # noqa: E402

from rb5s6s import config as C  # noqa: E402
from rb5s6s.pmfmt import pm_cells  # noqa: E402   # value and error at two significant digits


from rb5s6s.density import number_density_cm3  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.linefit import (_shared_profile_grid, adaptive_halfwidth,  # noqa: E402
                            to_frequency, transit_fwhm_at_T)
from rb5s6s.noise import condition_noise_model, sigma_of_v, signal_level  # noqa: E402
from run_beta_self import load_t_rates  # noqa: E402


def _pm(v, e, signed=False):
    vt, et = pm_cells(v, e)
    return (('+' + vt) if signed and not vt.startswith('-') else vt), et


NU0_MHZ = 2.0             # distance of the start of the wing from the line center, MHz
W_WING_MHZ = 6.0          # decay length of the wing, MHz. Fixed, because the 70 C data do not constrain it
F_WING_STARTS = (0.0, 0.02, 0.10, 0.20, 0.40)   # start values of f_w, see the comment in fit_wing
PEAKS = ("4121", "4154", "4192", "4207")


def fit_wing(recs, rate, T_C, side):
    """Fit one condition jointly; side=-1 is the red wing and +1 the blue wing.

    Returns (f_w, err, chi2_red). The error is inflated by sqrt(chi2_red).
    """
    volts = [load_trace(trace_path(r))[1] for r in recs]
    law = condition_noise_model(volts)
    tau = max(law.get("tau_int", 1.0), 1.0)
    tr = []
    for r in recs:
        t, v = load_trace(trace_path(r))
        nu = to_frequency(t, rate)
        lev, base = signal_level(v)
        c0 = float(nu[int(np.argmax(lev))])
        sg = np.maximum(sigma_of_v(np.maximum(lev, 0.0), law), 1e-6) * np.sqrt(tau)
        m = np.abs(nu - c0) <= adaptive_halfwidth(nu, v)
        tr.append((nu[m], v[m], sg[m], c0, float(lev.max()), float(base)))
    transit = transit_fwhm_at_T(T_C, C.TRANSIT_FWHM_ASSUMED_MHZ)
    p0 = np.concatenate([[0.5, 1.0, 0.0],
                         np.concatenate([[t[4], t[3], t[5], 0.0] for t in tr])])
    lo = np.concatenate([[0.0, 0.05, 0.0],
                         np.concatenate([[0.0, t[3] - 10, -np.inf, -np.inf] for t in tr])])
    hi = np.concatenate([[50.0, 50.0, 0.5],
                         np.concatenate([[np.inf, t[3] + 10, np.inf, np.inf] for t in tr])])

    def resid(p):
        gc, sl, fw = p[0], p[1], p[2]
        g, prof = _shared_profile_grid(gc, sl, transit, 0.0, "gaussian",
                                       dnu_floor=2e-2)
        if fw > 0:
            m = (side * g) > NU0_MHZ
            prof = prof.copy()
            prof[m] += fw * prof.max() * np.exp(-(np.abs(g[m]) - NU0_MHZ) / W_WING_MHZ)
        out = []
        for i, (nu, v, sg, *_) in enumerate(tr):
            A, cc, b0, b1 = p[3 + 4 * i: 7 + 4 * i]
            mdl = A * np.interp(nu - cc, g, prof, left=0., right=0.) + b0 + b1 * nu
            out.append((v - mdl) / sg)
        return np.concatenate(out)

    # Several starts. On the conditions with the largest signal the wing amplitude has a second
    # local minimum, and a fit started at f_w = 0 converges to it. The data of 4207 at 130 C
    # give from five starts:
    #
    #     start 0.00 -> f_w 0.194  chi2 30845
    #     start 0.02 -> f_w 0.198  chi2 30756
    #     start 0.10 -> f_w 0.000  chi2  1577     (the global minimum)
    #     start 0.20 -> f_w 0.000  chi2  1577
    #     start 0.40 -> f_w 0.000  chi2  1577
    #
    # The minimum reached from zero has twenty times the chi2 of the global one and would be
    # read as a large one-sided wing at the highest density. The fit keeps the lowest chi2.
    best = None
    for fw0 in F_WING_STARTS:
        pp = p0.copy()
        pp[2] = fw0
        s = least_squares(resid, pp, bounds=(lo, hi), max_nfev=4000,
                          x_scale="jac", ftol=1e-12, xtol=1e-12)
        r = resid(s.x)
        # np.sum in place of r @ r, which raises spurious floating-point warnings with the
        # Accelerate library on Apple Silicon
        ssq = float(np.sum(r * r))
        if best is None or ssq < best[1]:
            best = (s, ssq, r)
    s, ssq, r = best
    dof = max(len(r) - len(p0), 1)
    chi2_red = ssq / dof
    try:
        cov = np.linalg.inv(s.jac.T @ s.jac)
        fe = float(np.sqrt(max(cov[2, 2], 0)) * np.sqrt(max(chi2_red, 1)))
    except np.linalg.LinAlgError:
        fe = float("nan")
    return float(s.x[2]), fe, chi2_red


def wmean(pairs):
    w = np.array([1 / max(e, 1e-4) ** 2 for _, e in pairs])
    return (float(np.sum([v * wi for (v, _), wi in zip(pairs, w)]) / w.sum()),
            float(1 / np.sqrt(w.sum())))


def main() -> int:
    take_script_lock("run_wing_check")
    rows = load_manifest()
    _, prates = load_t_rates()
    out_rows = []

    # temperature series at 225 mW, with the 130 C condition of the power series
    byT = defaultdict(list)
    for r in rows:
        if r["flag"] != "canonical" or r["rf_on"] == "True":
            continue
        if r["role"] == "t_sweep" or r.get("serves_t130") == "True":
            byT[(r["peak"], int(r["temperature_C"]))].append(r)
    n70 = float(number_density_cm3(np.array([70.0]))[0])
    perT = defaultdict(lambda: {"red": [], "blue": []})
    print("temperature series (225 mW):")
    for (pk, T), recs in sorted(byT.items()):
        rate, _ = prates[pk]
        for lab, side in (("red", -1), ("blue", +1)):
            f, e, c2 = fit_wing(recs, rate, float(T), side)
            perT[T][lab].append((f, e))
            out_rows.append([f"f_wing_{lab}", f"{pk}_T{T}", *_pm(f, e), "fraction of peak",
                             f"amplitude of the {lab} wing for one line at one temperature, 225 mW"])
        print(f"  {pk} T={T}", flush=True)
    for T in sorted(perT):
        nn = float(number_density_cm3(np.array([float(T)]))[0]) / n70
        for lab in ("red", "blue"):
            m, e = wmean(perT[T][lab])
            out_rows.append([f"f_wing_{lab}_mean", f"T{T}", *_pm(m, e), "fraction of peak",
                             f"inverse-variance mean over the four lines. The density is {nn:.1f} "
                             f"times that at 70 C"])
            print(f"  T={T} {lab}: {m:+.4f} +/- {e:.4f}  (N/N70 {nn:.0f})")

    # power series at 130 C
    byP = defaultdict(list)
    for r in rows:
        if r["flag"] == "canonical" and r["role"] == "p_sweep":
            byP[(r["peak"], int(r["power_mW"]))].append(r)
    perP = defaultdict(list)
    print("power series (130 C), red side:")
    for (pk, P), recs in sorted(byP.items()):
        if len(recs) < 3:
            continue
        rate, _ = prates[pk]
        f, e, c2 = fit_wing(recs, rate, 130.0, -1)
        perP[P].append((f, e))
        out_rows.append(["f_wing_red", f"{pk}_P{P}", *_pm(f, e), "fraction of peak",
                         "amplitude of the red wing for one line at one power, 130 C"])
        print(f"  {pk} P={P}", flush=True)
    for P in sorted(perP):
        m, e = wmean(perP[P])
        out_rows.append(["f_wing_red_mean", f"P{P}", *_pm(m, e), "fraction of peak",
                         "inverse-variance mean over the four lines. The density is fixed, so a "
                         "physical wing would be the same fraction at every power"])
        print(f"  P={P}: {m:+.4f} +/- {e:.4f}")

    # The quantity of interest is red minus blue. A symmetric misfit of the line core raises
    # both wings equally and cancels in the difference.
    import math as _math
    for T in sorted(perT):
        rv, re_ = wmean(perT[T]["red"])
        bv, be = wmean(perT[T]["blue"])
        out_rows.append(["asymmetry_red_minus_blue", f"T{T}",
                         *_pm(rv - bv, _math.hypot(re_, be), signed=True),
                         "fraction of peak",
                         "red mean minus blue mean at this temperature. A symmetric misfit of the "
                         "line core cancels in the difference and a one-sided wing does not"])
    # Density ratio between 130 C and 70 C, from the default vapor-pressure law (Alcock).
    _lever = float(number_density_cm3(130.0) / number_density_cm3(70.0))
    _a130 = wmean(perT[130]["red"])[0] - wmean(perT[130]["blue"])[0]
    _e130 = _math.hypot(wmean(perT[130]["red"])[1], wmean(perT[130]["blue"])[1])
    out_rows.append(["asymmetry_130C", "summary", *_pm(_a130, _e130, signed=True),
                     "fraction of peak",
                     f"red minus blue at 130 C, where a collisional satellite would be "
                     f"{_lever:.1f} times larger than at 70 C"])

    # The red side alone at 130 C, tabulated beside the difference of the two sides.
    m130, e130 = wmean(perT[130]["red"])
    out_rows.append(["f_wing_red_130C", "summary", *_pm(m130, e130), "fraction of peak",
                     "mean amplitude of the red wing at 130 C"])
    out_rows.append(["density_ratio", "summary", f"{_lever:.1f}", "", "dimensionless",
                     "N(130 C)/N(70 C) from the vapor-pressure law of Alcock, the default of "
                     "density.py"])

    status = {"asymmetry_red_minus_blue": "NULL", "asymmetry_130C": "NULL",
              "density_ratio": "DIAGNOSTIC"}
    with open(C.RESULTS_DIR / "wing_check.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["quantity", "key", "value", "err", "unit", "note", "status"])
        w.writerows(row + [status.get(row[0], "BOUND")] for row in out_rows)
    print("wrote results/wing_check.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
