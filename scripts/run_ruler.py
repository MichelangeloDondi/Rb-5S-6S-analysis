#!/usr/bin/env python3
"""Calibrate the frequency axis from every EOM ruler block of the 2025 data and write the ruler tables."""

from __future__ import annotations

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s.constants import TOOTH_SPACING_LASER_HZ  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.noise import condition_noise_model  # noqa: E402
from rb5s6s.qc import (trace_metrics, hard_flags, ingest_flags,  # noqa: E402
                       group_outlier)
from rb5s6s.ruler import (fit_comb_free_centers, combine_block,  # noqa: E402
                          validated_comb_fit)
from rb5s6s import rate_model as RMOD  # noqa: E402

MHZ_PER_TOOTH = TOOTH_SPACING_LASER_HZ / 1e6  # 6.25 MHz, laser axis

TRACE_HEADER = [
    "file", "session", "peak", "T", "bracket", "repeat_idx",
    "delta_ms", "delta_err_ms", "rate_MHzms", "width_ms", "chi2_red",
    "init_fallback", "acf_score",
    # the seven fitted tooth heights, k = -3 .. +3
    "h_m3", "h_m2", "h_m1", "h_0", "h_p1", "h_p2", "h_p3",
    "fit_rms", "resid_norm", "n_fitted", "t0_ms",
    # the top-three amplitude verdict. top3_gated says whether the verdict was
    # applied in this run (config.RULER_TOP3_GATED) or only recorded, which is
    # the difference between a diagnostic and an exclusion rule.
    "top3_ok", "top3_marginal", "rank_m1", "rank_p1", "n_railed", "verdict",
    "top3_gated",
    *(("fold_k", "fold_misfit", "fold_chi2_nsigma")
      if C.RULER_FOLD_SEED == "amplitude" else ()),
    "reindex_action", "reindex_j", "excised_k", "n_refits", "delta_advised_ms",
    "excluded_advised", "excluded", "excluded_reason",
    # the trim record written by the residual-tail trimmer (rb5s6s/trim.py)
    "trimmed", "trim_start_ms", "trim_end_ms", "trim_reason",
    # the group outlier rule. An outlier keeps its row and enters no
    # fit, like an excluded trace.
    "outlier", "outlier_reason",
]
_H_COLS = ["h_m3", "h_m2", "h_m1", "h_0", "h_p1", "h_p2", "h_p3"]

OUTLIER_REASON = "spacing_outlier"
"""The only reason string that the spacing-outlier exclusion writes."""


def trace_row(r, session, peak, T, bracket, f, rate, outlier=False):
    """Return one ruler trace as a dict ordered as TRACE_HEADER."""
    row = {"file": r["file"], "session": session, "peak": peak, "T": T,
           "bracket": bracket, "repeat_idx": r["repeat_idx"],
           "delta_ms": f["delta_ms"], "delta_err_ms": f["delta_err_ms"],
           "rate_MHzms": rate, "width_ms": f["width_ms"],
           "chi2_red": f["chi2_red"], "init_fallback": f["init_fallback"],
           "acf_score": f["acf_score"]}
    row.update(dict(zip(_H_COLS, f["heights"])))
    for k in ("fit_rms", "resid_norm", "n_fitted", "t0_ms", "rank_m1", "rank_p1",
              "n_railed", "verdict", "top3_gated",
              *(("fold_k", "fold_misfit", "fold_chi2_nsigma")
                if C.RULER_FOLD_SEED == "amplitude" else ()),
              "reindex_action", "reindex_j",
              "excised_k", "n_refits", "delta_advised_ms", "excluded_advised",
              "excluded", "excluded_reason", "trimmed",
              "trim_start_ms", "trim_end_ms", "trim_reason"):
        row[k] = f[k]
    row["top3_ok"] = f["top3_ok"]
    row["top3_marginal"] = f["marginal"]
    row["outlier"] = int(bool(outlier))
    row["outlier_reason"] = OUTLIER_REASON if outlier else ""
    return row


def block_key(r):
    """Return the key of the block of a ruler trace: session, peak, temperature and bracket."""
    if r["role"] == "ruler_t":
        return ("T", r["peak"], r["temperature_C"], "")
    return ("P", r["peak"], "130", r["bracket"])  # before/after brackets


def rate_of(delta_ms, delta_err_ms):
    """Return the rate in MHz/ms (laser axis) and its error from the tooth spacing Δ (ms)."""
    rate = MHZ_PER_TOOTH / delta_ms
    return rate, rate * delta_err_ms / delta_ms


def combine_rates(rates, errs):
    """Return the inverse-variance mean, its error inflated by the scatter as in the PDG procedure, and chi2_red."""
    rates, errs = np.asarray(rates), np.asarray(errs)
    w = 1.0 / errs ** 2
    mean = float(np.sum(w * rates) / np.sum(w))
    err = float(1.0 / np.sqrt(np.sum(w)))
    chi2 = float(np.sum(w * (rates - mean) ** 2) / max(len(rates) - 1, 1))
    if chi2 > 1.0:
        err *= np.sqrt(chi2)
    return mean, err, chi2


def _clipped_mean(x, nsigma=3.0):
    """Return the mean after iteratively dropping members that lie more than `nsigma` sample standard deviations from the running mean."""
    keep = np.ones(len(x), dtype=bool)
    while keep.sum() > 2:
        mu, sd = float(np.mean(x[keep])), float(np.std(x[keep], ddof=1))
        if sd <= 0:
            break
        drop = keep & (np.abs(x - mu) > nsigma * sd)
        if not drop.any():
            break
        keep &= ~drop
    return float(np.mean(x[keep]))


def estimator_family(rates, errs, sessions):
    """Return eight estimators of the campaign rate and the half-range of their values."""
    rates = np.asarray(rates, dtype=float)
    errs = np.asarray(errs, dtype=float)
    sessions = np.asarray(sessions)
    fam = {
        "invvar_pdg": combine_rates(rates, errs)[0],
        "unweighted": float(np.mean(rates)),
        "median": float(np.median(rates)),
        "clipped3": _clipped_mean(rates),
    }
    for name, sel in (("P_only", sessions == "P"), ("T_only", sessions == "T")):
        fam[name] = combine_rates(rates[sel], errs[sel])[0] if sel.sum() >= 2 else np.nan
    loo = [combine_rates(np.delete(rates, i), np.delete(errs, i))[0]
           for i in range(len(rates))]
    fam["loo_min"], fam["loo_max"] = float(min(loo)), float(max(loo))
    vals = np.array([v for v in fam.values() if np.isfinite(v)])
    return fam, float(0.5 * (vals.max() - vals.min()))


def position_mismatch_relerr(nlmap_rows):
    """Return the relative rate error that arises because the rulers and the lines sit at different positions in the acquisition window."""
    if len(nlmap_rows) < 2:
        return 0.0, float("nan"), float("nan")
    pos = np.array([r[0] for r in nlmap_rows], dtype=float)
    rel = np.array([r[1] for r in nlmap_rows], dtype=float)
    rel_err = np.array([r[2] for r in nlmap_rows], dtype=float)
    cnt = np.array([r[3] for r in nlmap_rows], dtype=float)
    # count-weighted median position: where the ruler measurement actually sits
    order = np.argsort(pos)
    cw = np.cumsum(cnt[order]) / cnt.sum()
    ruler_pos = float(pos[order][int(np.searchsorted(cw, 0.5))])

    qc = C.RESULTS_DIR / "qc_metrics.csv"
    if not qc.exists():
        return 0.0, ruler_pos, float("nan")
    peaks = [float(r["peak_pos_ms"]) for r in csv.DictReader(open(qc))
             if r["flag"] == "canonical" and r["rf_on"] == "False"]
    if not peaks:
        return 0.0, ruler_pos, float("nan")
    line_pos = float(np.median(peaks))

    r_r = float(np.interp(ruler_pos, pos[order], rel[order]))
    r_l = float(np.interp(line_pos, pos[order], rel[order]))
    e_r = float(np.interp(ruler_pos, pos[order], rel_err[order]))
    e_l = float(np.interp(line_pos, pos[order], rel_err[order]))
    # take the larger of the two, so that no mismatch smaller than the resolution
    # of the map is quoted
    return max(abs(r_l - r_r), float(np.hypot(e_r, e_l))), ruler_pos, line_pos


def main() -> int:
    """Fit every ruler trace, combine the blocks, and write the ruler tables and the campaign rate."""
    rows = load_manifest()
    blocks = defaultdict(list)
    for r in rows:
        if r["flag"] == "canonical" and r["rf_on"] == "True":
            blocks[block_key(r)].append(r)

    print(f"ruler calibration over {len(blocks)} blocks ...")
    RESULTS_DIR = C.RESULTS_DIR
    RESULTS_DIR.mkdir(exist_ok=True)

    block_out, trace_out, nlmap_pts = [], [], []
    outliers = []
    for key in sorted(blocks):
        session, peak, T, bracket = key
        traces, tvs, skipped = [], [], 0
        for r in blocks[key]:
            t, v, info = load_trace(trace_path(r), with_info=True)
            m = trace_metrics(t, v, rf_on=True)
            # skip only traces that are unusable as rulers (many dropouts or no comb);
            # a low signal-to-noise ratio is not a reason to skip, because the fit and the combination handle it.
            hf = hard_flags(m, rf_on=True) + ingest_flags(info)
            if any("dropout" in f or "no comb" in f or "truncated" in f for f in hf):
                skipped += 1
                continue
            traces.append(r); tvs.append((t, v))
        if len(tvs) < 2:
            print(f"  [skip] {key}: only {len(tvs)} usable traces")
            continue

        law = condition_noise_model([v for _, v in tvs])
        recs = []
        for (r, (t, v)) in zip(traces, tvs):
            try:
                f = validated_comb_fit(t, v, law)
            except RuntimeError as e:
                print(f"  [warn] fit failed {r['file']}: {e}")
                continue
            recs.append((r, t, v, f))

        cand = [i for i, (_, _, _, f) in enumerate(recs) if not f["excluded"]]
        iout, dev, thr = group_outlier([recs[i][3]["delta_ms"] for i in cand],
                                       floor_frac=C.OUTLIER_MAD_FLOOR_FRAC, m=1)
        drop = cand[iout] if iout is not None else None
        if drop is not None:
            outliers.append({"file": recs[drop][0]["file"], "block": key,
                             "delta_ms": recs[drop][3]["delta_ms"],
                             "dev": dev, "thr": thr, "n": len(cand)})

        fits, fits_all, nfallback, block_nl = [], [], 0, []
        for i, (r, t, v, f) in enumerate(recs):
            rate, _ = rate_of(f["delta_ms"], f["delta_err_ms"])
            trace_out.append(trace_row(r, session, peak, T, bracket, f, rate,
                                       outlier=(i == drop)))
            # An excluded or outlier trace keeps its row and contributes
            # nothing to the block spacing, the campaign rate or the
            # nonlinearity map.
            if f["excluded"]:
                continue
            fits_all.append(f)
            if i == drop:
                continue
            nfallback += int(f["init_fallback"])
            fits.append(f)
            # free-center diagnostic gives local (position, rate) tooth-pair points
            try:
                fc = fit_comb_free_centers(t, v, f, law)
                cs = sorted(zip(fc["n"], fc["centers_ms"], fc["center_err_ms"]))
                for (n1, c1, e1), (n2, c2, e2) in zip(cs, cs[1:]):
                    if n2 - n1 == 1 and (c2 - c1) > 0:
                        dc = c2 - c1
                        local_rate = MHZ_PER_TOOTH / dc
                        # error on rate = rate * relative error on the spacing dc
                        rate_err_pt = local_rate * np.hypot(e1, e2) / dc
                        block_nl.append((0.5 * (c1 + c2), local_rate, rate_err_pt))
            except RuntimeError:
                pass

        if len(fits) < 2:
            continue
        blk = combine_block(fits)
        blk_all = combine_block(fits_all)
        rate, rate_err = rate_of(blk["delta_ms"], blk["delta_err_ms"])
        rate_all, _ = rate_of(blk_all["delta_ms"], blk_all["delta_err_ms"])
        for pos, lr, le in block_nl:
            nlmap_pts.append((pos, lr / rate, le / rate))
        block_out.append({
            "session": session, "peak": peak, "T": T, "bracket": bracket,
            "delta_ms": blk["delta_ms"], "delta_err_ms": blk["delta_err_ms"],
            "rate": rate, "rate_err": rate_err, "block_chi2_red": blk["block_chi2_red"],
            "n": blk["n"], "n_fallback": nfallback, "skipped": skipped,
            # the same block with the outlier kept, so that the effect of the removal can be read from the table
            "n_outlier": int(drop is not None),
            "delta_ms_all": blk_all["delta_ms"],
            "delta_err_ms_all": blk_all["delta_err_ms"],
            "rate_all": rate_all,
            "block_chi2_red_all": blk_all["block_chi2_red"],
        })

    # ---- nonlinearity map (needed before the campaign rate, because the
    # systematic of the ruler position against the line position uses it) ----
    rows_map = []
    if nlmap_pts:
        pts = np.array(nlmap_pts)
        pos, rrel, le = pts[:, 0], pts[:, 1], pts[:, 2]  # rrel = local rate over block rate
        edges = np.linspace(pos.min(), pos.max(), C.RULER_NLMAP_NBINS + 1)
        for i in range(C.RULER_NLMAP_NBINS):
            mask = (pos >= edges[i]) & (pos < edges[i + 1])
            if mask.sum() >= 3:
                ww = 1.0 / le[mask] ** 2
                r = float(np.sum(ww * rrel[mask]) / np.sum(ww))
                e = float(1.0 / np.sqrt(np.sum(ww)))
                rows_map.append((0.5 * (edges[i] + edges[i + 1]), r, e, int(mask.sum())))
        with open(RESULTS_DIR / "ruler_nlmap.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["pos_ms", "rate_rel", "rate_rel_err", "n", "status"])
            w.writerows((*row, "CALIB") for row in rows_map)

    # ---- write tables ----
    with open(RESULTS_DIR / "ruler_traces.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[*TRACE_HEADER, "status"], lineterminator="\n")
        w.writeheader()
        w.writerows({**row, "status": "CALIB"} for row in trace_out)
    with open(RESULTS_DIR / "ruler_blocks.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[*block_out[0].keys(), "status"], lineterminator="\n")
        w.writeheader()
        w.writerows({**row, "status": "CALIB"} for row in block_out)

    # ---- campaign rate ----
    rates = np.array([b["rate"] for b in block_out])
    errs = np.array([b["rate_err"] for b in block_out])
    sess = np.array([b["session"] for b in block_out])
    crate, cerr, cchi2 = combine_rates(rates, errs)
    crate_all = combine_rates(np.array([b["rate_all"] for b in block_out]), errs)[0]
    fam, spread = estimator_family(rates, errs, sess)
    pmis, ruler_pos, line_pos = position_mismatch_relerr(rows_map)
    err_total = float(np.hypot(cerr, spread))
    with open(C.RESULTS_DIR / "ruler_campaign.csv", "w", newline="") as f:
        wc = csv.DictWriter(f, fieldnames=["rate_laser", "rate_laser_err", "block_chi2_red",
                                           "n_blocks", "scatter_pct",
                                           "rate_est_spread", "rate_err_total",
                                           "position_mismatch_relerr",
                                           "rate_laser_with_outliers", "status"], lineterminator="\n")
        wc.writeheader()
        wc.writerow({"rate_laser": crate, "rate_laser_err": cerr, "block_chi2_red": cchi2,
                     "n_blocks": len(block_out),
                     "scatter_pct": float(100 * rates.std() / rates.mean()),
                     "rate_est_spread": spread, "rate_err_total": err_total,
                     "position_mismatch_relerr": pmis,
                     "rate_laser_with_outliers": crate_all, "status": "MEASURED"})
    print(f"\n{'='*70}\nCampaign rate (laser axis): {crate:.5f} +/- {cerr:.5f} MHz/ms"
          f"  (block chi2_red {cchi2:.1f})")
    print(f"  = {crate*2:.5f} MHz/ms transition axis; mean tooth spacing "
          f"{MHZ_PER_TOOTH/crate:.1f} ms; block spread {100*rates.std()/rates.mean():.1f}% RMS")
    print(f"  blocks: {len(block_out)}, plain range {rates.min():.4f}-{rates.max():.4f}")

    # ---- how much of the rate depends on the choice of estimator ----
    print(f"\n{'-'*70}\nEstimator family (the same blocks, eight ways):")
    for name, val in fam.items():
        print(f"  {name:<12s} {val:.7f}   ({1e2*(val - crate)/crate:+.4f}% of central)")
    print(f"  half-range rate_est_spread = {spread:.7f} "
          f"({1e2*spread/crate:.4f}% of the central rate)")
    print(f"  ruler-against-line position mismatch = {1e2*pmis:.4f}% "
          f"(rulers at {ruler_pos:.0f} ms, lines at {line_pos:.0f} ms)")
    print(f"  rate_err_total = {err_total:.7f} against rate_laser_err "
          f"{cerr:.7f}, a factor {err_total/cerr:.2f}")

    trace_dicts = [{k: str(row[k]) for k in TRACE_HEADER}
                   for row in trace_out
                   if not row["excluded"] and not row["outlier"]]
    models = RMOD.fit_rate_models(trace_dicts, RMOD.load_clock())
    if models:
        RMOD.write_models(models)
        print(f"  rate(t) models: {len(models)} (session,peak) fits -> "
              f"results/{RMOD.MODEL_CSV}")

    gated = bool(C.RULER_TOP3_GATED)
    verdicts = Counter(r["verdict"] for r in trace_out)
    actions = Counter(r["reindex_action"] for r in trace_out)
    reasons = Counter(r["excluded_reason"] for r in trace_out
                      if r["excluded_advised"])
    nq = sum(1 for r in trace_out if r["excluded"])
    nadv = sum(1 for r in trace_out if r["excluded_advised"])
    shifts = [abs(r["delta_advised_ms"] - r["delta_ms"]) for r in trace_out]
    print(f"\n{'-'*70}\nTooth-indexing validity over {len(trace_out)} fitted ruler traces "
          f"({'applied' if gated else 'recorded only, config.RULER_TOP3_GATED is False'}):")
    print("  top-three verdict: " + ", ".join(
        f"{v} {verdicts.get(v, 0)}" for v in ("PASS", "MARGINAL", "FAIL")))
    print("  correction:        " + ", ".join(
        f"{a} {actions.get(a, 0)}" for a in ("none", "phase_shift", "excision")))
    if C.RULER_FOLD_SEED == "amplitude":
        folds = Counter(int(r["fold_k"]) for r in trace_out)
        moved = [r for r in trace_out if int(r["fold_k"])]
        cost = [r["fold_chi2_nsigma"] for r in moved
                if np.isfinite(r["fold_chi2_nsigma"])]
        print(f"  fold seed:         {len(moved)} of {len(trace_out)} numbered off "
              f"the window-center rule (" + ", ".join(
                  f"k {k:+d} on {n}" for k, n in sorted(folds.items()) if k) + ")")
        if cost:
            print(f"    consistency check: the amplitude fold costs "
                  f"{min(cost):+.2f} to {max(cost):+.2f} sigma of chi2_red against "
                  f"the proximity fold, median {float(np.median(cost)):+.2f}, and "
                  f"{sum(1 for c in cost if c > 1.0)} exceed one sigma")
        mis = [r["fold_misfit"] for r in trace_out if np.isfinite(r["fold_misfit"])]
        if mis:
            print(f"    seed misfit against the Bessel law: {min(mis):.4f} to "
                  f"{max(mis):.4f}, median {float(np.median(mis)):.4f}")
    print(f"  largest change of spacing by the correction: {max(shifts):.2f} ms "
          f"({sum(1 for s in shifts if s > 0.01)} traces would move at all)")
    if gated:
        print(f"  excluded traces: {nq} trace(s) excluded from every block, "
              f"from the campaign rate and from the nonlinearity map")
    else:
        print(f"  excluded traces: {nq} excluded. {nadv} trace(s) would be "
              f"excluded if the verdict were applied, and they are not:")
    for reason, n in sorted(reasons.items()):
        print(f"    {n:>3d}  {reason}")
        for r in trace_out:
            if r["excluded_reason"] == reason:
                print(f"         {r['file']}  (delta {r['delta_ms']:.2f} ms, "
                      f"ranks {r['rank_m1']}/{r['rank_p1']}, "
                      f"{r['n_railed']} railed, {r['n_refits']} refits)")
    if not reasons:
        print("    none")

    # ---- count of trimmed traces ----
    ntrim = sum(1 for r in trace_out if r["trimmed"])
    nrefuse = sum(1 for r in trace_out if r["trim_reason"].startswith("refused"))
    print(f"\n{'-'*70}\nResidual-tail trim over {len(trace_out)} fitted ruler traces: "
          f"{ntrim} trimmed, {nrefuse} rejected, "
          f"{len(trace_out) - ntrim - nrefuse} untouched")
    for r in trace_out:
        if r["trimmed"]:
            print(f"    {r['file']}  keeps {r['trim_start_ms']:.0f} to "
                  f"{r['trim_end_ms']:.0f} ms  ({r['trim_reason']})")

    # ---- count of outliers ----
    print(f"\n{'-'*70}\nSpacing outliers removed, one pass, at most one per block:")
    if outliers:
        for o in outliers:
            s, p, T, br = o["block"]
            print(f"    {o['file']}  block {s} {p} T{T} {br or '-'} (n={o['n']}): "
                  f"delta {o['delta_ms']:.2f} ms, deviation {o['dev']:.2f} against "
                  f"a threshold of {o['thr']:.2f}")
        print("  block spacings with and without the removals:")
        print(f"    {'block':<22s} {'with (ms)':>16s} {'without (ms)':>16s} {'n':>4s}")
        for b in block_out:
            if not b["n_outlier"]:
                continue
            name = f"{b['session']} {b['peak']} T{b['T']} {b['bracket'] or '-'}"
            print(f"    {name:<22s} {b['delta_ms_all']:>8.2f}+/-{b['delta_err_ms_all']:<7.2f}"
                  f" {b['delta_ms']:>8.2f}+/-{b['delta_err_ms']:<7.2f} {b['n']:>4d}")
        print(f"  campaign rate with the outliers kept: {crate_all:.7f} MHz/ms, "
              f"without: {crate:.7f} MHz/ms "
              f"({1e2*(crate - crate_all)/crate_all:+.4f}%)")
    else:
        print("    none")

    # ---- before and after brackets per peak (drift systematic of the power session) ----
    print(f"\n{'-'*70}\nBefore and after brackets per peak (drift of the session at fixed conditions):")
    print(f"{'peak':>6s} {'before Δ(ms)':>16s} {'after Δ(ms)':>16s} {'Δdiff/σ':>9s}")
    for peak in ("4121", "4154", "4192", "4207"):
        b = next((x for x in block_out if x["session"] == "P" and x["peak"] == peak
                  and x["bracket"] == "before"), None)
        a = next((x for x in block_out if x["session"] == "P" and x["peak"] == peak
                  and x["bracket"] == "after"), None)
        if b and a:
            nsig = (b["delta_ms"] - a["delta_ms"]) / np.hypot(b["delta_err_ms"], a["delta_err_ms"])
            print(f"{peak:>6s} {b['delta_ms']:>8.2f}+/-{b['delta_err_ms']:<5.2f} "
                  f"{a['delta_ms']:>8.2f}+/-{a['delta_err_ms']:<5.2f} {nsig:>+9.1f}")

    # ---- cold-block behavior ----
    print(f"\n{'-'*70}\nCold blocks (init fallbacks used / block chi2_red):")
    for b in block_out:
        if b["n_fallback"] > 0 or b["block_chi2_red"] > 3.0:
            print(f"  {b['session']} {b['peak']} T{b['T']} {b['bracket']}: "
                  f"{b['n_fallback']}/{b['n']} fallback, chi2_red {b['block_chi2_red']:.1f}, "
                  f"rate {b['rate']:.4f}, {b['skipped']} skipped")

    # ---- nonlinearity map (computed and written above) ----
    if rows_map:
        rmap = np.array([r[1] for r in rows_map])
        emap = np.array([r[2] for r in rows_map])
        # is the dependence on position significant against the errors of the bins?
        chi2_flat = float(np.sum(((rmap - 1.0) / emap) ** 2) / len(rmap))
        print(f"\n{'-'*70}\nNonlinearity map (rate normalized per block): "
              f"{len(nlmap_pts)} tooth-pair points, {len(rows_map)} bins")
        print(f"  relative local rate {rmap.min():.4f}-{rmap.max():.4f} "
              f"({100*(rmap.max()-rmap.min()):.1f}% peak-to-peak); "
              f"chi2/bin vs flat = {chi2_flat:.1f} "
              f"({'significant curvature' if chi2_flat > 3 else 'consistent with a flat sweep'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
