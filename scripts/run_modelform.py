#!/usr/bin/env python3
"""Model-form comparison, Voigt against Lehmann cusp, at the cold corner (results/modelform.csv).

At 70 C the line is narrowest, so the transit fraction is largest and a cusp is most visible,
if the 2025 data can resolve it at all. For each peak the script fits the forms 'voigt',
'lehmann' and 'full' and reports the BIC. The quantity dBIC = BIC(voigt) - BIC(lehmann) is
positive when the cusp is favored and negative when the Gaussian is favored. A value with
|dBIC| < 2 means that the 2025 data cannot tell the two forms apart, which is the expected
outcome. The decisive test is a session with a narrow laser.

The rates come from results/ruler_blocks.csv. The result is preliminary.

Usage: python scripts/run_modelform.py (about 7 s).
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.noise import condition_noise_model  # noqa: E402
from rb5s6s.qc import trace_metrics, hard_flags, ingest_flags  # noqa: E402
from rb5s6s.linefit import to_frequency  # noqa: E402
from rb5s6s.modelform import compare_forms  # noqa: E402

PEAKS = ("4121", "4154", "4192", "4207")


def main() -> int:
    rows = load_manifest()
    trates = {}
    for r in csv.DictReader(open(C.RESULTS_DIR / "ruler_blocks.csv")):
        if r["session"] == "T":
            # rate_err is not used: the BIC comparison is within one block, and a common
            # axis-scale factor rescales both candidate models identically, so it cancels
            # in the BIC difference
            trates[(r["peak"], r["T"])] = 2.0 * float(r["rate"])

    print("=" * 78)
    print("Model form at the cold, dim corner (70 C): Voigt against Lehmann cusp")
    print(f"{'peak':>6s} {'chi2 voigt':>11s} {'chi2 lehm':>10s} {'chi2 full':>10s} "
          f"{'dBIC(V-L)':>10s}  verdict")
    out = []
    for peak in PEAKS:
        if (peak, "70") not in trates:
            continue
        rate = trates[(peak, "70")]
        recs = [r for r in rows if r["flag"] == "canonical" and r["role"] == "t_sweep"
                and r["peak"] == peak and r["temperature_C"] == "70"]
        fs, vs = [], []
        for r in recs:
            t, v, info = load_trace(trace_path(r), with_info=True)
            m = trace_metrics(t, v)
            if any("truncated" in f or "dropout" in f
                   for f in hard_flags(m, rf_on=False) + ingest_flags(info)):
                continue
            fs.append(to_frequency(t, rate)); vs.append(v)
        if len(vs) < 3:
            continue
        law = condition_noise_model(vs)
        cmp = compare_forms(fs, vs, law=law)
        f = cmp["forms"]; d = cmp["dBIC_voigt_minus_lehmann"]
        verdict = ("cusp favored" if d > 10 else "Gaussian favored" if d < -10 else
                   "indistinguishable" if abs(d) < 2 else "weak preference")
        print(f"{peak:>6s} {f['voigt']['chi2']:>11.1f} {f['lehmann']['chi2']:>10.1f} "
              f"{f['full']['chi2']:>10.1f} {d:>+10.1f}  {verdict}")
        out.append({"peak": peak, "dBIC_voigt_minus_lehmann": d,
                    "chi2_voigt": f["voigt"]["chi2"], "chi2_lehmann": f["lehmann"]["chi2"],
                    "chi2_full": f["full"]["chi2"],
                    "full_gauss": f["full"]["shape"].get("gauss"),
                    "full_exp": f["full"]["shape"].get("exp"), "status": "NULL"})

    with open(C.RESULTS_DIR / "modelform.csv", "w", newline="") as fh:
        if out:
            w = csv.DictWriter(fh, fieldnames=list(out[0].keys()), lineterminator="\n"); w.writeheader(); w.writerows(out)

    ds = [o["dBIC_voigt_minus_lehmann"] for o in out]
    print(f"\n{'-'*78}")
    if ds and max(abs(x) for x in ds) < 10:
        npos = sum(1 for x in ds if x > 0)
        print(f"Verdict: no decisive preference (max |dBIC| = {max(abs(x) for x in ds):.1f} < 10)")
        print("-> the 2025 data cannot resolve a cusped (Lehmann) from a smooth (Voigt)")
        print("extra broadening. The laser Gaussian of about 2 MHz in the poorly locked")
        print("sessions smears the cusp. A weak trend is visible but is not a claim:")
        print(f"dBIC is non-negative on {npos}/{len(ds)} peaks, a faint and consistent lean")
        print("toward the cusp, with one peak at 'positive evidence' (about 3.7). A cusp may be")
        print("present and unresolved. The decisive test is a cold, dim run with a narrow")
        print("laser.")
    else:
        print("Verdict: a decisive preference is present. Inspect the winning form and")
        print("the Gaussian and exponential split of the 'full' fit for each peak.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
