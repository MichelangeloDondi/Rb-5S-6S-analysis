"""Prints a bias only together with its uncertainty and the coverage of the error bar behind it."""
from __future__ import annotations

import math

import numpy as np

from . import pmfmt


class BiasRefused(Exception):
    """Raised when a bias cannot be reported with a standard error and a coverage."""


def bias_with_coverage(values, truth: float, bars) -> dict:
    """Return the bias, its standard error, the scatter and the coverage, or raise BiasRefused."""
    v = np.asarray(values, dtype=float)
    b = np.asarray(bars, dtype=float)
    if v.ndim != 1 or v.size < 2:
        raise BiasRefused(
            f"a bias needs at least two realizations to carry a standard error; got {v.size}")
    if not np.isfinite(v).all():
        raise BiasRefused(
            "the realizations include a non-finite value, so their mean is not a bias")
    if b.shape != v.shape:
        raise BiasRefused(f"one bar per realization: {b.shape} bars against {v.shape} values")
    ok = np.isfinite(b)
    if not ok.any():
        raise BiasRefused("no finite bar, so no coverage can be computed and no bias is reported")
    sd = float(v.std(ddof=1))
    out = {"bias": float(v.mean() - truth), "bias_se": sd / math.sqrt(v.size), "sd": sd,
           "coverage": float(np.mean(np.abs(v[ok] - truth) <= b[ok])), "n": int(v.size),
           "n_with_bar": int(ok.sum()), "median_bar": float(np.median(b[ok]))}
    for k in ("bias", "bias_se", "sd", "coverage", "median_bar"):
        if not math.isfinite(out[k]):
            raise BiasRefused(f"{k} is not finite ({out[k]}), so nothing is printed")
    out["deterministic"] = out["sd"] == 0.0
    return out


def format_bias(stats: dict, unit: str = "") -> str:
    """Bias and its standard error as one cell, the value given to the decimals of the error."""
    tail = f" {unit}" if unit else ""
    if stats.get("deterministic") or stats["bias_se"] == 0.0:
        return f"{stats['bias']:+.6g} exactly{tail} (no scatter across {stats['n']} realizations)"
    val, err = pmfmt.pm_cells(stats["bias"], stats["bias_se"])
    return f"{val} +- {err}{tail}"


def report_bias(label: str, values, truth: float, bars, unit: str = "", printer=print) -> dict:
    """Print a bias with its standard error and coverage, or raise BiasRefused and print nothing."""
    s = bias_with_coverage(values, truth, bars)
    scatter = "0 exactly" if s["deterministic"] else pmfmt.fmt_err(s["sd"])
    printer(f"  {label}: bias {format_bias(s, unit)}, scatter {scatter}, "
            f"median bar {pmfmt.fmt_err(s['median_bar'])}, "
            f"coverage {s['coverage']:.2f} over {s['n_with_bar']} of {s['n']}")
    return s


def _self_test() -> int:
    """Test cases for the checks above; return 0 on success and 1 on failure."""
    fails = []
    rng = np.random.default_rng(7)
    v = 42.0 + 0.6094 + rng.normal(0, 0.5, 40)
    b = np.full(40, 1.0)

    def refuses(what, *a, **k):
        try:
            bias_with_coverage(*a, **k)
        except BiasRefused:
            return True
        fails.append(f"no error raised for {what}")
        return False

    refuses("one realization", [1.0], 0.0, [1.0])
    refuses("a NaN among the values", [1.0, float("nan"), 3.0], 0.0, [1.0, 1.0, 1.0])
    refuses("no finite bar", [1.0, 2.0], 0.0, [float("nan"), float("inf")])
    refuses("a bar per nothing", [1.0, 2.0, 3.0], 0.0, [1.0, 1.0])
    det = bias_with_coverage([2.0, 2.0, 2.0], 2.0, [1.0, 1.0, 1.0])
    if not det["deterministic"] or det["bias_se"] != 0.0 or det["bias"] != 0.0:
        fails.append(f"the noiseless case did not report as deterministic: {det}")
    if "exactly" not in format_bias(det):
        fails.append("a zero standard error was formatted as a measured bar instead of "
                     "stated in words")

    s = bias_with_coverage(v, 42.0, b)          # a valid input must not raise
    if not (0.0 <= s["coverage"] <= 1.0):
        fails.append(f"coverage outside [0, 1]: {s['coverage']}")
    if abs(s["bias_se"] - s["sd"] / math.sqrt(s["n"])) > 1e-12:
        fails.append("the standard error is not the scatter over sqrt(n)")

    got = format_bias({"bias": 0.6094, "bias_se": 0.1372})
    if got != "0.61 +- 0.14":
        fails.append(f"format_bias gave {got!r}, expected '0.61 +- 0.14'")
    got2 = format_bias({"bias": -0.00066, "bias_se": 0.000123})
    if "0.00012" not in got2:
        fails.append(f"a small uncertainty lost its two digits: {got2!r}")

    printed = []
    try:
        report_bias("invalid input", [1.0], 0.0, [1.0], printer=printed.append)
    except BiasRefused:
        pass
    if printed:
        fails.append(f"report_bias printed before raising: {printed}")

    for f in fails:
        print("FAIL:", f)
    print("report_bias self-test:", "FAIL" if fails else
          "PASS (five errors are raised, a valid input is reported, the two-digit format holds, "
          "and a rejected input prints nothing)")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(_self_test())
