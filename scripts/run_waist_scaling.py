#!/usr/bin/env python3
"""Dependence of every model term on a known waist magnification (results/waist_scaling.csv).

An adjustable beam expander scales the waist at fixed power and fixed retroreflection ratio. The
terms of the forward model carry different powers of the magnification, so a fit across settings
measures the reference waist instead of assuming it. The powers are quoted in
`docs/METHODS.md`. This script computes each term from the package function that owns it and fits
the exponent back, so the table can be re-derived and a change in any of those functions shows up
as a change in the table.

The script is analytic. It uses no noise, no traces and no estimator.

Columns per magnification: the magnification, the waist, the transit FWHM, the peak light shift,
the two-photon Rabi frequency, the axial collection ratio, the second and third moments of the
ramp against those of the pure ramp at that ratio, the relative excitation cycles of one crossing,
the relative rate per atom, the relative collected signal and the relative peak height. Then one
row per term holds the fitted exponent across the scan and the exponent that the derivation
predicts.

The collected signal has a closed form. The transverse integral of I^2 equals P^2/(pi w(z)^2) and
the axial half-window L is fixed by the detector, so

    S(w0) = (2 P^2 / lambda) * arctan(L / zR),   zR = pi w0^2 / lambda.

Tightening the beam therefore gains far less than 1/w0^2, and the peak height gains still less
because the line broadens as 1/w0.

Usage: python scripts/run_waist_scaling.py [output.csv] (about 10 s).
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np

from rb5s6s import config as C_cfg
from rb5s6s import constants as C
from rb5s6s.reference_point import reference_point
from rb5s6s.hyperpolarizability import two_photon_rabi_hz
from rb5s6s.lineshape import ramp_moment_contributions
from rb5s6s.stark import stark_shift_S0_mhz

W0_REF_M = C.W0_CENTRAL_M          # the adopted waist, the reference of the scan
POWER_W = 0.225                     # the highest power of the campaign
T_C = 130.0
RHO = 0.94
MAGNIFICATIONS = (1.0, 0.625, 0.390625, 0.25)   # fractions of the anchor waist


def _session_sigma_upper() -> float:
    """Upper end of the session range: the largest per-block laser width of the campaign sessions.

    The value is read from the `sigma_laser` rows of the temperature blocks of the campaign (keys
    `camp*`) in `results/global_dataset_fit.csv`.
    """
    path = C_cfg.RESULTS_DIR / "global_dataset_fit.csv"
    with open(path, newline="", encoding="utf-8") as fh:
        vals = [float(r["value"]) for r in csv.DictReader(fh)
                if r["quantity"] == "sigma_laser" and r["key"].startswith("camp")]
    if not vals:
        raise SystemExit(f"run_waist_scaling: {path} carries no campaign sigma_laser rows")
    return max(vals)


GAMMA_COLL = reference_point()["gamma_coll"]   # collisional width at 130 C, MHz
SIGMA_LASER = _session_sigma_upper()         # upper end of the session range, MHz FWHM

# Reference values of the relative columns, from the same package functions that make the
# columns, so that no power of the magnification is entered by hand.
RABI_ANCHOR_HZ = two_photon_rabi_hz(POWER_W, W0_REF_M, RHO)
TRANSIT_ANCHOR_MHZ = C.transit_fwhm_from_w0(W0_REF_M, T_C)

PREDICTED = {"transit_fwhm_mhz": -1.0, "s0_mhz": -2.0, "rabi_hz": -2.0,
             "z_ratio": -2.0, "cycles_rel": -3.0, "rate_rel": -4.0}



def _mu3_axial(z_ratio: float, n_photon: int, n_grid: int = 600_001) -> float:
    """Third moment of the axially windowed ramp at photon order n, in units of the on-axis shift
    cubed.

    The one-photon comparison below uses it. In the transverse limit the closed forms are 0 for
    n = 1 and 1/135 of the on-axis shift cubed in magnitude for n = 2, with the sign set by
    `lineshape.RAMP_SIDE`. The axial form degenerates at `z_ratio` exactly zero, which no
    magnification reaches."""
    import numpy as np
    from rb5s6s._compat import trapezoid
    from rb5s6s.lineshape import stark_ramp_axial
    # The grid covers both sides of the line, so it does not depend on the side of the ramp
    # (lineshape.RAMP_SIDE).
    nu = np.linspace(-1.0000001, 1.0000001, 2 * n_grid - 1)
    f = stark_ramp_axial(nu, 1.0, z_ratio, n_photon=n_photon)
    a = trapezoid(f, nu)
    if not a:
        return float("nan")
    f = f / a
    m = trapezoid(nu * f, nu)
    return float(trapezoid((nu - m) ** 3 * f, nu))


def _one_over_two(z_ratio: float) -> float:
    """|mu3| of a one-photon ramp over a two-photon one at the same window."""
    a, b = abs(_mu3_axial(z_ratio, 1)), abs(_mu3_axial(z_ratio, 2))
    return a / b if b else float("nan")


def _line_fwhm(w0_m: float) -> float:
    """Full width of the composite line at this waist, in MHz.

    The transit width alone is not used. The transit is about a fifth of the line at the
    conditions of the 2025 dataset, and at tight waists the ramp of the light shift contributes
    most. Dividing the collected signal by the transit width alone would overstate how fast the
    line broadens.
    """
    from rb5s6s.lineshape import model_profile
    nu = np.linspace(-80.0, 80.0, 80001)
    y = model_profile(nu, gamma_coll=GAMMA_COLL, sigma_laser_fwhm=SIGMA_LASER,
                      transit_fwhm=C.transit_fwhm_from_w0(w0_m, T_C),
                      s0=stark_shift_S0_mhz(POWER_W, w0_m, RHO), resolve_shift=True)
    half = y.max() / 2.0
    i = np.where(y >= half)[0]
    return float(nu[i[-1]] - nu[i[0]])


def _rows() -> list[dict]:
    out = []
    for m in MAGNIFICATIONS:
        w0 = W0_REF_M * m
        z_ratio = C.collection_z_ratio(w0_m=w0)
        ramp = ramp_moment_contributions(stark_shift_S0_mhz(POWER_W, w0, RHO), z_ratio=z_ratio)
        pure = ramp_moment_contributions(stark_shift_S0_mhz(POWER_W, w0, RHO), z_ratio=0.0)
        out.append(dict(
            magnification=m,
            w0_um=w0 * 1e6,
            transit_fwhm_mhz=C.transit_fwhm_from_w0(w0, T_C),
            s0_mhz=stark_shift_S0_mhz(POWER_W, w0, RHO),
            rabi_hz=two_photon_rabi_hz(POWER_W, w0, RHO),
            z_ratio=z_ratio,
            mu2_over_pure=(ramp["excess_var"] / pure["excess_var"]) if pure["excess_var"] else float("nan"),
            mu3_over_pure=(ramp.get("mu3", float("nan")) / pure["mu3"]) if pure.get("mu3") else float("nan"),
            # The one-photon null holds for a thin window. The transverse law is uniform at
            # n = 1 and a uniform density is symmetric about its mean, so its third moment
            # vanishes. The observed density is the axial mixture of uniforms with different
            # upper limits, which is neither uniform nor symmetric. The null is recovered as
            # z_ratio goes to zero, which means a wide waist and a large collection
            # magnification.
            mu3_one_photon_over_two=_one_over_two(z_ratio),
            rate_rel=(two_photon_rabi_hz(POWER_W, w0, RHO) / RABI_ANCHOR_HZ) ** 2,
            cycles_rel=((two_photon_rabi_hz(POWER_W, w0, RHO) / RABI_ANCHOR_HZ) ** 2
                        * TRANSIT_ANCHOR_MHZ / C.transit_fwhm_from_w0(w0, T_C)),
            signal_rel=math.atan(z_ratio),
            line_fwhm_mhz=_line_fwhm(w0),
            peak_rel=math.atan(z_ratio) / _line_fwhm(w0),
        ))
    # The reference values are taken before the loop, because dividing in place would make the
    # first row its own divisor.
    s_ref, p_ref = out[0]["signal_rel"], out[0]["peak_rel"]
    for r in out:
        r["signal_rel"] /= s_ref
        r["peak_rel"] /= p_ref
    return out


def _exponents(rows: list[dict]) -> list[dict]:
    lm = np.log(np.array([r["magnification"] for r in rows]))
    out = []
    for term, want in PREDICTED.items():
        y = np.log(np.array([abs(r[term]) for r in rows]))
        slope = float(np.polyfit(lm, y, 1)[0])
        out.append(dict(term=term, fitted_exponent=slope, predicted_exponent=want,
                        agrees=abs(slope - want) < 1e-6))
    return out


def peak_height_optimum() -> tuple[float, float, float]:
    """Return the magnification that maximizes the peak height, with its waist and z ratio.

    The collected signal goes as arctan(L/zR) and the peak height is that signal divided by the
    composite line width. At tight waists the ramp of the light shift dominates the width and
    turns the peak height over. The maximum is located on a grid.
    """
    grid = np.linspace(0.10, 1.5, 141)
    val = np.array([math.atan(C.collection_z_ratio(w0_m=W0_REF_M * m))
                    / _line_fwhm(W0_REF_M * m) for m in grid])
    i = int(np.argmax(val))
    return (float(grid[i]), float(W0_REF_M * grid[i] * 1e6),
            float(C.collection_z_ratio(w0_m=W0_REF_M * grid[i])))


def main(out_path: Path | None = None) -> Path:
    rows = _rows()
    exps = _exponents(rows)
    m_opt, w_opt, z_opt = peak_height_optimum()
    dest = out_path or (Path(C_cfg.RESULTS_DIR) / "waist_scaling.csv")
    note = ("analytic scan of the beam waist at fixed power and retroreflection ratio, each term "
            "computed by the corresponding function of the package. The column signal_rel is the "
            "closed form (2 P^2 / lambda) arctan(L / zR) normalized to the reference waist. "
            "The column peak_rel divides it by the composite line width, the width that sets the "
            "peak height. The columns mu2_over_pure and mu3_over_pure are the moments of the ramp "
            "seen through the axial collection window, divided by those of the pure ramp. "
            "The third moment changes sign where the window exceeds about one Rayleigh range.")
    with dest.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["row_kind", "magnification", "w0_um", "transit_fwhm_mhz", "s0_mhz", "rabi_hz",
                    "z_ratio", "mu2_over_pure", "mu3_over_pure", "mu3_one_photon_over_two",
                    "cycles_rel", "rate_rel",
                    "signal_rel", "line_fwhm_mhz", "peak_rel", "term", "fitted_exponent",
                    "predicted_exponent", "status", "note"])
        for r in rows:
            w.writerow(["waist", f"{r['magnification']:.6f}", f"{r['w0_um']:.3f}",
                        f"{r['transit_fwhm_mhz']:.6f}", f"{r['s0_mhz']:.6f}", f"{r['rabi_hz']:.3f}",
                        f"{r['z_ratio']:.6f}", f"{r['mu2_over_pure']:.6f}", f"{r['mu3_over_pure']:.6f}",
                        f"{r['mu3_one_photon_over_two']:.6f}",
                        f"{r['cycles_rel']:.6f}", f"{r['rate_rel']:.6f}", f"{r['signal_rel']:.6f}",
                        f"{r['line_fwhm_mhz']:.4f}", f"{r['peak_rel']:.6f}", "", "", "", "DIAGNOSTIC", note])
        for e in exps:
            w.writerow(["exponent", "", "", "", "", "", "", "", "", "", "", "", "", "", "",
                        e["term"], f"{e['fitted_exponent']:.6f}", f"{e['predicted_exponent']:.1f}", "DIAGNOSTIC", note])
        w.writerow(["peak_optimum", f"{m_opt:.6f}", f"{w_opt:.3f}", "", "", "",
                    f"{z_opt:.6f}", "", "", "", "", "", "", "", "",
                    "peak_height_max", "", "", "DIAGNOSTIC", note])
    return dest


if __name__ == "__main__":
    import sys
    p = main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    print(f"wrote {p}")
    for line in p.read_text().splitlines()[:2]:
        print("  " + line[:150])
