#!/usr/bin/env python
"""Compare the quantization step of the digitizer with the analog noise and write results/quantization.csv."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rb5s6s import config as C                                    # noqa: E402
from rb5s6s.ingest import load_trace, trace_path                  # noqa: E402
from rb5s6s.qc import hard_flags, ingest_flags, trace_metrics     # noqa: E402

OUT = C.RESULTS_DIR / "quantization.csv"
QUANT_NOISE = 1.0 / np.sqrt(12.0)      # LSB, uniform quantizer
EDGE_FRACTION = 10                     # outer tenth at each end is baseline


def _trace_numbers(path):
    """Return (step, lattice fraction, baseline sigma, peak height) of one trace, or None if it is unusable."""
    t, v = load_trace(path)
    v = np.asarray(v, dtype=float)
    if v.size < 200:
        return None
    uniq = np.unique(v)
    steps = np.diff(uniq)
    steps = steps[steps > 1e-12]
    if steps.size == 0:
        return None
    lsb = float(np.min(steps))
    lattice = float(np.mean(
        np.abs((v - v.min()) / lsb - np.round((v - v.min()) / lsb)) < 0.02))
    n = v.size
    edge = np.concatenate([v[: n // EDGE_FRACTION], v[-(n // EDGE_FRACTION):]])
    sigma = float(np.std(edge))
    peak = float(v.max() - np.median(edge))
    return lsb, lattice, sigma, peak


def main() -> int:
    """Compute the step-to-noise ratios of all conditions and write the table."""
    rows = []
    with (ROOT / "data_raw" / "MANIFEST.csv").open() as fh:
        manifest = list(csv.DictReader(fh))

    per_cond = {}
    for r in manifest:
        if r.get("rf_on", "").strip().lower() in ("true", "1", "yes"):
            continue
        key = (r.get("role"), r.get("peak"), r.get("temperature_C"),
               r.get("power_mW"))
        try:
            t, v, info = load_trace(trace_path(r), with_info=True)
        except Exception:
            continue
        m = trace_metrics(t, v)
        if any("truncated" in f or "dropout" in f
               for f in hard_flags(m, rf_on=False) + ingest_flags(info)):
            continue
        got = _trace_numbers(trace_path(r))
        if got is None:
            continue
        per_cond.setdefault(key, []).append(got)

    def add(scope, quantity, value, unit, note, status="DIAGNOSTIC"):
        rows.append(dict(scope=scope, quantity=quantity, value=value,
                         unit=unit, note=note, status=status))

    ratios, inflations, lattices = [], [], []
    for key in sorted(per_cond):
        vals = per_cond[key]
        lsb = float(np.median([x[0] for x in vals]))
        lattice = float(np.median([x[1] for x in vals]))
        sigma = float(np.median([x[2] for x in vals]))
        peak = float(np.median([x[3] for x in vals]))
        ratio = sigma / lsb
        infl = float(np.hypot(ratio, QUANT_NOISE) / ratio - 1.0)
        ratios.append(ratio)
        inflations.append(infl)
        lattices.append(lattice)
        scope = "_".join(str(k) for k in key)
        add(scope, "sigma_over_lsb", f"{ratio:.1f}", "LSB",
            f"baseline noise in units of the true quantization step, over "
            f"{len(vals)} traces. Lattice fraction {lattice:.2f}, peak "
            f"{peak / lsb:.0f} LSB, {np.log2(peak / lsb):.1f} bits of range")
        add(scope, "quantization_noise_inflation", f"{100 * infl:.3f}",
            "percent",
            "contribution of the quantizer to the analog noise, added in "
            "quadrature as LSB/sqrt(12)")

    r_arr = np.array(ratios)
    add("all_conditions", "n_conditions", len(ratios), "count",
        "conditions included: radio frequency off, quality control passed")
    add("all_conditions", "sigma_over_lsb_lo", f"{r_arr.min():.1f}", "LSB",
        "smallest value over the conditions")
    add("all_conditions", "sigma_over_lsb_median", f"{np.median(r_arr):.1f}", "LSB",
        "median over the conditions")
    add("all_conditions", "sigma_over_lsb_hi", f"{r_arr.max():.1f}", "LSB",
        "largest value over the conditions")
    add("all_conditions", "median_inflation", f"{100 * float(np.median(inflations)):.4f}",
        "percent", "median over the conditions")
    add("all_conditions", "inflation_hi", f"{100 * max(inflations):.3f}", "percent",
        "largest value over the conditions")
    add("all_conditions", "lattice_fraction_median", f"{np.median(lattices):.2f}",
        "fraction",
        "fraction of the samples that lie on the inferred grid. Below about "
        "0.9 the stored values have structure finer than one step, so the "
        "ratio above is a lower bound on the noise in units of the step")

    # The same traces as converted by a hypothetical eight-bit front end.
    eight = []
    for key in sorted(per_cond):
        vals = per_cond[key]
        sigma = float(np.median([x[2] for x in vals]))
        peak = float(np.median([x[3] for x in vals]))
        if peak <= 0:
            continue
        s8 = sigma / (peak / 256.0)
        eight.append(float(np.hypot(s8, QUANT_NOISE) / s8 - 1.0))
    if eight:
        add("eight_bit", "median_inflation",
            f"{100 * float(np.median(eight)):.2f}", "percent",
            "median over the conditions for the same hypothetical configuration")
        add("eight_bit", "inflation_hi", f"{100 * max(eight):.2f}",
            "percent",
            "the same traces converted to a hypothetical eight-bit front end "
            "with the line peak filling the screen")

    import numpy as _np
    nm = {}
    with (C.RESULTS_DIR / "noise_model.csv").open() as fh:
        for r in csv.DictReader(fh):
            if r.get("role") == "p_sweep":
                nm.setdefault(r["peak"], []).append(
                    (float(r["power_mW"]), float(r["a_V"]), float(r["b_V"])))
    intercepts, bvals, growth = [], [], []
    for peak, pts in sorted(nm.items()):
        pts.sort()
        P = _np.array([x[0] for x in pts]); A = _np.array([x[1] for x in pts])
        coef = _np.polyfit(P, A, 1)
        r_lin = float(_np.corrcoef(A, _np.polyval(coef, P))[0, 1])
        r_sqrt = float(_np.corrcoef(A, _np.sqrt(P))[0, 1])
        intercepts.append(float(coef[1]))
        bvals += [x[2] for x in pts]
        growth.append(float(A[-1] / A[0]))
        add(f"peak_{peak}", "a_vs_P_slope", f"{coef[0] * 1e3:.4f}", "mV per mW",
            f"slope of a straight line fitted to the baseline noise a against the power. The correlation "
            f"coefficient of a with the power is {r_lin:.3f} and with the square root of the power {r_sqrt:.3f}")
        add(f"peak_{peak}", "a_at_P0", f"{coef[1] * 1e3:.3f}", "mV",
            "intercept of the straight line at zero power. A negative value shows that the straight line "
            "does not describe the noise down to zero power")
        add(f"peak_{peak}", "a_ratio_highest_to_lowest_power", f"{growth[-1]:.1f}", "ratio",
            f"baseline noise at {P[-1]:.0f} mW divided by that at {P[0]:.0f} mW")
    add("noise_model", "a_at_P0_median", f"{_np.median(intercepts) * 1e3:.2f}",
        "mV", "median over the peaks of the intercept at zero power")
    add("noise_model", "b_median", f"{_np.median(bvals) * 1e3:.3f}", "mV",
        "median over the conditions of the coefficient of the variance proportional to the signal level")
    add("noise_model", "a_ratio_highest_to_lowest_power_min", f"{min(growth):.1f}", "ratio",
        "smallest growth of the baseline noise over the power series, across the peaks")
    add("noise_model", "a_ratio_highest_to_lowest_power_max", f"{max(growth):.1f}", "ratio",
        "largest growth of the baseline noise over the power series, across the peaks")

    limiting = max(inflations) >= 0.05
    add("summary", "quantization_limits_the_noise", str(limiting), "boolean",
        f"True if the quantizer adds 5 percent or more to the analog noise in any condition. The largest "
        f"contribution is {100 * max(inflations):.3f} percent and the baseline noise is at least "
        f"{r_arr.min():.1f} quantization steps")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["scope", "quantity", "value",
                                           "unit", "note", "status"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"table written: {OUT} ({len(rows)} rows, {len(ratios)} conditions)")
    print(f"  sigma/LSB  min {r_arr.min():.1f}  median {np.median(r_arr):.1f}"
          f"  max {r_arr.max():.1f}")
    print(f"  largest contribution of the quantizer to the noise {100 * max(inflations):.3f} percent")
    print(f"  quantization limits the noise: {limiting}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
