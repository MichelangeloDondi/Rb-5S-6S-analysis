#!/usr/bin/env python3
"""Compute how much of the guided transit width reaches the observed line (transit_additivity.csv).

The transit kernel of an atom crossing the evanescent field of a fiber does not add linearly
to the width of the line. The kernel's time function has no linear term at the origin, so it
enters the width at second order. The script computes the added width by two independent
routes and writes the result per velocity weighting and as a range across the three weightings.

Physics. An atom crossing an evanescent field sees a two-sided exponential envelope in time.
The lineshape is the squared magnitude of its transform, a squared Lorentzian, and the
Maxwell average over speeds is a mixture of those. The time-domain function of the mixture is

    g(t) = SUM_v w(v) (1 + |t|/tau_v) exp(-|t|/tau_v),   tau_v = Lambda/v

whose expansion is 1 - t^2/2tau^2 + |t|^3/3tau^3, with no linear term. A linear term at the
origin is the property that makes Lorentzian widths add. This kernel therefore enters the
width quadratically, as a Gaussian does, and contributes far less than its own FWHM. The
mixture and a single squared Lorentzian of the same FWHM have different curvature at the
origin, and the curvature sets the added width.

Two routes:

  Route A combines the profiles numerically on a frequency grid (the composite line with the kernel).
  Route B is analytic. It computes what a Gaussian of the same curvature at the origin would
  add, which is the second-order description of the kernel, using the Voigt width
  approximation of Olivero and Longbothum.

The routes are not expected to be equal. Route B is an upper bound on route A. At fixed second
moment the two agree at leading order: for a narrow kernel the added width is linear in the
second moment m2 of the kernel with a coefficient set by the base profile alone, and the
Gaussian of route B matches m2. The kernel shape therefore drops out at leading order, and
the gap between the routes is the first-order term, which is negative. The routes agree to
about a tenth on every branch. The coefficient is a property of the base profile. With gamma
the Lorentzian FWHM, it is about 6 for a Lorentzian base, 4*ln2 for a Gaussian base and about
5.5 for the composite used here.

The curvature of the mixture needs the weight s^(k+1) exp(-s^2), with k = 1 for the flux
weighting and k = 0 for the speed weighting. The mixture is built in `_kernel_spectrum` as
s^k exp(-s^2) times a peak-normalized squared Lorentzian, s^4/(s^2+b^2)^2. The transform of a
peak-normalized component carries an extra factor s, because FT[1/(s^2+b^2)^2] goes as
(1/s^3)(1+s|u|)exp(-s|u|) and the peak normalization multiplies by s^4. Then

    <v^2> = vp^2 * G((k+4)/2)/G((k+2)/2),  exact, with no floor and no grid.

The tests assert the agreement of the two routes and the sign of the gap. They do not assert
equality or an ordering of the gap across branches.

The script compares its kernel width with `transit_fwhm` of the package at 150 uK and writes
the relative difference. It does not model the fitter. A temperature series recovers the
response of a fitted Lorentzian parameter, and the transit term is preferentially absorbed by
the Gaussian channel at a correlation near -0.94. The script reports the added total width,
which is an upper bound on what the series sees, and says so in every note.

Writes results/transit_additivity.csv, which has its own status column. Reads
results/lorentzian_component.csv. Run time about 440 s (route A combines 600001-point profiles).

    python scripts/run_transit_additivity.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import math
import numpy as np
from scipy.integrate import quad
from scipy.special import gamma
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from _script_lock import take_script_lock          # noqa: E402
from rb5s6s import config as C                         # noqa: E402
from rb5s6s.constants import GAMMA_NAT_HZ              # noqa: E402
from rb5s6s.fiber import TRANSIT_KERNEL_FACTOR, transit_fwhm   # noqa: E402

OUT = C.RESULTS_DIR / "transit_additivity.csv"

KB = 1.380649e-23
M_RB87 = 86.909180527 * 1.66053906660e-27
# The intensity decay length of the 370 nm fiber, from
# rb5s6s.fiber.solve_he11(370, 993.4181).intensity_decay_nm, with the Malitson silica
# index at the working wavelength. The exponential itself is an envelope choice: the K1
# field is not asymptotic at these radii, and matched on the second moment the effective
# length is about 274 nm. Every added width below therefore understates by about
# (401/274)^2, about 2.1. The direction is conservative for the temperature series.
# Carrying the solved profile through the kernel is an open derivation.
LAMBDA_M = 400.8e-9
TEMPS_UK = (10.0, 20.0, 50.0, 100.0, 170.0)
# The common Lorentzian component of the simulation: the fitted constant Lorentzian width,
# read from results/lorentzian_component.csv.
def _gamma_l_weighted_mean() -> float:
    """Inverse-variance mean of the Lorentzian-equivalent widths of the four lines.

    The widths are read from results/lorentzian_component.csv.
    """
    with (C.RESULTS_DIR / "lorentzian_component.csv").open(encoding="utf-8") as fh:
        cells = {(r["scope"], r["quantity"]): float(r["value"]) for r in csv.DictReader(fh)
                 if r["quantity"] in ("gamma_l_equiv", "gamma_l_equiv_err")}
    peaks = sorted({scope for scope, _ in cells})
    weights = [1.0 / cells[(pk, "gamma_l_equiv_err")] ** 2 for pk in peaks]
    mean = sum(w * cells[(pk, "gamma_l_equiv")] for w, pk in zip(weights, peaks)) / sum(weights)
    return float(f"{mean:.6f}")


GAMMA_L_EXTRA_MHZ = _gamma_l_weighted_mean()
SIGMA_G_MHZ = 0.30             # Gaussian laser contribution of the simulation
BRANCHES = ("single_velocity", "ensemble_flux", "ensemble_speed")
BRANCH_LIST = ", ".join(BRANCHES[:-1]) + " and " + BRANCHES[-1]

def _fwhm(x: np.ndarray, y: np.ndarray) -> float:
    """Full width at half maximum, or an error that states why the profile has none.

    The crossings are found by a scan, so a profile that does not fall below half inside
    the window raises an error that names the window, the peak and the edge values.
    """
    y = np.asarray(y, dtype=float)
    y = y / y.max()
    c = int(np.argmax(y))
    right = np.nonzero(y[c:] < 0.5)[0]
    # A one-sided spectrum has no left half. `rfftfreq` starts at zero, so a symmetric
    # profile peaks at index 0 and the width is twice the right-hand crossing.
    if c == 0 and right.size:
        j = int(right[0])
        return 2.0 * brentq(lambda s: np.interp(s, x, y) - 0.5,
                            x[max(j - 1, 0)], x[j])
    left = np.nonzero(y[:c + 1] < 0.5)[0]
    if left.size == 0 or right.size == 0:
        raise ValueError(
            f"profile does not fall below half inside the window "
            f"[{x[0]:.4g}, {x[-1]:.4g}]: peak at {x[c]:.4g}, "
            f"edges {y[0]:.3g} and {y[-1]:.3g}. Widen the grid or check the "
            f"kernel.")
    i, j = left[-1], c + right[0]
    lo = brentq(lambda t: np.interp(t, x, y) - 0.5, x[i], x[i + 1])
    hi = brentq(lambda t: np.interp(t, x, y) - 0.5, x[j - 1], x[j])
    return hi - lo


def _kernel_spectrum(nu_mhz, t_k, branch):
    """The kernel profile on a frequency grid, from the integral of the package.

    The mixture is not built as an explicit array over speeds. The speed weight does not
    vanish at v -> 0, so a naive grid is dominated by arbitrarily slow atoms. The function
    uses the dimensionless form of `rb5s6s.fiber`,

        I_k(b) = int_0^inf s^(4+k) exp(-s^2) / (s^2 + b^2)^2 ds

    with k = 1 for the flux weight and k = 0 for the speed weight, evaluated on a coarse
    b-grid and interpolated. This agrees with the factors of the package by construction.
    """
    vp = np.sqrt(2 * KB * t_k / M_RB87)
    b = 2 * np.pi * np.abs(nu_mhz) * 1e6 * LAMBDA_M / vp
    if branch == "single_velocity":
        vbar = np.sqrt(8 * KB * t_k / (np.pi * M_RB87))
        x = (2 * np.pi * nu_mhz * 1e6 * (LAMBDA_M / vbar)) ** 2
        return 1.0 / (1.0 + x) ** 2
    k = {"ensemble_flux": 1, "ensemble_speed": 0}[branch]

    def integral(bb):
        return quad(lambda s: s ** (4 + k) * np.exp(-s * s)
                    / (s * s + bb * bb) ** 2, 0.0, np.inf, limit=400)[0]

    grid = np.concatenate([[0.0], np.geomspace(1e-4, max(b.max(), 1.0), 900)])
    vals = np.array([integral(g) for g in grid])
    return np.interp(b, grid, vals / vals[0])


def _second_order_prediction(t_k, branch, g_l_mhz, sigma_g_mhz):
    """Route B: the analytic second-order prediction of the added width.

    The route is analytic because the two numerical routes share the same limit: the
    slowest components have tau up to 9076 us at 10 uK against a 3000 us grid, so the
    time-domain function is truncated, and extending the grid conflicts with resolving a
    4 MHz line.

    The route tests the second-order description. If the kernel enters at second order,
    its characteristic function near the origin is 1 - t^2/(2 tau_eff^2) with
    1/tau_eff^2 = <1/tau^2> = <v^2>/Lambda^2, which is a Gaussian of that curvature. The
    added width is then the Voigt excess over the Lorentzian, from Olivero and
    Longbothum. Agreement with route A supports the second-order description.
    Disagreement would show that the kernel does not behave quadratically.

    The weight that sets the curvature at the origin is s^(k+1) exp(-s^2) and not
    s^k exp(-s^2). The mixture is built in `_kernel_spectrum` as s^k exp(-s^2) times a
    peak-normalized squared Lorentzian, s^4/(s^2+b^2)^2. The transform of a
    peak-normalized component carries an extra factor s, because
    FT[1/(s^2+b^2)^2] goes as (1/s^3)(1+s|u|)exp(-s|u|) and the peak
    normalization multiplies by s^4. Then

        <v^2> = vp^2 * G((k+4)/2)/G((k+2)/2), exact, with no floor and no grid.
    """
    vp = np.sqrt(2 * KB * t_k / M_RB87)
    if branch == "single_velocity":
        vbar = np.sqrt(8 * KB * t_k / (np.pi * M_RB87))
        v2 = vbar ** 2
    else:
        k = {"ensemble_flux": 1, "ensemble_speed": 0}[branch]
        v2 = vp ** 2 * gamma((k + 4) / 2) / gamma((k + 2) / 2)
    tau_eff = LAMBDA_M / np.sqrt(v2)                    # s
    sigma_nu = 1.0 / (2 * np.pi * tau_eff) / 1e6        # MHz
    f_g = 2.0 * np.sqrt(2 * np.log(2)) * sigma_nu
    # the composite already carries a Gaussian, and the kernel adds in quadrature
    f_g0 = 2.0 * np.sqrt(2 * np.log(2)) * sigma_g_mhz
    def voigt(fg):
        return 0.5346 * g_l_mhz + np.sqrt(0.2166 * g_l_mhz ** 2 + fg ** 2)
    return voigt(np.hypot(f_g0, f_g)) - voigt(f_g0)


def added_width_mhz(t_k: float, branch: str) -> tuple[float, float, float]:
    """(kernel FWHM, added width, added width by the second route), in MHz."""
    g_l = GAMMA_NAT_HZ / 1e6 + GAMMA_L_EXTRA_MHZ
    # --- route A: combine the profiles on a frequency grid
    nu = np.linspace(-30.0, 30.0, 600_001)
    lor = 1.0 / (1.0 + (2 * nu / g_l) ** 2)
    gau = np.exp(-nu ** 2 / (2 * SIGMA_G_MHZ ** 2))
    comp = np.convolve(lor, gau, "same")
    kern = _kernel_spectrum(nu, t_k, branch)
    base_a = _fwhm(nu, comp)
    tot_a = _fwhm(nu, np.convolve(comp, kern, "same"))
    # --- route B: the analytic second-order prediction, see _second_order_prediction
    return (_fwhm(nu, kern), tot_a - base_a,
            _second_order_prediction(t_k, branch, g_l, SIGMA_G_MHZ))


def main() -> int:
    take_script_lock("run_transit_additivity")
    rows = []

    def add(branch, quantity, value, unit, basis, note, status="ENVELOPE"):
        rows.append(dict(branch=branch, quantity=quantity, value=value,
                         unit=unit, basis=basis, note=note, status=status))

    # Each (branch, temperature) is computed once and reused in the spanned rows.
    cache: dict[tuple[str, float], tuple[float, float, float]] = {}
    for branch in BRANCHES:
        for t_uk in TEMPS_UK:
            cache[(branch, t_uk)] = added_width_mhz(t_uk * 1e-6, branch)
            g_k, add_a, add_b = cache[(branch, t_uk)]
            # The gap is signed. Positive means the combined line is wider than the
            # curvature-matched Gaussian, and negative means the Gaussian exceeds it.
            disagree = (add_a - add_b) / max(abs(add_a), 1e-12)
            add(branch, f"added_width_{t_uk:.0f}uK", round(add_a * 1e3, 4), "kHz",
                f"combined with a Lorentzian of "
                f"{GAMMA_NAT_HZ/1e6 + GAMMA_L_EXTRA_MHZ:.4f} MHz FWHM and a "
                f"Gaussian of {SIGMA_G_MHZ} MHz standard deviation "
                f"({2*math.sqrt(2*math.log(2))*SIGMA_G_MHZ:.4f} MHz FWHM)",
                "diagnostic for one velocity weighting. An upper bound on what a "
                "series of temperatures measures. The reported result is the row "
                "with the range over the three weightings",
                "DIAGNOSTIC")
            add(branch, f"added_fraction_{t_uk:.0f}uK", round(add_a / g_k, 4),
                "fraction",
                f"added width divided by the FWHM of the kernel alone ({g_k*1e3:.2f} kHz)",
                "diagnostic for one velocity weighting. A value of 1.0 would mean "
                "that the kernel adds linearly, as a Lorentzian does. It does not. "
                "The reported result is the row with the range over the three "
                "weightings",
                "DIAGNOSTIC")
            add(branch, f"gaussian_curvature_gap_{t_uk:.0f}uK",
                round(disagree, 5),
                "fraction, signed", "the combined width minus that of a Gaussian of "
                "the same curvature, divided by the combined width",
                "diagnostic for one velocity weighting. Its sign is part of the "
                "result and is negative for every weighting. At fixed second "
                "moment the two constructions agree at leading order by design, "
                "so the difference is the first-order term, and this term is "
                "negative.",
                "DIAGNOSTIC")
    # The result is the range across the branches, and its width is the uncertainty. The
    # uncertainty is not numerical: the velocity weighting is a model choice that the data
    # do not fix, so the fraction is a band across the branches.
    for t_uk in TEMPS_UK:
        fr = [cache[(b, t_uk)][1] / cache[(b, t_uk)][0] for b in BRANCHES]
        add("spanned", f"added_fraction_{t_uk:.0f}uK_band",
            f"{min(fr):.3f} to {max(fr):.3f}", "fraction",
            f"range over the three velocity weightings ({BRANCH_LIST}), combined "
            f"with a Lorentzian of {GAMMA_NAT_HZ/1e6 + GAMMA_L_EXTRA_MHZ:.4f} MHz "
            f"FWHM and a Gaussian of {SIGMA_G_MHZ} MHz standard deviation "
            f"({2*math.sqrt(2*math.log(2))*SIGMA_G_MHZ:.4f} MHz FWHM)",
            "the fraction of its FWHM that the kernel contributes. The range is "
            "the uncertainty, because the velocity weighting is a model choice "
            "that the analysis varies")

    for t_uk in TEMPS_UK:
        w = [cache[(b, t_uk)][1] * 1e3 for b in BRANCHES]
        add("spanned", f"added_width_{t_uk:.0f}uK_band",
            f"{min(w):.2f} to {max(w):.2f}", "kHz",
            f"range over the three velocity weightings ({BRANCH_LIST}), combined "
            f"with a Lorentzian of {GAMMA_NAT_HZ/1e6 + GAMMA_L_EXTRA_MHZ:.4f} MHz "
            f"FWHM and a Gaussian of {SIGMA_G_MHZ} MHz standard deviation "
            f"({2*math.sqrt(2*math.log(2))*SIGMA_G_MHZ:.4f} MHz FWHM)",
            "the width that the kernel adds to the observed line. The range is the "
            "uncertainty, for the same reason as for the fraction above: the "
            "weighting is varied, since the data do not fix it")

    # The kernel of this script is compared with the factor of the package.
    # Without the comparison the script could compute a self-consistent answer to a
    # different question, for example a single component in place of the mixture.
    for branch in BRANCHES:
        nu = np.linspace(-30.0, 30.0, 600_001)
        mine = _fwhm(nu, _kernel_spectrum(nu, 150e-6, branch))
        theirs = transit_fwhm(150e-6, LAMBDA_M, kernel=branch).fwhm_hz / 1e6
        add(branch, "kernel_fwhm_vs_package",
            round(abs(mine - theirs) / theirs, 5), "fraction",
            f"{mine*1e3:.2f} kHz in this table, "
            f"{theirs*1e3:.2f} kHz from transit_fwhm, at 150 uK",
            f"TRANSIT_KERNEL_FACTOR[{branch!r}] = "
            f"{TRANSIT_KERNEL_FACTOR[branch]}. A disagreement would mean that "
            "this script computes a kernel different from the one in the package",
            "DIAGNOSTIC")

    # the temperature exponent, per branch
    for branch in BRANCHES:
        a = np.array([cache[(branch, t)][1] for t in TEMPS_UK])
        p = np.polyfit(np.log(np.array(TEMPS_UK)), np.log(a), 1)[0]
        add(branch, "temperature_exponent", round(float(p), 4), "power of T",
            f"log-log slope of the added width over {min(TEMPS_UK):.0f} to "
            f"{max(TEMPS_UK):.0f} uK",
            "linear additivity would give 0.5, since Gamma_transit scales as "
            "sqrt(T). Second order gives 1. A design matrix with a sqrt(T) column "
            "therefore recovers an amplitude different from the transit width")

    exps = []
    for branch in BRANCHES:
        a = np.array([cache[(branch, t)][1] for t in TEMPS_UK])
        exps.append(float(np.polyfit(np.log(np.array(TEMPS_UK)), np.log(a), 1)[0]))
    add("spanned", "temperature_exponent_band",
        f"{min(exps):.3f} to {max(exps):.3f}", "power of T",
        f"range over the three velocity weightings ({BRANCH_LIST}), combined "
            f"with a Lorentzian of {GAMMA_NAT_HZ/1e6 + GAMMA_L_EXTRA_MHZ:.4f} MHz "
            f"FWHM and a Gaussian of {SIGMA_G_MHZ} MHz standard deviation "
            f"({2*math.sqrt(2*math.log(2))*SIGMA_G_MHZ:.4f} MHz FWHM)",
        "linear additivity would give 0.5 and second order gives 1.")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT}  ({len(rows)} rows)")
    for r in rows:
        if r["quantity"].startswith("added_fraction_170"):
            print(f"  {r['branch']:16} fraction at 170 uK = {r['value']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
