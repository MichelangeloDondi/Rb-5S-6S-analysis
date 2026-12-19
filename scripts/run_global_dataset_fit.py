#!/usr/bin/env python3
"""Global fit of the whole dataset: every canonical trace enters one likelihood."""

from __future__ import annotations

import csv
import json
import pickle
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix, vstack

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))  # _script_lock lives here
from _script_lock import take_script_lock     # noqa: E402

_POOL_TIMEOUT_S = 86400      # seconds; a pool that has not returned after one day is treated as stalled
sys.path.insert(0, str(REPO / "scripts"))

from rb5s6s import config as C  # noqa: E402
from rb5s6s.constants import W0_CENTRAL_M  # noqa: E402
from rb5s6s.density import number_density_cm3  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.linefit import (_shared_profile_grid, adaptive_halfwidth,  # noqa: E402
                            to_frequency, transit_fwhm_at_T)
from rb5s6s.stark import kappa_pred_per_watt  # noqa: E402
from rb5s6s.noise import condition_noise_model, condition_key as noise_key, sigma_of_v, signal_level  # noqa: E402
from run_beta_self import load_t_rates  # noqa: E402
from _sessions import (PEAKS, SESSION_20250717, SESSION_20250704,  # noqa: E402
                       load_session_20250717, load_session_20250704)

PK_IX = {p: i for i, p in enumerate(PEAKS)}
DNU_FLOOR = 2e-2
W0_FIT_M = W0_CENTRAL_M   # the assumed waist; it sets the transit width through config.TRANSIT_FWHM_ASSUMED_MHZ
KAPPA_PRED = kappa_pred_per_watt(W0_FIT_M, C.RHO_RETRO)   # per recorded watt
KAPPAS = tuple(sorted({0.0, 0.25, 0.5, 0.75, 1.0, round(KAPPA_PRED, 3),
                       2.0, 2.62, 3.5, 5.0}))

SL_BLOCKS = ["camp70", "camp90", "camp110", "camp130", "jul04", "jul17"]
SL_IX = {b: i for i, b in enumerate(SL_BLOCKS)}
NS = 2 + len(SL_BLOCKS) + 2 + len(PEAKS) + 1   # kappa, beta, laser widths, two saturation voltages, sweep rates of 4 July, scale of 17 July
I_KAPPA, I_BETA = 0, 1
I_SL = 2
I_VSAT_AG = I_SL + len(SL_BLOCKS)          # Agilent (campaign and 17 July)
I_VSAT_LC = I_VSAT_AG + 1                  # LeCroy (4 July)
I_RATE_JUL04 = I_VSAT_LC + 1
I_SCALE_JUL17 = I_RATE_JUL04 + len(PEAKS)

N_UNIT = 1e12

SIGMA_SP_PRIOR_MHZ = 0.15
"""Width of the hierarchical shrinkage prior on the deviations of the per-(session-block, peak) sigma_sp from the mean sigma_s of their block."""


def sp_keys_for(traces):
    """Return the (sigma_laser block, peak) pairs that occur in `traces`, sorted.

    The sorted order fixes the parameter ordering shared by build(), make_resid() and sparsity().
    All three recompute the pairs from the same `traces` list.
    """
    return sorted({(t["sl"], t["peak"]) for t in traces})


def load_campaign_all():
    """Return the campaign traces of the power sweep and the temperature sweep, each tagged with its temperature."""
    rows = load_manifest()
    _, prates = load_t_rates()
    out = []
    groups = defaultdict(list)
    for r in rows:
        if r["flag"] != "canonical" or r["rf_on"] == "True":
            continue
        if r["role"] == "p_sweep":
            groups[(r["peak"], 130.0, int(r["power_mW"]) / 1e3)].append(r)
        elif r["role"] == "t_sweep":
            groups[(r["peak"], float(r["temperature_C"]), 0.225)].append(r)
    for (pk, T, P), recs in sorted(groups.items()):
        if len(recs) < 3:
            continue
        rate, _ = prates[pk]
        volts = [load_trace(trace_path(r))[1] for r in recs]
        law = condition_noise_model(volts, key=noise_key(recs[0].get("peak"), recs[0].get("temperature_C"), recs[0].get("power_mW")))
        tau = max(law.get("tau_eff", law.get("tau_int", 1.0)), 1.0)
        for r in recs:
            t, v = load_trace(trace_path(r))
            nu = to_frequency(t, rate)
            lev, base = signal_level(v)
            c0 = float(nu[int(np.argmax(lev))])
            sg = np.maximum(sigma_of_v(np.maximum(lev, 0.0), law), 1e-6) * np.sqrt(tau)
            m = np.abs(nu - c0) <= adaptive_halfwidth(nu, v)
            out.append(dict(sess="camp", peak=pk, T=T, P=P, x=nu[m], v=v[m],
                            sg=sg[m], c0=c0, A0=float(lev.max()), b0=float(base),
                            sl=f"camp{int(T)}", tau=tau))
    return out


USE_RULERS = True         # five uniform teeth with the carrier suppressed (see the module docstring)
TOOTH_MHZ = 12.5          # transition-axis comb spacing (constants: OMEGA)
N_TEETH = 7               # carrier +/-1 +/-2 +/-3: the 6th and 7th
                          # teeth are present, and truncating them
                          # drives gamma_coll to its lower bound at zero
TEETH = tuple(range(-(N_TEETH // 2), N_TEETH // 2 + 1))
RULER_HALFWIN_MHZ = 44.0  # 3*12.5 + ~1.3 linewidths of margin


def load_rulers_t():
    """Return the 61 canonical ruler_t traces as comb spectra with free tooth amplitudes."""
    rows = load_manifest()
    _, prates = load_t_rates()
    out = []
    groups = defaultdict(list)
    for r in rows:
        if r["flag"] == "canonical" and r["role"] == "ruler_t":
            groups[(r["peak"], float(r["temperature_C"]))].append(r)
    for (pk, T), recs in sorted(groups.items()):
        rate, _ = prates[pk]
        volts = [load_trace(trace_path(r))[1] for r in recs]
        law = condition_noise_model(volts, key=noise_key(recs[0].get("peak"), recs[0].get("temperature_C"), recs[0].get("power_mW")))
        tau = max(law.get("tau_eff", law.get("tau_int", 1.0)), 1.0)
        for r in recs:
            t, v = load_trace(trace_path(r))
            nu = to_frequency(t, rate)
            lev, base = signal_level(v)
            c0 = float(nu[int(np.argmax(lev))])
            sg = np.maximum(sigma_of_v(np.maximum(lev, 0.0), law), 1e-6) * np.sqrt(tau)
            m = np.abs(nu - c0) <= RULER_HALFWIN_MHZ
            out.append(dict(sess="ruler", peak=pk, T=T, P=0.225, x=nu[m],
                            v=v[m], sg=sg[m], c0=c0, A0=float(lev.max()),
                            b0=float(base), sl=f"camp{int(T)}", tau=tau))
    return out


def measured_scale_jul17():
    """Return the measured scale factor and its error if results/morning_ruler.csv holds it, else None."""
    import csv as _csv
    path = C.RESULTS_DIR / "morning_ruler.csv"
    if not path.exists():
        return None
    for r in _csv.DictReader(open(path)):
        if r["quantity"] == "sweep_rate_scale_measured":
            return float(r["value"]), float(r["err"])
    return None


def build(traces):
    """Return the start values, lower and upper bounds and the trace offsets of the parameter vector."""
    sp_keys = sp_keys_for(traces)
    n_sp = len(sp_keys)
    p0 = np.zeros(NS + n_sp + (N_TEETH + 3) * len(traces))
    lo = np.full_like(p0, -np.inf)
    hi = np.full_like(p0, np.inf)
    p0[I_KAPPA] = 0.0; lo[I_KAPPA] = 0.0; hi[I_KAPPA] = 60.0
    p0[I_BETA] = 0.03; lo[I_BETA] = 0.0; hi[I_BETA] = 5.0
    for b in SL_BLOCKS:
        i = I_SL + SL_IX[b]
        p0[i] = 1.2; lo[i] = 0.05; hi[i] = 50.0
    for i in (I_VSAT_AG, I_VSAT_LC):
        p0[i] = 5.0; lo[i] = -1.0; hi[i] = 6.0
    r0 = np.log(5.9 / 470.0)
    for k in range(len(PEAKS)):
        i = I_RATE_JUL04 + k
        p0[i] = r0; lo[i] = r0 - np.log(4); hi[i] = r0 + np.log(4)
    p0[I_SCALE_JUL17] = 0.0
    _mps = measured_scale_jul17()
    if _mps is not None:
        _m, _e = _mps
        p0[I_SCALE_JUL17] = np.log(_m)
        lo[I_SCALE_JUL17] = np.log(_m - 5 * _e); hi[I_SCALE_JUL17] = np.log(_m + 5 * _e)
    else:
        lo[I_SCALE_JUL17] = np.log(0.9); hi[I_SCALE_JUL17] = np.log(1.1)
    # per-(session-block, peak) sigma_sp: started at the same value as the
    # pooled sigma_s blocks and tied to them by the shrinkage prior in resid()
    for i, (blk, pk) in enumerate(sp_keys):
        idx = NS + i
        p0[idx] = 1.2; lo[idx] = 0.05; hi[idx] = 50.0
    j = NS + n_sp
    offsets = []
    for t in traces:
        offsets.append(j)
        if t["sess"] == "ruler":
            p0[j:j + N_TEETH] = 0.5 * t["A0"]
            lo[j:j + N_TEETH] = 0.0
            p0[j + N_TEETH] = t["c0"]
            lo[j + N_TEETH] = t["c0"] - 8.0
            hi[j + N_TEETH] = t["c0"] + 8.0
            p0[j + N_TEETH + 1] = t["b0"]; p0[j + N_TEETH + 2] = 0.0
            j += N_TEETH + 3
        else:
            p0[j:j + 4] = [t["A0"], t["c0"], t["b0"], 0.0]
            lo[j] = 0.0
            span = 8.0 if t["sess"] != "jul04" else 1200.0
            lo[j + 1] = t["c0"] - span; hi[j + 1] = t["c0"] + span
            j += 4
    return p0[:j], lo[:j], hi[:j], offsets


def make_resid(traces, offsets, direction=-1, transit_ref=None):
    """Return the function that computes the normalized residuals of all traces from the parameter vector."""
    dens = {T: float(number_density_cm3(np.array([T]))[0]) / N_UNIT
            for T in sorted({t["T"] for t in traces})}
    sp_keys = sp_keys_for(traces)
    sp_ix = {k: i for i, k in enumerate(sp_keys)}

    def resid(p, kappa=None):
        kap = p[I_KAPPA] if kappa is None else kappa
        beta = p[I_BETA]
        cache = {}
        out = []
        for i, t in enumerate(traces):
            T = t["T"]
            gc = beta * dens[T]                       # the collisional model
            sl = p[NS + sp_ix[(t["sl"], t["peak"])]]
            transit = transit_fwhm_at_T(
                T, C.TRANSIT_FWHM_ASSUMED_MHZ
                if transit_ref is None else transit_ref)
            s0 = kap * t["P"]
            key = (t["sess"] == "jul04", round(gc, 7), round(sl, 7),
                   round(transit, 7), round(s0, 8))
            if key not in cache:
                g, prof = _shared_profile_grid(gc, sl, transit, s0, "gaussian",
                                               dnu_floor=DNU_FLOOR)
                if t["sess"] == "jul04" and direction < 0:
                    prof = prof[::-1]
                cache[key] = (g, prof)
            g, prof = cache[key]
            j = offsets[i]
            if t["sess"] == "ruler":
                amps = p[j:j + N_TEETH]
                cc = p[j + N_TEETH]
                b0, b1 = p[j + N_TEETH + 1], p[j + N_TEETH + 2]
                lin = np.zeros_like(t["x"])
                for kk, ak in zip(TEETH, amps):
                    lin = lin + ak * np.interp(t["x"] - cc - kk * TOOTH_MHZ,
                                               g, prof, left=0., right=0.)
                Vs = np.exp(p[I_VSAT_AG])
                mdl = Vs * (1.0 - np.exp(-lin / Vs)) + b0 + b1 * t["x"]
                out.append((t["v"] - mdl) / t["sg"])
                continue
            A, cc, b0, b1 = p[j: j + 4]
            if t["sess"] == "jul04":
                rate = np.exp(p[I_RATE_JUL04 + PK_IX[t["peak"]]])
                lin = A * np.interp(rate * (t["x"] - cc), g, prof, left=0., right=0.)
                Vs = np.exp(p[I_VSAT_LC])
            elif t["sess"] == "jul17":
                lin = A * np.interp(np.exp(p[I_SCALE_JUL17]) * t["x"] - cc, g, prof,
                                    left=0., right=0.)
                Vs = np.exp(p[I_VSAT_AG])
            else:
                lin = A * np.interp(t["x"] - cc, g, prof, left=0., right=0.)
                Vs = np.exp(p[I_VSAT_AG])
            mdl = Vs * (1.0 - np.exp(-lin / Vs)) + b0 + b1 * t["x"]
            out.append((t["v"] - mdl) / t["sg"])
        out.append(np.array([
            (p[NS + i] - p[I_SL + SL_IX[blk]]) / SIGMA_SP_PRIOR_MHZ
            for (blk, pk), i in sp_ix.items()
        ]))
        return np.concatenate(out)
    return resid


def sparsity(traces, offsets, nparams):
    """Return the sparsity pattern of the Jacobian of the residuals."""
    sp_keys = sp_keys_for(traces)
    sp_ix = {k: i for i, k in enumerate(sp_keys)}
    n_rows = sum(len(t["x"]) for t in traces)
    S = lil_matrix((n_rows, nparams), dtype=int)
    r0 = 0
    for i, t in enumerate(traces):
        n = len(t["x"])
        S[r0:r0 + n, I_KAPPA] = 1
        S[r0:r0 + n, I_BETA] = 1
        S[r0:r0 + n, NS + sp_ix[(t["sl"], t["peak"])]] = 1
        if t["sess"] == "jul04":
            S[r0:r0 + n, I_VSAT_LC] = 1
            S[r0:r0 + n, I_RATE_JUL04 + PK_IX[t["peak"]]] = 1
        else:
            S[r0:r0 + n, I_VSAT_AG] = 1
            if t["sess"] == "jul17":
                S[r0:r0 + n, I_SCALE_JUL17] = 1
        width = N_TEETH + 3 if t["sess"] == "ruler" else 4
        S[r0:r0 + n, offsets[i]:offsets[i] + width] = 1
        r0 += n
    pri = lil_matrix((len(sp_keys), nparams), dtype=int)
    for (blk, pk), i in sp_ix.items():
        pri[i, I_SL + SL_IX[blk]] = 1
        pri[i, NS + i] = 1
    return vstack([S.tocsr(), pri.tocsr()]).tocsr()


def chain(resid, Sf, lo, hi, q0, kappas, tag, nfev=2500):
    """Fit all other parameters at each kappa in turn, each fit starting from the previous solution."""
    res, q = {}, q0.copy()
    for kap in kappas:
        t0 = time.time()
        fn = lambda z: resid(np.concatenate([[0.0], z]), kappa=kap)  # noqa: E731
        s = least_squares(fn, q, bounds=(lo[1:], hi[1:]), jac_sparsity=Sf,
                          max_nfev=nfev, x_scale="jac", ftol=1e-12, xtol=1e-12)
        q = s.x.copy()
        r = fn(q)
        res[kap] = (float(np.sum(r * r)), q.copy())
        print(f"    [{tag}] kappa={kap:5.2f} chi2={np.sum(r*r):12.2f} "
              f"beta={q[I_BETA - 1]:.4f} {time.time()-t0:4.0f}s nfev={s.nfev}",
              flush=True)
    return res


def _crossings(x, c, thresh):
    """Return both edges of a profile interval, interpolated to the crossing of the threshold."""
    x = np.asarray(x, float)
    c = np.asarray(c, float) - float(np.min(c))
    i = int(np.argmin(c))
    root = np.sqrt(np.maximum(c, 0.0))
    root_t = float(np.sqrt(thresh))

    def edge(idxs, fallback):
        prev = i
        for j in idxs:
            if c[j] > thresh:
                return float(np.interp(root_t, [root[prev], root[j]],
                                       [x[prev], x[j]]))
            prev = j
        return float(fallback)

    lo = edge(range(i - 1, -1, -1), x[0])
    hi = edge(range(i + 1, len(x)), x[-1])
    return lo, hi


def ub95(k, c):
    """Return the 95 percent one-sided upper bound of kappa from the profile chi-squared c(k)."""
    c = np.asarray(c) - np.min(c)
    k = np.asarray(k)
    i = int(np.argmin(c))
    above = np.where((k > k[i]) & (c > 2.706))[0]
    if not len(above):
        return float("nan")
    j = above[0]
    return float(np.interp(2.706, [c[j - 1], c[j]], [k[j - 1], k[j]]))


_W: dict = {}


def _load_everything():
    """Assemble the traces and the residual function exactly as main() does, for use by the worker processes."""
    camp = load_campaign_all()
    jul04, _ = load_session_20250704()
    _, prates = load_t_rates()
    jul17 = load_session_20250717(prates["4192"][0])
    rul = load_rulers_t() if USE_RULERS else []
    for t in jul04:
        t["T"] = 130.0
        t["sl"] = "jul04"
    for t in jul17:
        t["T"] = 130.0
        t["sl"] = "jul17"
    traces = camp + jul04 + jul17 + rul
    p0, lo, hi, offsets = build(traces)
    resid = make_resid(traces, offsets)
    Sf = sparsity(traces, offsets, len(p0))[:, 1:]
    return {"traces": traces, "offsets": offsets, "p0": p0,
            "lo": lo, "hi": hi, "resid": resid, "Sf": Sf}


def _init_worker():
    import os as _os
    # One BLAS thread per worker. At this problem size it makes no difference
    # (speedup of 3.58 unpinned against 3.60 pinned), and it protects a larger
    # grid from oversubscription.
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
              "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
        _os.environ.setdefault(v, "1")
    _W.update(_load_everything())


def _p2d_row(args):
    """Compute one kappa row of the 2D grid: a beta sweep in which each fit starts from the previous one."""
    kap, betas, q0, nfev = args
    resid, Sf, lo, hi = _W["resid"], _W["Sf"], _W["lo"], _W["hi"]
    q = np.asarray(q0, float).copy()
    out = {}
    for b in betas:
        def fn(z, _k=kap, _b=b):
            z = z.copy()
            z[I_BETA - 1] = _b
            return resid(np.concatenate([[0.0], z]), kappa=_k)
        sol = least_squares(fn, q, bounds=(lo[1:], hi[1:]), jac_sparsity=Sf,
                            max_nfev=nfev, x_scale="jac", ftol=1e-11, xtol=1e-11)
        q = sol.x.copy()
        r = fn(q)
        out[(kap, b)] = float(np.sum(r * r))
    print(f"    [2Dp] kappa={kap:5.2f} done", flush=True)
    return out


def _w0_row(args):
    """Compute one assumed waist of the w0 scan, with its own residual function and its own chain of fits."""
    w0, kappas, nfev = args
    traces, offsets = _W["traces"], _W["offsets"]
    tr_ref = C.transit_fwhm_from_w0(w0, 110.0)
    resid = make_resid(traces, offsets, transit_ref=tr_ref)
    p0, lo, hi, _ = build(traces)
    Sf = sparsity(traces, offsets, len(p0))[:, 1:]
    res = chain(resid, Sf, lo, hi, p0[1:], kappas, f"w{w0 * 1e6:.0f}",
                nfev=nfev)
    ks = np.array(kappas)
    cs = np.array([res[k][0] for k in kappas])
    kmin = float(ks[int(np.argmin(cs))])
    return (w0, tr_ref, ub95(ks, cs), kmin, float(res[kmin][1][I_BETA - 1]))


def n_workers() -> int:
    """Return the number of worker processes; 0 means sequential, which is the default."""
    from rb5s6s.workers import n_workers as _n
    return _n()


def profile2d(resid, Sf, lo, hi, q0, kappas, betas, tag="2D"):
    """Return chi-squared on a (kappa, beta) grid; each fit starts from the previous one along a row."""
    nw = n_workers()
    if nw > 0:
        import multiprocessing as _mp
        jobs = [(kap, tuple(betas), np.asarray(q0, float).copy(), 800)
                for kap in kappas]
        with _mp.get_context("spawn").Pool(nw, initializer=_init_worker) as pool:
            rows = pool.map_async(_p2d_row, jobs).get(_POOL_TIMEOUT_S)
        out = {}
        for r in rows:
            out.update(r)
        return out
    out = {}
    for kap in kappas:
        q = q0.copy()
        for b in betas:
            def fn(z, _k=kap, _b=b):
                z = z.copy()
                z[I_BETA - 1] = _b
                return resid(np.concatenate([[0.0], z]), kappa=_k)
            # beta is overwritten inside fn, so its slot has no effect. Its bounds are left
            # unchanged because scipy raises a ValueError when lower and upper bounds are equal.
            s = least_squares(fn, q, bounds=(lo[1:], hi[1:]), jac_sparsity=Sf,
                              max_nfev=800, x_scale="jac", ftol=1e-11, xtol=1e-11)
            q = s.x.copy()
            r = fn(q)
            out[(kap, b)] = float(np.sum(r * r))
        print(f"    [{tag}] kappa={kap:5.2f} done", flush=True)
    return out


# The waists of the scan over the assumed waist (the reasons are stated at its call in main), and the
# units of work they make: 0 the kappa profiles, 1 the joint region, then one per waist.
W0_SCAN_M = (41e-6, 42e-6, W0_FIT_M, 45e-6, 50e-6, 56e-6)
GDF_UNITS = 2 + len(W0_SCAN_M)


def w0_scan(traces, offsets, w0s, kappas):
    """Return kappa and beta as functions of the assumed waist."""
    nw = n_workers()
    if nw > 0:
        import multiprocessing as _mp
        jobs = [(w0, tuple(kappas), 1200) for w0 in w0s]
        with _mp.get_context("spawn").Pool(min(nw, len(jobs)),
                                           initializer=_init_worker) as pool:
            rows = pool.map_async(_w0_row, jobs).get(_POOL_TIMEOUT_S)
        for r in rows:
            print(f"  w0={r[0] * 1e6:.0f}um transit={r[1]:.3f}: "
                  f"kappa<{r[2]:.3f} beta={r[4]:.4f}", flush=True)
        return rows

    rows = []
    for w0 in w0s:
        tr_ref = C.transit_fwhm_from_w0(w0, 110.0)
        resid = make_resid(traces, offsets, transit_ref=tr_ref)
        p0, lo, hi, _ = build(traces)
        Sf = sparsity(traces, offsets, len(p0))[:, 1:]
        res = chain(resid, Sf, lo, hi, p0[1:], kappas, f"w{w0*1e6:.0f}",
                    nfev=1200)
        ks = np.array(kappas)
        cs = np.array([res[k][0] for k in kappas])
        kmin = float(ks[int(np.argmin(cs))])
        rows.append((w0, tr_ref, ub95(ks, cs), kmin,
                     float(res[kmin][1][I_BETA - 1])))
        print(f"  w0={w0*1e6:.0f}um transit={tr_ref:.3f}: "
              f"kappa<{rows[-1][2]:.3f} beta={rows[-1][4]:.4f}", flush=True)
    return rows


def _preflight() -> str | None:
    """Test every path that this run needs before the first expensive step; return an error message or None."""
    import os as _os
    for label, d in (("2025-07-04 tree", SESSION_20250704), ("2025-07-17 tree", SESSION_20250717),
                     ("results directory", C.RESULTS_DIR)):
        try:
            if not d.is_dir():
                return f"{label} is not a directory: {d}"
            _os.listdir(d)
        except OSError as exc:
            return (f"{label} cannot be read: {d}\n  {exc}\n"
                    f"  On macOS this is usually the Files-and-Folders "
                    f"permission for the terminal application.")
    try:
        _os.getcwd()
    except OSError as exc:
        return f"the working directory cannot be read: {exc}"
    return None


EXPECTED_N_P_SWEEP, EXPECTED_N_T_SWEEP, EXPECTED_N_JUL04, EXPECTED_N_JUL17 = 100, 59, 46, 26

def main() -> int:
    """Run the global fit, the kappa and beta profiles and the waist scan, and write results/global_dataset_fit.csv."""
    if "--unit-from" not in sys.argv[1:]:
        take_script_lock("run_global_dataset_fit")
    if not (SESSION_20250704.is_dir() and SESSION_20250717.is_dir()):
        print(f"the folders of the two additional sessions are absent ({SESSION_20250704}, {SESSION_20250717}): "
              f"nothing is computed and results/global_dataset_fit.csv is left unchanged.")
        return 1
    complaint = _preflight()
    if complaint is not None:
        print(f"preflight check failed, nothing has been computed:\n  {complaint}")
        return 2
    # Stated once at the top, so that after a crash it is clear whether
    # a results file was changed.
    print("  writes nothing until the end, into "
          "results/global_dataset_fit.csv")
    camp = load_campaign_all()
    jul04, n_corrupt = load_session_20250704()
    _, prates = load_t_rates()
    jul17 = load_session_20250717(prates["4192"][0])
    rul = load_rulers_t() if USE_RULERS else []
    for t in jul04:
        t["T"] = 130.0; t["sl"] = "jul04"
    for t in jul17:
        t["T"] = 130.0; t["sl"] = "jul17"
    traces = camp + jul04 + jul17 + rul
    npts = sum(len(t["x"]) for t in traces)
    nT = sum(1 for t in camp if t["T"] != 130.0)
    print(f"Global dataset fit: {len(traces)} traces "
          f"({len(camp)-nT} campaign p_sweep + {nT} campaign t_sweep + "
          f"{len(jul04)} of 4 July + {len(jul17)} of 17 July + {len(rul)} ruler "
          f"combs = ~{len(rul)*N_TEETH} tooth replicas), {npts} points")

    _counts = {"campaign p_sweep": (len(camp) - nT, EXPECTED_N_P_SWEEP),
               "campaign t_sweep": (nT, EXPECTED_N_T_SWEEP),
               "4 July": (len(jul04), EXPECTED_N_JUL04),
               "17 July": (len(jul17), EXPECTED_N_JUL17)}
    _bad = [f"{k}: {got} against {want}" for k, (got, want) in _counts.items() if got != want]
    if _bad:
        raise SystemExit(
            "the trace count does not match the design.\n  "
            + "\n  ".join(_bad)
            + "\nA zero here means that a session directory is unset or wrong, not that a session is empty: "
              "RB5S6S_SESSION_20250704_DIR and RB5S6S_SESSION_20250717_DIR name the parent of the "
              "tree, because this script appends the dated subdirectory itself. Change "
              "EXPECTED_N_* if the design itself has changed.")

    p0, lo, hi, offsets = build(traces)
    print(f"  {len(p0)} parameters")
    resid = make_resid(traces, offsets)
    Sf = sparsity(traces, offsets, len(p0))[:, 1:]
    t0 = time.time()
    _argv = sys.argv[1:]
    _state = Path(_argv[_argv.index("--state") + 1]) if "--state" in _argv else None
    _combine = "--combine" in _argv
    if _combine:
        _units = ()
    elif "--unit-from" in _argv:
        _u0 = int(_argv[_argv.index("--unit-from") + 1])
        _units = tuple(range(_u0, min(_u0 + int(_argv[_argv.index("--units") + 1]), GDF_UNITS)))
    else:
        _units = tuple(range(GDF_UNITS))
    _staged = _combine or "--unit-from" in _argv
    if _staged and _state is None:
        raise SystemExit("--unit-from and --combine need --state DIR")
    if _state is not None:
        _state.mkdir(parents=True, exist_ok=True)

    def _save(k, obj):
        if _state is not None:
            with open(_state / f"unit_{k}.pkl", "wb") as fh:
                pickle.dump(obj, fh)

    def _load(k):
        path = _state / f"unit_{k}.pkl"
        if not path.is_file():
            raise SystemExit(f"unit {k} has no state in {_state}; the units run in order, 0 first")
        with open(path, "rb") as fh:
            return pickle.load(fh)

    if 0 in _units:
        print("  kappa profile, forward:")
        fwd = chain(resid, Sf, lo, hi, p0[1:], KAPPAS, "F")
        print("  kappa profile, backward:")
        bwd = chain(resid, Sf, lo, hi, fwd[KAPPAS[-1]][1], KAPPAS[::-1], "B")
        prof = {k: min(fwd[k][0], bwd[k][0]) for k in KAPPAS}
        kmin = min(prof, key=prof.get)
        best_q = fwd[kmin][1] if fwd[kmin][0] <= bwd[kmin][0] else bwd[kmin][1]
        ks = np.array(KAPPAS); cs = np.array([prof[k] for k in KAPPAS])
        ka = ub95(ks, cs)
        beta_fit = best_q[I_BETA - 1]
        _save(0, dict(prof=prof, kmin=kmin, best_q=best_q, ks=ks, cs=cs, ka=ka, beta_fit=beta_fit))
    elif 1 in _units or _combine:
        _s = _load(0)
        prof, kmin, best_q, ks, cs, ka, beta_fit = (
            _s[k] for k in ("prof", "kmin", "best_q", "ks", "cs", "ka", "beta_fit"))

    if 1 in _units:
        betas = tuple(round(b, 6) for b in np.linspace(beta_fit / 3.0, 5.0 * beta_fit, 8))
        print("\n  joint (kappa, beta) region:")
        g2 = profile2d(resid, Sf, lo, hi, best_q, KAPPAS, betas)
        c2min = min(g2.values())
        # one-parameter and two-parameter thresholds
        beta_prof = {b: min(g2[(k, b)] for k in KAPPAS) for b in betas}
        bmin = min(beta_prof, key=beta_prof.get)
        b_lo95, b_hi95 = _crossings(sorted(beta_prof),
                                    [beta_prof[b] for b in sorted(beta_prof)], 3.841)

        MIN_SPAN_STEPS, MAX_ROUNDS = 4.0, 4
        step = float(betas[1] - betas[0])
        for rnd in range(1, MAX_ROUNDS + 1):
            if (b_hi95 - b_lo95) >= MIN_SPAN_STEPS * step:
                break
            step /= 8.0
            center = min(beta_prof, key=beta_prof.get)
            fresh = tuple(sorted({round(center + j * step, 6)
                                  for j in range(-6, 7)} - set(beta_prof)))
            fresh = tuple(b for b in fresh if b > 0)
            if not fresh:
                break
            print(f"    refine round {rnd}: {len(fresh)} betas at step {step:.5f} "
                  f"about {center:.4f}", flush=True)
            g2.update(profile2d(resid, Sf, lo, hi, best_q, KAPPAS, fresh,
                                tag=f"2D-r{rnd}"))
            for b in fresh:
                beta_prof[b] = min(g2[(k, b)] for k in KAPPAS)
            bs_sorted = sorted(beta_prof)
            b_lo95, b_hi95 = _crossings(bs_sorted,
                                        [beta_prof[b] for b in bs_sorted], 3.841)
        beta_grid_step = step
        c2min = min(g2.values())
        beta_prof = {b: min(g2[(k, b)] for k in KAPPAS) for b in sorted(beta_prof)}
        bmin = min(beta_prof, key=beta_prof.get)
        print(f"    beta_self profile minimum {bmin:.4f}, "
              f"95% (1-par, dchi2<3.84) range [{b_lo95:.4f}, {b_hi95:.4f}] "
              f"at grid step {beta_grid_step:.5f}")
        if not (b_lo95 <= beta_fit <= b_hi95):
            print(f"    note: the free-fit beta_self {beta_fit:.4f} lies outside "
                  f"this interval. The two constructions differ "
                  f"(kappa free against kappa profiled on the kappa grid), which can produce "
                  f"this, and the difference is reported as it is", flush=True)

        _save(1, dict(g2=g2, beta_prof=beta_prof, bmin=bmin, b_lo95=b_lo95, b_hi95=b_hi95,
                      beta_grid_step=beta_grid_step, betas=betas, c2min=c2min))
    elif _combine:
        _s = _load(1)
        g2, beta_prof, bmin, b_lo95, b_hi95, beta_grid_step, betas, c2min = (
            _s[k] for k in ("g2", "beta_prof", "bmin", "b_lo95", "b_hi95", "beta_grid_step", "betas", "c2min"))

    # ---- how the answer depends on the assumed waist ------------------
    print("\n  w0 dependence (the dependence on the assumed waist):")
    if not _staged:
        w0rows = w0_scan(traces, offsets, W0_SCAN_M, KAPPAS)
    else:
        for _k in _units:
            if _k >= 2:
                _save(_k, w0_scan(traces, offsets, (W0_SCAN_M[_k - 2],), KAPPAS)[0])
        if _combine:
            w0rows = [_load(_k) for _k in range(2, GDF_UNITS)]
    if "--unit-from" in _argv:
        _dump = Path(_argv[_argv.index("--dump") + 1])
        _dump.write_text(json.dumps({"units": list(_units), "state": str(_state)}))
        print(f"wrote units {list(_units)} to {_state}")
        return 0

    print(f"\n  min kappa = {kmin}, dchi2(0) = {prof[0.0]-min(cs):.2f}")
    print(f"  beta_self (joint, at the profile minimum) = {beta_fit:.4f} "
          f"MHz per 1e12 cm^-3")
    print(f"  ({(time.time()-t0)/3600:.1f} h)")

    with open(C.RESULTS_DIR / "global_dataset_fit.csv", "w", newline="") as fh:
        # every row has the status PRELIM: the transit width follows from a waist that was not measured
        out = csv.writer(fh, lineterminator="\n")
        out.writerow(["quantity", "key", "value", "err", "unit", "status"])

        def row(cells):
            out.writerow([*cells, "PRELIM"])

        row(["beta_self_joint", "primary", f"{beta_fit:.4f}", "",
                    "MHz per 1e12 cm^-3, from the best fit of all traces on the grid of "
                    "the light-shift coefficient kappa, over the factor of 48 in density, "
                    "with no prior on beta"])
        for b in SL_BLOCKS:
            row(["sigma_laser", b, f"{best_q[I_SL + SL_IX[b] - 1]:.3f}", "",
                        "MHz on the transition axis, one free value for each temperature "
                        "of the campaign and for each other session"])
        sp_keys = sp_keys_for(traces)
        sp_ix = {k: i for i, k in enumerate(sp_keys)}
        for (blk, pk), i in sp_ix.items():
            sp_val = best_q[NS + i - 1]
            dev = sp_val - best_q[I_SL + SL_IX[blk] - 1]
            row(["sigma_laser_sp", f"{blk}_{pk}", f"{sp_val:.3f}", f"{dev:+.3f}",
                        f"MHz on the transition axis, laser width of one line in one session, "
                        f"with a Gaussian prior of width {SIGMA_SP_PRIOR_MHZ*1e3:.0f} kHz about the "
                        f"value of the session {blk}. The err column gives the difference "
                        f"from that value"])
        for k, pk in enumerate(PEAKS):
            row(["sweep_rate_jul04", pk, f"{np.exp(best_q[I_RATE_JUL04 + k - 1]):.5f}",
                        "", "MHz per ms on the transition axis, fitted sweep rate of the session of 4 July"])
        row(["sweep_rate_scale_jul17", "nuisance",
                    f"{np.exp(best_q[I_SCALE_JUL17 - 1]):.4f}", "",
                    "sweep rate of the session of 17 July relative to that of the campaign for the 4192 component"])
        row(["n_traces", "power_series/temperature_series/jul04/jul17/ruler",
                    f"{len(camp)-nT}/{nT}/{len(jul04)}/{len(jul17)}/{len(rul)}", "",
                    f"{npts} points in total, {n_corrupt} files of 4 July "
                    f"unreadable. The frequency calibration traces enter "
                    f"as five-line combs with free line amplitudes"])
        row(["beta_self_min", "joint_region", f"{bmin:.5f}", "",
                    "MHz per 1e12 cm^-3, beta at the 2D profile minimum, on the "
                    f"refined grid of step {beta_grid_step:.5f}"])
        row(["beta_self_lo95", "joint_region", f"{b_lo95:.5f}", "",
                    "MHz per 1e12 cm^-3, one-parameter 95% interval (dchi2 < "
                    "3.841) with kappa profiled out at each beta. The edges are "
                    "interpolated in sqrt(dchi2) on a grid refined until the "
                    "interval spans it"])
        row(["beta_self_hi95", "joint_region", f"{b_hi95:.5f}", "",
                    "MHz per 1e12 cm^-3, upper edge of the same interval"])
        row(["beta_grid_step", "joint_region", f"{beta_grid_step:.5f}", "",
                    "MHz per 1e12 cm^-3, the grid spacing at which the interval "
                    f"above was resolved, refined from {float(betas[1] - betas[0]):.5f}. "
                    "It is quoted with the interval"])
        for (kk, bb), cc in sorted(g2.items()):
            if bb not in betas:
                continue
            row(["joint_chi2", f"k{kk:.3f}_b{bb:.4f}",
                        f"{cc - c2min:+.3f}", "",
                        "dchi2 above the joint minimum on the (kappa, beta) "
                        "grid. It defines the joint confidence region of the two "
                        "coefficients"])
        for bb in sorted(beta_prof):
            row(["beta_profile", f"{bb:.5f}",
                        f"{beta_prof[bb] - min(beta_prof.values()):+.3f}", "",
                        "dchi2 above the minimum of the beta profile, with kappa "
                        "profiled out on the kappa grid. The 95% interval is read "
                        "from this curve, with the coarse and refined points "
                        "together"])
        for w0, tr_ref, kub, kmn, bfit in w0rows:
            row(["w0_scan", f"{w0*1e6:g}um", f"{bfit:.4f}", "",
                        f"MHz per 1e12 cm^-3, beta_self with the transit width of this "
                        f"assumed waist ({tr_ref:.3f} MHz at 110 C). The data do not "
                        f"determine the waist"])
    print("\n  Wrote results/global_dataset_fit.csv.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
