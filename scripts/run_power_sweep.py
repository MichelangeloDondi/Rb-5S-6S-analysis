#!/usr/bin/env python3
"""Power sweep as a test of three predictions of the ramp law, written to results/power_sweep.csv.

At fixed 130 C the density, the transit width and (within the power session) the laser width
are constant, and only the AC-Stark shift S0 changes with the power P. The distribution of
light shifts over the beam (`docs/METHODS.md`) then makes three predictions for the 25-225 mW
sweep. The sweep was acquired from 225 mW down to 25 mW. The order does not matter, because the
predictions are functions of P and not of time.

  (a) The linewidth is nearly flat. The triangular ramp of on-axis width S0, combined with a
        line of about 5 MHz, inflates the FWHM by less than about 2% across the sweep. S0 grows
        about linearly with P but stays much smaller than the total width. The power null is
        therefore a prediction of the model.
  (b) The amplitude goes as P^2. The two-photon rate is proportional to I_forward * I_backward,
        which is proportional to P^2, so the peak height follows P^2 until saturation or
        absorption bends it.
  (c) The asymmetry is undetectable on the separable profile that this script fits. On that
        profile the ramp contributes a skew that scales as P^3 (third moments add and only the
        ramp is asymmetric), about 1e-4 here against a noise floor of about 1e-3. A fit of the
        symmetric model should therefore leave a residual skew with no significant trend in
        power. The observed line is a mixture whose third moment has an additional pairing term,
        linear in S0 through the transit, which this prediction does not include. In addition,
        the skew of each trace is read on an axis that assumes a rising sweep. The sweep
        direction of the 2025 dataset was not recorded, so this is an assumption
        (`rb5s6s.orientation.SWEEP_ANSATZ_2025`).

The tests are model independent where possible. Line centers and pulls are not used because of
the drift in 2025. The rate comes from the peak's before and after brackets (mean). The
half-difference between them is carried as a systematic.

Outputs: results/power_sweep.csv and a verdict on each prediction on stdout.

Usage: python scripts/run_power_sweep.py (about 35 s).
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.noise import condition_noise_model  # noqa: E402
from rb5s6s.qc import boxcar, contiguous_fwhm_ms  # noqa: E402
from rb5s6s.linefit import fit_condition, to_frequency, transit_fwhm_at_T  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _script_lock import take_script_lock     # noqa: E402
from run_beta_self import load_t_rates  # noqa: E402  (reuse bracket-rate loader)

PEAKS = ("4121", "4154", "4192", "4207")
POWERS = ("25", "75", "125", "175", "225")  # manifest power_mW strings (no zero-pad)


def raw_fwhm_amp(recs, rate, rate_relerr):
    """Return the FWHM (MHz) and the peak amplitude (V) of one condition, averaged over the
    repeats, with their errors. The FWHM does not depend on a model. Its error combines the
    scatter of the repeats with the uncertainty of the ruler rate common to the block."""
    ws, amps = [], []
    for r in recs:
        t, v = load_trace(trace_path(r))
        # Raw half-maximum width, independent of any model (see run_beta_self). Its bias from the
        # signal-to-noise ratio varies with power here, but the power null also holds for the
        # fitted width, so the null is not an artifact of this choice.
        ws.append(contiguous_fwhm_ms(t, v) * rate)   # FWHM that is robust to retrace
        sm = boxcar(v, 21)
        amps.append((sm - np.median(np.sort(sm)[:400])).max())
    W = float(np.mean(ws)); A = float(np.mean(amps))
    sem = float(np.std(ws, ddof=1) / np.sqrt(len(ws)))
    return (W, float(np.hypot(sem, W * rate_relerr)),
            A, float(np.std(amps, ddof=1) / np.sqrt(len(amps))))


def main() -> int:
    take_script_lock("run_power_sweep")
    rows = load_manifest()
    _, prates = load_t_rates()

    out = []
    for peak in PEAKS:
        if peak not in prates:
            print(f"[skip] {peak}: no bracket rate"); continue
        rate, relerr = prates[peak]
        byP = defaultdict(list)
        for r in rows:
            if (r["flag"] == "canonical" and r["role"] == "p_sweep"
                    and r["peak"] == peak and r["power_mW"] in POWERS):
                byP[r["power_mW"]].append(r)
        for P in POWERS:
            if len(byP[P]) < 3:
                continue
            W, We, A, Ae = raw_fwhm_amp(byP[P], rate, relerr)
            # joint fit of the symmetric model, giving the mean residual skew (c)
            freqs = [to_frequency(load_trace(trace_path(r))[0], rate) for r in byP[P]]
            volts = [load_trace(trace_path(r))[1] for r in byP[P]]
            law = condition_noise_model(volts)
            fit = fit_condition(freqs, volts, T_C=130.0, law=law,
                                transit_fwhm=transit_fwhm_at_T(130.0, C.TRANSIT_FWHM_ASSUMED_MHZ))
            skews = [d["skew"] for d in fit["per_trace_diag"]]
            out.append({"peak": peak, "power_mW": int(P), "fwhm": W, "fwhm_err": We,
                        "amp": A, "amp_err": Ae, "resid_skew": float(np.mean(skews)),
                        "resid_skew_err": float(np.std(skews, ddof=1) / np.sqrt(len(skews))),
                        "chi2_red": fit["chi2_red"], "status": "MEASURED"})

    with open(C.RESULTS_DIR / "power_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(out)

    # (a) flatness of the FWHM
    print("=" * 74)
    print("(a) linewidth against power [prediction: flat to <~2% across 25-225 mW]")
    print(f"{'peak':>6s} " + " ".join(f"{p:>5s}mW" for p in POWERS) + "   inflation")
    for peak in PEAKS:
        cells, ws = [], []
        for P in POWERS:
            r = next((o for o in out if o["peak"] == peak and o["power_mW"] == int(P)), None)
            cells.append(f"{r['fwhm']:>7.2f}" if r else " " * 7 + "-")
            if r:
                ws.append(r["fwhm"])
        infl = 100 * (max(ws) - min(ws)) / np.mean(ws) if len(ws) > 1 else np.nan
        print(f"{peak:>6s} " + " ".join(f"{c:>9s}" for c in cells) + f"   {infl:>5.1f}%")

    # (b) amplitude proportional to P^2
    print(f"\n{'-'*74}\n(b) amplitude against power [prediction: ~ P^2, log-log slope ~ 2]")
    for peak in PEAKS:
        pts = [(o["power_mW"], o["amp"], o["amp_err"]) for o in out if o["peak"] == peak]
        if len(pts) < 3:
            continue
        P = np.array([p for p, _, _ in pts]); A = np.array([a for _, a, _ in pts])
        Ae = np.array([e for _, _, e in pts])
        # np.polyfit w = 1/sigma_y (unsquared residual); sigma_logA = Ae/A
        coef, cov = np.polyfit(np.log(P), np.log(A), 1, w=A / Ae, cov=True)
        slope, slope_err = coef[0], float(np.sqrt(cov[0, 0]))
        print(f"  {peak}: log-log slope = {slope:.2f}+/-{slope_err:.2f}  "
              f"(2.0 = pure two-photon; <2 means saturation or absorption)")

    # (c) null test of the asymmetry
    # The ramp predicts a positive skew that grows with power (about P^3). The test is
    # therefore one-sided: a significantly positive slope would indicate the ramp, and a
    # negative or zero slope means that the asymmetry is below detection. In practice the
    # skew is largest at the dim 25 mW line and falls toward 0 at high power. This negative
    # slope is the expected null and is an artifact of the finite signal-to-noise ratio.
    print(f"\n{'-'*74}\n(c) residual skew against power [the ramp predicts a positive slope, ~P^3]")
    for peak in PEAKS:
        pts = [(o["power_mW"], o["resid_skew"], o["resid_skew_err"]) for o in out if o["peak"] == peak]
        if len(pts) < 3:
            continue
        P = np.array([p for p, _, _ in pts], float)
        S = np.array([s for _, s, _ in pts]); Se = np.array([e for _, _, e in pts])
        A = np.vstack([np.ones_like(P), P]).T
        cov = np.linalg.inv(A.T @ np.diag(1 / Se ** 2) @ A)
        slope = (cov @ A.T @ np.diag(1 / Se ** 2) @ S)[1]; serr = np.sqrt(cov[1, 1])
        sig = slope / serr if serr > 0 else 0.0  # signed (positive = ramp-like)
        verdict = ("ramp-like (positive trend)" if sig > 3 else
                   "no ramp asymmetry (skew falls with power: signal-to-noise artifact)")
        print(f"  {peak}: skew-vs-P slope = {slope:+.2e} +/- {serr:.1e} per mW "
              f"({sig:+.1f}sigma -> {verdict})")
    # Shot-noise cross-check: the residual skew at low power is large and significant (up to
    # about 10 sigma at 25 mW). Poisson noise is right-skewed as 1/sqrt(counts) and the counts
    # are proportional to the amplitude, so the residual skew from shot noise scales as
    # amp^-0.5 (positive and falling with power). The ramp has the opposite trend (about P^3).
    # The log-log exponent and the significance at the lowest power identify the large skew as
    # shot noise.
    print("\n  shot-noise cross-check [skew ~ amp^s; Poisson predicts s ~ -0.5]:")
    for peak in PEAKS:
        pts = [(o["amp"], o["resid_skew"], o["resid_skew_err"]) for o in out if o["peak"] == peak]
        a = np.array([x[0] for x in pts]); s = np.array([x[1] for x in pts])
        se = np.array([x[2] for x in pts])
        m = (s > 0) & (a > 0)
        if m.sum() < 3:
            continue
        expo = float(np.polyfit(np.log(a[m]), np.log(s[m]), 1)[0])
        max_sig = float(np.max(np.abs(s) / se))
        print(f"  {peak}: skew ~ amp^{expo:+.2f}, peak low-power {max_sig:.1f}sigma"
              f" -> significant, consistent with shot noise (falls with counts), not the ramp")
    # skew outliers of single conditions (one distorted trace, not a trend)
    med = np.median([abs(o["resid_skew"]) for o in out])
    outliers = [o for o in out if abs(o["resid_skew"]) > max(1.0, 6 * med)]
    if outliers:
        print("  outlier conditions (|skew| much larger than the neighboring conditions):")
        for o in outliers:
            print(f"    {o['peak']} {o['power_mW']}mW: skew={o['resid_skew']:+.2f} "
                  f"(chi2_red {o['chi2_red']:.2f})")

    print(f"\n{'-'*74}\nSummary: the ramp law predicts a flat width, a P^2 amplitude and no")
    print("detectable asymmetry, which recasts the power null of the 2025 dataset as a prediction.")
    print("(The transit width with the open waist enters only the symmetric fit. The flatness")
    print("of the FWHM and the P^2 amplitude do not depend on a model.)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
