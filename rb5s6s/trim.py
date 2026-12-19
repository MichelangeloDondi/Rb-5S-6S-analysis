"""Residual-tail trimming: removal of sustained residual excursions outside a guarded core."""

from __future__ import annotations

from typing import Dict, Optional

import numpy as np

from . import config as C
from .qc import boxcar


TRIM_REASONS = (
    "sustained positive residual, upper tail",
    "sustained positive residual, lower tail",
    "sustained positive residual, both tails",
    "refused, trim would reach into the guarded half",
    "not applicable, multi-peak trace",
)
"""Allowed values of `trim_reason`."""


def _robust_sigma(x: np.ndarray) -> float:
    """Scaled median absolute deviation of the raw residual."""
    x = np.asarray(x, dtype=float)
    if x.size == 0:
        return 0.0
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def cusum_onset(resid: np.ndarray, *, sigma: Optional[float] = None,
                smooth_w: int = C.TRIM_SMOOTH_W,
                drift: float = C.TRIM_CUSUM_DRIFT,
                h: float = C.TRIM_CUSUM_H,
                min_run: int = C.TRIM_MIN_RUN) -> Optional[int]:
    """Index at which a sustained positive excursion begins, or None."""
    z = np.asarray(resid, dtype=float)
    if z.size == 0:
        return None
    s0 = _robust_sigma(z) if sigma is None else float(sigma)
    if not np.isfinite(s0) or s0 <= 0:
        return None
    z = boxcar(z / s0, smooth_w)

    start, n = 0, z.size
    while start < n:
        seg = z[start:]
        # c[i] is the accumulated excess after consuming seg[:i], so c[0] = 0
        # and an onset at c-index i means the excursion starts at seg[i].
        c = np.concatenate([[0.0], np.cumsum(seg - drift)])
        m = np.minimum.accumulate(c)
        s = c - m
        idx = np.arange(c.size)
        reset = np.maximum.accumulate(np.where(c <= m, idx, 0))
        cross = np.flatnonzero(s >= h)
        if cross.size == 0:
            return None
        ic = int(cross[0])
        i0 = int(reset[ic])
        # the excursion ends where the statistic returns to its reset level
        back = np.flatnonzero(s[ic:] <= 0.0)
        iend = ic + int(back[0]) if back.size else c.size - 1
        imax = i0 + int(np.argmax(s[i0:iend + 1]))
        if imax - i0 >= min_run:
            return start + i0
        start += ic + 1
    return None


def tail_trim(t_ms: np.ndarray, resid: np.ndarray, core_lo: int, core_hi: int,
              **kw) -> Dict:
    """Trim sustained residual tails outside a guarded core, each side separately."""
    t_ms = np.asarray(t_ms, dtype=float)
    resid = np.asarray(resid, dtype=float)
    n = resid.size
    mask = np.ones(n, dtype=bool)
    out = {"trimmed": False, "mask": mask, "n_trimmed": 0,
           "trim_start_ms": float("nan"), "trim_end_ms": float("nan"),
           "trim_reason": ""}
    core_lo = int(np.clip(core_lo, 0, n - 1))
    core_hi = int(np.clip(core_hi, 0, n - 1))
    if core_hi < core_lo:
        core_lo, core_hi = core_hi, core_lo

    kw.setdefault("sigma", _robust_sigma(resid))

    refused, cut_hi, cut_lo = False, None, None

    # upper side: scan outward from the core edge toward the last sample
    room = n - 1 - core_hi
    if room > 0:
        j = cusum_onset(resid[core_hi:], **kw)
        if j is not None:
            i = core_hi + j
            if i - core_hi >= 0.5 * room:
                cut_hi = i
            else:
                refused = True

    # lower side: the same scan, run backward from the core edge toward the first sample
    room = core_lo
    if room > 0:
        j = cusum_onset(resid[:core_lo + 1][::-1], **kw)
        if j is not None:
            i = core_lo - j
            if core_lo - i >= 0.5 * room:
                cut_lo = i
            else:
                refused = True

    if cut_hi is None and cut_lo is None:
        out["trim_reason"] = TRIM_REASONS[3] if refused else ""
        return out

    if cut_hi is not None:
        mask[cut_hi:] = False
    if cut_lo is not None:
        mask[:cut_lo + 1] = False
    kept = np.flatnonzero(mask)
    out.update(trimmed=True, mask=mask, n_trimmed=int(n - kept.size),
               trim_start_ms=float(t_ms[kept[0]]),
               trim_end_ms=float(t_ms[kept[-1]]))
    if cut_hi is not None and cut_lo is not None:
        out["trim_reason"] = TRIM_REASONS[2]
    elif cut_hi is not None:
        out["trim_reason"] = TRIM_REASONS[0]
    else:
        out["trim_reason"] = TRIM_REASONS[1]
    return out


def _isotonic_decreasing(y: np.ndarray) -> np.ndarray:
    """Least-squares fit of a non-increasing sequence (pool adjacent violators)."""
    y = np.asarray(y, dtype=float)
    if y.size == 0:
        return y
    vals = np.empty(y.size)
    wts = np.empty(y.size)
    lens = np.empty(y.size, dtype=int)
    k = 0
    for x in y:
        vals[k], wts[k], lens[k] = x, 1.0, 1
        k += 1
        while k > 1 and vals[k - 2] < vals[k - 1]:
            w = wts[k - 2] + wts[k - 1]
            vals[k - 2] = (vals[k - 2] * wts[k - 2] + vals[k - 1] * wts[k - 1]) / w
            wts[k - 2], lens[k - 2] = w, lens[k - 2] + lens[k - 1]
            k -= 1
    return np.repeat(vals[:k], lens[:k])


def _wing_trend(t_ms: np.ndarray, v: np.ndarray, sm: np.ndarray) -> np.ndarray:
    """Linear background fitted on the wings, evaluated everywhere."""
    from .qc import wing_mask
    w = wing_mask(v)
    if w.sum() < 50:
        return np.zeros_like(sm)
    p = np.polyfit(t_ms[w], v[w], 1)
    return np.polyval(p, t_ms)


def envelope_residual(t_ms: np.ndarray, v: np.ndarray,
                      smooth_w: int = C.TRIM_SMOOTH_W) -> np.ndarray:
    """Residual against a model-free decaying envelope, used by the quality checks."""
    v = np.asarray(v, dtype=float)
    sm = boxcar(v, smooth_w)
    trend = _wing_trend(t_ms, v, sm)
    flat = sm - trend
    ipk = int(np.argmax(flat))
    env = np.empty_like(flat)
    env[ipk:] = _isotonic_decreasing(flat[ipk:])
    env[:ipk + 1] = _isotonic_decreasing(flat[:ipk + 1][::-1])[::-1]
    return v - trend - env
