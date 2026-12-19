#!/usr/bin/env python3
"""Upper bound and expected size of the collisional shift of the 5S-6S line; writes
`results/collisional_shift_bound.csv`.

The line model has a collisional width and no collisional shift. This script gives the size of the
omitted term at the four temperatures of the 2025 campaign, in two ways.

The bound is the vapor pressure times 30 MHz/Torr. Orson et al. (2021), section 3, take this value
from other rubidium and cesium transitions, since the density shift of the 5S-6S line has not been
measured. It rests on the self-shift of the 5S-5D5/2 line, -27(2) kHz/mTorr (Zameroski et al. 2014).
The bound is increased by the spread between published vapor-pressure correlations
(`density.N_SCALE_FRAC_SYST`).

The expectation is the self-broadening coefficient of the 6S level, anchored on the 5S-7S rate of
Zameroski et al. at their cell temperature of 393.15 K, times the measured ratio of shift to width.
The coefficient is scaled to each temperature by the impact-theory speed factor (T/393.15)**0.3.
Both the bound and the expectation rest on Zameroski et al., so they are not independent.

All frequencies are on the transition axis, twice the laser axis. Zameroski et al. define
nu = 2 nu_L and report their rates on that axis.

    python scripts/run_collisional_shift_bound.py        about 1 s
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s import density as D  # noqa: E402
from rb5s6s import vanderwaals as V  # noqa: E402

# Cell temperatures of the 2025 campaign, in degrees Celsius.
GRID_C = (70.0, 90.0, 110.0, 130.0)

# Upper bound on the density shift of the 5S-6S line (Orson et al. 2021, section 3).
ORSON_BOUND_MHZ_PER_TORR = 30.0

# Ratio of the collisional shift to the collisional full width at half maximum. Two measurements
# agree: -27(2) over 79(4) kHz/mTorr for the 85Rb 5S-5D5/2 line (Zameroski et al. 2014, section 2.2)
# and -1.38 over 4.18 kHz per 1e12 cm^-3 for the Cs 6S-7D3/2 line (Rahaman et al. 2022). The
# Lindholm-Foley value for a -C6/R^6 potential is about -0.36 of the full width.
SHIFT_TO_WIDTH_FWHM = -0.33

# Cell temperature at which Zameroski et al. convert their rate per pressure to a rate per density.
ZAMEROSKI_T_K = 393.15


def _rows():
    f = D.N_SCALE_FRAC_SYST
    bounds, expects, raws = {}, {}, {}
    beta6_anchor = V.beta_self_anchored(T_K=ZAMEROSKI_T_K)["beta6_khz"]
    for T in GRID_C:
        p_torr = D.vapor_pressure_torr(T)
        raws[T] = ORSON_BOUND_MHZ_PER_TORR * p_torr
        bounds[T] = raws[T] * (1.0 + f)
        speed = ((T + 273.15) / ZAMEROSKI_T_K) ** 0.3
        n12 = D.number_density_cm3(T) / 1e12
        expects[T] = SHIFT_TO_WIDTH_FWHM * beta6_anchor * speed * n12 / 1e3

    for T in GRID_C:
        yield ["bound", f"shift_bound_{int(T)}C", f"{bounds[T]:.5f}",
               "MHz, transition axis",
               f"vapor pressure {D.vapor_pressure_torr(T):.3e} Torr times the upper bound of "
               f"{ORSON_BOUND_MHZ_PER_TORR:g} MHz/Torr taken from the literature, increased by "
               f"(1 + {f:g}) for the spread between published vapor-pressure correlations as in "
               f"density.py.", "BOUND"]

    lo, hi = min(bounds.values()), max(bounds.values())
    yield ["bound", "shift_bound_differential", f"{hi - lo:.5f}",
           "MHz, transition axis",
           f"over the temperatures of the campaign, {'/'.join(str(int(t)) for t in GRID_C)} C. "
           f"The spread of the literature bound over these temperatures, given beside the "
           f"absolute bound because it is the smaller scale.", "BOUND"]

    for T in GRID_C:
        yield ["expectation", f"shift_expected_{int(T)}C", f"{expects[T]:.5f}",
               "MHz, transition axis",
               f"the expected shift of this atom, an estimate and not a bound. beta_self(6S) "
               f"is anchored once at 120 C and scaled to each grid point by the impact-theory "
               f"speed factor (T/393.15)**0.3, then multiplied by the measured shift-to-width "
               f"ratio {SHIFT_TO_WIDTH_FWHM:g} of FWHM.", "ENVELOPE"]

    e_diff = abs(max(expects.values()) - min(expects.values()))
    yield ["expectation", "shift_expected_differential", f"{e_diff:.5f}",
           "MHz, transition axis",
           "the expected differential across the same grid, the quantity to compare against "
           "shift_bound_differential", "ENVELOPE"]

    raw_lo, raw_hi = min(raws.values()), max(raws.values())
    yield ["expectation", "expectation_over_bound",
           f"{e_diff / (raw_hi - raw_lo):.3f}",
           "dimensionless",
           "ratio of the shift expected in this study to the upper bound taken from the "
           "literature, both without rounding. Both scale with the same vapor density, so the "
           "systematic uncertainty of the density scale is common and cancels in the ratio.",
           "DIAGNOSTIC"]


def main():
    out = C.RESULTS_DIR / "collisional_shift_bound.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["scope", "quantity", "value", "unit", "note", "status"])
        for row in _rows():
            w.writerow(row)
    print(f"wrote {out}")
    for row in _rows():
        print(f"  {row[0]:12s} {row[1]:34s} {row[2]:>10s}  {row[3]}")


if __name__ == "__main__":
    main()
