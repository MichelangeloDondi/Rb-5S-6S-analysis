#!/usr/bin/env python3
"""Frequency calibration of the session of 17 July 2025 from its own sideband traces (results/morning_ruler.csv).

In the joint fit the sweep rate of this session is the rate of the campaign for the 4192 component
times a scale factor. The session also contains 27 traces recorded with the modulator on, in two
groups: "Def" (10 traces of three columns, with the piezo ramp recorded beside the signal) and
"Initial attempts" (17 traces of two columns, at a time base of 1 ms). The files have the Agilent
format with 2000 points, and `rb5s6s.ruler.fit_comb` fits the comb of each trace.

For each trace the script gives the comb spacing and the sweep rate on the laser axis, 6.25 MHz
divided by the spacing. For each group it gives the inverse-variance weighted rate, with its
uncertainty scaled by the square root of the reduced chi-squared, as in `run_ruler.py`. The ratio
of the rate of the Def group to the rate of the campaign for the 4192 component is a measurement of
the scale factor. The group "Initial attempts" is reported and is not used for the ratio, because
its time base differs and part of it was recorded while the scan was being adjusted.

The traces of this session are not public. The environment variable RB5S6S_SESSION_20250717_DIR
names their folder. Without them the script computes nothing and leaves the table unchanged.

Usage: python scripts/run_morning_ruler.py
"""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from rb5s6s import config as C  # noqa: E402
from rb5s6s.ruler import fit_comb  # noqa: E402
from run_ruler import MHZ_PER_TOOTH, combine_rates  # noqa: E402

QP = Path(os.environ.get(
    "RB5S6S_SESSION_20250717_DIR", "~/rb-2025-sessions/2025-07-17")).expanduser()
GROUPS = {
    "def": QP / "EOM ruler" / "Def",
    "initial": QP / "EOM ruler" / "Initial attempts",
}
CAMPAIGN_4192_KEY = "4192"


def load_trace(path: Path):
    """Read an Agilent CSV with a two-line header. The signal is the last voltage column, since
    the Def group records the piezo ramp in the first one."""
    d = np.genfromtxt(path, delimiter=",", skip_header=2)
    d = d[~np.isnan(d).any(axis=1)]
    return d[:, 0] * 1e3, d[:, -1]


def campaign_4192_rate() -> float:
    """Return the sweep rate of the campaign for the 4192 component in the power series, on the laser axis.

    It is the mean of the rates of the calibration blocks recorded before and after the series.
    """
    rows = [r for r in csv.DictReader(open(C.RESULTS_DIR / "ruler_blocks.csv"))
            if r["session"] == "P" and r["peak"] == CAMPAIGN_4192_KEY]
    rates = [float(r["rate"]) for r in rows]
    return float(np.mean(rates))


def main() -> int:
    if not QP.is_dir():
        print(f"the traces of 17 July 2025 are not at {QP}: "
              f"nothing is computed and results/morning_ruler.csv is left unchanged.")
        return 1

    out_rows = []
    group_rates = {}
    for gname, gdir in GROUPS.items():
        fits = []
        for p in sorted(gdir.glob("*.csv")):
            t, v = load_trace(p)
            try:
                f = fit_comb(t, v)
            except Exception as e:  # a trace that cannot be fitted is reported
                print(f"  {p.name}: fit failed ({e})")
                out_rows.append(["trace_failed", f"{gname}/{p.name}", "", "",
                                 "comb fit did not converge"])
                continue
            rate = MHZ_PER_TOOTH / f["delta_ms"]
            err = rate * f["delta_err_ms"] / f["delta_ms"]
            railed = (f["delta_ms"] - C.RULER_DELTA_RANGE_MS[0] < 0.5 or
                      C.RULER_DELTA_RANGE_MS[1] - f["delta_ms"] < 0.5)
            if railed:
                # in nine traces of "Initial attempts" the fitted comb spacing lies at a bound of
                # the fit: they were recorded with a different scan amplitude and are excluded
                out_rows.append(["trace_railed", f"{gname}/{p.name}",
                                f"{rate:.6f}", "",
                                f"comb spacing at the bound of the fit, {f['delta_ms']:.1f} ms. "
                                f"Recorded before the scan was adjusted and excluded from the group rate"])
                continue
            fits.append((p.name, rate, err, f["delta_ms"], f["chi2_red"]))
            out_rows.append(["trace_rate", f"{gname}/{p.name}", f"{rate:.6f}",
                            f"{err:.6f}",
                            f"MHz/ms on the laser axis (comb spacing {f['delta_ms']:.2f} ms, "
                            f"chi2_red {f['chi2_red']:.2f})"])
        if len(fits) >= 3:
            r = np.array([x[1] for x in fits])
            e = np.array([x[2] for x in fits])
            mean, err, chi2 = combine_rates(r, e)
            group_rates[gname] = (mean, err, len(fits), chi2)
            print(f"  {gname}: {len(fits)} traces -> rate "
                  f"{mean:.6f} +/- {err:.6f} MHz/ms (chi2_red {chi2:.2f}, "
                  f"tooth {MHZ_PER_TOOTH/mean:.2f} ms)")
            out_rows.append(["group_rate", gname, f"{mean:.6f}", f"{err:.6f}",
                            f"MHz/ms on the laser axis, weighted mean of {len(fits)} traces. "
                            f"The uncertainty is scaled by the square root of chi2_red = {chi2:.2f}"])

    if "def" in group_rates:
        camp = campaign_4192_rate()
        mean, err, n, _ = group_rates["def"]
        scale = mean / camp
        out_rows.append(["sweep_rate_scale_measured", "def_vs_campaign_4192",
                        f"{scale:.5f}", f"{err/camp:.5f}",
                        "sweep rate of the Def group divided by the sweep rate of the campaign "
                        "for the 4192 component. The joint fit takes this value and five times "
                        "its uncertainty as the range of its scale factor"])
        print(f"  measured scale factor = {scale:.5f} +/- {err/camp:.5f}")

    C.RESULTS_DIR.mkdir(exist_ok=True)
    with open(C.RESULTS_DIR / "morning_ruler.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["quantity", "key", "value", "err", "unit", "status"])
        w.writerows([*row, "CALIB"] for row in out_rows)
    print("  Wrote results/morning_ruler.csv.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
