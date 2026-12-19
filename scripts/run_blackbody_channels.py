#!/usr/bin/env python3
"""Compute the blackbody-radiation channels of a 400 K vapor cell and write blackbody_channels.csv.

The cell runs at 70 to 130 C, so it sits inside its own blackbody field. The script answers
two questions with different answers:

  (a) Does blackbody light re-drive 5P to 6S on the 1324 and 1367 nm cascade legs, as trapped
      light does?
  (b) Does it affect the detected 795 nm fluorescence?

One number sets every answer. At 403 K the blackbody photon spectrum peaks near 9.1 um, and
every line in this cascade lies between 0.79 and 2.8 um. The occupation number goes as
exp(-h nu / kT), so a factor of nine in wavelength is a factor of 1e-12 in photons.

  (a) No, by twelve orders of magnitude. The occupation numbers are 2.0e-12 at 1324 nm and
      4.6e-12 at 1367 nm, so blackbody light drives 5P to 6S at 7.4e-6 and 3.3e-5 per second.
      The trapped-infrared halo of run_trapping_channels.py re-excites at about 1.9e3 per
      second, so blackbody light is 1e-8 of a channel that is itself one percent.

  (b) No, for a different reason in each direction. Stimulated emission on D1 runs at
      1.2e-12 per second against a 28 ns lifetime. The blackbody background at the detector
      is bounded by the photocathode's red edge and not by the 50 dB of 795 nm filtering. The
      tube is an R636-10 in a Thorlabs PXT1/M housing. The attribution comes from Nieddu 2019
      on a different bench and was reconciled with the photograph taken during the campaign
      (see APPARATUS.md). The result does not rest on it: a GaAs response ends near 900 nm,
      and any photocathode whose red edge is below a couple of microns is blind to a 9.1 um
      peak. In the band the cathode can respond to, the whole cell wall emits 3.0e3 photons
      per second at 70 C and 3.6e6 at 130 C, before any collection solid angle and before
      the filters. That is a per-mille background at the hottest point at most. It is flat in
      laser frequency, and the fits carry a free baseline per trace. The measured shot-noise
      coefficient is flat from 70 to 130 C, which a background growing by three orders of
      magnitude would have broken.

Two effects are not negligible.

  1. The one relevant blackbody channel is 6S to 6P, at 2.73 and 2.79 um, where the
     occupation number is 2e-6 and not 2e-12 because those lines sit much closer to the
     blackbody peak. It transfers out of 6S at about 32 per second at 130 C against a natural
     decay of 2.19e7 per second, a leak of 1.5 parts per million out of the detected cascade.
     It is negligible here. It rises steeply with temperature, which matters for a 150 to
     170 C extension.

  2. The blackbody AC Stark shift is hundreds of hertz and not the ~1 Hz the ground state
     alone would give, because the differential polarizability is 5171 minus 318 a.u. and
     because the 6S resonances sit inside the blackbody band. It is computed by integrating
     the dynamic polarizabilities of this package over the Planck spectrum. It shifts the
     line and does not broaden it, so it does not affect beta_self. It is a T^4 systematic
     on the line center, which is the observable of a fixed-lock session.

Consistency check. The long-wavelength limit of the integration reproduces alpha_5s = 318.3
and alpha_6s = 5171.1 a.u., against the tabulated alpha_5s_static = 318.28 and
alpha_6s_static = 5167.0 of results/polarizability.csv. The first value is validated against
Holmgren 2010 and the second is calibrated to the value of the Safronova group. The
integration is therefore a consistency check of the polarizability module with itself.

Status. The occupation numbers and rates are exact given the line data. The detector
background is ENVELOPE: it uses the nominal cell size of 25 by 100 mm and no collection solid
angle, so it is an upper bound. The shift is a converged principal value through the two 6S
to 6P poles. Its error bar is the tabulated alpha_6s_static band, read from
results/polarizability.csv and carried through.

Writes results/blackbody_channels.csv, with its own status and err_kind columns. Reads
results/polarizability.csv, so it runs after run_polarizability.py. Run time about 4 s.

    python scripts/run_blackbody_channels.py
"""
from __future__ import annotations

import csv
import os
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s.constants import TAU_5P12_S, TAU_6S_S  # noqa: E402
from rb5s6s.polarizability import (E_6S_CM, LINES_6S, alpha_5s,  # noqa: E402
                                   alpha_6s)

H = 6.62607015e-34
KB = 1.380649e-23
CL = 2.99792458e8
# Displacement constants, wavelength times temperature at the peak. The two differ because
# photon number is energy divided by h nu, which shifts the maximum.
WIEN_ENERGY_UM_K = 2897.8          # energy per unit wavelength
PHOTON_PEAK_UM_K = 3669.7          # photon number per unit wavelength
EPS0 = 8.8541878128e-12
A0 = 5.29177210903e-11
E_C = 1.602176634e-19
HBAR = 1.054571817e-34
LAM_D1_M = 794.979e-9
CELL_D_M, CELL_L_M = 0.025, 0.100      # nominal, 10 percent, see APPARATUS.md
# GaAs response of the R636-10 in its PXT1/M housing. The tube attribution is assumed
# (it comes from Nieddu 2019, a different bench, and APPARATUS.md records how it was
# reconciled with the photograph taken during the campaign). The band is taken from the
# datasheet and not checked against it. Neither matters: any cathode whose red edge is
# below a couple of microns is blind to a 9.1 um peak, so widening this band by an
# octave, or changing the tube, changes nothing below.
CATHODE_NM = (300.0, 900.0)
# The 6S to 6P resonances sit inside the 403 K blackbody band, so the shift integral
# runs through two poles and needs a principal value. The poles are 2.16 percent apart
# in frequency. A symmetric window wider than about one percent merges them, and the
# pairing center is then the midpoint of the merged window and not a pole, which is not
# a principal value. The result is stable to the last printed digit from 0.2 to 1.0
# percent.
POLE_CM = (23715.081, 23792.591)       # 6P1/2 and 6P3/2, NIST ASD
POLE_HALF_WIDTH = 0.005                # fraction of the pole frequency


def nbar(lam_m: float, t_k: float) -> float:
    """Planck occupation number of one mode at this wavelength."""
    x = H * CL / (lam_m * KB * t_k)
    return 1.0 / math.expm1(x) if x < 700.0 else 0.0


def einstein_a(lam_m: float, d_au: float, g_upper: float = 2.0) -> float:
    """Einstein A of a decay with reduced dipole element `d_au`, divided by 2J+1 of the upper level.

    `g_upper` is 2 for a decay out of 6S1/2, 2 for 6P1/2 and 4 for 6P3/2.
    """
    omega = 2.0 * math.pi * CL / lam_m
    d = d_au * E_C * A0
    return omega ** 3 * d ** 2 / (3.0 * math.pi * EPS0 * HBAR * CL ** 3 * g_upper)


#: The two 6P levels, 6P1/2 below 6P3/2 (NIST ASD energies), with their reduced dipole
#: elements to 6S1/2 (Safronova and Safronova 2011) and their 2J+1.
LEVELS_6P = ((23715.081, 9.72, "6P1/2", 2.0), (23792.591, 13.645, "6P3/2", 4.0))


def transfer_6s_to_6p(t_k: float) -> tuple:
    """Return (total, legs): the blackbody transfer out of 6S1/2 into the two 6P levels at `t_k`.

    `total` is in 1/s. `legs` lists, per level, (name, wavelength in m, A(6P_J -> 6S1/2),
    Planck occupation, upward rate), the upward rate being nbar A g(6P_J) / g(6S1/2).
    The coefficients reproduce Table III of Safronova and Safronova 2011, 4.402e6 and
    4.625e6 /s, to 0.02 percent. The total is 31.97 /s at 130 C.
    """
    legs, total = [], 0.0
    for e_cm, d_au, name, g_up in LEVELS_6P:
        lam = 1e7 / (e_cm - E_6S_CM) * 1e-9
        a = einstein_a(lam, d_au, g_upper=g_up)
        n = nbar(lam, t_k)
        rate = n * a * g_up / 2.0
        legs.append((name, lam, a, n, rate))
        total += rate
    return total, legs


def photon_exitance(t_k: float, lo_nm: float, hi_nm: float,
                    n: int = 40000) -> float:
    """Photons per second per m^2 into the hemisphere, band-limited."""
    lo, hi = lo_nm * 1e-9, hi_nm * 1e-9
    step = (hi - lo) / n
    tot = 0.0
    for i in range(n):
        lam = lo + (i + 0.5) * step
        x = H * CL / (lam * KB * t_k)
        if x > 700.0:
            continue
        tot += 2.0 * math.pi * CL / lam ** 4 / math.expm1(x) * step
    return tot


def _shift_integrand(nu: float, t_k: float) -> float:
    """d(shift)/d(nu) in Hz per Hz, in the convention dE = -(1/2) alpha <E^2>."""
    x = H * nu / (KB * t_k)
    if nu <= 0.0 or x > 700.0:
        return 0.0
    e2 = 8.0 * math.pi * H * nu ** 3 / CL ** 3 / math.expm1(x) / EPS0
    lam_nm = CL / nu * 1e9
    d_alpha = (alpha_6s(lam_nm) - alpha_5s(lam_nm)) * 4.0 * math.pi * EPS0 * A0 ** 3
    return -0.5 * d_alpha * e2 / H


def _nonresonant_shift_hz(t_k: float, lam_min_m: float = 3.2e-6,
                          n: int = 8000) -> float:
    """The same integral with the resonances excluded.

    It is used to compare the principal value against it, which gives the size of the
    resonant contribution.
    """
    lo, hi = 1e11, CL / lam_min_m
    step = (hi - lo) / n
    return sum(_shift_integrand(lo + (k + 0.5) * step, t_k)
               for k in range(n)) * step


def bbr_shift_hz(t_k: float, half_width: float = POLE_HALF_WIDTH,
                 n_sym: int = 3000, n_reg: int = 5000) -> float:
    """Differential 5S to 6S blackbody shift, transition axis, in Hz.

    The integral is a principal value. Away from the poles it is ordinary quadrature.
    Across each pole the integrand is sampled in pairs equidistant on either side of
    the pole, so the divergent halves cancel.

    A uniform grid run through the poles varies by about 10 Hz with the position of
    the grid points relative to the poles. Excluding the resonances by cutting the
    band at 3.2 um leaves a residue that is not quantified. Pairing symmetrically
    with windows wide enough to merge the two poles centers the pairing on the
    midpoint between them and not on a pole. A narrow window about each pole is
    stable to the last printed digit from 0.2 to 1.0 percent, while the merged
    window moves by 10 Hz over the same range.

    The resonances contribute -0.33 Hz at 70 C and -2.44 Hz at 130 C.
    """
    poles = sorted(CL * (e - E_6S_CM) * 100.0 for e in POLE_CM)
    wins = [(p * (1 - half_width), p * (1 + half_width)) for p in poles]
    if wins[0][1] >= wins[1][0]:
        raise ValueError("windows merged: the pairing center would not be a pole")
    lo, hi = 1e11, 2.5e14
    tot = 0.0
    for a, b in ((lo, wins[0][0]), (wins[0][1], wins[1][0]), (wins[1][1], hi)):
        step = (b - a) / n_reg
        tot += sum(_shift_integrand(a + (k + 0.5) * step, t_k)
                   for k in range(n_reg)) * step
    for p, (a, b) in zip(poles, wins):
        step = (b - a) / (2 * n_sym)
        for k in range(n_sym):
            d = (k + 0.5) * step
            tot += (_shift_integrand(p - d, t_k)
                    + _shift_integrand(p + d, t_k)) * step
    return tot


def alpha6s_fractional_band() -> float:
    """Half-width of the tabulated alpha_6s_static band, as a fraction.

    The band is read from results/polarizability.csv, which holds the static
    polarizabilities and their Monte Carlo bands. The blackbody shift is linear in the
    differential polarizability, so this fraction carries over to it directly.
    """
    path = C.RESULTS_DIR / "polarizability.csv"
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            if row["quantity"] == "alpha_6s_static":
                v = float(row["value"])
                lo, hi = float(row["err_lo16"]), float(row["err_hi84"])
                return 0.5 * (hi - lo) / v
    raise KeyError("alpha_6s_static not in polarizability.csv")


def main() -> int:
    print("=" * 78)
    print("Wavelengths of the cascade and the blackbody spectrum")
    # The photon number per unit wavelength peaks at hc/k divided by 3.9207, which is
    # 3669.7 um K. The familiar Wien value of 2897.8 um K is the peak of the energy
    # spectrum. No rate below uses either, since every rate comes from h nu / k T line
    # by line.
    print(f"  the blackbody photon spectrum at 130 C peaks near "
          f"{PHOTON_PEAK_UM_K/403.15:.1f} um "
          f"(the energy spectrum peaks at {WIEN_ENERGY_UM_K/403.15:.1f} um)")
    print("  every line of this cascade is between 0.79 and 2.8 um")
    print()
    print("Photon occupation numbers and the rates that they drive at 130 C")
    print(f"  {'transition':>18} {'lambda':>10} {'hv/kT':>7} {'nbar':>11} "
          f"{'A (/s)':>10} {'nbar*A':>11}")
    legs = []
    for (e_cm, d_au, _), name in zip(LINES_6S[:2], ("6S -> 5P1/2", "6S -> 5P3/2")):
        lam = 1e7 / (E_6S_CM - e_cm) * 1e-9
        a = einstein_a(lam, d_au)
        n = nbar(lam, 403.15)
        legs.append((name, lam, a, n))
        print(f"  {name:>18} {lam*1e9:9.1f}n {H*CL/(lam*KB*403.15):7.2f} "
              f"{n:11.3e} {a:10.3e} {n*a:11.3e}")
    a_d1 = 1.0 / TAU_5P12_S
    n_d1 = nbar(LAM_D1_M, 403.15)
    print(f"  {'5P1/2 -> 5S (D1)':>18} {LAM_D1_M*1e9:9.1f}n "
          f"{H*CL/(LAM_D1_M*KB*403.15):7.2f} {n_d1:11.3e} {a_d1:10.3e} "
          f"{n_d1*a_d1:11.3e}")
    up, legs_6p = transfer_6s_to_6p(403.15)
    for name, lam, a, n, rate in legs_6p:
        print(f"  {'6S -> ' + name:>18} {lam*1e6:8.2f}um {H*CL/(lam*KB*403.15):7.2f} "
              f"{n:11.3e} {a:10.3e} {rate:11.3e}")

    print()
    print("(a) Excitation of 5P to 6S by blackbody light")
    for (name, _, a, n), g5 in zip(legs, (2.0, 4.0)):       # upward from 5P_J: g(6S1/2) / g(5P_J), 1 and 1/2
        print(f"    {name.replace('6S ->', '')} upward: {n*a*2.0/g5:.3e} /s")
    print("    the trapped-infrared halo does it at about 1.9e3 /s "
          "(run_trapping_channels.py, 1.07 percent of the primary rate)")
    print(f"    natural 6S decay for scale: {1.0/TAU_6S_S:.3e} /s")

    print()
    print("    The one relevant blackbody channel is 6S to 6P, because 2.7 um lies")
    print(f"    near the blackbody peak where 1.3 um does not: {up:.1f} /s out")
    print(f"    of 6S, which is {up*TAU_6S_S*1e6:.1f} parts per million of the")
    print("    natural decay. It is negligible here and grows with temperature, which")
    print("    matters for a 150 to 170 C extension.")

    print()
    print("(b) Blackbody background in the 795 nm signal. The photocathode limits the")
    print("    background and not the filters. The R636-10 in its")
    print("    PXT1/M housing is GaAs and stops near "
          f"{CATHODE_NM[1]:.0f} nm, so it cannot")
    print("    see the 9.1 um peak whatever the 50 dB of filtering does. The")
    print("    tube attribution is assumed, and it does not matter: no")
    print("    photocathode responds at 9 um.")
    area = math.pi * CELL_D_M * CELL_L_M + 2.0 * math.pi * (CELL_D_M / 2) ** 2
    print()
    print(f"    cell inner area {area*1e4:.1f} cm^2, whole-wall emission, no")
    print("    collection solid angle applied, so an upper bound:")
    print(f"      {'T':>6} {'in 300-900 nm':>16} {'in 780-810 nm':>16}")
    for t_c in (70.0, 130.0):
        wide = photon_exitance(t_c + 273.15, *CATHODE_NM) * area
        narrow = photon_exitance(t_c + 273.15, 780.0, 810.0) * area
        print(f"      {t_c:5.0f}C {wide:16.3e} {narrow:16.3e}   photons/s")
    print("    against a signal of order 1e5 to 1e6 detected photons per second")
    print("    on a peak. It is also flat in laser frequency, so it enters the")
    print("    free per-trace baseline and not the lineshape. The measured")
    print("    shot-noise coefficient is flat from 70 to 130 C, which is an")
    print("    empirical bound on it.")

    print()
    print("Light shift of the line by the blackbody field")
    print(f"  alpha_5s at the long-wavelength limit {alpha_5s(1e5):.1f} a.u. and "
          f"alpha_6s {alpha_6s(1e5):.1f},")
    print("  reproducing the tabulated alpha_5s_static 318.28 and")
    print("  alpha_6s_static 5167.0 of results/polarizability.csv. The")
    print("  differential is sixteen times the ground-state value, and this")
    print("  integration is consistent with the tabulated static values.")
    print()
    print(f"  {'T':>6} {'shift (Hz)':>12} {'vs the 5.25 MHz line':>22}")
    ref = None
    for t_c in (70.0, 90.0, 110.0, 130.0):
        s = bbr_shift_hz(t_c + 273.15)
        ref = s if ref is None else ref
        print(f"  {t_c:5.0f}C {s:12.2f} {abs(s)/5.25e6:22.2e}")
    swing = bbr_shift_hz(403.15) - bbr_shift_hz(343.15)
    print()
    print(f"  Across the sweep the shift moves {swing:+.1f} Hz, and it moves as")
    print("  T^4 through the field and faster through the resonances. It is a")
    print("  principal value through the two 6S to 6P poles at 2.73 and 2.79 um,")
    print("  paired about each pole separately because they are only 2.16 percent")
    print("  apart and a wider window merges them. It is stable to the last")
    print("  digit from a 0.2 to a 1.0 percent window. Relative to excluding the")
    print("  resonances by cutting the band at 3.2 um, they contribute")
    print(f"  {bbr_shift_hz(343.15) - _nonresonant_shift_hz(343.15):+.2f} Hz at "
          f"70 C and {bbr_shift_hz(403.15) - _nonresonant_shift_hz(403.15):+.2f} "
          "Hz at 130 C. A grid straddling the poles")
    print("  varies by about 10 Hz, which is a grid effect.")
    print()
    print("  It shifts the line and does not broaden it, so it does not affect")
    print("  beta_self, which is read from widths. It is quoted for the fixed-lock")
    print("  session, where the center is the observable and the T^4 systematic")
    print("  on it matters.")
    frac = alpha6s_fractional_band()
    rows = [("nbar", "1324nm", legs[0][3], "", "",
             "Planck occupation number at 130 C", "DIAGNOSTIC"),
            ("nbar", "1367nm", legs[1][3], "", "",
             "Planck occupation number at 130 C", "DIAGNOSTIC"),
            ("nbar", "795nm", n_d1, "", "",
             "Planck occupation number at 130 C, the detected line",
             "DIAGNOSTIC"),
            ("bbr_reexcitation", "5P3/2_to_6S", legs[1][3] * legs[1][2] * 0.5,
             "", "", "per second at 130 C, the larger of the two legs. Re-excitation by "
             "trapped infrared photons has a rate of about 1.9e3 per second",
             "DIAGNOSTIC"),
            ("bbr_transfer", "6S_to_6P", up, "", "",
             "per second at 130 C, summed over both fine-structure levels, "
             "the largest blackbody channel out of 6S", "DIAGNOSTIC")]
    for t_c in (70.0, 90.0, 110.0, 130.0):
        sh = bbr_shift_hz(t_c + 273.15)
        rows.append(("bbr_stark_shift", f"T{int(t_c)}C", sh, abs(sh) * frac,
                     "polarizability",
                     "Hz on the transition axis, principal value through the "
                     "6S to 6P poles. err is the tabulated uncertainty of "
                     "alpha_6s_static, propagated", "ENVELOPE"))
    for t_c in (70.0, 130.0):
        rows.append(("bbr_detector_background", f"T{int(t_c)}C",
                     photon_exitance(t_c + 273.15, *CATHODE_NM) * area, "", "",
                     "photons per second from the whole cell wall in the band "
                     "the photocathode can respond to, before any collection "
                     "solid angle, so an upper bound", "ENVELOPE"))
    out = C.RESULTS_DIR / "blackbody_channels.csv"
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["quantity", "key", "value", "err", "err_kind", "unit",
                    "status"])
        for q, k, v, e, ek, u, st in rows:
            w.writerow([q, k, f"{v:.6g}", (f"{e:.4g}" if e != "" else ""),
                        ek, u, st])
    print()
    print(f"  wrote {os.path.relpath(out, C.REPO_ROOT)} ({len(rows)} rows)")
    print()
    print("=" * 78)
    print("Each row of the table has a status.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
