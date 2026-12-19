#!/usr/bin/env python3
"""Identifiability of the collisional and laser widths at one condition, and
results/kernel_identifiability.csv.

The script asks whether one condition of the 2025 dataset can separate the laser contribution to
the linewidth from the collisional one, for a Gaussian and for a Lorentzian laser line shape.

Analytic result. The line model builds

    homog = gamma_nat + gamma_coll          # a Lorentzian
    prof  = lorentzian(g, homog) broadened by lk   # lk = the laser line shape

and two Lorentzian broadenings of FWHM a and b combine into one Lorentzian of FWHM a + b. With a
Lorentzian laser line shape the profile at a fixed condition therefore depends on gamma_coll and
sigma_laser only through their sum. The direction (1, -1)/sqrt(2) is an exact null direction, for
every trace, temperature and power. A fit with a Lorentzian laser line shape has one shape
parameter where a fit with a Gaussian one has two, so a comparison of the two fits by their chi2
favors the Gaussian by construction.

The script computes the following.

  1. Jacobian at a fixed condition. The numerical derivatives of the profile with respect to
     gamma_coll and sigma_laser for each laser line shape, their correlation and the singular
     values of the two-column Jacobian. For the Lorentzian the second singular value is at the
     level of the numerical noise, and for the Gaussian it is not. The Gaussian case is the
     control: a calculation that reported a degeneracy for both would measure its own round-off.

  2. Direct test of the sum. gamma_coll and sigma_laser are moved by the same amount in opposite
     directions, which keeps their sum fixed, and in the same direction, which changes it.

  3. The model with a Gaussian laser width and an additional Lorentzian width gamma_l. At a
     fixed condition gamma_l and gamma_coll are exactly degenerate.

  4. Fisher matrix with the transit width free. The temperature series separates the collisional
     slope from a density-independent intercept

         Gamma_intercept = Gamma_laser,L + Gamma_transit + Gamma_residual

     A matrix computed with the transit width fixed can be well conditioned for a fit that is
     degenerate once the transit width is free. The script computes both and reports the
     smallest singular value and its direction.

The derivatives are taken at the fitted gamma_coll and sigma_laser of the 4121 line at 130 C and
225 mW in results/linefit_conditions.csv, with the transit width at that temperature. The script
fits no data. It runs in seconds.

    python scripts/run_kernel_identifiability.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C                       # noqa: E402
from rb5s6s.lineshape import composite_profile
from rb5s6s.linefit import transit_fwhm_at_T          # noqa: E402

OUT = C.RESULTS_DIR / "kernel_identifiability.csv"

# The derivatives are taken at the fitted widths of the 4121 line at 130 C and 225 mW in
# results/linefit_conditions.csv.
NU = np.linspace(-8.0, 8.0, 801)          # MHz about the line center
EXPANSION_ROW = ("p_sweep", "4121", "130", "225")   # role, peak, T (C), P (mW)


def _expansion_point() -> tuple[float, float]:
    """Return (gamma_coll, sigma_laser) in MHz of EXPANSION_ROW in linefit_conditions.csv."""
    path = C.RESULTS_DIR / "linefit_conditions.csv"
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if (r["role"], r["peak"], r["T"], r["P"]) == EXPANSION_ROW:
                return float(r["gamma_coll"]), float(r["sigma_laser"])
    raise KeyError(f"{path} has no row {EXPANSION_ROW}")


GAMMA_COLL, SIGMA_LASER = _expansion_point()   # MHz, fitted values of that row
TRANSIT = transit_fwhm_at_T(float(EXPANSION_ROW[2]), C.TRANSIT_FWHM_ASSUMED_MHZ)  # MHz
REL_STEP = 1e-4


def _profile(gamma_coll, sigma_laser, transit_fwhm, kind):
    """Return the composite profile of the package, interpolated onto the common grid NU.

    `composite_profile` returns its own grid, whose step is set by the narrowest component, so a
    change of a width can move the grid as well as the profile. The interpolation onto one fixed
    grid removes this from the finite difference. It does not remove the round-off that the
    interpolation adds, which is why the Gaussian case serves as a control.
    """
    g, prof = composite_profile(gamma_coll, sigma_laser, transit_fwhm, kind)
    return np.interp(NU, g, prof)


def _column(kind, which, gc, sl, tr):
    """Central-difference derivative of the profile with respect to one parameter."""
    base = {"gamma_coll": gc, "sigma_laser": sl, "transit_fwhm": tr}
    h = REL_STEP * max(base[which], 1e-3)
    up, dn = dict(base), dict(base)
    up[which] += h
    dn[which] -= h
    return (_profile(up["gamma_coll"], up["sigma_laser"], up["transit_fwhm"], kind)
            - _profile(dn["gamma_coll"], dn["sigma_laser"], dn["transit_fwhm"], kind)) / (2 * h)


def _pin(v):
    """Return the singular vector with its largest component positive.

    LAPACK may return either sign of a singular vector. A direction and its negative are the same
    direction, so the sign is fixed before the value is written.
    """
    v = np.asarray(v, float)
    return v if v[int(np.argmax(np.abs(v)))] >= 0 else -v


def main() -> int:
    rows = []

    # --- 1. Jacobian of the two widths at a fixed condition, for both laser line shapes ---
    for kind in ("gaussian", "lorentzian"):
        jg = _column(kind, "gamma_coll", GAMMA_COLL, SIGMA_LASER, TRANSIT)
        jl = _column(kind, "sigma_laser", GAMMA_COLL, SIGMA_LASER, TRANSIT)
        J = np.column_stack([jg, jl])
        corr = float(np.corrcoef(jg, jl)[0, 1])
        sv = np.linalg.svd(J, compute_uv=False)
        ratio = float(sv[1] / sv[0])
        # the least constrained direction: the right singular vector of the smallest singular value
        v = _pin(np.linalg.svd(J, full_matrices=False)[2][-1])
        rows.append(dict(
            block="fixed_condition_jacobian", kind=kind,
            corr_gamma_sigma=f"{corr:.10f}",
            sv_ratio=f"{ratio:.3e}",
            null_dir_gamma=f"{v[0]:+.6f}", null_dir_sigma=f"{v[1]:+.6f}",
            note=("components of the least constrained direction on (gamma_coll, sigma_laser). "
                  f"Components of magnitude 1/sqrt(2) = {1/np.sqrt(2):.4f} with opposite signs mean "
                  "that only the sum of the two widths is constrained"),
            status="DIAGNOSTIC"))

    # --- 2. direct test without finite differences -------------------------
    # The singular values above divide by a step, so their floor is set by the interpolation.
    # This test moves gamma_coll and sigma_laser in opposite directions by the same amount, which
    # keeps their sum fixed. If the profile depends on the sum alone, the line does not change.
    # The control is the move in the same direction, which changes the sum and the line for both
    # line shapes.
    D = 0.05  # MHz
    for kind in ("gaussian", "lorentzian"):
        base = _profile(GAMMA_COLL, SIGMA_LASER, TRANSIT, kind)
        scale = float(np.max(np.abs(base)))
        opp = _profile(GAMMA_COLL + D, SIGMA_LASER - D, TRANSIT, kind)
        same = _profile(GAMMA_COLL + D, SIGMA_LASER + D, TRANSIT, kind)
        r_opp = float(np.max(np.abs(opp - base)) / scale)
        r_same = float(np.max(np.abs(same - base)) / scale)
        rows.append(dict(
            block="sum_invariance", kind=kind,
            corr_gamma_sigma="",
            sv_ratio=f"{r_opp / r_same:.3e}",
            null_dir_gamma=f"{r_opp:.3e}", null_dir_sigma=f"{r_same:.3e}",
            note=(f"a move of 0.05 MHz that keeps the sum of the two widths fixed changes the "
                  f"line by {r_opp:.2e} of its peak, and a move that changes the sum by "
                  f"{r_same:.2e}. The last two columns hold these two values and sv_ratio "
                  f"their ratio"),
            status="DIAGNOSTIC"))

    # --- 3. Gaussian laser width with an additional Lorentzian width --------
    # The blocks above treat a purely Gaussian and a purely Lorentzian laser line shape. This
    # block adds a Lorentzian width gamma_l to the Gaussian one (the gamma_l argument of
    # composite_profile) and tests whether gamma_l is identifiable beside gamma_coll. The two
    # limits below compare the profile with the purely Gaussian and purely Lorentzian ones.
    def _mixed(gamma_coll, sigma_g, gamma_l, transit_fwhm):
        """Return the profile with both widths on the common grid NU."""
        g, prof = composite_profile(gamma_coll, sigma_g, transit_fwhm,
                                    "gaussian", gamma_l=gamma_l)
        return np.interp(NU, g, prof)

    for limit, kind, args in (
            ("gamma_L->0", "gaussian", (GAMMA_COLL, SIGMA_LASER, 0.0, TRANSIT)),
            ("sigma_G->0", "lorentzian", (GAMMA_COLL, 0.0, SIGMA_LASER, TRANSIT))):
        mine = _mixed(*args)
        theirs = _profile(GAMMA_COLL, SIGMA_LASER, TRANSIT, kind)
        dev = float(np.max(np.abs(mine - theirs)) / np.max(np.abs(theirs)))
        rows.append(dict(
            block="mixed_model_validation", kind=limit,
            corr_gamma_sigma="", sv_ratio=f"{dev:.3e}",
            null_dir_gamma="", null_dir_sigma="",
            note=("largest difference, as a fraction of the peak, between the profile with both "
                  "widths in this limit and the profile with one laser line shape (column "
                  f"sv_ratio): {'they agree' if dev < 1e-3 else 'they disagree'}"),
            status="DIAGNOSTIC"))

    # Four-parameter Jacobian. gamma_coll and gamma_l enter the same Lorentzian sum, so their
    # columns are identical and the pair is degenerate at a fixed condition for any Gaussian
    # width. A series of densities separates them, because gamma_coll scales with the density and
    # gamma_l does not. A matrix at one condition cannot show this.
    P = ("gamma_coll", "sigma_g", "gamma_l", "transit")
    base_vals = dict(gamma_coll=GAMMA_COLL, sigma_g=SIGMA_LASER,
                     gamma_l=0.10, transit=TRANSIT)
    cols = []
    for name in P:
        h = REL_STEP * max(base_vals[name], 1e-3)
        up, dn = dict(base_vals), dict(base_vals)
        up[name] += h
        dn[name] -= h
        cols.append((_mixed(up["gamma_coll"], up["sigma_g"], up["gamma_l"], up["transit"])
                     - _mixed(dn["gamma_coll"], dn["sigma_g"], dn["gamma_l"], dn["transit"])) / (2 * h))
    J = np.column_stack(cols)
    sv = np.linalg.svd(J, compute_uv=False)
    Vt = np.linalg.svd(J, full_matrices=False)[2]
    v = _pin(Vt[-1])
    rows.append(dict(
        block="mixed_model_jacobian", kind="G+L",
        corr_gamma_sigma=f"{float(np.corrcoef(cols[0], cols[2])[0, 1]):.10f}",
        sv_ratio=f"{float(sv[-1] / sv[0]):.3e}",
        null_dir_gamma=f"{v[0]:+.6f}", null_dir_sigma=f"{v[2]:+.6f}",
        note=("four parameters (gamma_coll, sigma_G, gamma_l, transit width) at one condition. "
              "The correlation and the direction refer to gamma_coll and gamma_l"),
        status="DIAGNOSTIC"))

    # --- 4. singular values with the transit width fixed and free ------------
    # Three parameters: gamma_coll, the laser width and the transit width. The case with the
    # transit width fixed is written beside the case with the transit width free.
    for kind in ("gaussian", "lorentzian"):
        cols = {p: _column(kind, p, GAMMA_COLL, SIGMA_LASER, TRANSIT)
                for p in ("gamma_coll", "sigma_laser", "transit_fwhm")}
        for label, params in (("transit_fixed", ("gamma_coll", "sigma_laser")),
                              ("transit_free", ("gamma_coll", "sigma_laser", "transit_fwhm"))):
            J = np.column_stack([cols[p] for p in params])
            U, sv, Vt = np.linalg.svd(J, full_matrices=False)
            ratio = float(sv[-1] / sv[0])
            v = _pin(Vt[-1])
            # component of the least constrained direction on the laser width
            i_laser = params.index("sigma_laser")
            i_gamma = params.index("gamma_coll")
            rows.append(dict(
                block=f"fisher_{label}", kind=kind,
                corr_gamma_sigma="",
                sv_ratio=f"{ratio:.3e}",
                null_dir_gamma=f"{v[i_gamma]:+.6f}", null_dir_sigma=f"{v[i_laser]:+.6f}",
                note=(f"{len(params)} parameters. The least constrained direction has the "
                      f"component {abs(v[i_laser]):.4f} on the laser width"),
                status="DIAGNOSTIC"))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()),
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    for r in rows:
        print(f"{r['block']:<26} {r['kind']:<11} sv_ratio={r['sv_ratio']}  {r['note']}")
    print(f"\nwrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
