#!/usr/bin/env python3
"""Draw a representative fitted line of the 2025 data: one condition is fitted again and drawn with its residuals."""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s.constants import GAMMA_NAT_HZ, peak_title  # noqa: E402
from rb5s6s.pmfmt import fmt_err  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.noise import condition_noise_model, signal_level, sigma_of_v  # noqa: E402
from rb5s6s.qc import trace_metrics, hard_flags, ingest_flags  # noqa: E402
from rb5s6s.linefit import (fit_condition, to_frequency, transit_fwhm_at_T,  # noqa: E402
                            joint_condition_profile)

GNAT = GAMMA_NAT_HZ / 1e6
FIG = C.REPO_ROOT / "figures"
FIG.mkdir(exist_ok=True)
PEAK_COLOR = {"4121": "#0072B2", "4154": "#D55E00", "4192": "#009E73", "4207": "#E69F00"}
# The hyperfine level is written out, because "F1" could be read as a label code.
_ISO = {"4121": "$^{87}$Rb F = 1", "4154": "$^{85}$Rb F = 2",
        "4192": "$^{85}$Rb F = 3", "4207": "$^{87}$Rb F = 2"}
PLOT_HALFWIDTH_MHZ = 15.0  # detuning window shown (excludes the ~40 MHz mirror)

plt.rcParams.update({"figure.dpi": 130, "font.size": 10, "axes.grid": True,
                     "grid.alpha": 0.25, "axes.axisbelow": True, "legend.frameon": False})


def _footer(fig, text, y=0.008, fontsize=6.3):
    """Write the provenance line of a figure: the sources it is drawn from and the command that regenerates it."""
    fig.text(0.01, y, text, fontsize=fontsize, color="0.35", va="bottom")


def pm(value, err):
    """Format a width and its uncertainty: two significant digits of the uncertainty, the value at the same decimals."""
    text = fmt_err(float(err))
    places = len(text.split(".")[1]) if "." in text else 0
    return f"{float(value):.{places}f} $\\pm$ {text}"


def condition_row(role, peak, T, P):
    """Return the row of results/linefit_conditions.csv for the condition."""
    for r in csv.DictReader(open(C.RESULTS_DIR / "linefit_conditions.csv")):
        if (r["role"], r["peak"], r["T"], r["P"]) == (role, peak, T, P):
            return r
    raise SystemExit(f"no linefit_conditions row for {(role, peak, T, P)}")


def fitted_total_width(role, peak, T, P):
    """Return the fitted total FWHM of the condition and its uncertainty from results/linefit_conditions.csv."""
    for r in csv.DictReader(open(C.RESULTS_DIR / "linefit_conditions.csv")):
        if (r["role"], r["peak"], r["T"], r["P"]) == (role, peak, T, P):
            return float(r["total_fwhm"]), float(r["total_fwhm_err"])
    raise SystemExit(f"no linefit_conditions row for {(role, peak, T, P)}")


def _block_rates():
    """Return the scan rate on the transition axis for each block (as in run_linefit.load_block_rates)."""
    trate, pbr = {}, defaultdict(dict)
    for r in csv.DictReader(open(C.RESULTS_DIR / "ruler_blocks.csv")):
        rate = 2.0 * float(r["rate"])  # laser -> transition axis
        if r["session"] == "T":
            trate[(r["peak"], r["T"])] = rate
        else:
            pbr[r["peak"]][r["bracket"]] = rate
    prate = {p: float(np.mean(list(br.values()))) for p, br in pbr.items()}
    return trate, prate


def load_condition(role, peak, T, P):
    """Return (freqs, volts, law) for one canonical RF-off condition.

    The quality control and the scan-rate assignment are those of scripts/run_linefit.py.
    """
    trate, prate = _block_rates()
    rate = trate.get((peak, T)) if role == "t_sweep" else prate.get(peak)
    if rate is None:
        raise SystemExit(f"no M2 rate for {(role, peak, T, P)}")
    freqs, volts = [], []
    for r in load_manifest():
        if (r["flag"], r["rf_on"], r["role"], r["peak"], r["temperature_C"],
                r["power_mW"]) != ("canonical", "False", role, peak, T, P):
            continue
        t, v, info = load_trace(trace_path(r), with_info=True)
        m = trace_metrics(t, v)
        if any("truncated" in f or "dropout" in f
               for f in hard_flags(m, rf_on=False) + ingest_flags(info)):
            continue
        freqs.append(to_frequency(t, rate)); volts.append(v)
    if len(volts) < 3:
        raise SystemExit(f"only {len(volts)} usable traces for {(role, peak, T, P)}")
    return freqs, volts, condition_noise_model(volts)


def make(role="p_sweep", peak="4192", T="130", P="225"):
    """Refit one condition and draw the line, the fit and the residuals into figures/fig1_spectrum.png."""
    freqs, volts, law = load_condition(role, peak, T, P)
    transit = transit_fwhm_at_T(float(T), C.TRANSIT_FWHM_ASSUMED_MHZ)
    fit = fit_condition(freqs, volts, T_C=float(T), law=law, transit_fwhm=transit)
    # The curve and the box use the values in results/linefit_conditions.csv, so that the figure and the table
    # agree. This refit supplies the amplitudes, centers and the residual panel.
    rec = condition_row(role, peak, T, P)
    gc, sl = float(rec["gamma_coll"]), float(rec["sigma_laser"])

    # the brightest single trace of the repeats is the representative spectrum
    i = int(np.argmax(fit["amps"]))
    nu, v = freqs[i], volts[i]
    c = fit["centers"][i]

    # Rebuild the fitted shared (area-normalized) shape and recover the linear
    # parameters [A, b0, b1] of this trace by least squares at fixed shape and center.
    # They are linear, so this reproduces the values of the fit for this trace.
    g, prof = joint_condition_profile(gc, sl, "gaussian", T_C=float(T))
    shape = np.interp(nu - c, g, prof, left=0.0, right=0.0)
    win = np.abs(nu - c) <= PLOT_HALFWIDTH_MHZ
    D = np.vstack([shape[win], np.ones(win.sum()), nu[win]]).T
    (A, b0, b1), *_ = np.linalg.lstsq(D, v[win], rcond=None)

    x = nu[win] - c
    base = b0 + b1 * nu[win]
    peakV = float((A * shape[win]).max())
    y = (v[win] - base) / peakV
    ymod = (A * shape[win]) / peakV
    resid = y - ymod
    lev, _ = signal_level(v)
    sig = sigma_of_v(np.maximum(lev, 0.0), law)[win] / peakV
    rstd = resid / np.maximum(sig, 1e-9)

    # smooth model on a fine axis for the overlay curve
    xf = np.linspace(-PLOT_HALFWIDTH_MHZ, PLOT_HALFWIDTH_MHZ, 1200)
    yf = A * np.interp(xf, g, prof, left=0.0, right=0.0) / peakV

    total_fwhm, total_fwhm_err = fitted_total_width(role, peak, T, P)
    col = PEAK_COLOR[peak]

    fig, (ax, axr) = plt.subplots(2, 1, figsize=(6.4, 5.3), sharex=True,
                                  gridspec_kw={"height_ratios": [3.2, 1]},
                                  constrained_layout=True)
    ax.plot(x, y, "o", ms=3.2, color=col, alpha=0.7, label="data (one of 5 repeats)")
    ax.plot(xf, yf, "-", color="k", lw=1.6,
            label="fit: trajectory-resolved line with natural,\n"
                  "collisional and laser widths")
    ax.axhline(0.0, color="0.6", lw=0.8, ls=":")
    ax.set_ylabel("normalized fluorescence")
    ax.set_title(peak_title(peak) + f" ({T} $^{{\\circ}}$C, {P} mW)",
                 fontsize=9.5)
    # the upper left corner holds only the baseline of the line
    ax.legend(fontsize=8, loc="upper left")
    ax.set_ylim(-0.10, 1.12)

    gc_err = float(rec["gamma_coll_err"])
    sl_err = float(rec["sigma_laser_err"])
    ax.annotate("fit components, FWHM\n"
                f"natural {GNAT:.2f} MHz (fixed, 6S lifetime)\n"
                f"collisional {pm(gc, gc_err)} MHz\n"
                f"transit {fit['transit_fwhm']:.2f} MHz (from the assumed waist)\n"
                f"laser {pm(sl, sl_err)} MHz\n"
                f"total {pm(total_fwhm, total_fwhm_err)} MHz\n"
                f"reduced $\\chi^2$ {float(rec['chi2_red']):.2f}",
                xy=(0.98, 0.97), xycoords="axes fraction", va="top", ha="right",
                fontsize=7.5, color="0.25",
                bbox=dict(boxstyle="round", fc="white", ec="0.8", alpha=0.85))

    axr.axhspan(-1.0, 1.0, color="0.5", alpha=0.15, label=r"$\pm 1\sigma$ of one point")
    axr.plot(x, rstd, "o", ms=2.6, color=col, alpha=0.7)
    axr.axhline(0.0, color="k", lw=0.9)
    axr.set_ylabel(r"residual / $\sigma$", fontsize=8.5)
    axr.set_xlabel("two-photon detuning (MHz)")
    axr.legend(fontsize=7, loc="upper right")
    rmax = min(max(float(np.max(np.abs(rstd))) * 1.55, 3.2), 8.0)
    axr.set_ylim(-rmax, rmax)
    _footer(fig, "Sources: one raw trace of the condition, fitted again by this script, "
                 "results/ruler_blocks.csv (frequency axis)\n"
                 "and results/linefit_conditions.csv (widths and uncertainties). "
                 "Script: scripts/make_fig1_spectrum.py.")
    # constrained_layout does not account for fig.text, so the strip for the footer
    # is reserved in the layout engine (its rect is left, bottom, width, height,
    # unlike the corner pair that tight_layout takes)
    fig.get_layout_engine().set(rect=(0.0, 0.048, 1.0, 0.945))
    out = FIG / "fig1_spectrum.png"
    fig.savefig(out); plt.close(fig)
    print(f"wrote {out}")
    print(f"  {peak} {role} T{T} P{P}: A={A:.2f} V, total_fwhm={total_fwhm:.4f} +/- "
          f"{total_fwhm_err:.4f} MHz (results/linefit_conditions.csv), "
          f"gamma_coll={gc:.2f}, sigma_laser={sl:.2f}, chi2_red={fit['chi2_red']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(make())
