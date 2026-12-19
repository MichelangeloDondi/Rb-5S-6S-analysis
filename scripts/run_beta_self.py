#!/usr/bin/env python3
"""Fit the collisional self-broadening coefficient beta_self and test it against confounding effects."""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
import pathlib
from pathlib import Path

import numpy as np
from scipy.stats import t as student_t

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _script_lock import take_script_lock     # noqa: E402
from rb5s6s import config as C
from rb5s6s import rate_model as RM
from rb5s6s import constants as _CONST  # noqa: E402
from rb5s6s.density import density_units, N_SCALE_FRAC_SYST  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.noise import condition_noise_model  # noqa: E402
from rb5s6s.qc import (trace_metrics, hard_flags, ingest_flags,  # noqa: E402
                       outlier_files)
from rb5s6s.ruler import campaign_rate_relsyst  # noqa: E402
from rb5s6s.linefit import to_frequency  # noqa: E402
from rb5s6s.beta import fit_beta_self, collisional_slope  # noqa: E402
from rb5s6s.qc import contiguous_fwhm_ms  # noqa: E402

PEAKS = ("4121", "4154", "4192", "4207")
TSWEEP = ("70", "90", "110")


def raw_fwhm_mhz(recs, rate, rate_relerr=0.0):
    """Return the model-independent line FWHM of a condition and its uncertainty.

    The width is the smoothed half-maximum width in ms multiplied by the scan rate of the block.
    """
    ws = []
    for r in recs:
        t, v = load_trace(trace_path(r))
        ws.append(contiguous_fwhm_ms(t, v) * rate)   # safe against retrace (shared helper)
    W = float(np.mean(ws))
    sem = float(np.std(ws, ddof=1) / np.sqrt(len(ws)))
    return W, float(np.hypot(sem, W * rate_relerr))


def condition_widths(rows, peak, trates, prates, include_130=False):
    """Return the model-independent width of one line for each condition as lists (N, W, E)."""
    byT = defaultdict(list)
    for r in rows:
        if (r["flag"] == "canonical" and r["role"] == "t_sweep"
                and r["peak"] == peak and r["temperature_C"] in TSWEEP):
            byT[r["temperature_C"]].append(r)
    N, W, E = [], [], []
    for T in TSWEEP:
        if T in byT and (peak, T) in trates:
            rate, relerr = trates[(peak, T)]
            m, e = raw_fwhm_mhz(byT[T], rate, relerr)
            N.append(density_units(float(T))); W.append(m); E.append(e)
    if include_130 and peak in prates:
        recs = [r for r in rows if r["flag"] == "canonical" and r["role"] == "p_sweep"
                and r["peak"] == peak and r["power_mW"] == "225"]
        if len(recs) >= 3:
            rate, relerr = prates[peak]
            m, e = raw_fwhm_mhz(recs, rate, relerr)
            N.append(density_units(130.0)); W.append(m); E.append(e)
    return N, W, E


def width_vs_density_probe(rows, peak, trates, prates, include_130=False):
    """Fit the raw FWHM(N) = W0 + beta_eff*N, the probe that does not depend on the line model."""
    N, W, E = condition_widths(rows, peak, trates, prates, include_130)
    if len(N) < 3:
        return None
    return collisional_slope(N, W, E)


def load_t_rates():
    """Return the scan rates on the transition axis of each block with their relative errors.

    The power-session rates are the combination of the before and after brackets of each peak.
    """
    path = C.RESULTS_DIR / "ruler_blocks.csv"
    trate, brackets = {}, defaultdict(dict)
    for r in csv.DictReader(open(path)):
        rr, ee = 2.0 * float(r["rate"]), 2.0 * float(r["rate_err"])
        if r["session"] == "T":
            trate[(r["peak"], r["T"])] = (rr, ee / rr)
        else:
            brackets[r["peak"]][r["bracket"]] = (rr, ee)
    prate = {}
    for peak, br in brackets.items():
        if "before" in br and "after" in br:
            (rb, eb), (ra, ea) = br["before"], br["after"]
            mean = 0.5 * (rb + ra)
            err = np.sqrt(0.5 * (eb ** 2 + ea ** 2) + (0.5 * (rb - ra)) ** 2)
            prate[peak] = (mean, err / mean)
    trate, prate = _apply_rate_models(trate, prate)
    syst = campaign_rate_relsyst()
    if syst > 0:
        for d in (trate, prate):
            for k, (rr, rel) in list(d.items()):
                d[k] = (rr, float(np.hypot(rel, syst)))
    return trate, prate


def _apply_rate_models(trate, prate):
    """Replace the rates by the time-resolved rate(t) model where acquisition times exist."""
    models = RM.read_models()
    if not models:
        return trate, prate
    clock = RM.load_clock()
    man = defaultdict(list)
    for r in csv.DictReader(open(C.MANIFEST_CSV)):
        if r["flag"] != "canonical":
            continue
        t = clock.get(pathlib.Path(r["file"]).name.lower())
        if t is not None:
            man[(r["role"], r["peak"], r["temperature_C"])].append(t)
    for (peak, T), _ in list(trate.items()):
        m = models.get(("T", peak))
        times = man.get(("t_sweep", peak, T))
        if not m or not times:
            continue
        span = m["t_max_epoch"] - m["t_min_epoch"]
        tc = float(np.mean(times))
        if not (m["t_min_epoch"] - 0.25 * span <= tc <= m["t_max_epoch"] + 0.25 * span):
            continue
        r, rel = RM.rate_at(m, tc)
        trate[(peak, T)] = (2.0 * r, rel)
    for peak in list(prate):
        m = models.get(("P", peak))
        times = man.get(("p_sweep", peak, "130"))
        if not m or not times:
            continue
        rates = np.array([RM.rate_at(m, t)[0] for t in times])
        rc, rel = RM.rate_at(m, float(np.mean(times)))
        rel = float(np.sqrt(rel ** 2 + np.var(rates) / rc ** 2))
        prate[peak] = (2.0 * rc, rel)
    return trate, prate


def _load_block_condition(recs, T_C, rate):
    """Load the traces of one block, apply the quality control, convert to frequency and return a condition dict for beta.fit."""
    freqs, volts = [], []
    for r in recs:
        t, v, info = load_trace(trace_path(r), with_info=True)
        m = trace_metrics(t, v)
        if any("truncated" in f or "dropout" in f
               for f in hard_flags(m, rf_on=False) + ingest_flags(info)):
            continue
        freqs.append(to_frequency(t, rate)); volts.append(v)
    if len(volts) < 3:
        return None
    law = condition_noise_model(volts)
    return {"T_C": float(T_C), "N_units": density_units(float(T_C)),
            "freqs": freqs, "volts": volts, "law": law}


def load_conditions(rows, peak, trates, prates=None):
    """Return the conditions of one peak for beta.fit.

    With prates=None only the three temperature-sweep conditions are returned, for diagnostics.
    """
    byT = defaultdict(list)
    for r in rows:
        if (r["flag"] == "canonical" and r["role"] == "t_sweep"
                and r["peak"] == peak and r["temperature_C"] in TSWEEP):
            byT[r["temperature_C"]].append(r)
    conds = []
    for T in TSWEEP:
        entry = trates.get((peak, T))
        if entry is None:
            continue
        cond = _load_block_condition(byT[T], T, entry[0])
        if cond is not None:
            conds.append(cond)
    if prates is not None and peak in prates:
        recs130 = [r for r in rows if r["flag"] == "canonical" and r["role"] == "p_sweep"
                   and r["peak"] == peak and r["power_mW"] == "225"]
        cond130 = _load_block_condition(recs130, 130.0, prates[peak][0])
        if cond130 is not None:
            conds.append(cond130)
    return conds


POOL_CONDITIONS_C = (70.0, 90.0, 110.0, 130.0)
POOLED_ANCHOR_C = 70.0        # the coldest end of the temperature range, with the weakest traces
POOLED_VARIANT = "70 to 130 C, the four lines with one common slope and one intercept per line"


def pooled_width_table(rows, peaks, trates, prates):
    """Return the sixteen model-independent widths as a (line, condition) table."""
    N_ref, W, E, used = None, [], [], []
    for peak in peaks:
        N, w, e = condition_widths(rows, peak, trates, prates, include_130=True)
        if len(N) != len(POOL_CONDITIONS_C):
            return None
        if N_ref is None:
            N_ref = N
        elif not np.allclose(N, N_ref):
            return None
        used.append(peak); W.append(w); E.append(e)
    if len(used) < 2:
        return None
    return used, np.asarray(N_ref, float), np.asarray(W, float), np.asarray(E, float)


def profile_f_range(ss_cond, df_cond, ss_int, df_int, n_line, dchi2=3.841):
    """Return the 95 percent profile range of the common-mode fraction f."""
    f = np.linspace(0.0, 1.0, 20001)[:-1]
    k1 = f + (1.0 - f) / n_line              # V as a fraction of the total
    k2 = 1.0 - f                             # s_ind^2 as a fraction of the total
    total = (ss_cond / k1 + ss_int / k2) / (df_cond + df_int)
    dev = (df_cond * np.log(k1 * total) + ss_cond / (k1 * total)
           + df_int * np.log(k2 * total) + ss_int / (k2 * total))
    inside = dev <= dev.min() + dchi2
    return float(f[inside].min()), float(f[inside].max())


def pooled_width_slope(N, W, E=None, n_frac_syst=N_SCALE_FRAC_SYST):
    """Fit a common floor-plus-slope model to a balanced (line, condition) width table."""
    N = np.asarray(N, float)
    W = np.asarray(W, float)
    n_line, n_cond = W.shape
    df_cond, df_int = n_cond - 2, (n_line - 1) * (n_cond - 1)
    if df_cond < 1 or df_int < 1:
        raise ValueError("pooled slope needs >= 3 conditions and >= 2 lines")

    wbar_cond = W.mean(axis=0)
    Nc = N - N.mean()
    S_NN = float(np.sum(Nc ** 2))
    lever = Nc / S_NN
    slope = float(lever @ wbar_cond)
    floor = float(np.mean(wbar_cond) - slope * float(np.mean(N)))
    resid_cond = wbar_cond - (floor + slope * N)
    ss_cond = float(np.sum(resid_cond ** 2))

    # The interaction residual is what is left of a width after the mean of its line
    # and the mean of its condition are removed. It does not contain the
    # condition-common departure, so it measures s_ind alone.
    inter = W - W.mean(axis=1, keepdims=True) - wbar_cond[None, :] + W.mean()
    ss_int = float(np.sum(inter ** 2))
    ms_cond, ms_int = ss_cond / df_cond, ss_int / df_int

    s_ind2, V = ms_int, ms_cond
    s_c2 = V - s_ind2 / n_line
    at_bound = bool(s_c2 < 0.0)
    if at_bound:
        # constrained REML with s_c^2 = 0: one variance component for both subspaces
        s_c2 = 0.0
        s_ind2 = (n_line * ss_cond + ss_int) / (df_cond + df_int)
        V = s_ind2 / n_line
        g_cond = df_cond / (df_cond + df_int)
        g_int = df_int / (n_line * (df_cond + df_int))
    else:
        g_cond, g_int = 1.0, 0.0
    dof_eff = float(V ** 2 / ((g_cond * ms_cond) ** 2 / df_cond
                              + (g_int * ms_int) ** 2 / df_int))

    se = float(np.sqrt(V / S_NN))
    t95 = float(student_t.ppf(0.95, dof_eff))
    bound95 = abs(slope) + t95 * se
    f_common = float(s_c2 / (s_c2 + s_ind2)) if (s_c2 + s_ind2) > 0 else 0.0
    f_lo, f_hi = profile_f_range(ss_cond, df_cond, ss_int, df_int, n_line)

    formal_err, rms_within = float("nan"), float("nan")
    if E is not None:
        E = np.asarray(E, float)
        var_mean = np.sum(E ** 2, axis=0) / n_line ** 2
        formal_err = float(np.sqrt(np.sum(lever ** 2 * var_mean)))
        rms_within = float(np.sqrt(np.mean(E ** 2)))

    return {
        "beta_eff": slope, "floor": floor,
        "formal_err": formal_err, "syst_err": se,
        "resid_rms": float(np.sqrt(V)), "snr": abs(slope) / se if se > 0 else 0.0,
        "dof": dof_eff, "t95": t95, "bound95": bound95,
        "n_frac_syst": n_frac_syst,
        "bound95_nscale": bound95 * (1.0 + n_frac_syst),
        # the slope is given as an upper value whatever its signal-to-noise ratio
        "verdict": "BOUND",
        "monotonic": bool(np.all(np.diff(wbar_cond[np.argsort(N)]) > 0)),
        "s_c": float(np.sqrt(s_c2)), "s_ind": float(np.sqrt(s_ind2)),
        "s_c2": float(s_c2), "s_ind2": float(s_ind2), "V": float(V),
        "f_common": f_common, "f_lo": f_lo, "f_hi": f_hi,
        "ms_cond": ms_cond, "ms_int": ms_int,
        "df_cond": df_cond, "df_int": df_int,
        "g_cond": g_cond, "g_int": g_int, "reml_at_bound": at_bound,
        "rms_within": rms_within, "S_NN": S_NN, "lever": lever,
        "wbar_cond": wbar_cond, "resid_cond": resid_cond,
        # residual of every width under the shared slope with the floor of its own line;
        # the number of lines that sit low at a condition is counted on it
        "resid_line_cond": W - W.mean(axis=1, keepdims=True) - slope * Nc[None, :],
        # the per-line slopes of the same construction (equal weights), whose
        # mean is equal to the pooled slope
        "slopes_line": W @ lever,
    }


def pooled_group_split(N, W, groups, s_ind2):
    """Compare the slopes of two groups of lines under the shared-slope model."""
    N = np.asarray(N, float)
    W = np.asarray(W, float)
    groups = list(groups)
    Nc = N - N.mean()
    S_NN = float(np.sum(Nc ** 2))
    lever = Nc / S_NN
    labels = sorted(set(groups))
    slopes = {g: float(lever @ W[[i for i, x in enumerate(groups) if x == g]].mean(axis=0))
              for g in labels}
    counts = {g: sum(1 for x in groups if x == g) for g in labels}
    out = {"slopes": slopes, "counts": counts}
    if len(labels) == 2:
        lo, hi = labels
        diff = slopes[hi] - slopes[lo]
        se = float(np.sqrt(s_ind2 * (1.0 / counts[hi] + 1.0 / counts[lo]) / S_NN))
        out.update({"label": f"{hi} minus {lo}", "diff": diff, "se": se,
                    "sigma": abs(diff) / se if se > 0 else float("inf")})
    return out


def anchor_narrowing_share(pooled, N, T_C, anchor_C=POOLED_ANCHOR_C):
    """Return the share of the pooled slope that comes from the narrowing at the coldest point."""
    T_C = np.asarray(T_C, float)
    i = int(np.argmin(np.abs(T_C - anchor_C)))
    resid = float(pooled["resid_cond"][i])
    d_slope = float(pooled["lever"][i]) * resid
    return {
        "anchor_C": float(T_C[i]),
        "share": d_slope / pooled["beta_eff"] if pooled["beta_eff"] else float("nan"),
        "shortfall_mhz": -resid,
        "shortfall_frac": -resid / float(pooled["wbar_cond"][i]),
        "slope_without": pooled["beta_eff"] - d_slope,
        "n_lines_low": int(np.sum(pooled["resid_line_cond"][:, i] < 0.0)),
    }


def pooled_probe_rows(fields, pooled, split, anchor, chi2_line, gain, worst_peak):
    """Return the pooled fit as rows of results/beta_self_probe.csv."""
    def row(name, variant, **vals):
        r = {k: "" for k in fields}
        r["peak"], r["variant"], r["single_line"] = name, variant, "no"
        r.update(vals)
        return r

    head = row("pooled_slope", POOLED_VARIANT,
               **{k: pooled[k] for k in
                  ("beta_eff", "formal_err", "syst_err", "resid_rms", "snr",
                   "dof", "t95", "bound95", "n_frac_syst", "bound95_nscale",
                   "verdict", "monotonic")})
    return [
        head,
        row("pooled_s_c", "width scatter common to the lines of one condition (MHz), restricted maximum "
            "likelihood on the sixteen widths", beta_eff=pooled["s_c"]),
        row("pooled_s_ind", "width scatter of the single lines (MHz), restricted maximum likelihood on the "
            "sixteen widths. It contains the error within a block", beta_eff=pooled["s_ind"]),
        # pooled_rms_within must be below pooled_s_ind. Otherwise the sixteen widths scatter less than
        # their error bars and the two-component model does not describe them.
        row("pooled_rms_within", "rms width error within a block (MHz), from the repeats and the sweep rate",
            beta_eff=pooled["rms_within"]),
        row("pooled_f_common", "fraction of the variance common to the lines, s_c^2/(s_c^2+s_ind^2)",
            beta_eff=pooled["f_common"]),
        row("pooled_f_common_lo", "the same fraction, lower end of the 95% profile interval (dchi2 < 3.841)",
            beta_eff=pooled["f_lo"]),
        row("pooled_f_common_hi", "the same fraction, upper end of the 95% profile interval (dchi2 < 3.841)",
            beta_eff=pooled["f_hi"]),
        row("pooled_gain_vs_worst_perline",
            f"largest 95% upper value of a single line ({worst_peak}) divided by the pooled one",
            beta_eff=gain),
        row("pooled_share_70C",
            f"fraction of the pooled slope due to the widths at {anchor['anchor_C']:.0f} C, which lie below "
            "the fitted line and have the lowest signal-to-noise ratio", beta_eff=anchor["share"]),
        row("pooled_isotope_split",
            f"{split['label']} Rb, difference between the pooled slopes of the two isotopes. Expected to be zero",
            beta_eff=split["diff"], formal_err=split["se"], snr=split["sigma"]),
        row("pooled_perline_chi2",
            "chi2 per degree of freedom of the four single-line slopes about the common slope, with their "
            "total errors", beta_eff=chi2_line,
            dof=len(pooled["slopes_line"]) - 1),
    ]


def main() -> int:
    """Fit beta_self per peak, run the model-independent width probes and write the results tables."""
    take_script_lock("run_beta_self")
    rows = load_manifest()
    dropped = outlier_files()
    if dropped:
        rows = [r for r in rows if r["file"] not in dropped]
        print(f"excluding {len(dropped)} sibling outlier(s) from every fit here: "
              + ", ".join(sorted(dropped)))
    trates, prates = load_t_rates()

    results = []
    fits = {}
    for peak in PEAKS:
        conds = load_conditions(rows, peak, trates, prates)
        if len(conds) < 2:
            print(f"[skip] {peak}: {len(conds)} temperatures"); continue
        fit = fit_beta_self(conds, transit_ref_mhz=C.TRANSIT_FWHM_ASSUMED_MHZ)
        fits[peak] = (fit, conds)
        results.append({"peak": peak, **{k: fit[k] for k in
                        ("beta_self", "beta_self_err", "sigma_laser", "sigma_laser_err",
                         "chi2_red", "corr_beta_laser", "noise_floor_limited",
                         "beta_at_bound", "sigma_laser_at_bound")}, "status": "PRELIM"})

    with open(C.RESULTS_DIR / "beta_self.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(results)

    swap_rows = []
    for peak, (fit_w, conds) in fits.items():
        uni = fit_beta_self([dict(c, law=None) for c in conds],
                            transit_ref_mhz=C.TRANSIT_FWHM_ASSUMED_MHZ)
        swap_rows.append({
            "peak": peak,
            "isotope": _CONST.PEAKS[peak]["isotope"],
            "beta_measured_law": f"{fit_w['beta_self']:.4f}",
            "beta_uniform": f"{uni['beta_self']:.4f}",
            "shift": f"{uni['beta_self'] - fit_w['beta_self']:+.4f}",
            "unit": "MHz per 1e12 cm^-3",
            "status": "DIAGNOSTIC",
        })
    if swap_rows:
        with open(C.RESULTS_DIR / "noise_law_swap.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(swap_rows[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(swap_rows)
        mx = max(abs(float(r["shift"])) for r in swap_rows)
        print(f"\n  noise-law swap (measured weights -> uniform): max |d beta| = {mx:.4f} "
              f"MHz/1e12, wrote results/noise_law_swap.csv")

    print("=" * 74)
    print("beta_self in MHz per 1e12 cm^-3, with the transit width of the assumed waist:")
    print(f"{'peak':>6s} {'beta_self':>16s} {'sigma_laser':>14s} {'chi2':>6s} {'corr(b,L)':>9s}")
    for r in results:
        print(f"{r['peak']:>6s} {r['beta_self']:>7.3f}+/-{r['beta_self_err']:<7.3f} "
              f"{r['sigma_laser']:>6.2f}+/-{r['sigma_laser_err']:<5.2f} "
              f"{r['chi2_red']:>6.2f} {r['corr_beta_laser']:>9.2f}")

    # ---- consistency of beta between peaks and pooling within an isotope ----
    print(f"\n{'-'*74}\nConsistency of beta_self between the four peaks:")
    iso = {"4121": 87, "4207": 87, "4154": 85, "4192": 85}
    bp = {r["peak"]: (r["beta_self"], r["beta_self_err"]) for r in results}
    for isotope in (87, 85):
        ps = [p for p in ("4121", "4207", "4154", "4192") if iso[p] == isotope and p in bp]
        if len(ps) < 2:
            continue
        v = np.array([float(bp[p][0]) for p in ps])
        e = np.array([float(bp[p][1]) for p in ps])
        wmean = np.sum(v / e ** 2) / np.sum(1 / e ** 2)
        werr = 1.0 / np.sqrt(np.sum(1 / e ** 2))
        chi2 = np.sum(((v - wmean) / e) ** 2) / max(len(ps) - 1, 1)
        pull = {p: (float(bp[p][0]) - wmean) / float(bp[p][1]) for p in ps}
        worst = max(pull, key=lambda k: abs(pull[k]))
        print(f"  {isotope}Rb {ps}: pooled beta = {wmean:.4f}+/-{werr:.4f}  "
              f"chi2/dof={chi2:.1f}  "
              f"({'consistent' if chi2 < 3 else 'inconsistent'}; "
              f"worst {worst} at {pull[worst]:+.1f}sigma)")
    # consistency between the peaks of the collisional width at 110 C
    N110 = density_units(110.0)
    gc110 = [(r["peak"], r["beta_self"] * N110, r["beta_self_err"] * N110) for r in results]
    vals = np.array([g[1] for g in gc110]); errs = np.array([g[2] for g in gc110])
    wmean = np.sum(vals / errs ** 2) / np.sum(1 / errs ** 2)
    chi2_cross = np.sum(((vals - wmean) / errs) ** 2) / max(len(vals) - 1, 1)
    print("\ncollisional width at 110 C by peak: " +
          ", ".join(f"{p}={v:.2f}" for p, v, e in gc110) +
          f"  | chi2/dof about the weighted mean = {chi2_cross:.1f}")

    # half-maximum width against density, without a line-shape model
    print(f"\n{'-'*74}\nslope of the half-maximum width against density (no line-shape model):")
    print(f"{'peak':>6s} {'beta_eff':>10s} {'formal':>8s} {'+syst':>8s} "
          f"{'resid':>7s} {'sig':>5s} {'mono':>5s}  verdict")
    probe_rows = []
    _lever = density_units(130.0) / density_units(70.0)
    variant = f"70 to 130 C, four temperatures in one optical configuration, density ratio {_lever:.1f}"
    print(f"  --- {variant} ---")
    for peak in PEAKS:
        pr = width_vs_density_probe(rows, peak, trates, prates, include_130=True)
        if pr is None:
            continue
        probe_rows.append({"peak": peak, "variant": variant, "single_line": "yes",
                          **{k: pr[k] for k in
                          ("beta_eff", "formal_err", "syst_err", "resid_rms", "snr",
                           "dof", "t95", "bound95", "n_frac_syst",
                           "bound95_nscale", "verdict", "monotonic")}})
        print(f"{peak:>6s} {pr['beta_eff']:>10.4f} {pr['formal_err']:>8.4f} "
              f"{pr['syst_err']:>8.4f} {pr['resid_rms']:>7.3f} {pr['snr']:>5.1f} "
              f"{('yes' if pr['monotonic'] else 'NO'):>5s}  {pr['verdict']}"
              + (f" (<{pr['bound95_nscale']:.3f} @95%; t({pr['dof']})="
                 f"{pr['t95']:.2f}, x{1 + pr['n_frac_syst']:.1f} N-scale)"
                 if pr['verdict'] == 'BOUND' else ""))
    pooled_rows = []
    perline = {r["peak"]: r for r in probe_rows}
    table = pooled_width_table(rows, PEAKS, trates, prates)
    if table is None or len(perline) < len(PEAKS):
        print("\nThe table of four lines by four temperatures is incomplete. The pooled fit is not computed.")
    else:
        used, Npool, Wpool, Epool = table
        pooled = pooled_width_slope(Npool, Wpool, Epool)
        split = pooled_group_split(Npool, Wpool,
                                   [_CONST.PEAKS[p]["isotope"] for p in used],
                                   pooled["s_ind2"])
        anchor = anchor_narrowing_share(pooled, Npool, POOL_CONDITIONS_C)
        # each single-line slope is compared with the common slope in units of its total error
        pulls = {p: (float(perline[p]["beta_eff"]) - pooled["beta_eff"])
                 / float(perline[p]["syst_err"]) for p in used}
        chi2_line = sum(v ** 2 for v in pulls.values()) / max(len(used) - 1, 1)
        worst_peak = max(perline, key=lambda p: float(perline[p]["bound95_nscale"]))
        worst = float(perline[worst_peak]["bound95_nscale"])
        gain = worst / pooled["bound95_nscale"]
        pooled_rows = pooled_probe_rows(list(probe_rows[0].keys()), pooled, split,
                                        anchor, chi2_line, gain, worst_peak)

        print(f"\n{'-'*74}\npooled fit, one common slope and one intercept per line:")
        print(f"  design: {Wpool.shape[0]} lines x {Wpool.shape[1]} conditions "
              f"({', '.join(f'{t:.0f}' for t in POOL_CONDITIONS_C)} C), "
              f"density ratio {Npool.max() / Npool.min():.1f}, "
              f"lines {', '.join(used)}")
        print(f"  pooled slope = {pooled['beta_eff']:+.5f} +/- {pooled['syst_err']:.5f} "
              f"MHz per 1e12 cm^-3   (error within the blocks alone: {pooled['formal_err']:.5f})")
        print(f"  95% upper value < {pooled['bound95_nscale']:.5f}   "
              f"(|b| + t95*err = {pooled['bound95']:.5f}, then "
              f"times {1 + pooled['n_frac_syst']:.1f} for the density scale, with "
              f"t(0.95, {pooled['dof']:.2f}) = {pooled['t95']:.2f})")
        print(f"  variance: s_c = {pooled['s_c']:.4f} MHz (common to a condition), "
              f"s_ind = {pooled['s_ind']:.4f} MHz (per line), "
              f"rms within a block {pooled['rms_within']:.4f} MHz")
        print(f"            f = {pooled['f_common']:.3f} "
              f"[{pooled['f_lo']:.3f}, {pooled['f_hi']:.3f}] 95% profile, "
              f"V = {pooled['V']:.5f} MHz^2, dof_eff = {pooled['dof']:.2f}"
              + ("  (maximum at the boundary s_c = 0)" if pooled["reml_at_bound"] else ""))
        # in a complete table the mean of the single-line slopes equals the pooled slope
        ident = abs(float(np.mean(pooled["slopes_line"])) - pooled["beta_eff"])
        print(f"  mean of the single-line slopes minus the pooled slope: {ident:.1e} MHz per 1e12 cm^-3")
        print("  single-line slopes minus the common slope, in units of their total errors: "
              + ", ".join(f"{p} {pulls[p]:+.1f}s" for p in used)
              + f"  chi2/dof = {chi2_line:.2f}")
        print(f"  difference between the isotopes, {split['label']} Rb = "
              f"{split['diff']:+.5f} +/- {split['se']:.5f} ({split['sigma']:.1f} sigma from zero)")
        print(f"  widths at {anchor['anchor_C']:.0f} C: the mean of the condition lies "
              f"{-100 * anchor['shortfall_frac']:+.1f}% ({-anchor['shortfall_mhz']:+.3f} MHz) from the fitted line, "
              f"{anchor['n_lines_low']} of {Wpool.shape[0]} lines are below it, and the condition accounts for "
              f"{100 * anchor['share']:+.1f}% of the pooled slope (without it {anchor['slope_without']:+.5f})")
        print(f"  largest single-line upper value {worst:.5f} ({worst_peak}), pooled "
              f"{pooled['bound95_nscale']:.5f}, ratio {gain:.2f}")


    with open(C.RESULTS_DIR / "beta_self_probe.csv", "w", newline="") as f:
        if probe_rows:
            # the status BOUND refers to the one-sided upper value of each slope
            w = csv.DictWriter(f, fieldnames=[*probe_rows[0].keys(), "status"], lineterminator="\n")
            w.writeheader()
            w.writerows({**row, "status": "BOUND"} for row in probe_rows + pooled_rows)

    n_nonmono = sum(1 for p in probe_rows if not p["monotonic"])
    print(f"\n{n_nonmono} of {len(probe_rows)} lines have a width that is not monotonic in density.")
    print("The scatter of the widths between acquisition blocks is the largest error, so these slopes are "
          "given as upper values.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
