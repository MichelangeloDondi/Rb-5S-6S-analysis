"""Loaders of the two sessions of July 2025 recorded before the campaign of 17 and 18 July.

`load_session_20250704` reads the LeCroy session of the evening of 4 July 2025 and
`load_session_20250717` reads the Agilent session of the morning of 17 July 2025. Their raw
traces are not public. The folders are given by the environment variables
`RB5S6S_SESSION_20250704_DIR` and `RB5S6S_SESSION_20250717_DIR`.
"""
from __future__ import annotations

import datetime
import glob
import os
import re
from pathlib import Path

import numpy as np

from rb5s6s.linefit import adaptive_halfwidth
from rb5s6s.noise import condition_noise_model, sigma_of_v, signal_level

PEAKS = ("4121", "4154", "4192", "4207")
SESSION_20250704 = Path(os.environ.get(
    "RB5S6S_SESSION_20250704_DIR", "~/rb-2025-sessions")).expanduser()
SESSION_20250717 = Path(os.environ.get(
    "RB5S6S_SESSION_20250717_DIR", "~/rb-2025-sessions/2025-07-17")).expanduser() / "4192nm91c650ma"


def load_session_20250704():
    """Load the session of the evening of 4 July 2025, recorded with the LeCroy oscilloscope.

    The trigger time is read from the file header, the line is found by a 50 ms boxcar segmentation,
    the window is +/-1.6 FWHM and the sampling is reduced to 0.5 ms.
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
        out.append(dict(sess="jul04", peak=m.group(1), P=int(m.group(2)) / 1e3,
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
    """Load the session of the morning of 17 July 2025, recorded with the Agilent oscilloscope.

    Its frequency axis is the sweep rate of the campaign for the 4192 component times a scale factor of the joint fit.
    The width at 210 mW in sweep time agrees with that of the campaign at 225 mW within 2.9%, so the factor is close to one.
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
        out.append(dict(sess="jul17", peak="4192", P=int(m.group(1)) / 1e3,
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
