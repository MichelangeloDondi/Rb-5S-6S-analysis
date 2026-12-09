#!/usr/bin/env python3
"""The global dataset fit -- every canonical trace, one likelihood."""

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
sys.path.insert(0, str(Path(__file__).resolve().parent))  # _producer_lock lives here
from _producer_lock import take_producer_lock     # noqa: E402

_POOL_TIMEOUT_S = 7200
sys.path.insert(0, str(REPO / "scripts"))

from rb5s6s import config as C  # noqa: E402
from rb5s6s.density import number_density_cm3  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.linefit import (_shared_profile_grid, adaptive_halfwidth,  # noqa: E402
                            to_frequency, transit_fwhm_at_T)
from rb5s6s.stark import kappa_pred_per_watt  # noqa: E402
from rb5s6s.noise import condition_noise_model, condition_key as noise_key, sigma_of_v, signal_level  # noqa: E402
from run_beta_self import load_t_rates  # noqa: E402
from run_stark_joint import PEAKS, SESSION_20250717, SESSION_20250704, load_session_20250717, load_session_20250704  # noqa: E402

PK_IX = {p: i for i, p in enumerate(PEAKS)}
DNU_FLOOR = 2e-2
W0_FIT_M = 42.38e-6   # the waist of results/global_dataset_fit.csv, the calculated focus of the beam clipped by the modulator's aperture.
                      # The adopted 43 um of rb5s6s.constants came after the table, which needs the raw traces to be made again.
KAPPA_PRED = kappa_pred_per_watt(W0_FIT_M, C.RHO_RETRO)   # per recorded watt
KAPPAS = tuple(sorted({0.0, 0.25, 0.5, 0.75, 1.0, round(KAPPA_PRED, 3),
                       2.0, 2.62, 3.5, 5.0}))

SL_BLOCKS = ["camp70", "camp90", "camp110", "camp130", "reh", "pil"]
SL_IX = {b: i for i, b in enumerate(SL_BLOCKS)}
NS = 2 + len(SL_BLOCKS) + 2 + len(PEAKS) + 1   # kappa,beta + sl + Vsat*2 + rates + campaign-morning
I_KAPPA, I_BETA = 0, 1
I_SL = 2
I_VSAT_AG = I_SL + len(SL_BLOCKS)          # Agilent (campaign + campaign-morning)
I_VSAT_LC = I_VSAT_AG + 1                  # LeCroy (evening session)
I_REHRATE = I_VSAT_LC + 1
I_PILSCALE = I_REHRATE + len(PEAKS)

N_UNIT = 1e12

SIGMA_SP_PRIOR_MHZ = 0.15
"""Hierarchical shrinkage prior width for the per-(session-block, peak) sigma_sp deviations from
their block's sigma_s mean (see the module docstring, Sigma granularity upgrade).
"""


def sp_keys_for(traces):
    """Realized (sigma_laser block, peak) pairs, sorted for a deterministic parameter ordering
    shared by build(), make_resid() and sparsity() (all three recompute this from the same
    `traces` list rather than threading an extra argument through every call site, including
    profile2d and w0_scan).
    """
    return sorted({(t["sl"], t["peak"]) for t in traces})


def load_campaign_all():
    """Campaign p_sweep AND t_sweep, each tagged with its temperature."""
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


USE_RULERS = True         # 5 uniform teeth, carrier suppressed: see docstring
TOOTH_MHZ = 12.5          # transition-axis comb spacing (constants: OMEGA)
N_TEETH = 7               # carrier +/-1 +/-2 +/-3: the 6th and 7th
                          # teeth are present and truncating them
                          # RAILS gamma_coll at zero (see docstring)
TEETH = tuple(range(-(N_TEETH // 2), N_TEETH // 2 + 1))
RULER_HALFWIN_MHZ = 44.0  # 3*12.5 + ~1.3 linewidths of margin


def load_rulers_t():
    """The 61 canonical ruler_t traces as five-tooth COMBS."""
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


def measured_pilot_scale():
    """The M26 measured pilot_rate_scale, if the committed CSV carries it."""
    import csv as _csv
    path = C.RESULTS_DIR.parent / "results" / "morning_ruler.csv"
    if not path.exists():
        return None
    for r in _csv.DictReader(open(path)):
        if r["quantity"] == "pilot_rate_scale_measured":
            return float(r["value"]), float(r["err"])
    return None


def build(traces):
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
        i = I_REHRATE + k
        p0[i] = r0; lo[i] = r0 - np.log(4); hi[i] = r0 + np.log(4)
    p0[I_PILSCALE] = 0.0
    _mps = measured_pilot_scale()
    if _mps is not None:
        _m, _e = _mps
        p0[I_PILSCALE] = np.log(_m)
        lo[I_PILSCALE] = np.log(_m - 5 * _e); hi[I_PILSCALE] = np.log(_m + 5 * _e)
    else:
        lo[I_PILSCALE] = np.log(0.9); hi[I_PILSCALE] = np.log(1.1)
    # per-(session-block, peak) sigma_sp: seeded at the same value as the
    # pooled sigma_s blocks, tied to them by the shrinkage prior in resid().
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
            span = 8.0 if t["sess"] != "reh" else 1200.0
            lo[j + 1] = t["c0"] - span; hi[j + 1] = t["c0"] + span
            j += 4
    return p0[:j], lo[:j], hi[:j], offsets


def make_resid(traces, offsets, direction=-1, transit_ref=None):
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
                T, C.TRANSIT_FWHM_PLACEHOLDER_MHZ
                if transit_ref is None else transit_ref)
            s0 = kap * t["P"]
            key = (t["sess"] == "reh", round(gc, 7), round(sl, 7),
                   round(transit, 7), round(s0, 8))
            if key not in cache:
                g, prof = _shared_profile_grid(gc, sl, transit, s0, "gaussian",
                                               dnu_floor=DNU_FLOOR)
                if t["sess"] == "reh" and direction < 0:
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
            if t["sess"] == "reh":
                rate = np.exp(p[I_REHRATE + PK_IX[t["peak"]]])
                lin = A * np.interp(rate * (t["x"] - cc), g, prof, left=0., right=0.)
                Vs = np.exp(p[I_VSAT_LC])
            elif t["sess"] == "pil":
                lin = A * np.interp(np.exp(p[I_PILSCALE]) * t["x"] - cc, g, prof,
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
        if t["sess"] == "reh":
            S[r0:r0 + n, I_VSAT_LC] = 1
            S[r0:r0 + n, I_REHRATE + PK_IX[t["peak"]]] = 1
        else:
            S[r0:r0 + n, I_VSAT_AG] = 1
            if t["sess"] == "pil":
                S[r0:r0 + n, I_PILSCALE] = 1
        width = N_TEETH + 3 if t["sess"] == "ruler" else 4
        S[r0:r0 + n, offsets[i]:offsets[i] + width] = 1
        r0 += n
    pri = lil_matrix((len(sp_keys), nparams), dtype=int)
    for (blk, pk), i in sp_ix.items():
        pri[i, I_SL + SL_IX[blk]] = 1
        pri[i, NS + i] = 1
    return vstack([S.tocsr(), pri.tocsr()]).tocsr()


def chain(resid, Sf, lo, hi, q0, kappas, tag, nfev=2500):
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
    """Both edges of a profile interval, INTERPOLATED to the threshold crossing."""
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
    """The exact trace assembly main() performs, factored for the workers."""
    camp = load_campaign_all()
    reh, _ = load_session_20250704()
    _, prates = load_t_rates()
    pil = load_session_20250717(prates["4192"][0])
    rul = load_rulers_t() if USE_RULERS else []
    for t in reh:
        t["T"] = 130.0
        t["sl"] = "reh"
    for t in pil:
        t["T"] = 130.0
        t["sl"] = "pil"
    traces = camp + reh + pil + rul
    p0, lo, hi, offsets = build(traces)
    resid = make_resid(traces, offsets)
    Sf = sparsity(traces, offsets, len(p0))[:, 1:]
    return {"traces": traces, "offsets": offsets, "p0": p0,
            "lo": lo, "hi": hi, "resid": resid, "Sf": Sf}


def _init_worker():
    import os as _os
    # One BLAS thread per worker. Measured a non-issue at this problem size
    # (x3.58 unpinned against x3.60 pinned), kept because it is free and it
    # protects a future larger grid from oversubscription.
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
              "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
        _os.environ.setdefault(v, "1")
    _W.update(_load_everything())


def _p2d_row(args):
    """One kappa row of the 2D grid: the warm-started beta sweep, verbatim."""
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
    """One assumed waist of the w0 scan: its own residual, its own chain."""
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
    """0 means sequential, which is the default and the path of record."""
    from rb5s6s.workers import n_workers as _n
    return _n()


def profile2d(resid, Sf, lo, hi, q0, kappas, betas, tag="2D"):
    """Chi2 on a (kappa, beta) grid, warm-started along each row."""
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
            # beta is overwritten inside fn, so its slot is INERT: leave its
            # bounds alone (pinning lo==hi is a scipy ValueError, the v2 crash)
            s = least_squares(fn, q, bounds=(lo[1:], hi[1:]), jac_sparsity=Sf,
                              max_nfev=800, x_scale="jac", ftol=1e-11, xtol=1e-11)
            q = s.x.copy()
            r = fn(q)
            out[(kap, b)] = float(np.sum(r * r))
        print(f"    [{tag}] kappa={kap:5.2f} done", flush=True)
    return out


# The waists the conditionality scan walks (its reasons are stated at its call in main), and the wave
# units they make: 0 the kappa profiles, 1 the joint region, then one per waist.
W0_SCAN_M = (41e-6, W0_FIT_M, 45e-6, 50e-6, 56e-6)
GDF_UNITS = 2 + len(W0_SCAN_M)


def w0_scan(traces, offsets, w0s, kappas):
    """Kappa and beta as functions of the ASSUMED waist."""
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
    """Every path this run needs, tested before the first expensive step."""
    import os as _os
    for label, d in (("2025-07-04 tree", SESSION_20250704), ("campaign-morning tree", SESSION_20250717),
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


GATE_N_P_SWEEP, GATE_N_T_SWEEP, GATE_N_EVENING, GATE_N_MORNING = 100, 59, 46, 26

def main() -> int:
    if "--unit-from" not in sys.argv[1:]:
        take_producer_lock("run_global_dataset_fit")
    if not (SESSION_20250704.is_dir() and SESSION_20250717.is_dir()):
        print(f"excluded trees absent ({SESSION_20250704}, {SESSION_20250717}) -- the "
              f"committed results/global_dataset_fit.csv is the record.")
        return 0
    complaint = _preflight()
    if complaint is not None:
        print(f"PREFLIGHT FAILED, nothing has been computed:\n  {complaint}")
        return 2
    # Said once, at the top, because at the moment of a crash the difference
    # between an expensive annoyance and a damaged record should be readable
    # rather than deduced from the source.
    print("  writes nothing until the end, into "
          "results/global_dataset_fit.csv")
    camp = load_campaign_all()
    reh, n_corrupt = load_session_20250704()
    _, prates = load_t_rates()
    pil = load_session_20250717(prates["4192"][0])
    rul = load_rulers_t() if USE_RULERS else []
    for t in reh:
        t["T"] = 130.0; t["sl"] = "reh"
    for t in pil:
        t["T"] = 130.0; t["sl"] = "pil"
    traces = camp + reh + pil + rul
    npts = sum(len(t["x"]) for t in traces)
    nT = sum(1 for t in camp if t["T"] != 130.0)
    print(f"(M25) GLOBAL DATASET FIT: {len(traces)} traces "
          f"({len(camp)-nT} campaign p_sweep + {nT} campaign t_sweep + "
          f"{len(reh)} evening-session + {len(pil)} campaign-morning + {len(rul)} ruler "
          f"combs = ~{len(rul)*N_TEETH} tooth replicas), {npts} points")

    _census = {"campaign p_sweep": (len(camp) - nT, GATE_N_P_SWEEP),
               "campaign t_sweep": (nT, GATE_N_T_SWEEP),
               "evening-session": (len(reh), GATE_N_EVENING),
               "campaign-morning": (len(pil), GATE_N_MORNING)}
    _bad = [f"{k}: {got} against {want}" for k, (got, want) in _census.items() if got != want]
    if _bad:
        raise SystemExit(
            "REFUSING TO RUN: the trace census does not match the design.\n  "
            + "\n  ".join(_bad)
            + "\nA zero here is an unset or mis-pointed session directory, not an empty session: "
              "RB5S6S_SESSION_20250704_DIR and RB5S6S_SESSION_20250717_DIR name the PARENT of the "
              "tree, because this producer appends the dated subdirectory itself. Set "
              "GATE_N_* deliberately if the design itself has changed.")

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
        # 1-parameter and 2-parameter thresholds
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
            centre = min(beta_prof, key=beta_prof.get)
            fresh = tuple(sorted({round(centre + j * step, 6)
                                  for j in range(-6, 7)} - set(beta_prof)))
            fresh = tuple(b for b in fresh if b > 0)
            if not fresh:
                break
            print(f"    refine round {rnd}: {len(fresh)} betas at step {step:.5f} "
                  f"about {centre:.4f}", flush=True)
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
            print(f"    NOTE: the free-fit beta_self {beta_fit:.4f} lies OUTSIDE "
                  f"this interval, which the two constructions differing "
                  f"(kappa free vs profiled on the kappa grid) can produce and "
                  f"which is reported rather than reconciled", flush=True)

        _save(1, dict(g2=g2, beta_prof=beta_prof, bmin=bmin, b_lo95=b_lo95, b_hi95=b_hi95,
                      beta_grid_step=beta_grid_step, betas=betas, c2min=c2min))
    elif _combine:
        _s = _load(1)
        g2, beta_prof, bmin, b_lo95, b_hi95, beta_grid_step, betas, c2min = (
            _s[k] for k in ("g2", "beta_prof", "bmin", "b_lo95", "b_hi95", "beta_grid_step", "betas", "c2min"))

    # ---- how the answer depends on the assumed waist ------------------
    print("\n  w0 dependence (the conditionality, mapped):")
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
    print(f"  **95% UB kappa < {ka:.3f} MHz/W -> S0(225) < {ka*0.225:.3f} MHz**")
    print(f"  beta_self (joint, at the profile minimum) = {beta_fit:.4f} "
          f"MHz per 1e12 cm^-3")
    print(f"  ({(time.time()-t0)/3600:.1f} h)")

    with open(C.RESULTS_DIR / "global_dataset_fit.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["quantity", "key", "value", "err", "unit"])
        w.writerow(["kappa_ub95", "primary", f"{ka:.3f}", "",
                    "MHz per W, 95% one-sided profile-likelihood bound on the "
                    "AC-Stark coefficient, beta_self free (not a prior)"])
        w.writerow(["S0_225mW_ub95", "primary", f"{ka*0.225:.3f}", "",
                    "MHz, transition axis, at the campaign's maximum power"])
        w.writerow(["kappa_min", "primary", f"{kmin:.3f}", "",
                    "MHz per W, profile minimum -- NOT a detection unless "
                    "dchi2_kappa0 is large"])
        w.writerow(["dchi2_kappa0", "primary", f"{prof[0.0]-min(cs):.2f}", "",
                    "chi2(kappa=0) - chi2(min)"])
        w.writerow(["kappa_pred", "prediction", f"{KAPPA_PRED:.3f}", "",
                    f"MHz per W at w0={W0_FIT_M*1e6:.0f} um, "
                    f"rho={C.RHO_RETRO}"])
        w.writerow(["beta_self_joint", "primary", f"{beta_fit:.4f}", "",
                    "MHz per 1e12 cm^-3, fitted JOINTLY with kappa over the "
                    "x48 density lever -- no Stark prior, no transit-derived "
                    "beta prior, the two coefficients' covariance propagated"])
        for b in SL_BLOCKS:
            w.writerow(["sigma_laser", b, f"{best_q[I_SL + SL_IX[b] - 1]:.3f}", "",
                        "MHz, transition axis, free per session/temperature block"])
        sp_keys = sp_keys_for(traces)
        sp_ix = {k: i for i, k in enumerate(sp_keys)}
        for (blk, pk), i in sp_ix.items():
            sp_val = best_q[NS + i - 1]
            dev = sp_val - best_q[I_SL + SL_IX[blk] - 1]
            w.writerow(["sigma_laser_sp", f"{blk}_{pk}", f"{sp_val:.3f}", f"{dev:+.3f}",
                        f"MHz, transition axis, per-(session,peak) sigma_laser, "
                        f"hierarchical shrinkage prior width "
                        f"{SIGMA_SP_PRIOR_MHZ*1e3:.0f} kHz toward the {blk} pooled "
                        f"mean (err column: deviation from that mean)"])
        for k, pk in enumerate(PEAKS):
            w.writerow(["reh_rate", pk, f"{np.exp(best_q[I_REHRATE + k - 1]):.5f}",
                        "", "MHz per ms, transition, fitted evening-session scan rate"])
        w.writerow(["pilot_rate_scale", "nuisance",
                    f"{np.exp(best_q[I_PILSCALE - 1]):.4f}", "",
                    "campaign-morning axis = campaign 4192 rate x this, bounded [0.9,1.1]"])
        w.writerow(["n_traces", "camp_p/camp_t/reh/pil/ruler",
                    f"{len(camp)-nT}/{nT}/{len(reh)}/{len(pil)}/{len(rul)}", "",
                    f"{npts} points total ({n_corrupt} evening-session files "
                    f"unusable), rulers enter as five-tooth combs with free "
                    f"tooth amplitudes"])
        for k in KAPPAS:
            w.writerow(["profile_point", f"{k:.3f}", f"{prof[k]:.2f}", "",
                        "chi2 at this kappa, beta and all nuisances re-minimized"])
        w.writerow(["beta_self_min", "joint_region", f"{bmin:.5f}", "",
                    "MHz per 1e12 cm^-3, beta at the 2D profile minimum, on the "
                    f"refined grid of step {beta_grid_step:.5f}"])
        w.writerow(["beta_self_lo95", "joint_region", f"{b_lo95:.5f}", "",
                    "MHz per 1e12 cm^-3, 1-parameter 95% (dchi2 < 3.841), "
                    "kappa profiled out at each beta, edges interpolated in "
                    "sqrt(dchi2) on a grid refined until the interval spans it"])
        w.writerow(["beta_self_hi95", "joint_region", f"{b_hi95:.5f}", "",
                    "MHz per 1e12 cm^-3, upper edge of the same interval"])
        w.writerow(["beta_grid_step", "joint_region", f"{beta_grid_step:.5f}", "",
                    "MHz per 1e12 cm^-3, the spacing the interval above was "
                    "resolved on, refined down from 0.01000 by the loop of "
                    "addendum 30 -- quote it whenever the interval is quoted"])
        for (kk, bb), cc in sorted(g2.items()):
            if bb not in betas:
                continue
            w.writerow(["joint_chi2", f"k{kk:.3f}_b{bb:.4f}",
                        f"{cc - c2min:+.3f}", "",
                        "dchi2 above the joint minimum on the (kappa, beta) "
                        "grid -- the confidence REGION, not two separate bounds"])
        for bb in sorted(beta_prof):
            w.writerow(["beta_profile", f"{bb:.5f}",
                        f"{beta_prof[bb] - min(beta_prof.values()):+.3f}", "",
                        "dchi2 above the beta profile minimum, kappa profiled "
                        "out on the kappa grid -- the curve the 95% interval "
                        "is read off, coarse and refined points together"])
        for w0, tr_ref, kub, kmn, bfit in w0rows:
            w.writerow(["w0_scan", f"{w0*1e6:.0f}um",
                        f"{kub:.3f}", f"{bfit:.4f}",
                        f"value=95% kappa bound, err=beta_self, at transit_ref "
                        f"{tr_ref:.3f} MHz -- how both coefficients depend on "
                        f"the ASSUMED waist, which the dataset cannot pin"])
    print("\n  Wrote results/global_dataset_fit.csv.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
