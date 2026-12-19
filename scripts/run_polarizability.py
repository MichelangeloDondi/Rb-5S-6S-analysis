#!/usr/bin/env python3
"""Compute the dynamic polarizabilities of 5S and 6S, the validation anchors and the 5S-6S magic wavelengths."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s.polarizability import (alpha_5s, alpha_6s,  # noqa: E402
                                   tuneout_5s, magic_wavelengths, mc_band,
                                   _alpha, LINES_5S, LINES_6S, E_6S_CM,
                                   _POLES_6S_NM)
from scipy.optimize import brentq  # noqa: E402


def _cross_window(lam0: float, half: float = 25.0):
    """Return a brentq window about a crossing, clipped to the pole-free segment.

    The 6S->nP resonances bound the range where the difference is finite.
    """
    lo, hi = lam0 - half, lam0 + half
    for p in _POLES_6S_NM:
        if lam0 < p < hi:
            hi = p - 1.5
        if lo < p < lam0:
            lo = p + 1.5
    return lo, hi


def _a5(kw5, lam):
    return _alpha(LINES_5S, lam, 0.0, kw5["tail"], kw5["core"], kw5["scale"])


def _a6(kw6, lam):
    return _alpha(LINES_6S, lam, E_6S_CM, kw6["tail"], kw6["core"], kw6["scale"])


def main() -> int:
    print("=" * 74)
    print("Dynamic polarizabilities of 5S and 6S: reference values and magic wavelengths")
    a5s, a6s = alpha_5s(0.0), alpha_6s(0.0)
    t0 = tuneout_5s()
    LAM_DRIVE_NM = 2e7 / E_6S_CM

    a6_1064 = alpha_6s(1064.0)
    magic = magic_wavelengths()

    b_a5s = mc_band(lambda k5, k6: _a5(k5, 0.0))
    b_a6s = mc_band(lambda k5, k6: _a6(k6, 0.0))
    b_t0 = mc_band(lambda k5, k6: brentq(lambda x: _a5(k5, x), 781.0, 794.0,
                                         xtol=1e-6))
    b_a5_993 = mc_band(lambda k5, k6: _a5(k5, LAM_DRIVE_NM))
    b_a6_993 = mc_band(lambda k5, k6: _a6(k6, LAM_DRIVE_NM))
    b_a6_1064 = mc_band(lambda k5, k6: _a6(k6, 1064.0))

    print("\n  Comparison with reference values:")
    print(f"    alpha_5S(0)  = {a5s:8.2f} a.u.  (measured 318.79(1.42), not used by the calculation)")
    print(f"    alpha_6S(0)  = {a6s:8.1f} a.u.  (calculated 5167(22), to which the tail of the sum is set)")
    print(f"    5S tune-out  = {t0:9.3f} nm   (measured 790.032326(32), not used by the calculation)")
    print("\n  The differential polarizability at 993 nm is computed by scripts/run_polarizability_deep.py")
    print("    (results/polarizability_deep.csv).")
    print("\n  Polarizability of 6S at 1064 nm and magic wavelengths of the 5S and 6S pair:")
    print(f"    alpha_6S(1064 nm) = {a6_1064:+.1f} a.u.")
    bands = {}
    for lam, aval in magic:
        wlo, whi = _cross_window(lam)

        def _cross(k5, k6, a=wlo, b=whi):
            return brentq(lambda x: _a6(k6, x) - _a5(k5, x), a, b, xtol=1e-5)
        bands[lam] = cb = mc_band(_cross)
        print(f"    magic wavelength: {lam:8.2f} nm (alpha {aval:+.0f} a.u.)  "
              f"[band {cb['lo']:.2f} .. {cb['hi']:.2f}; {cb['failed']} of "
              f"{cb['n'] + cb['failed']} draws left the window]")

    # Every entry below is a 1500-draw 16-84% Monte Carlo band, so one pair of
    # columns (err_lo16, err_hi84) holds the band of every row.
    with open(C.RESULTS_DIR / "polarizability.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["quantity", "key", "value", "err_lo16", "err_hi84", "unit",
                    "status"])
        w.writerow(["alpha_5s_static", "model", f"{a5s:.2f}",
                    f"{b_a5s['lo']:.2f}", f"{b_a5s['hi']:.2f}",
                    "a.u., to be compared with the measured 318.79(1.42) (Holmgren 2010), which the calculation does not use", "DIAGNOSTIC"])
        w.writerow(["alpha_6s_static", "model", f"{a6s:.1f}",
                    f"{b_a6s['lo']:.1f}", f"{b_a6s['hi']:.1f}",
                    "a.u., the tail of the sum is set to reproduce the calculated 5167(22) of the Safronova group", "DIAGNOSTIC"])
        w.writerow(["tuneout_5s", "model", f"{t0:.4f}",
                    f"{b_t0['lo']:.4f}", f"{b_t0['hi']:.4f}",
                    "nm, to be compared with the measured 790.032326(32) "
                    "(Leonard 2015 as corrected by the 2017 erratum), which the calculation does not use", "DIAGNOSTIC"])
        w.writerow(["alpha_5s_993", "model", f"{alpha_5s(LAM_DRIVE_NM):.1f}",
                    f"{b_a5_993['lo']:.1f}", f"{b_a5_993['hi']:.1f}",
                    "a.u., positive: 993 nm is red-detuned from the D1 and D2 lines (795 and 780 nm)", "DIAGNOSTIC"])
        w.writerow(["alpha_6s_993", "model", f"{alpha_6s(LAM_DRIVE_NM):.1f}",
                    f"{b_a6_993['lo']:.1f}", f"{b_a6_993['hi']:.1f}",
                    "a.u., negative: the 6S-6P term (-847 a.u.) outweighs "
                    "the 6S-5P term (+624 a.u.)", "DIAGNOSTIC"])
        w.writerow(["alpha_6s_1064", "model", f"{a6_1064:.1f}",
                    f"{b_a6_1064['lo']:.1f}", f"{b_a6_1064['hi']:.1f}",
                    "a.u., small and negative. A 1064 nm trap beam adds nearly the "
                    "full alpha_5S(1064), about +687 a.u., to the differential shift", "ENVELOPE"])
        for lam, aval in magic:
            cb = bands[lam]
            w.writerow(["magic_5s6s", f"{lam:.0f}nm", f"{lam:.2f}",
                        f"{cb['lo']:.2f}", f"{cb['hi']:.2f}",
                        f"nm, where both states have alpha = {aval:.0f} a.u. and are trapped. "
                        f"Scalar polarizabilities only. The vector shifts near the "
                        f"6S-5P lines are not included", "CALCULATED"])
    print("\n  Table written: results/polarizability.csv.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
