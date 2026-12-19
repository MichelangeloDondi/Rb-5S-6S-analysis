#!/usr/bin/env python3
"""Compute the radiation trapping channels of the 5S to 6S experiment (trapping_channels.csv).

Trapping acts through two channels. In the first, the detected 795 nm photon is reabsorbed by
ground-state atoms. The escape probability is the same at every point of a frequency scan, so
this channel rescales amplitudes and does not distort the lineshape. In the second, trapped
light acts on the other transitions of the cascade, the 5P to 6S legs at 1324 and 1367 nm
that the same atoms radiate on. The script quantifies the escape factors across the
temperature sweep and the effect on the infrared legs. The second channel matters at the top
of the sweep, and it is not a lineshape effect.

Results:

* The two infrared legs, computed from the NIST matrix elements of this package, sum to
  100.3 percent of the measured 6S decay rate. 6S has no allowed decay to 5S, so this closes
  the line data against an independently measured lifetime to three parts in a thousand. The
  branching is 34.1 percent through 5P1/2 and 65.9 percent through 5P3/2.

* The Doppler-broadened peak cross-sections of the two infrared legs are 1.41e-11 and
  1.50e-11 cm^2, the same as the D1 cross-section used for 795 nm. Per atom in the lower
  state the infrared lines absorb as strongly as D1. The two channels differ only in
  population.

* Inside the driven volume both infrared lines are inverted, by 4.8 and 5.3 in the
  degeneracy-weighted populations, because 5P empties in 27 ns while 6S is refilled by the
  drive. Trapped infrared light there stimulates 6S downward and does not re-excite 5P to 6S.

* Re-excitation occurs outside the driven volume. Trapped 795 nm photons deposit 5P1/2
  population in a halo around the driven column where there is no 6S, and there the infrared
  lines absorb. At 130 C the halo reaches 1.13e10 cm^-3, which is 64 percent of the 5P
  density inside the beam, and it re-excites 5P to 6S at about 1 percent of the primary
  two-photon rate. At 70 C it is negligible.

* This 1 percent is not a lineshape distortion. The halo is fed by trapped 795 nm photons,
  whose number is proportional to the two-photon rate, so the re-excited population follows
  the line and adds no pedestal. It rescales the amplitude, as direct trapping does, through
  a second mechanism with a steeper density dependence. It affects amplitude-against-density
  comparisons and not widths.

The escape path is the standoff of the focus from the nearest window. The escape probability
is the Holstein asymptotic form, clamped at one because the form exceeds one just above its
cutoff.

Status. The line-data quantities are exact given the line list and are tagged DIAGNOSTIC.
The halo is ENVELOPE: its volume and the escape factor are geometric estimates, the D1
cross-section carries its own envelope tag in constants.py, and the Holstein form assumes a
Doppler-broadened line in a cylinder. The standoff is not recorded, so the halo result is
quoted as a band over the 1 to 5 mm that the measurements bracket, and that band is the error
bar in the table.

Writes results/trapping_channels.csv, with its own status and err_kind columns. Run time
about 2 s.

    python scripts/run_trapping_channels.py
"""
from __future__ import annotations

import csv
import os
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s import constants as C_CONST  # noqa: E402
from rb5s6s.constants import (ABUNDANCE_RB85, K_B_J_PER_K,  # noqa: E402
                              M_RB87_KG, SIGMA_D1_CM2, TAU_5P12_S, TAU_6S_S)
from rb5s6s.density import d1_optical_depth_per_cm, number_density_cm3  # noqa: E402
from rb5s6s.polarizability import E_6S_CM, LINES_6S  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ramp_moments import ramp_moments  # noqa: E402

A0 = 5.29177210903e-11
E_C = 1.602176634e-19
HBAR = 1.054571817e-34
EPS0 = 8.8541878128e-12
CL = 2.99792458e8
T_C = 130.0
# The lifetime is taken from constants.py.
TAU_5P32_S = C_CONST.TAU_5P32_S
# One length serves two purposes. The escape path is the distance from the source to the
# nearest way out. It is the standoff of the focus from the near window and not the cell
# radius, because the waist is placed close to the collection lens. The halo is the region
# that trapped 795 nm photons excite around the driven column, and it extends about one
# absorption path, which is the same length. The two are equal by construction.
STANDOFF_CM = 0.2             # see APPARATUS.md, focus position in the cell
HALO_RADIUS_CM = STANDOFF_CM
# The standoff is not measured, and the halo result is dominated by geometry, so a point
# value would carry false precision. The magnification estimate gives 2.0 to 2.4 mm and
# the confinement factors run from 1 mm to 5 mm. That range is carried as the error bar.
STANDOFF_BAND_CM = (0.10, 0.50)
SIGMA_V = math.sqrt(K_B_J_PER_K * (T_C + 273.15) / M_RB87_KG)


def _leg(e_cm: float, d_au: float) -> tuple[float, float]:
    """Wavelength (m) and Einstein A (s^-1) for one 6S to 5P leg."""
    lam = 1e7 / (E_6S_CM - e_cm) * 1e-9
    omega = 2.0 * math.pi * CL / lam
    d = d_au * E_C * A0
    return lam, omega ** 3 * d ** 2 / (3.0 * math.pi * EPS0 * HBAR * CL ** 3 * 2)


def _sigma_peak_cm2(lam_m: float, a_einstein: float, g_up: int, g_lo: int) -> float:
    """Doppler-broadened peak cross-section, in cm^2."""
    dnu_d = 2.0 * math.sqrt(2.0 * math.log(2.0)) * SIGMA_V / lam_m
    return (lam_m ** 2 / (8.0 * math.pi)) * a_einstein * (0.93944 / dnu_d) \
        * (g_up / g_lo) * 1e4


def _escape_factor(tau: float) -> float:
    """Holstein escape probability per emission, Doppler line, cylinder.

    The asymptotic form is valid for large tau and exceeds one just above the cutoff of
    1.2, crossing unity near tau = 1.46. The result is clamped at one, because an
    escape probability cannot exceed one. Without the clamp the halo density would be
    negative at the coldest point of the sweep.
    """
    if tau <= 1.2:
        return 1.0
    return min(1.0, 1.60 / (tau * math.sqrt(math.pi * math.log(tau))))


def halo_reexcitation(t_c: float, standoff_cm: float, f_ex: float,
                      b12: float, s12: float, v_beam: float) -> tuple:
    """5P density in the halo and the 5P-to-6S re-excitation it drives.

    Returns (n_halo, n_beam, percent_of_primary_rate). The same arithmetic produces the
    printed table, the error bar and the table row.
    """
    n_drv = ABUNDANCE_RB85 * 0.5 * number_density_cm3(t_c)
    tau = d1_optical_depth_per_cm(t_c, 85) * standoff_cm
    g = _escape_factor(tau)
    v_halo = (4.0 / 3.0) * math.pi * standoff_cm ** 3
    r_dec = f_ex * n_drv * v_beam / TAU_6S_S
    n_halo = r_dec * b12 * (1.0 / g - 1.0) * TAU_5P12_S / v_halo
    n_beam = f_ex * n_drv * a_leg12() * TAU_5P12_S
    p_abs = 1.0 - math.exp(-n_halo * s12 * standoff_cm)
    return n_halo, n_beam, 100.0 * p_abs * b12


def a_leg12() -> float:
    return _leg(*LINES_6S[0][:2])[1]


def halo_band(t_c: float, f_ex: float, b12: float, s12: float,
              v_beam: float, n: int = 41) -> tuple:
    """Min and max of the halo re-excitation over the standoff range.

    The band is sampled across the standoff range and not read off the two ends, because
    the function is not monotonic in the standoff. Below the Holstein cutoff the escape
    factor is exactly 1, so the halo is exactly zero, and at 90 C a 1 mm standoff sits
    below that cutoff while 2 mm does not. A band from the endpoints alone would exclude
    the point value.
    """
    lo_cm, hi_cm = STANDOFF_BAND_CM
    vals = [halo_reexcitation(t_c, lo_cm + (hi_cm - lo_cm) * k / (n - 1),
                              f_ex, b12, s12, v_beam)[2] for k in range(n)]
    return min(vals), max(vals)


def main() -> int:
    lam12, a12 = _leg(*LINES_6S[0][:2])
    lam32, a32 = _leg(*LINES_6S[1][:2])
    b12 = a12 / (a12 + a32)

    print("=" * 78)
    print("THE TWO INFRARED LEGS, from the matrix elements of this package")
    print(f"  6S -> 5P1/2  {lam12*1e9:7.1f} nm   A = {a12:9.3e} /s   "
          f"branching {b12:.4f}")
    print(f"  6S -> 5P3/2  {lam32*1e9:7.1f} nm   A = {a32:9.3e} /s   "
          f"branching {1-b12:.4f}")
    closure = (a12 + a32) * TAU_6S_S
    print(f"  sum A times the measured 6S lifetime = {closure:.4f}. 6S has no")
    print("  allowed decay to 5S, so this closes the line data against an")
    print("  independent lifetime measurement to three parts in a thousand.")

    s12 = _sigma_peak_cm2(lam12, a12, 2, 2)
    s32 = _sigma_peak_cm2(lam32, a32, 2, 4)
    print()
    print("Peak cross-sections, Doppler-broadened at 130 C")
    print(f"  1324 nm {s12:.3e} cm^2      1367 nm {s32:.3e} cm^2")
    print(f"  D1 795 nm {SIGMA_D1_CM2:.3e} cm^2 (constants.SIGMA_D1_CM2)")
    print("  The infrared absorbs as strongly per lower-state atom as D1 does.")
    print("  The channels differ only in population.")

    m = ramp_moments(C.W0_CENTRAL_M, 0.225, 2.2e-3)
    f_ex = (m["sat_w"] / 2.0) / (1.0 + m["sat_w"])
    n6s, n5p12, n5p32 = f_ex, f_ex * a12 * TAU_5P12_S, f_ex * a32 * TAU_5P32_S
    print()
    print("Inversion inside the driven volume, per driven atom")
    print(f"  n(6S)/2      {n6s/2:.6f}")
    print(f"  n(5P1/2)/2   {n5p12/2:.6f}   -> 1324 inverted by "
          f"{(n6s/2)/(n5p12/2):.2f}")
    print(f"  n(5P3/2)/4   {n5p32/4:.6f}   -> 1367 inverted by "
          f"{(n6s/2)/(n5p32/4):.2f}")
    print("  Trapped infrared light here stimulates 6S downward. The 5P to 6S")
    print("  re-excitation does not occur where the atoms are driven.")

    z_r = math.pi * C.W0_CENTRAL_M ** 2 / C_CONST.LAMBDA_LASER_M
    v_beam = math.pi * C.W0_CENTRAL_M ** 2 * (2.0 * z_r) * 1e6
    v_halo = (4.0 / 3.0) * math.pi * HALO_RADIUS_CM ** 3
    print()
    print("The halo, where re-excitation occurs. Trapped 795 nm light deposits 5P1/2")
    print("outside the driven column, where there is no 6S and the infrared")
    print(f"absorbs. Driven volume {v_beam:.3e} cm^3, halo "
          f"{v_halo:.3e} cm^3 at a {STANDOFF_CM*10:.0f} mm escape path.")
    print()
    print(f"  {'T':>4} {'tau':>9} {'1/g':>7} {'n5P halo':>11} "
          f"{'n5P beam':>11} {'halo/beam':>10} {'re-exc':>8} {'band':>16}")
    band = {}
    # The temperature range extends to 170 C. The channel grows steeply with density and
    # saturates, so the 150 and 170 C rows are computed and not extrapolated: a linear
    # reading of the rows up to 130 C overstates 170 C by about a factor of six.
    for t_c in (70.0, 90.0, 110.0, 130.0, 150.0, 170.0):
        tau = d1_optical_depth_per_cm(t_c, 85) * STANDOFF_CM
        n_halo, n_beam, pct = halo_reexcitation(t_c, STANDOFF_CM, f_ex, b12,
                                                s12, v_beam)
        blo, bhi = halo_band(t_c, f_ex, b12, s12, v_beam)
        band[t_c] = (pct, blo, bhi)
        print(f"  {t_c:4.0f} {tau:9.2f} {1/_escape_factor(tau):7.1f} "
              f"{n_halo:11.3e} {n_beam:11.3e} {n_halo/n_beam:9.2f} "
              f"{pct:7.2f} % {blo:6.2f} to {bhi:5.2f} %")
    print()
    print(f"  The band is the {STANDOFF_BAND_CM[0]*10:.0f} to "
          f"{STANDOFF_BAND_CM[1]*10:.0f} mm standoff range, and it")
    print("  is the error bar, because the standoff is not measured and this")
    print("  result is dominated by geometry. It is sampled across that range and")
    print("  not read off the two ends, because the function is not monotonic:")
    print("  below the Holstein cutoff the escape factor is exactly one and the")
    print("  halo is exactly zero, which at 90 C happens between 1 and 2 mm.")
    print()
    print("  The last column is the 5P to 6S re-excitation rate as a")
    print("  percentage of the primary two-photon rate. It is nothing at 70 C")
    print("  and about one percent at 130 C.")
    print()
    print("  It is not a lineshape effect. The halo is fed by trapped 795")
    print("  photons, whose number is proportional to the two-photon rate, so")
    print("  the re-excited population follows the line and adds no")
    print("  pedestal. It rescales the amplitude, as direct trapping does,")
    print("  through a second mechanism with a steeper density dependence. It")
    print("  affects amplitude-against-density comparisons and not widths.")
    rows = [
        ("ir_branching", "5P1/2", b12, "", "",
         "fraction of 6S decays through the 1324 nm leg, calculated from the tabulated "
         "matrix elements", "DIAGNOSTIC"),
        ("ir_branching", "5P3/2", 1.0 - b12, "", "",
         "fraction of 6S decays through the 1367 nm leg", "DIAGNOSTIC"),
        ("line_data_closure", "sum_A_times_tau6S", closure, "", "",
         "dimensionless, 6S has no allowed decay to 5S so this closes the "
         "line data against an independently measured lifetime", "DIAGNOSTIC"),
        ("sigma_peak", "1324nm", s12, "", "",
         "cm^2, Doppler-broadened at 130 C", "DIAGNOSTIC"),
        ("sigma_peak", "1367nm", s32, "", "",
         "cm^2, Doppler-broadened at 130 C", "DIAGNOSTIC"),
        ("inversion_in_beam", "1324nm", (n6s / 2) / (n5p12 / 2), "", "",
         "degeneracy-weighted population ratio. Above 1 means trapped light "
         "stimulates 6S down and cannot re-excite 5P", "DIAGNOSTIC"),
        ("inversion_in_beam", "1367nm", (n6s / 2) / (n5p32 / 4), "", "",
         "degeneracy-weighted population ratio", "DIAGNOSTIC"),
    ]
    # The band is asymmetric. The point value sits at a 2 mm standoff and the band runs
    # over 1 to 5 mm, and the halo is not linear in the standoff, so the point is not
    # near the middle of the band. The table carries the distances to the two ends.
    for t_c, (pct, lo, hi) in sorted(band.items()):
        rows.append(("halo_reexcitation", f"T{int(t_c)}C", pct,
                     "", "geometry",
                     "percent of the primary two-photon rate at a 2 mm "
                     f"standoff. err_lo and err_hi are the distances to the "
                     f"ends of the standoff band of {STANDOFF_BAND_CM[0]*10:.0f} to "
                     f"{STANDOFF_BAND_CM[1]*10:.0f} mm. This band is the range of an "
                     "unknown geometric parameter and has no statistical meaning",
                     "ENVELOPE", pct - lo, hi - pct))
    out = C.RESULTS_DIR / "trapping_channels.csv"
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["quantity", "key", "value", "err", "err_lo", "err_hi",
                    "err_kind", "unit", "status"])
        for row in rows:
            q, k, v, e, ek, u, st = row[:7]
            lo, hi = (row[7], row[8]) if len(row) > 7 else ("", "")
            w.writerow([q, k, f"{v:.6g}", (f"{e:.4g}" if e != "" else ""),
                        (f"{lo:.4g}" if lo != "" else ""),
                        (f"{hi:.4g}" if hi != "" else ""), ek, u, st])
    print()
    print(f"  wrote {os.path.relpath(out, C.REPO_ROOT)} ({len(rows)} rows)")
    print()
    print("=" * 78)
    print("ENVELOPE where tagged. The table carries its own status column.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
