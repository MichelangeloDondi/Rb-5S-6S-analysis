#!/usr/bin/env python3
"""Injection-recovery test on simulated spectra of the trajectory-resolved line, with the measured noise model.

Five simulated repeats of one 2025 condition are drawn from the trajectory-resolved line (`joint_condition_profile`),
with a known collisional width and laser width. The condition is the 85Rb F = 3 -> F' = 3 component (peak label 4192)
at 130 °C and 225 mW. In the trajectory-resolved line each atom crosses the focused beam on its own path. Each sample
carries Gaussian noise with the variance sigma(V)^2 = a^2 + b V + c V^2 measured on the recorded traces of that
condition. The three coefficients are the row of results/noise_model.csv, and tests/test_example_synthetic_recovery.py
checks that they still are. The same line model is fitted to each set of five repeats, and the fitted widths are
compared with the injected values.

    python examples/synthetic_recovery.py                                     12 sets, about 25 seconds
    python examples/synthetic_recovery.py --figure figures/fig2_twin_recovery.png  also draws Fig. 2 from the first set
"""
from __future__ import annotations

import argparse
import math

import numpy as np

from rb5s6s.constants import W0_CENTRAL_M
from rb5s6s.linefit import fit_condition, joint_condition_profile
from rb5s6s.noise import sigma_of_v

T_C = 130.0                  # °C, the cell temperature of the condition
GAMMA_COLL_TRUE = 0.25       # MHz, the collisional width, near the fitted value of this condition
SIGMA_LASER_TRUE = 0.57      # MHz, the laser width (Gaussian FWHM), near the fitted value of this condition
PEAK_V = 4.3                 # V, the height of the recorded line of this condition
N_REPEATS = 5                # repeats of the condition, as recorded in 2025
SPAN_MHZ = 42.0             # MHz, about the half span of a recorded trace, whose far wings set the baseline
N_POINTS = 7000
LAW = {"a": 1.554173e-02, "b": 9.347924e-04, "c": 0.0,          # V, V and 1: the noise model of peak 4192 at 130 C and 225 mW
       "tau_int": 1.0, "tau_eff": 1.0}          # the samples drawn here are independent


def stated(law: dict) -> None:
    """Print the settings of the simulation before any fit."""
    print("Settings of the simulation and of the fit")
    print(f"  line model      trajectory-resolved, waist {W0_CENTRAL_M * 1e6:.0f} um, {T_C:.0f} C, no light shift,")
    print("                  Gaussian laser line shape, the same line generates and fits")
    print(f"  injected        collisional width {GAMMA_COLL_TRUE} MHz, laser width {SIGMA_LASER_TRUE} MHz")
    print(f"  noise           model measured on peak 4192 at 130 C and 225 mW: a = {law['a'] * 1e3:.1f} mV,")
    print(f"                  b = {law['b'] * 1e3:.2f} mV, c = {law['c']:.0f}, independent Gaussian samples")
    print(f"  data            {N_REPEATS} repeats of {N_POINTS} samples over +-{SPAN_MHZ:.0f} MHz, line height {PEAK_V} V")
    print()


def draw(rng: np.random.Generator, law: dict):
    """Draw one set of repeats from the trajectory-resolved line, with a height and offset per trace and the measured noise model."""
    grid, prof = joint_condition_profile(GAMMA_COLL_TRUE, SIGMA_LASER_TRUE, "gaussian", s0=0.0, T_C=T_C)
    nu = np.linspace(-SPAN_MHZ, SPAN_MHZ, N_POINTS)
    shape = np.interp(nu, grid, prof, left=0.0, right=0.0)
    shape = shape / shape.max()
    freqs, volts = [], []
    for i in range(N_REPEATS):
        level = PEAK_V * (1.0 + 0.03 * i) * shape
        offset = 0.010 + 0.001 * i
        volts.append(level + offset + sigma_of_v(level, law) * rng.standard_normal(nu.size))
        freqs.append(nu.copy())
    return freqs, volts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sets", type=int, default=12)
    ap.add_argument("--figure", default=None, help="where to write the figure of the first set, none by default")
    args = ap.parse_args()
    law = dict(LAW)
    stated(law)
    rng = np.random.default_rng(20261209)
    rows, first = [], None
    for k in range(args.sets):
        freqs, volts = draw(rng, law)
        fit = fit_condition(freqs, volts, T_C=T_C, law=law, model="joint", w0_m=W0_CENTRAL_M)
        rows.append((float(fit["gamma_coll"]), float(fit["gamma_coll_err"]), float(fit["sigma_laser"]), float(fit["sigma_laser_err"]), float(fit["chi2_red"])))
        first = first or (freqs, volts, fit)
        print(f"set {k + 1}: collisional {rows[-1][0]:.3f} +- {rows[-1][1]:.3f} MHz, laser {rows[-1][2]:.3f} +- {rows[-1][3]:.3f} MHz, "
              f"reduced chi-squared {rows[-1][4]:.2f}")
    a = np.array(rows)
    pull_g, pull_s = (a[:, 0] - GAMMA_COLL_TRUE) / a[:, 1], (a[:, 2] - SIGMA_LASER_TRUE) / a[:, 3]
    print("\nRecovery of the injected widths")
    print(f"  collisional width  mean pull {pull_g.mean():+.2f}, rms {math.sqrt(np.mean(pull_g ** 2)):.2f}")
    print(f"  laser width        mean pull {pull_s.mean():+.2f}, rms {math.sqrt(np.mean(pull_s ** 2)):.2f}")
    print(f"  reduced chi-squared, mean of {len(a)} sets: {a[:, 4].mean():.3f}")
    print(f"  correlation of the two widths in the first fit: {float(first[2].get('corr_laser_coll', float('nan'))):+.2f}")
    print("\nThe two widths are anticorrelated, so a fit can trade one against the other. Their recovery here shows that")
    print("simulated data with a known waist constrain the pair. It does not show that the 2025 data do, because their waist")
    print("was not measured.")
    if args.figure:
        figure(first, law, args.figure)
    ok = bool(np.all(np.abs(pull_g) < 3) and np.all(np.abs(pull_s) < 3) and abs(a[:, 4].mean() - 1) < 0.1)
    print(f"\nResult: {'PASS' if ok else 'FAIL'}, every width within 3 standard errors of the injected value and the mean reduced chi-squared within 0.1 of 1.")
    return 0 if ok else 1


def figure(first, law: dict, path: str) -> None:
    """One simulated repeat, the fitted trajectory-resolved line, and the residuals in units of the noise model."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    freqs, volts, fit = first
    grid, prof = joint_condition_profile(float(fit["gamma_coll"]), float(fit["sigma_laser"]), "gaussian", s0=0.0, T_C=T_C)
    nu, v = freqs[0], volts[0]
    b0, b1 = fit["baselines"][0]
    line = float(fit["amps"][0]) * np.interp(nu - float(fit["centers"][0]), grid, prof, left=0.0, right=0.0)
    model = line + b0 + b1 * nu
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    top.plot(nu, v, ".", ms=2.5, color="#0072B2", label="simulated repeat")
    top.plot(nu, model, "-", lw=1.8, color="#E69F00", label="fit, trajectory-resolved line")
    top.set_ylabel("signal (V)", fontsize=13)
    top.legend(fontsize=12, frameon=True, loc="upper left")
    bottom.plot(nu, (v - model) / sigma_of_v(np.maximum(line, 0.0), law), ".", ms=2.5, color="#009E73")
    bottom.axhline(0, color="gray", lw=1)
    bottom.set_xlabel("detuning (MHz)", fontsize=13)
    bottom.set_ylabel("residual / noise", fontsize=13)
    for ax in (top, bottom):
        ax.tick_params(labelsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=110, metadata={"Software": None})   # no version stamp, so a redraw is byte-identical
    plt.close(fig)
    print(f"figure written: {path}")


if __name__ == "__main__":
    raise SystemExit(main())
