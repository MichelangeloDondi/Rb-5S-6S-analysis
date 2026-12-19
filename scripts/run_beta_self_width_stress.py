#!/usr/bin/env python3
"""Stress tests of the width slope behind results/beta_self_probe.csv.

The slope of the total linewidth against the atomic density, pooled over four lines and taken
over 70 to 130 C, is a statistic of a half-maximum width read off a smoothed trace. This script
writes the sixteen widths it is built from (results/beta_self_pooled_inputs.csv) and then moves
one thing at a time (results/beta_self_width_stress.csv): the smoothing of the estimator, each
temperature left out, an offset of the 130 C end, the vapor-pressure law, a line of constant
shape with the measured noise, and the response of the half-maximum width to the collisional
width on a noiseless line.

It reads the raw traces, which are not public. The rows of the leave-one-out, offset, leverage
and density-law cases follow from results/beta_self_pooled_inputs.csv alone, as
tests/test_beta_self_width_stress.py checks.
"""

from __future__ import annotations

import csv
import inspect
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _script_lock import take_script_lock  # noqa: E402
import run_beta_self as RBS  # noqa: E402
from rb5s6s import config as C  # noqa: E402
from rb5s6s import constants as CONST  # noqa: E402
from rb5s6s import density  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.linefit import joint_condition_profile  # noqa: E402
from rb5s6s.noise import sigma_of_v  # noqa: E402
from rb5s6s.pmfmt import pm_cells  # noqa: E402
from rb5s6s.qc import contiguous_fwhm_ms, outlier_files  # noqa: E402

PEAKS = RBS.PEAKS
TEMPS = RBS.POOL_CONDITIONS_C                  # 70, 90, 110 and 130 C
RECORD_SPAN = inspect.signature(contiguous_fwhm_ms).parameters["smooth_w"].default
SPANS = (7, 11, 15, 21, 31, 41, 61, 81, 101)   # boxcar widths of the width estimator, in samples
SIM_SPANS = (15, 21, 31)
N_DRAWS = 400
SEED = 20261213
HOT_OFFSET_MHZ = 0.1
KHZ = 1e3
UNIT = "kHz per 1e12 cm^-3"
# the line shape simulated at every temperature: the joint fit of the 4192 line at 130 C and 225 mW
SHAPE_PEAK, SHAPE_T, SHAPE_P = "4192", "130", "225"
LASER_ARGS_MHZ = (0.53, 0.98)       # two laser widths near the ends of the range fitted at 130 C, 0.57 to 1.00 MHz
BETA_PROBE_MHZ = 0.026              # 26 kHz per 1e12 cm^-3, the coefficient the response is read at


def load_conditions(rows, trates, prates):
    """(peak, T) -> (traces, rate, relative rate error) for the sixteen conditions of the table.

    The three colder conditions are the temperature arm, with its own sweep-rate calibration;
    the 130 C condition is the 225 mW point of the power series, with the rate of its own session.
    """
    out = {}
    for peak in PEAKS:
        for T in TEMPS:
            if T < 130.0:
                key = f"{T:.0f}"
                recs = [r for r in rows if r["flag"] == "canonical" and r["role"] == "t_sweep"
                        and r["peak"] == peak and r["temperature_C"] == key]
                rate, rel = trates[(peak, key)]
            else:
                recs = [r for r in rows if r["flag"] == "canonical" and r["role"] == "p_sweep"
                        and r["peak"] == peak and r["power_mW"] == "225"]
                rate, rel = prates[peak]
            if len(recs) < 3:
                raise SystemExit(f"{peak} at {T:.0f} C has {len(recs)} traces, expected at least 3")
            traces = [(*load_trace(trace_path(r)), r) for r in recs]
            out[(peak, T)] = (traces, rate, rel)
    return out


def width_table(conds, span):
    """Return the widths of the 4 lines x 4 conditions with the boxcar of the estimator set to `span` samples."""
    shape = (len(PEAKS), len(TEMPS))
    n, W, S, R, E = (np.zeros(shape) for _ in range(5))
    for i, peak in enumerate(PEAKS):
        for j, T in enumerate(TEMPS):
            traces, rate, rel = conds[(peak, T)]
            ws = np.array([contiguous_fwhm_ms(t, v, span) * rate for t, v, _ in traces])
            n[i, j], W[i, j], R[i, j] = len(ws), ws.mean(), rel
            S[i, j] = ws.std(ddof=1) / np.sqrt(len(ws))
            E[i, j] = np.hypot(S[i, j], W[i, j] * rel)
    return n, W, S, R, E


def slope_khz(N, W, E=None):
    """Return the pooled slope, its error, the 95 percent bound and the bound with the density-scale factor, in kHz per 1e12 cm^-3."""
    q = RBS.pooled_width_slope(N, W, E)
    return q["beta_eff"] * KHZ, q["syst_err"] * KHZ, q["bound95"] * KHZ, q["bound95_nscale"] * KHZ


def line_slope_khz(N, W):
    """Equal-weight slope of the condition means, the same statistic with fewer conditions."""
    return float(np.polyfit(N, W.mean(axis=0), 1)[0]) * KHZ


def noise_law(rows_nm, peak, T):
    """Return the noise law of one condition: from the temperature series, or the 225 mW point of the power series."""
    role = "t_sweep" if T < 130.0 else "p_sweep"
    for r in rows_nm:
        if (r["peak"], float(r["temperature_C"]), r["role"]) != (peak, T, role):
            continue
        if role == "p_sweep" and r["power_mW"] != SHAPE_P:
            continue
        return {"a": float(r["a_V"]), "b": float(r["b_V"]), "c": float(r["c"])}
    raise SystemExit(f"no noise law for {peak} at {T:.0f} C")


def fitted_shape(path):
    """Return the collisional and laser widths (MHz) of the line simulated at every temperature."""
    for r in csv.DictReader(open(path)):
        if (r["role"], r["peak"], r["T"], r["P"]) == ("p_sweep", SHAPE_PEAK, SHAPE_T, SHAPE_P):
            return float(r["gamma_coll"]), float(r["sigma_laser"])
    raise SystemExit("the 4192 condition at 130 C and 225 mW is not in linefit_conditions.csv")


def constant_shape_slopes(conds, N, rng):
    """Return the slope of a line that does not change with temperature, read with the width estimator of the analysis.

    Every trace is replaced by the same fitted line, at the trace's recorded height, baseline,
    position, time axis and sweep rate, with independent Gaussian noise from the condition's
    noise law. Returns, per boxcar width, the slope of N_DRAWS noisy draws and of the noiseless
    line, in kHz per 1e12 cm^-3, and the shift the noise gives the mean width of each
    temperature, in MHz.
    """
    gamma, sigma = fitted_shape(C.RESULTS_DIR / "linefit_conditions.csv")
    grid, prof = joint_condition_profile(gamma, sigma, "gaussian", T_C=130.0)
    prof = prof / prof.max()
    qc = {r["file"]: r for r in csv.DictReader(open(C.RESULTS_DIR / "qc_metrics.csv"))}
    nm = list(csv.DictReader(open(C.RESULTS_DIR / "noise_model.csv")))
    shape = (N_DRAWS, len(PEAKS), len(TEMPS))
    noisy = {s: np.zeros(shape) for s in SIM_SPANS}
    clean = {s: np.zeros((len(PEAKS), len(TEMPS))) for s in SIM_SPANS}
    for i, peak in enumerate(PEAKS):
        for j, T in enumerate(TEMPS):
            traces, rate, _ = conds[(peak, T)]
            law = noise_law(nm, peak, T)
            acc = {s: np.zeros((N_DRAWS, len(traces))) for s in SIM_SPANS}
            ref = {s: np.zeros(len(traces)) for s in SIM_SPANS}
            for k, (t, _v, r) in enumerate(traces):
                q = qc[r["file"]]
                y = float(q["height_v"]) * np.interp((t - float(q["peak_pos_ms"])) * rate,
                                                      grid, prof, left=0.0, right=0.0)
                sd = sigma_of_v(y, law)
                y = y + float(q["baseline_v"])
                for s in SIM_SPANS:
                    ref[s][k] = contiguous_fwhm_ms(t, y, s) * rate
                for m in range(N_DRAWS):
                    draw = y + sd * rng.normal(size=len(t))
                    for s in SIM_SPANS:
                        acc[s][m, k] = contiguous_fwhm_ms(t, draw, s) * rate
            for s in SIM_SPANS:
                noisy[s][:, i, j] = acc[s].mean(axis=1)
                clean[s][i, j] = ref[s].mean()
    slopes, shifts = {}, {}
    for s in SIM_SPANS:
        draws = np.array([np.polyfit(N, w, 1)[0] for w in noisy[s].mean(axis=1)]) * KHZ
        slopes[s] = (draws, line_slope_khz(N, clean[s]))
        shifts[s] = noisy[s].mean(axis=(0, 1)) - clean[s].mean(axis=0)
    return slopes, shifts, gamma, sigma


def half_width(x, y):
    """Return the full width at half height of a noiseless profile, with interpolated crossings."""
    i = int(y.argmax())
    half = y[i] / 2.0
    return float(np.interp(half, y[i:][::-1], x[i:][::-1]) - np.interp(half, y[: i + 1], x[: i + 1]))


def width_response(N):
    """Compute the noiseless half-maximum width against density for a collisional coefficient of zero and of 26 kHz per 1e12 cm^-3.

    The transit width of each temperature is included. Returns, per laser width, the slope at
    zero coefficient and the response of the slope to the coefficient.
    """
    out = {}
    for sig in LASER_ARGS_MHZ:
        z = []
        for beta in (0.0, BETA_PROBE_MHZ):
            widths = [half_width(*joint_condition_profile(beta * n, sig, "gaussian", T_C=T))
                      for T, n in zip(TEMPS, N)]
            z.append(float(np.polyfit(N, widths, 1)[0]) * KHZ)
        out[sig] = (z[0], (z[1] - z[0]) / (BETA_PROBE_MHZ * KHZ))
    return out


def width_response_boxcar(N, spacing):
    """Return the response of the width read by the estimator to the collisional coefficient, without noise.

    The profile is sampled on a grid eight times finer than the recorded one and smoothed by a boxcar
    of the same width in MHz as the estimator's, so that the broadening by the boxcar enters the
    response. Returns {(laser width, boxcar samples): response}.
    """
    fine = 8
    step = spacing / fine
    x = np.arange(-int(40.0 / step), int(40.0 / step) + 1) * step
    out = {}
    for sig in LASER_ARGS_MHZ:
        profiles = {}
        for beta in (0.0, BETA_PROBE_MHZ):
            for T, n in zip(TEMPS, N):
                g, p = joint_condition_profile(beta * n, sig, "gaussian", T_C=T)
                profiles[(beta, T)] = np.interp(x, g, p / p.max(), left=0.0, right=0.0)
        for span in SPANS:
            slopes = []
            for beta in (0.0, BETA_PROBE_MHZ):
                widths = [contiguous_fwhm_ms(x, profiles[(beta, T)], span * fine) for T in TEMPS]
                slopes.append(float(np.polyfit(N, widths, 1)[0]) * KHZ)
            out[(sig, span)] = (slopes[1] - slopes[0]) / (BETA_PROBE_MHZ * KHZ)
    return out


def main() -> int:
    """Write the table of the sixteen widths and the stress-test rows of the width slope."""
    take_script_lock("run_beta_self_width_stress")
    rows = load_manifest()
    dropped = outlier_files()
    if dropped:
        rows = [r for r in rows if r["file"] not in dropped]
    trates, prates = RBS.load_t_rates()
    conds = load_conditions(rows, trates, prates)
    N = np.array([density.density_units(T) for T in TEMPS])

    # the width table, rebuilt here and compared with the script that wrote the probe
    n, W, S, R, E = width_table(conds, RECORD_SPAN)
    _, N_ref, W_ref, E_ref = RBS.pooled_width_table(rows, PEAKS, trates, prates)
    if not (np.allclose(W, W_ref, rtol=0, atol=1e-12) and np.allclose(E, E_ref, rtol=0, atol=1e-12)
            and np.allclose(N, N_ref, rtol=0, atol=1e-12)):
        raise SystemExit("the width table no longer matches run_beta_self.pooled_width_table")

    with open(C.RESULTS_DIR / "beta_self_pooled_inputs.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["peak", "isotope", "temperature_C", "session", "n_traces", "density_1e12_cm3",
                    "width_mhz", "repeat_sem_mhz", "rate_relerr", "width_err_mhz",
                    "smoothing_samples", "status"])
        for i, peak in enumerate(PEAKS):
            for j, T in enumerate(TEMPS):
                w.writerow([peak, CONST.PEAKS[peak]["isotope"], f"{T:.0f}",
                            "T" if T < 130.0 else "P", int(n[i, j]), repr(float(N[j])),
                            repr(float(W[i, j])), repr(float(S[i, j])), repr(float(R[i, j])),
                            repr(float(E[i, j])), RECORD_SPAN, "DIAGNOSTIC"])

    out = []

    def add(case, quantity, value, err, basis, note, unit=UNIT):
        v, e = pm_cells(value, err) if err else (f"{value:.4g}", "")
        out.append(dict(case=case, quantity=quantity, value=v, err=e, unit=unit,
                        basis=basis, note=note, status="DIAGNOSTIC"))

    # 1. the boxcar of the width estimator
    spacing = float(np.median([np.median(np.diff(t)) * rate
                               for (tr, rate, _) in conds.values() for t, _v, _ in tr]))
    for span in SPANS:
        nn, Ws, Ss, Rs, Es = width_table(conds, span)
        slope, se, _upper, upper_n = slope_khz(N, Ws, Es)
        basis = (f"boxcar of {span} samples, {span * spacing:.2f} MHz, in the half-maximum width "
                 "estimator")
        record = span == RECORD_SPAN
        add("smoothing_window", f"slope_{span}", slope, se, basis,
            "reference analysis, equal to the pooled_slope row of beta_self_probe.csv" if record else
            "same traces, sweep rates and pooling with a different boxcar width. The rows are not "
            "independent measurements")
        add("smoothing_window", f"upper_{span}", upper_n, None, basis,
            "one-sided upper value as in beta_self_probe.csv: |slope| plus t95 standard errors, "
            "multiplied by the density-scale factor")

    # 2. each condition left out, and 3. its leverage
    centered = N - N.mean()
    hat = 1.0 / len(N) + centered ** 2 / float(np.sum(centered ** 2))
    for j, T in enumerate(TEMPS):
        keep = np.arange(len(TEMPS)) != j
        slope_k, se_k, _u, _un = slope_khz(N[keep], W[:, keep], E[:, keep])
        add("leave_one_out", f"without_{T:.0f}C", slope_k, se_k,
            "straight-line fit to the other three conditions, pooled over the four lines. The error "
            "is the standard error of that fit, with one degree of freedom for the scatter of the "
            "condition means",
            "the 130 C widths come from the power series, which has its own sweep calibration"
            if T == 130.0 else "fit to the three other conditions")
    for j, T in enumerate(TEMPS):
        add("leverage", f"hat_{T:.0f}C", float(hat[j]), None,
            "diagonal of the hat matrix of the straight-line fit of the condition means against "
            "density", "a value of 1.0 means that the fitted line passes through this condition",
            unit="fraction")

    # 4. an offset of the 130 C end
    slopes = []
    for sign in (+1.0, -1.0):
        shifted = W.copy()
        shifted[:, -1] += sign * HOT_OFFSET_MHZ
        slopes.append(slope_khz(N, shifted, E)[0])
        add("hot_end_offset", f"offset_{'plus' if sign > 0 else 'minus'}", slopes[-1], None,
            f"the four 130 C widths shifted by {sign * HOT_OFFSET_MHZ:+.1f} MHz",
            "hypothetical offset between the two acquisition sessions")
    add("hot_end_offset", "slope_change_per_0.1MHz", 0.5 * (slopes[0] - slopes[1]), None,
        f"half the difference between the two rows above, for {HOT_OFFSET_MHZ} MHz",
        "an offset of the 130 C widths and an intercept of the session of the power series are indistinguishable in this design")

    # 5. the vapor-pressure law
    for law in density.LAWS:
        n_law = density.number_density_cm3(np.array(TEMPS), law) * 1e-12
        slope, se, upper, _ = slope_khz(n_law, W, E)
        add("density_law", f"slope_{law}", slope, se, f"{law} vapor-pressure law",
            "the density-scale factor of the one-sided upper value is the spread of these laws")
        add("density_law", f"upper_before_allowance_{law}", upper, None,
            f"{law} vapor-pressure law", "|slope| plus t95 standard errors, before the density-scale factor")

    # 6. a line of constant shape with the measured noise
    rng = np.random.default_rng(SEED)
    sims, shifts, gamma, sigma = constant_shape_slopes(conds, N, rng)
    for span in SIM_SPANS:
        draws, noiseless = sims[span]
        lo, hi = np.percentile(draws, [2.5, 97.5])
        basis = (f"{N_DRAWS} noise draws of the 4192 line at 130 C and 225 mW (collisional "
                 f"{gamma:.3f} MHz, laser {sigma:.3f} MHz) at every temperature, each trace's "
                 f"height, baseline, position, time axis and sweep rate, boxcar of {span} samples")
        add("constant_shape_simulation", f"slope_{span}", float(draws.mean()), float(draws.std(ddof=1)),
            basis, f"slope of a line of constant shape, central 95 percent range "
            f"{round(lo, 1) + 0.0:.1f} to {round(hi, 1) + 0.0:.1f}. The noise is Gaussian and independent "
            "between samples and the recorded noise is correlated, so the effect of noise is probably "
            "underestimated")
        add("constant_shape_simulation", f"slope_noiseless_{span}", noiseless, None, basis,
            "same line without noise, which gives the geometry of the estimator")
        for j, T in enumerate(TEMPS):
            add("constant_shape_simulation", f"width_shift_{T:.0f}C_{span}", float(shifts[span][j]),
                None, basis, "mean width with noise minus mean width without noise, averaged over the "
                "four lines", unit="MHz")

    # 7. the response of the half-maximum width to the collisional width, no noise
    for sig, (z0, resp) in width_response(N).items():
        basis = (f"noiseless line, laser width {sig} MHz, interpolated half height, transit width "
                 "of each temperature")
        add("width_response", f"slope_at_zero_collisional_laser{sig}", z0, None, basis,
            "contribution of the temperature dependence of the transit width to the slope")
        add("width_response", f"response_to_collisional_laser{sig}", resp, None,
            f"{basis}. Collisional coefficient from 0 to {BETA_PROBE_MHZ * KHZ:.0f} {UNIT}",
            "change of the slope of the half-maximum width per unit change of the collisional coefficient",
            unit="ratio")
    for (sig, span), resp in width_response_boxcar(N, spacing).items():
        add("width_response", f"response_to_collisional_laser{sig}_boxcar{span}", resp, None,
            f"noiseless line, laser width {sig} MHz, boxcar of {span} samples ({span * spacing:.2f} MHz) "
            f"and the half-maximum width of the estimator, transit width of each temperature. "
            f"Collisional coefficient from 0 to {BETA_PROBE_MHZ * KHZ:.0f} {UNIT}",
            "ratio of the change of the slope to the change of the collisional coefficient, including "
            "the broadening by the boxcar", unit="ratio")

    with open(C.RESULTS_DIR / "beta_self_width_stress.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(out[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(out)
    print(f"wrote {len(out)} rows and the sixteen widths; smoothing of record {RECORD_SPAN} samples "
          f"({RECORD_SPAN * spacing:.2f} MHz)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
