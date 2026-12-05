#!/usr/bin/env python3
"""The joint Stark fit -- every lineshape from every session, one kappa."""

from __future__ import annotations

import csv
import datetime
import glob
import json
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix, vstack

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from rb5s6s import config as C  # noqa: E402
from rb5s6s.density import number_density_cm3  # noqa: E402
from rb5s6s.ingest import load_manifest, load_trace, trace_path  # noqa: E402
from rb5s6s.stark import kappa_pred_per_watt  # noqa: E402
from rb5s6s.linefit import (_shared_profile_grid, adaptive_halfwidth,  # noqa: E402
                            to_frequency, transit_fwhm_at_T)
from rb5s6s.noise import condition_noise_model, condition_key as noise_key, sigma_of_v, signal_level  # noqa: E402
from run_beta_self import load_t_rates  # noqa: E402

SESSION_20250704 = Path(os.environ.get(
    "RB5S6S_SESSION_20250704_DIR", "~/rb-2025-sessions/prehistory")).expanduser()
PEAKS = ("4121", "4154", "4192", "4207")
PK_IX = {p: i for i, p in enumerate(PEAKS)}
TRANSIT = transit_fwhm_at_T(130.0, C.TRANSIT_FWHM_PLACEHOLDER_MHZ)
DNU_FLOOR = 2e-2          # see _shared_profile_grid's docstring
NU0_WING = 2.0            # MHz standoff of the wing nuisance
KAPPA_PRED = kappa_pred_per_watt(C.W0_CENTRAL_M, C.RHO_RETRO)   # per RECORDED watt
"""The predicted coefficient, COMPUTED from the constants rather than typed."""
KAPPAS = tuple(sorted({0.0, 0.25, 0.5, 0.75, 1.0, round(KAPPA_PRED, 3),
                       1.5, 2.0, 2.62, 3.5, 5.0}))
KAPPAS_LOPO = tuple(sorted({0.0, 0.25, 1.0, round(KAPPA_PRED, 3), 2.0, 2.62}))
NS = 20                   # kappa, 2 Vsat, 4 gc, 8 sl, 4 evening-session rates, 1 campaign-morning rate-scale
SESSION_20250717 = Path(os.environ.get(
    "RB5S6S_SESSION_20250717_DIR", "~/rb-2025-sessions/pilot")).expanduser() / "4192nm91c650ma"


# ---------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------

def gc_priors() -> dict:
    """gamma_coll(130 C) per peak from the repo's own beta_self x N chain."""
    n130 = float(number_density_cm3(np.array([130.0]))[0]) / 1e12
    out = {}
    for r in csv.DictReader(open(C.RESULTS_DIR / "beta_self.csv")):
        out[r["peak"]] = (float(r["beta_self"]) * n130,
                          float(r["beta_self_err"]) * n130)
    return out


def load_campaign():
    rows = load_manifest()
    _, prates = load_t_rates()
    out = []
    for peak in PEAKS:
        rate, _ = prates[peak]
        byP = defaultdict(list)
        for r in rows:
            if (r["flag"] == "canonical" and r["role"] == "p_sweep"
                    and r["peak"] == peak):
                byP[r["power_mW"]].append(r)
        for P, recs in sorted(byP.items(), key=lambda kv: int(kv[0])):
            if len(recs) < 3:
                continue
            volts = [load_trace(trace_path(r))[1] for r in recs]
            law = condition_noise_model(volts, key=noise_key(recs[0].get("peak"), recs[0].get("temperature_C"), recs[0].get("power_mW")))
            tau = max(law.get("tau_eff", law.get("tau_int", 1.0)), 1.0)
            for r in recs:
                t, v = load_trace(trace_path(r))
                nu = to_frequency(t, rate)
                lev, base = signal_level(v)
                c0 = float(nu[int(np.argmax(lev))])
                sg = sigma_of_v(np.maximum(lev, 0.0), law) * np.sqrt(tau)
                m = np.abs(nu - c0) <= adaptive_halfwidth(nu, v)
                out.append(dict(sess="camp", peak=peak, P=int(P) / 1e3,
                                x=nu[m], v=v[m], sg=sg[m],
                                c0=c0, A0=float(lev.max()), b0=float(base)))
    return out


def load_session_20250704():
    """Reduce the LeCroy evening session in place: header TrigTime, 50 ms boxcar segmentation,
    window +/-1.6 FWHM, 0.5 ms sampling.
    """
    files = sorted(glob.glob(str(SESSION_20250704 / "2025-07-04" / "C2L=*.csv")))
    out, n_corrupt = [], 0
    raw_traces = {}
    for f in files:
        m = re.search(r"993\.(\d{4})nm.*P=(\d+)mW_n(\d+)", f)
        try:
            head = open(f, "rb").read(400).decode("utf-8")
            tm = re.search(r"#1,(\d{2}-\w{3}-\d{4} \d{2}:\d{2}:\d{2})", head)
            trig = datetime.datetime.strptime(
                tm.group(1), "%d-%b-%Y %H:%M:%S").timestamp()
            d = np.genfromtxt(f, delimiter=",", skip_header=5)
        except Exception:
            n_corrupt += 1
            continue
        t, v = d[:, 0], d[:, 1]
        k = 5001
        sm = np.convolve(v, np.ones(k) / k, "same")
        base = np.median(np.sort(sm)[:len(sm) // 5])
        pk = sm.max()
        above = sm > base + 0.5 * (pk - base)
        edges = np.flatnonzero(np.diff(above.astype(int)))
        segs = [(edges[i], edges[i + 1]) for i in range(0, len(edges) - 1, 2)
                if t[edges[i + 1]] - t[edges[i]] > 0.05]
        if not segs:
            n_corrupt += 1
            continue
        a, b = max(segs, key=lambda s: s[1] - s[0])
        w = t[b] - t[a]
        cmid = (t[a] + t[b]) / 2
        msk = (t > cmid - 1.6 * w) & (t < cmid + 1.6 * w)
        td, vd = t[msk][::50] * 1e3, v[msk][::50]        # ms, 0.5 ms sampling
        out.append(dict(sess="reh", peak=m.group(1), P=int(m.group(2)) / 1e3,
                        x=td, v=vd, sg=None, trig=trig,
                        c0=float(cmid * 1e3), A0=float(pk - base), b0=0.0))
        raw_traces.setdefault((m.group(1), m.group(2)), []).append(out[-1])
    for grp in raw_traces.values():
        law = condition_noise_model([t["v"] for t in grp])
        tau = max(law.get("tau_eff", law.get("tau_int", 1.0)), 1.0)
        for t in grp:
            lev = t["v"] - np.median(np.sort(t["v"])[:max(len(t["v"]) // 5, 8)])
            t["sg"] = sigma_of_v(np.maximum(lev, 0.0), law) * np.sqrt(tau)
    return out, n_corrupt


def load_session_20250717(rate_4192):
    """Its frequency axis is the campaign 4192 bracket rate times a free scale bounded to +/-10%
    (the raw 210 mW width matches the campaign 225 mW width to 2.9%, so the scale is a
    nuisance, not a leap).
    """
    files = sorted(glob.glob(str(SESSION_20250717 / "*mw*.csv")))
    out = []
    bycond = {}
    for f in files:
        m = re.search(r"(\d{3})mw(\d+)\.csv", f)
        d = np.genfromtxt(f, delimiter=",", skip_header=2)
        msk = np.isfinite(d[:, 0]) & np.isfinite(d[:, 1])
        t_ms, v = d[msk, 0] * 1e3, d[msk, 1]
        nu = t_ms * rate_4192
        lev, base = signal_level(v)
        c0 = float(nu[int(np.argmax(lev))])
        hw = adaptive_halfwidth(nu, v)
        w = np.abs(nu - c0) <= hw
        out.append(dict(sess="pil", peak="4192", P=int(m.group(1)) / 1e3,
                        x=nu[w], v=v[w], sg=None,
                        c0=c0, A0=float(lev.max()), b0=float(base)))
        bycond.setdefault(m.group(1), []).append(out[-1])
    for grp in bycond.values():
        law = condition_noise_model([t["v"] for t in grp])
        tau = max(law.get("tau_eff", law.get("tau_int", 1.0)), 1.0)
        for t in grp:
            lev = t["v"] - np.median(np.sort(t["v"])[:max(len(t["v"]) // 5, 8)])
            t["sg"] = np.maximum(
                sigma_of_v(np.maximum(lev, 0.0), law), 1e-6) * np.sqrt(tau)
    return out


# ---------------------------------------------------------------------------
# the model
# ---------------------------------------------------------------------------

def build(traces, priors, wing):
    r0 = np.log(5.9 / 470.0)
    ns_tot = NS + (2 if wing else 0)
    p0 = np.zeros(ns_tot + 4 * len(traces))
    lo = np.full_like(p0, -np.inf)
    hi = np.full_like(p0, np.inf)
    p0[0] = 0.0; lo[0] = 0.0; hi[0] = 60.0
    for j in (1, 2):
        p0[j] = 5.0; lo[j] = -1.0; hi[j] = 6.0
    for k, pk in enumerate(PEAKS):
        p0[3 + k] = priors[pk][0]; lo[3 + k] = 0.0; hi[3 + k] = 50.0
        p0[7 + k] = 1.0; lo[7 + k] = 0.05; hi[7 + k] = 50.0
        p0[11 + k] = 1.0; lo[11 + k] = 0.05; hi[11 + k] = 50.0
        p0[15 + k] = r0; lo[15 + k] = r0 - np.log(4); hi[15 + k] = r0 + np.log(4)
    _mps = measured_pilot_scale()
    if _mps is not None:
        _m, _e = _mps
        p0[19] = np.log(_m)
        lo[19] = np.log(_m - 5 * _e); hi[19] = np.log(_m + 5 * _e)
    else:
        p0[19] = 0.0; lo[19] = np.log(0.9); hi[19] = np.log(1.1)   # campaign-morning rate scale
    if wing:
        p0[NS] = 0.005; lo[NS] = 0.0; hi[NS] = 0.5
        p0[NS + 1] = np.log(6.0); lo[NS + 1] = np.log(2.0); hi[NS + 1] = np.log(60.0)
    for i, t in enumerate(traces):
        j = ns_tot + 4 * i
        p0[j:j + 4] = [t["A0"], t["c0"], t["b0"], 0.0]
        lo[j] = 0.0
        span = 8.0 if t["sess"] == "camp" else 1200.0
        lo[j + 1] = t["c0"] - span; hi[j + 1] = t["c0"] + span
    return p0, lo, hi


def make_resid(traces, priors, direction, wing):
    ns_tot = NS + (2 if wing else 0)

    def resid(p, kappa=None):
        kap = p[0] if kappa is None else kappa
        f_w = p[NS] if wing else 0.0
        w_w = np.exp(p[NS + 1]) if wing else 1.0
        cache = {}
        out = []
        for i, t in enumerate(traces):
            k = PK_IX[t["peak"]]
            gc = p[3 + k]
            s0 = kap * t["P"]
            sess = t["sess"]
            sl = p[11 + k] if sess == "reh" else p[7 + k]
            key = (sess == "reh", k, round(sl, 7), round(gc, 7), round(s0, 8),
                   round(f_w, 7), round(w_w, 5))
            if key not in cache:
                g, prof = _shared_profile_grid(gc, sl, TRANSIT, s0, "gaussian",
                                               dnu_floor=DNU_FLOOR)
                if f_w > 0:
                    msk = g < -NU0_WING
                    prof = prof.copy()
                    prof[msk] += (f_w * prof.max()
                                  * np.exp(-(np.abs(g[msk]) - NU0_WING) / w_w))
                if sess == "reh" and direction < 0:
                    prof = prof[::-1]
                cache[key] = (g, prof)
            g, prof = cache[key]
            A, cc, b0, b1 = p[ns_tot + 4 * i: ns_tot + 4 * i + 4]
            if sess == "camp":
                lin = A * np.interp(t["x"] - cc, g, prof, left=0., right=0.)
                Vs = np.exp(p[1])
            elif sess == "pil":
                scale = np.exp(p[19])
                lin = A * np.interp(scale * t["x"] - cc, g, prof, left=0., right=0.)
                Vs = np.exp(p[1])
            else:
                rate = np.exp(p[15 + k])
                lin = A * np.interp(rate * (t["x"] - cc), g, prof, left=0., right=0.)
                Vs = np.exp(p[2])
            mdl = Vs * (1.0 - np.exp(-lin / Vs)) + b0 + b1 * t["x"]
            out.append((t["v"] - mdl) / t["sg"])
        out.append(np.array([(p[3 + k] - priors[pk][0]) / priors[pk][1]
                             for k, pk in enumerate(PEAKS)]))
        return np.concatenate(out)
    return resid


def sparsity(traces, wing):
    ns_tot = NS + (2 if wing else 0)
    n_rows = sum(len(t["x"]) for t in traces)
    S = lil_matrix((n_rows, ns_tot + 4 * len(traces)), dtype=int)
    r0 = 0
    for i, t in enumerate(traces):
        n = len(t["x"]); k = PK_IX[t["peak"]]
        S[r0:r0 + n, 0] = 1
        S[r0:r0 + n, 3 + k] = 1
        if wing:
            S[r0:r0 + n, NS] = 1; S[r0:r0 + n, NS + 1] = 1
        if t["sess"] == "camp":
            S[r0:r0 + n, 1] = 1; S[r0:r0 + n, 7 + k] = 1
        elif t["sess"] == "pil":
            S[r0:r0 + n, 1] = 1; S[r0:r0 + n, 7 + k] = 1; S[r0:r0 + n, 19] = 1
        else:
            S[r0:r0 + n, 2] = 1; S[r0:r0 + n, 11 + k] = 1; S[r0:r0 + n, 15 + k] = 1
        S[r0:r0 + n, ns_tot + 4 * i: ns_tot + 4 * i + 4] = 1
        r0 += n
    pri = lil_matrix((4, S.shape[1]), dtype=int)
    for k in range(4):
        pri[k, 3 + k] = 1
    return vstack([S.tocsr(), pri.tocsr()]).tocsr()


# ---------------------------------------------------------------------------
# profiles
# ---------------------------------------------------------------------------

_UNIT = {"i": 0, "from": 0, "end": 0, "state": None, "prog": None, "t0": time.time(), "soft_s": None}


class SoftExit(Exception):
    """The next kappa step would not fit before the wave rule's fifty-minute judgement; the steps
    done are on disk.
    """


class WaveEnd(Exception):
    """The wave's quota of chain units is spent; everything computed so far is on disk."""


def _unit_file(idx, tag):
    safe = tag.replace(">", "_fwd").replace("<", "_bwd").replace("+", "plus").replace("-", "minus")
    return Path(_UNIT["state"]) / f"unit_{idx:02d}_{safe}.npz"


def _load_unit(f, kappas):
    with np.load(f) as z:
        ks, c, cc, qq = z["kappas"], z["chi2"], z["chi2c"], z["q"]
    if [float(k) for k in ks] != [float(k) for k in kappas]:
        raise RuntimeError(f"{f.name} was written for another kappa grid; clear the state directory")
    return {kap: (float(c[i]), float(cc[i]), qq[i].copy()) for i, kap in enumerate(kappas)}


def _save_unit(f, res, kappas):
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp.npz")
    np.savez(tmp, kappas=np.array([float(k) for k in kappas]), chi2=np.array([res[k][0] for k in kappas]),
             chi2c=np.array([res[k][1] for k in kappas]), q=np.array([res[k][2] for k in kappas]))
    tmp.replace(f)


def _save_part(part, res, kappas):
    """The kappas done so far of a chain still running, so a kill costs one kappa step and not
    the chain.
    """
    done = [k for k in kappas if k in res]
    part.parent.mkdir(parents=True, exist_ok=True)
    tmp = part.with_name(part.name + ".tmp.npz")
    np.savez(tmp, kappas=np.array([float(k) for k in done]), chi2=np.array([res[k][0] for k in done]),
             chi2c=np.array([res[k][1] for k in done]), q=np.array([res[k][2] for k in done]))
    tmp.replace(part)


def _load_part(part, kappas):
    with np.load(part) as z:
        ks, c, cc, qq = z["kappas"], z["chi2"], z["chi2c"], z["q"]
    if [float(k) for k in ks] != [float(k) for k in kappas][:len(ks)]:
        raise RuntimeError(f"{part.name} was written for another kappa grid; clear the state directory")
    return {kappas[i]: (float(c[i]), float(cc[i]), qq[i].copy()) for i in range(len(ks))}


def chain(resid, Sf, lo, hi, q0, kappas, ncamp, tag, nfev=1500):
    f = None
    if _UNIT["state"] is not None:
        idx = _UNIT["i"]
        _UNIT["i"] += 1
        f = _unit_file(idx, tag)
        if f.exists():
            print(f"    [{tag}] unit {idx} loaded from {f.name}", flush=True)
            return _load_unit(f, kappas)
        if idx < _UNIT["from"]:
            raise RuntimeError(f"unit {idx} ({tag}) precedes this wave and is absent from {_UNIT['state']}: the waves must run in order")
        if idx >= _UNIT["end"]:
            raise WaveEnd(idx)
    part = f.with_suffix(".part.npz") if f is not None else None
    if part is not None and part.exists():
        res = _load_part(part, kappas)
        q = res[kappas[len(res) - 1]][2].copy()
        print(f"    [{tag}] resumed after {len(res)} of {len(kappas)} kappas from {part.name}", flush=True)
    else:
        # a CALLABLE start is read here, after the wave window has been checked, so a window that stops before this chain
        # never asks for a seed the seeding family has not produced yet
        res, q = {}, np.array(q0() if callable(q0) else q0, dtype=float).copy()
    for kap in kappas:
        if kap in res:
            continue
        t_step = time.time()
        fn = lambda z: resid(np.concatenate([[0.0], z]), kappa=kap)
        s = least_squares(fn, q, bounds=(lo[1:], hi[1:]), jac_sparsity=Sf,
                          max_nfev=nfev, x_scale="jac", ftol=1e-12, xtol=1e-12)
        q = s.x.copy()
        r = fn(q)
        res[kap] = (float(np.sum(r * r)), float(np.sum(r[:ncamp] ** 2)), q.copy())
        print(f"    [{tag}] kappa={kap:5.2f}  chi2={np.sum(r * r):11.2f}", flush=True)
        if part is not None:
            _save_part(part, res, kappas)
        if _UNIT["prog"] is not None:
            _UNIT["prog"].step(1, f"{tag} kappa={kap}")
        last = time.time() - t_step
        if (part is not None and _UNIT["soft_s"] is not None and len(res) < len(kappas)
                and time.time() - _UNIT["t0"] + 1.3 * last > _UNIT["soft_s"]):
            raise SoftExit(f"{tag}: {len(res)} of {len(kappas)} kappas done, the next would need about {1.3 * last:.0f} s")
    if f is not None:
        _save_unit(f, res, kappas)
        if part is not None and part.exists():
            part.unlink()
    return res


def measured_pilot_scale():
    """The M26 measured pilot_rate_scale, if the committed CSV carries it."""
    import csv as _csv
    path = REPO / "results" / "morning_ruler.csv"
    if not path.exists():
        return None
    for r in _csv.DictReader(open(path)):
        if r["quantity"] == "pilot_rate_scale_measured":
            return float(r["value"]), float(r["err"])
    return None


def bidi_profile(traces, priors, direction, wing, tag, seed=None):
    """Bidi profile."""
    p0, lo, hi = build(traces, priors, wing)
    resid = make_resid(traces, priors, direction, wing)
    Sf = sparsity(traces, wing)[:, 1:]
    ncamp = sum(len(t["x"]) for t in traces if t["sess"] == "camp")
    fwd = chain(resid, Sf, lo, hi, p0[1:], KAPPAS, ncamp, tag + ">")
    bwd = chain(resid, Sf, lo, hi, fwd[KAPPAS[-1]][2], KAPPAS[::-1], ncamp, tag + "<")
    chains = [fwd, bwd]
    if seed is not None:
        chains.append(chain(resid, Sf, lo, hi, seed, KAPPAS, ncamp, tag + "s"))
    prof, best = [], (np.inf, None, None)
    for kap in KAPPAS:
        pick = min((c[kap] for c in chains), key=lambda r: r[0])
        prof.append((kap, pick[0], pick[1]))
        if pick[0] < best[0]:
            best = (pick[0], kap, pick[2])
    return np.array(prof), best[1], best[2]


def ub95(arr, col=1):
    k, c = arr[:, 0], arr[:, col] - arr[:, col].min()
    i = int(np.argmin(arr[:, col]))
    above = np.where((k > k[i]) & (c > 2.706))[0]
    if not len(above):
        return float("nan")
    j = above[0]
    return float(np.interp(2.706, [c[j - 1], c[j]], [k[j - 1], k[j]]))


# ---------------------------------------------------------------------------

def strip_wing(q):
    """A wing-family solution vector, re-cut for the no-wing layout."""
    return np.delete(q, [NS - 1, NS])


CAMPONLY = "--camponly" in sys.argv
"""Fit the Main campaign alone, opt-in, writing nothing into results/."""


_REQUIRED_SESSIONS = (
    ("RB5S6S_SESSION_20250704_DIR", SESSION_20250704,
     SESSION_20250704 / "2025-07-04" / "C2L=*.csv"),
    ("RB5S6S_SESSION_20250717_DIR", SESSION_20250717,
     SESSION_20250717 / "*mw*.csv"),
)


FAMILIES = ("C-", "A-", "A+", "C+", "LOPO")
_NEEDS = {"C-": (), "A-": ("C-",), "A+": ("A-",), "C+": ("C-",), "LOPO": ("A-",)}


def _flag(name: str, cast=str):
    if name in sys.argv:
        return cast(sys.argv[sys.argv.index(name) + 1])
    return None


FAMILY_FROM = _flag("--family-from", int)
FAMILY_N = _flag("--families", int)
FAMILY_DUMP = _flag("--dump")
STATE_DIR = _flag("--state")
COMBINE = "--combine" in sys.argv
UNIT_FROM = _flag("--unit-from", int)
UNIT_N = _flag("--units", int)


def lopo_fits(traces, priors, q_a):
    """The four leave-one-peak-out fits at the primary settings, seeded from the primary
    solution.
    """
    lopo, lopo_prof = {}, {}
    for drop in PEAKS:
        if _UNIT["state"] is not None:
            # the four drops are INDEPENDENT chains (each starts from the primary solution), so a wave that holds one of them
            # skips the others, which are another wave's units, and the family is assembled when every unit is on disk
            idx = _UNIT["i"]
            on_disk = [g for g in Path(_UNIT["state"]).glob(f"unit_{idx:02d}_*.npz") if ".part." not in g.name and ".tmp." not in g.name]
            if not (_UNIT["from"] <= idx < _UNIT["end"]) and not on_disk:
                _UNIT["i"] += 1
                continue
        keep = [i for i, t in enumerate(traces) if t["peak"] != drop]
        sub = [traces[i] for i in keep]
        p0s, los, his = build(sub, priors, False)
        qs = p0s[1:].copy()
        qs[:NS - 1] = q_a[:NS - 1]
        for j, i in enumerate(keep):
            qs[NS - 1 + 4 * j: NS - 1 + 4 * j + 4] = q_a[NS - 1 + 4 * i: NS - 1 + 4 * i + 4]
        rs = make_resid(sub, priors, -1, False)
        Sfs = sparsity(sub, False)[:, 1:]
        ncs = sum(len(t["x"]) for t in sub if t["sess"] == "camp")
        grid = KAPPAS if drop == "4192" else KAPPAS_LOPO
        res = chain(rs, Sfs, los, his, qs, grid, ncs, f"L{drop}", nfev=900)
        cs = {k: v[0] for k, v in res.items()}
        mn = min(cs.values())
        lopo[drop] = {k: cs[k] - mn for k in cs}
        lopo_prof[drop] = np.array([[k, cs[k], cs[k]] for k in sorted(cs)])
        print(f"  LOPO {drop}: "
              + "  ".join(f"k={k}:{lopo[drop][k]:+.2f}" for k in sorted(cs)))
    return lopo, lopo_prof


def run_family(fam, traces, priors, done):
    """One family of the joint fit, seeded from the families in `done` exactly as the one-process
    run seeds it.
    """
    if fam == "C-":
        print("  wing robustness (dir -1, cold; the minimum search):")
        return bidi_profile(traces, priors, -1, True, "C-")
    def _from(src, f=lambda q: q):
        def seed():
            if src not in done:
                raise RuntimeError(f"family {fam} seeds from {src}, which is not in the state directory yet")
            return f(done[src][2])
        return seed

    if fam == "A-":
        print("  primary profile (priors, evening-session dir -1, seeded from C-):")
        return bidi_profile(traces, priors, -1, False, "A-", seed=_from("C-", strip_wing))
    if fam == "A+":
        print("  direction check (dir +1, seeded from the dir -1 solution):")
        return bidi_profile(traces, priors, +1, False, "A+", seed=_from("A-"))
    if fam == "C+":
        print("  wing robustness (dir +1, seeded):")
        return bidi_profile(traces, priors, +1, True, "C+", seed=_from("C-"))
    if fam == "LOPO":
        return lopo_fits(traces, priors, _from("A-")())
    raise ValueError(f"no family {fam!r}; the families are {FAMILIES}")


def _family_file(state, fam):
    tag = fam.replace("+", "plus").replace("-", "minus")
    return Path(state) / f"family_{FAMILIES.index(fam)}_{tag}.npz"


def _save_family(state, fam, res):
    Path(state).mkdir(parents=True, exist_ok=True)
    if fam == "LOPO":
        np.savez(_family_file(state, fam), **{f"prof_{pk}": res[1][pk] for pk in PEAKS})
    else:
        prof, kmin, q = res
        np.savez(_family_file(state, fam), prof=prof, kmin=np.array(kmin), q=q)


def _load_family(state, fam):
    with np.load(_family_file(state, fam)) as z:
        if fam == "LOPO":
            lopo_prof = {pk: np.array(z[f"prof_{pk}"]) for pk in PEAKS}
            lopo = {}
            for pk, arr in lopo_prof.items():
                cs = {float(r[0]): float(r[1]) for r in arr}
                mn = min(cs.values())
                lopo[pk] = {k: cs[k] - mn for k in cs}
            return lopo, lopo_prof
        return np.array(z["prof"]), float(z["kmin"]), np.array(z["q"])


#: chain() calls each family makes, in the order the family makes them (C-: forward, backward; the seeded families add a
#: seeded chain; LOPO: one chain a dropped peak)
UNITS_IN = {"C-": 2, "A-": 3, "A+": 3, "C+": 3, "LOPO": len(PEAKS)}


def _unit_ranges():
    """{family: (first unit, one past the last)}, tiling 0..sum(UNITS_IN): C- 0-1, A- 2-4, A+
    5-7, C+ 8-10, Lopo 11-14.
    """
    out, a = {}, 0
    for fam in FAMILIES:
        out[fam] = (a, a + UNITS_IN[fam])
        a += UNITS_IN[fam]
    return out


def _unit_sizes():
    """Kappa steps in each chain unit, in unit order, for the wave's real progress marks."""
    n, nl = len(KAPPAS), len(KAPPAS_LOPO)
    return [n] * 11 + [n if d == "4192" else nl for d in PEAKS]


def _run_unit_wave(traces, priors) -> int:
    """One wave: chain units UNIT_FROM .."""
    if STATE_DIR is None or FAMILY_DUMP is None or CAMPONLY:
        print("REFUSING: --unit-from needs --dump and --state, and runs the pooled fit only (not --camponly)")
        return 2
    import _slice_units as SU
    sizes, total = _unit_sizes(), sum(UNITS_IN.values())
    assert len(sizes) == total, (len(sizes), total)
    lo, hi = UNIT_FROM, min(UNIT_FROM + (UNIT_N or 1), total)
    todo = [i for i in range(lo, hi)
            if not [g for g in Path(STATE_DIR).glob(f"unit_{i:02d}_*.npz") if ".part." not in g.name and ".tmp." not in g.name]]
    _UNIT.update(i=0, state=STATE_DIR, end=hi, soft_s=float(os.environ.get("STARK_SOFT_EXIT_S", "2700")))
    _UNIT["from"] = lo
    _UNIT["prog"] = SU.Progress(Path(FAMILY_DUMP), sum(sizes[i] for i in todo), "stark_joint chain units") if todo else None
    done = {f: _load_family(STATE_DIR, f) for f in FAMILIES if _family_file(STATE_DIR, f).exists()}
    ended = False
    try:
        for fam in FAMILIES:
            a, b = _unit_ranges()[fam]
            if fam in done or b <= lo or a >= hi:      # done, or outside this wave's window (A+, C+ and LOPO may run side by side)
                _UNIT["i"] = b
                continue
            # no refusal up front: a seed is read only by the chain that uses it, and a family's cold chains need none
            res = run_family(fam, traces, priors, done)
            if fam == "LOPO" and len(res[1]) < len(PEAKS):
                print(f"  family LOPO: {len(res[1])} of {len(PEAKS)} drops are on disk, the family waits for the others", flush=True)
                continue
            done[fam] = res
            _save_family(STATE_DIR, fam, done[fam])
            print(f"  family {fam} complete", flush=True)
    except WaveEnd as e:
        ended = True
        print(f"  wave quota spent at unit {e.args[0]}", flush=True)
    except SoftExit as e:
        print(f"  SOFT EXIT, no dump written, relaunch to resume: {e}", flush=True)
        return 75
    if _UNIT["prog"] is not None:
        _UNIT["prog"].finish("wave done")
    Path(FAMILY_DUMP).write_text(json.dumps({"from": lo, "n": hi - lo, "units_computed": todo,
                                             "families_done": [f for f in FAMILIES if f in done], "quota_spent": ended}))
    return 0


def _run_family_wave(traces, priors) -> int:
    """One wave: families FAMILY_FROM .."""
    if STATE_DIR is None or FAMILY_DUMP is None or CAMPONLY:
        print("REFUSING: --family-from needs --dump and --state, and runs the pooled fit only (not --camponly)")
        return 2
    done = {f: _load_family(STATE_DIR, f) for f in FAMILIES if _family_file(STATE_DIR, f).exists()}
    cells = []
    for idx in range(FAMILY_FROM, min(FAMILY_FROM + (FAMILY_N or 1), len(FAMILIES))):
        fam = FAMILIES[idx]
        absent = [f for f in _NEEDS[fam] if f not in done]
        if absent:
            print(f"REFUSING family {fam}: it seeds from {', '.join(absent)}, which is not in {STATE_DIR}")
            return 1
        t1 = time.time()
        if fam not in done:
            done[fam] = run_family(fam, traces, priors, done)
            _save_family(STATE_DIR, fam, done[fam])
        prof = done[fam][1]["4192"] if fam == "LOPO" else done[fam][0]
        cells.append([float(idx), 0.0, ub95(prof), fam, round(time.time() - t1, 1)])
        print(f"  family {fam}: 95% bound {cells[-1][2]:.3f} MHz/W ({cells[-1][4]:.0f} s)", flush=True)
    Path(FAMILY_DUMP).write_text(json.dumps(cells))
    return 0


def main() -> int:
    if not (SESSION_20250704.is_dir() and SESSION_20250717.is_dir()):
        print(f"excluded tree(s) not on this machine "
              f"({SESSION_20250704}, {SESSION_20250717}) -- the committed "
              f"results/stark_joint.csv is the record; nothing to do.")
        return 0
    for env_var, root, pattern in _REQUIRED_SESSIONS:
        if not glob.glob(str(pattern)):
            print(f"REFUSING TO RUN: {root} exists but holds no file matching "
                  f"{pattern.name}. This fit reads three sessions and would "
                  f"otherwise proceed on the two it can see, writing a "
                  f"headline bound built from less data than the committed "
                  f"one. Point {env_var} at the real tree, or leave the "
                  f"committed results/stark_joint.csv as the record.")
            return 1
    priors = gc_priors()
    camp = load_campaign()
    reh, n_corrupt = load_session_20250704()
    _, prates = load_t_rates()
    pil = load_session_20250717(prates["4192"][0])
    traces = camp if CAMPONLY else camp + reh + pil
    if CAMPONLY:
        print(f"  --camponly: {len(reh)} evening and {len(pil)} "
              f"campaign-morning traces LOADED and EXCLUDED. Every number "
              f"below is campaign-only and NOTHING is written to results/.")
    npts = sum(len(t["x"]) for t in traces)
    if CAMPONLY:
        print(f"(M23) CAMPAIGN-ONLY STARK FIT: {len(traces)} campaign traces "
              f"fitted, {npts} points. The {len(reh)} evening "
              f"({n_corrupt} unusable) and {len(pil)} campaign-morning traces "
              f"were loaded and are NOT in the residual.")
    else:
        print(f"(M23) JOINT THREE-SESSION STARK FIT: {len(camp)} campaign + "
              f"{len(reh)} evening-session ({n_corrupt} files unusable) + "
              f"{len(pil)} campaign-morning traces, {npts} points")

    t0 = time.time()
    if UNIT_FROM is not None:
        return _run_unit_wave(traces, priors)
    if FAMILY_FROM is not None:
        return _run_family_wave(traces, priors)
    if COMBINE:
        missing = [f for f in FAMILIES if not _family_file(STATE_DIR, f).exists()]
        if missing:
            print(f"REFUSING --combine: {', '.join(missing)} not in {STATE_DIR}; run the waves first")
            return 1
        done = {f: _load_family(STATE_DIR, f) for f in FAMILIES}
    else:
        done = {}
        for fam in FAMILIES:
            done[fam] = run_family(fam, traces, priors, done)
    prof_c, kmin_c, q_c = done["C-"]
    prof_a, kmin_a, q_a = done["A-"]
    prof_b, kmin_b, _ = done["A+"]
    prof_d, kmin_d, _ = done["C+"]
    lopo, lopo_prof = done["LOPO"]

    ka, kc = ub95(prof_a), ub95(prof_c)
    ka_camp = ub95(prof_a, col=2)
    dchi2_a = float(prof_a[0, 1] - prof_a[:, 1].min())
    dir_delta = float(np.abs(prof_a[:, 1] - prof_b[:, 1]).max())

    ka_d4192 = ub95(lopo_prof["4192"])

    print(f"\n  primary: min kappa = {kmin_a}, dchi2(kappa=0) = {dchi2_a:.2f}")
    print(f"  **95% UB kappa < {ka:.2f} MHz/W -> S0(225 mW) < {ka*0.225:.3f} MHz**")
    print(f"  campaign-only UB: kappa < {ka_camp:.2f} -> S0(225) < {ka_camp*0.225:.3f}")
    print(f"  wing-marginalized: min {kmin_c}, UB kappa < {kc:.2f}"
          f" -> S0(225) < {kc*0.225:.3f}")
    print(f"  direction indifference: max |dchi2| between dirs = {dir_delta:.2f}")
    print(f"  ({(time.time()-t0)/60:.0f} min)")

    _out = (C.RESULTS_DIR / "stark_joint.csv" if not CAMPONLY else
            Path(__file__).resolve().parents[1] / "local" / "run_logs"
            / "stark_camponly.csv")
    if CAMPONLY:
        _out.parent.mkdir(parents=True, exist_ok=True)
    assert not (CAMPONLY and _out.name == "stark_joint.csv"), \
        "--camponly must never write the pooled record"
    with open(_out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["quantity", "key", "value", "err", "unit"])
        w.writerow(["kappa_min", "primary", f"{kmin_a:.2f}", "",
                    "MHz per W, profile minimum, priors, dir -1, NOT a "
                    "detection (see dchi2_kappa0)"])
        w.writerow(["dchi2_kappa0", "primary", f"{dchi2_a:.2f}", "",
                    "chi2(kappa=0) - chi2(min), the strength of the kappa>0 "
                    "preference"])
        w.writerow(["kappa_ub95", "primary", f"{ka:.3f}", "",
                    "MHz per W, 95% one-sided profile-likelihood bound -- "
                    "THE quoted construction (negative kappa is flat by "
                    "construction: the ramp model broadens one side only)"])
        w.writerow(["S0_225mW_ub95", "primary", f"{ka*0.225:.3f}", "",
                    "MHz, transition axis, joint three-session bound at the "                    "campaign's maximum power"])
        w.writerow(["S0_270mW_ub95", "primary", f"{ka*0.270:.3f}", "",
                    "MHz, at the evening session's maximum power"])
        w.writerow(["kappa_pred", "prediction", f"{KAPPA_PRED:.3f}", "",
                    f"MHz per W, the PREDICTED coefficient at the current "
                    f"priors (w0 = {C.W0_CENTRAL_M*1e6:.0f} um, rho = "
                    f"{C.RHO_RETRO}), computed from constants -- what the "
                    f"bound is compared against"])
        w.writerow(["S0_225mW_pred", "prediction",
                    f"{KAPPA_PRED * 0.225:.3f}", "",
                    "MHz, transition axis, the prediction at 225 mW"])
        w.writerow(["kappa_ub95_drop4192", "robustness", f"{ka_d4192:.3f}", "",
                    "MHz per W, 95% bound with peak 4192 dropped, which "
                    "removes the ENTIRE campaign-morning session -- the most "
                    "conservative subset"])
        w.writerow(["S0_225mW_ub95_drop4192", "robustness",
                    f"{ka_d4192 * 0.225:.3f}", "",
                    "MHz, the drop-4192 bound at 225 mW"])
        w.writerow(["kappa_ub95_camponly", "robustness", f"{ka_camp:.3f}", "",
                    "MHz per W, campaign rows of the same profile -- the "
                    "bound does not lean on the evening session's soft rate anchor"])
        w.writerow(["kappa_min_wing", "robustness", f"{kmin_c:.2f}", "",
                    "MHz per W, minimum with the red-wing nuisance free"])
        w.writerow(["kappa_ub95_wing", "robustness", f"{kc:.3f}", "",
                    "MHz per W, bound with the wing marginalized -- quote "
                    "alongside the primary, the gap IS the wing systematic"])
        w.writerow(["direction_dchi2_max", "robustness", f"{dir_delta:.2f}", "",
                    "max |chi2 difference| between evening-session axis directions "
                    "across the profile, small = indifferent"])
        for pk in PEAKS:
            w.writerow(["lopo_dchi2_pred", pk,
                        f"{lopo[pk][round(KAPPA_PRED, 3)]:+.2f}", "",
                        (
                        "chi2(kappa_pred) - min with this peak dropped. compare against 2.706 and not against zero, since positivity was never the test, and reading these as all-positive-and-similar is the error withdrawn 2026-08-27. Each arm is a fit with one peak REMOVED measured against its OWN minimum, so the four are separate likelihoods. kappa_pred is whatever the constants gave at run time (this file's kappa_pred row). At another coefficient each arm is bracketed between its value here and that value plus its own secant slope to the 2.62 checkpoint, which RESULTS.md C3f computes from these rows, and a count of arms is read only from brackets clear of 2.706")])
            w.writerow(["lopo_dchi2_262", pk, f"{lopo[pk][2.62]:+.2f}", "",
                        "chi2(kappa=2.62)-min with this peak dropped. This "
                        "is a legacy checkpoint well above kappa_pred and it "
                        "cannot speak to the exclusion at the prediction"])
        for k, pk in enumerate(PEAKS):
            w.writerow(["gamma_coll_post", pk, f"{q_a[2 + k]:.3f}", "",
                        f"MHz, posterior under the beta_self prior "
                        f"{priors[pk][0]:.3f}+/-{priors[pk][1]:.3f}"])
            w.writerow(["reh_rate", pk, f"{np.exp(q_a[14 + k]):.5f}", "",
                        "MHz per ms, transition, fitted evening-session scan rate"])
        w.writerow(["Vsat_camp", "nuisance", f"{np.exp(q_a[0]):.1f}", "",
                    "V, detector saturation, campaign -- large = linear"])
        w.writerow(["Vsat_reh", "nuisance", f"{np.exp(q_a[1]):.1f}", "",
                    "V, detector saturation, evening session"])
        w.writerow(["n_traces", "camp/reh/pil", f"{len(camp)}/{len(reh)}/{len(pil)}", "",
                    f"canonical p_sweep / usable evening session ({n_corrupt} files "
                    f"corrupt or lineless) / campaign-morning sweep"])
        _box = ("box = measured M26 value +/- 5 sigma"
                if measured_pilot_scale() else "bounded [0.9, 1.1]")
        w.writerow(["pilot_rate_scale", "nuisance", f"{np.exp(q_a[18]):.4f}", "",
                    "campaign-morning axis = campaign 4192 bracket rate x this factor, "
                    + _box + ", the raw 210 vs 225 mW width ratio "
                    "0.971 justified the tight band"])
        for kap, c2, cc in prof_a:
            w.writerow(["profile_point", f"{kap:.2f}", f"{c2:.2f}", f"{cc:.2f}",
                        "chi2 total (value) and campaign-only (err column), "
                        "primary settings"])
    print(f"\n  Wrote {_out}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
