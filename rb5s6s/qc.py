"""Per-trace objective quality metrics and the curation audit."""

from __future__ import annotations

from typing import Dict, List

import numpy as np
from scipy.signal import medfilt

from . import config as C


# ---------------------------------------------------------------------------
# building blocks
# ---------------------------------------------------------------------------

def boxcar(v: np.ndarray, w: int) -> np.ndarray:
    """Centered boxcar smoothing; ~w/2 samples at each edge are edge-biased, which is acceptable
    for QC because the peak never sits at the very edge (and if it does, the edge-margin
    metric flags the trace anyway).
    """
    if w <= 1:
        return v.astype(float)
    return np.convolve(v, np.ones(w) / w, mode="same")


def robust_sigma_from_diff(x: np.ndarray) -> float:
    """Noise sigma from first differences, insensitive to slow background: std(diff)/sqrt(2),
    using MAD*1.4826 instead of std to resist outliers.
    """
    d = np.diff(x)
    return 1.4826 * np.median(np.abs(d - np.median(d))) / np.sqrt(2.0)


def median_standard_error(x: np.ndarray, robust: bool = False) -> float:
    """Standard error of a median: 1.2533 (= sqrt(pi/2)) times sd over sqrt(n) under
    near-Gaussian scatter.
    """
    x = np.asarray(x, dtype=float)
    n = x.size
    if n < 2:
        return float("nan")
    sd = 1.4826 * float(np.median(np.abs(x - np.median(x)))) if robust else float(np.std(x, ddof=1))
    return 1.2533 * sd / np.sqrt(n)


def contiguous_fwhm_ms(t_ms: np.ndarray, v: np.ndarray, smooth_w: int = 21) -> float:
    """Model-independent FWHM (ms) from the smoothed, baseline-subtracted line, measured on the
    contiguous above-half region containing the peak.
    """
    sm = boxcar(v, smooth_w)
    sm = sm - np.median(np.sort(sm)[: max(1, int(C.QC_BASELINE_LOW_FRACTION * len(sm)))])
    ipk = int(np.argmax(sm))
    half = 0.5 * sm[ipk]
    lo = ipk
    while lo > 0 and sm[lo - 1] >= half:
        lo -= 1
    hi = ipk
    while hi < len(sm) - 1 and sm[hi + 1] >= half:
        hi += 1
    return float(t_ms[hi] - t_ms[lo])


def wing_mask(v: np.ndarray) -> np.ndarray:
    """Boolean mask of 'wing' samples (far from any signal): smoothed value below
    QC_WING_FRACTION of the smoothed peak-above-baseline.
    """
    sm = boxcar(v, C.QC_SMOOTH_W)
    base = np.median(np.sort(sm)[: max(1, int(C.QC_BASELINE_LOW_FRACTION * len(sm)))])
    height = sm.max() - base
    return (sm - base) < C.QC_WING_FRACTION * height


def signal_free_segments(sm_minus_base: np.ndarray, sigma_w: float,
                         min_len: int = 120):
    """Contiguous index runs where the smoothed signal is < QC_STEP_WING_NSIGMA wing sigmas above
    baseline, so that the run contains no signal.
    """
    strict = sm_minus_base < C.QC_STEP_WING_NSIGMA * sigma_w
    idx = np.where(strict)[0]
    if len(idx) == 0:
        return []
    breaks = np.where(np.diff(idx) > 5)[0]
    return [seg for seg in np.split(idx, breaks + 1) if len(seg) >= min_len]


# ---------------------------------------------------------------------------
# per-trace metrics
# ---------------------------------------------------------------------------

def trace_metrics(t_ms: np.ndarray, v: np.ndarray,
                  rf_on: bool = False) -> Dict[str, float]:
    """All QC metrics for one trace."""
    m: Dict[str, float] = {}
    n = len(v)
    sm = boxcar(v, C.QC_SMOOTH_W)

    # --- baseline & wings ---
    base = np.median(np.sort(sm)[: max(1, int(C.QC_BASELINE_LOW_FRACTION * n))])
    wings = wing_mask(v)
    m["baseline_v"] = float(base)
    if wings.sum() > 50:
        # slope in V/s on the wings (drifting PMT background / stray light)
        p = np.polyfit(t_ms[wings] * 1e-3, v[wings], 1)
        m["base_slope_vps"] = float(p[0])
        m["sigma_wing_v"] = float(robust_sigma_from_diff(v[wings]))
    else:  # pathological trace: signal everywhere
        m["base_slope_vps"] = np.nan
        m["sigma_wing_v"] = float(robust_sigma_from_diff(v))

    # --- peak (on smoothed trace) ---
    height = sm.max() - base
    ipk = int(np.argmax(sm))
    m["height_v"] = float(height)
    m["snr"] = float(height / m["sigma_wing_v"]) if m["sigma_wing_v"] > 0 else np.inf
    m["peak_pos_ms"] = float(t_ms[ipk])
    # the horizontal-position setting this peak position is measured against
    m["window_start_ms"] = float(t_ms[0])
    mask = sm - base >= 0.5 * height
    lo = ipk
    while lo > 0 and mask[lo - 1]:
        lo -= 1
    hi = ipk
    while hi < n - 1 and mask[hi + 1]:
        hi += 1
    m["fwhm_ms"] = float(t_ms[hi] - t_ms[lo])
    m["edge_margin_ms"] = float(min(t_ms[lo] - t_ms[0], t_ms[-1] - t_ms[hi]))
    # count of disjoint above-half regions: a second one on an RF-off trace
    # is typically the sweep retrace re-crossing the same line (real signal
    # to be masked at fit time, not trace damage)
    m["n_half_regions"] = float(np.sum(mask[1:] & ~mask[:-1]) + (1 if mask[0] else 0))

    sms = boxcar(v, C.QC_STRUCT_SMOOTH_W) - base
    hi = C.QC_MAJOR_PEAK_FRAC * sms.max()
    lo = C.QC_MAJOR_VALLEY_FRAC * sms.max()
    n_major, armed = 0, True
    for x in sms:
        if armed and x >= hi:
            n_major, armed = n_major + 1, False
        elif not armed and x < lo:
            armed = True
    m["n_major"] = float(n_major)

    # --- point glitches against a provisional signal-dependent noise ---
    resid = v - medfilt(v, kernel_size=5)
    sig_local = m["sigma_wing_v"] * (
        1.0 + C.QC_PROVISIONAL_NOISE_GAIN * np.clip((sm - base) / height if height > 0 else 0.0, 0, 1)
    )
    with np.errstate(divide="ignore", invalid="ignore"):
        m["z_spike"] = float(np.nanmax(np.abs(resid) / sig_local))

    k = C.QC_STEP_CHUNK_SAMPLES
    se = 1.2533 * m["sigma_wing_v"] * np.sqrt(2.0 / k)
    z_step = np.nan
    for seg in signal_free_segments(sm - base, m["sigma_wing_v"], min_len=3 * k):
        r = v[seg] - np.polyval(np.polyfit(np.arange(len(seg)), v[seg], 1),
                                np.arange(len(seg)))
        nchunk = len(seg) // k
        meds = np.array([np.median(r[i * k:(i + 1) * k]) for i in range(nchunk)])
        z = np.max(np.abs(np.diff(meds))) / se if nchunk >= 2 else np.nan
        if np.isnan(z_step) or (np.isfinite(z) and z > z_step):
            z_step = float(z)
    m["z_step"] = z_step

    segs = signal_free_segments(sm - base, m["sigma_wing_v"])
    if segs:
        pooled = []
        for seg in segs:
            r = v[seg].astype(float)
            r = r - np.polyval(np.polyfit(np.arange(len(r)), r, 1), np.arange(len(r)))
            pooled.append(r)
        pooled = np.concatenate(pooled)
        direct = 1.4826 * np.median(np.abs(pooled - np.median(pooled)))
        diffsd = 1.4826 * np.median(np.abs(np.diff(pooled))) / np.sqrt(2.0)
        m["lf_ratio"] = float(direct / max(diffsd, 1e-12))
    else:
        m["lf_ratio"] = np.nan
    span_s = (t_ms[-1] - t_ms[0]) * 1e-3
    m["slope_frac"] = float(abs(m["base_slope_vps"]) * span_s / height) \
        if height > 0 and np.isfinite(m["base_slope_vps"]) else np.nan

    # --- ADC clipping: flat run at the global maximum ---
    at_max = np.isclose(v, v.max(), atol=1e-12) | (v >= v.max())
    runs, run = [], 0
    for flag in at_max:
        run = run + 1 if flag else 0
        runs.append(run)
    m["clip_run"] = float(max(runs))

    # --- comb periodicity (RF-state check + ruler sanity) ---
    x = boxcar(v, 5) - base
    x = x - x.mean()
    acf = np.correlate(x, x, mode="full")[n - 1 :]
    acf = acf / acf[0] if acf[0] > 0 else acf
    dt = t_ms[1] - t_ms[0]
    lo, hi = int(C.QC_COMB_LAG_MS[0] / dt), int(C.QC_COMB_LAG_MS[1] / dt)
    hi = min(hi, n - 1)
    seg = acf[lo:hi]
    m["comb_score"] = float(seg.max()) if len(seg) else np.nan
    m["comb_period_ms"] = float((lo + int(np.argmax(seg))) * dt) if len(seg) else np.nan

    # --- residual tail, against a model-free decaying envelope ---
    # Imported here because rb5s6s.trim uses this module's boxcar, and a top-level
    # import would be circular.
    from .trim import TRIM_REASONS, envelope_residual, tail_trim
    m["trimmed"] = 0.0
    m["trim_start_ms"] = np.nan
    m["trim_end_ms"] = np.nan
    if rf_on:
        m["trim_reason"] = TRIM_REASONS[4]
    else:
        guard = max(int(round(C.TRIM_CORE_GUARD_FWHM_MULT * m["fwhm_ms"] / dt)), 1)
        tr = tail_trim(t_ms, envelope_residual(t_ms, v), ipk - guard, ipk + guard)
        m["trimmed"] = float(tr["trimmed"])
        m["trim_start_ms"] = tr["trim_start_ms"]
        m["trim_end_ms"] = tr["trim_end_ms"]
        m["trim_reason"] = tr["trim_reason"]

    return m


# ---------------------------------------------------------------------------
# hard QC flags (thresholds fixed in advance and documented in config)
# ---------------------------------------------------------------------------

def hard_flags(m: Dict[str, float], rf_on: bool) -> List[str]:
    """Threshold-based failures for one trace."""
    flags = []
    if m["clip_run"] >= C.QC_CLIP_RUN_MAX:
        flags.append(f"clipped (run {int(m['clip_run'])} at max)")
    if not np.isnan(m["edge_margin_ms"]) and m["edge_margin_ms"] < C.QC_EDGE_MARGIN_MS:
        flags.append(f"peak cut by window (margin {m['edge_margin_ms']:.0f} ms)")
    if m["z_spike"] > C.QC_SPIKE_Z:
        flags.append(f"point glitch (z={m['z_spike']:.1f})")
    if (not rf_on) and not np.isnan(m["z_step"]) and m["z_step"] > C.QC_STEP_Z:
        flags.append(f"wing level step (z={m['z_step']:.1f})")
    if m["snr"] < C.QC_MIN_SNR:
        if rf_on:
            flags.append(f"calibration trace with a low signal-to-noise ratio ({m['snr']:.1f}), kept in the pooled calibration")
        else:
            # For the traces of the line the signal-to-noise ratio follows the vapor density, so an
            # exclusion on this flag would select on density. The flag is reported and excludes nothing.
            flags.append(f"SNR {m['snr']:.1f} < {C.QC_MIN_SNR} (reported only, since the "
                         "signal-to-noise ratio follows the vapor density)")
    if not np.isnan(m.get("lf_ratio", np.nan)) and m["lf_ratio"] > C.QC_LF_RATIO_MAX:
        flags.append(f"low-frequency wing power (lf_ratio {m['lf_ratio']:.2f})")
    if (not rf_on) and not np.isnan(m.get("slope_frac", np.nan)) \
            and m["slope_frac"] > C.QC_SLOPE_FRAC_MAX:
        # RF-off only: on weak rulers a few mV of ordinary PMT drift is
        # a large fraction of a small tooth, and the ruler fit's per-trace
        # fitted background absorbs it, so a flag there would only reflect noise.
        flags.append(f"strong baseline slope ({100*m['slope_frac']:.1f}% of height over window)")
    if (not rf_on) and m["n_major"] > 1.5:

        flags.append(
            f"second structure in RF-off trace (n={int(m['n_major'])}, "
            "likely the sweep-retrace crossing, masked in the fit)")
    if (not rf_on) and m["comb_score"] > C.QC_COMB_SCORE_RFOFF_MAX:
        flags.append(f"comb periodicity in RF-off trace (score {m['comb_score']:.2f})")
    if rf_on and m["comb_score"] < C.QC_COMB_SCORE_RFON_MIN:
        flags.append(f"no comb in RF-on ruler (score {m['comb_score']:.2f})")
    return flags


def ingest_flags(info: Dict[str, int]) -> List[str]:
    """Hard flags derived from the loader's dropout counts (see :func:`rb5s6s.ingest.load_trace`).

    Truncated exports and exports with many dropouts are excluded from the fits like any
    other hard-QC failure.
    """
    flags = []
    if info["n_valid"] < C.QC_MIN_VALID_POINTS:
        flags.append(f"short/truncated export ({info['n_valid']} valid samples)")
    if info["empty_interior"] > C.QC_MAX_INTERIOR_DROPOUTS:
        flags.append(f"dropout-riddled export ({info['empty_interior']} interior empty rows)")
    return flags


def outlier_files(results_dir=None) -> set:
    """Files marked as outliers within their condition group by the last quality run."""
    import csv as _csv
    d = C.RESULTS_DIR if results_dir is None else results_dir
    path = d / "qc_metrics.csv"
    if not path.exists():
        return set()
    rows = _csv.DictReader(open(path))
    return {r["file"] for r in rows if str(r.get("outlier", "")).strip() == "1"}


def outlier_threshold(n: int, m: int = 1, *, scaling: str = "group") -> float:
    """Deviation, in scaled median-absolute-deviation units, above which the most deviant of `n`
    group members counts as an outlier when `m` statistics are tested on each member.
    """
    n, m = int(n), int(m)
    if n < C.OUTLIER_MIN_GROUP:
        return float("inf")
    table = C.OUTLIER_THRESHOLDS[scaling]
    if (n, m) not in table:
        raise ValueError(
            f"no calibrated outlier threshold for n={n}, m={m} on the "
            f"{scaling} scaling. The calibrated range is n of 4 to 8 and m of "
            f"1 to 2. The table is not extrapolated: extend the null calibration first.")
    return float(table[(n, m)])


def group_outlier(values, *, floor_frac: float = 0.0, m: int = 1):
    """Index of the one member of a group that fails the outlier rule of the group.

    Returns (index or None, deviation, threshold).
    """
    x = np.asarray(values, dtype=float)
    n = x.size
    thr = outlier_threshold(n, m)
    if n < C.OUTLIER_MIN_GROUP or not np.all(np.isfinite(x)):
        return None, 0.0, thr
    med = float(np.median(x))
    mad = float(1.4826 * np.median(np.abs(x - med)))
    scale = max(mad, floor_frac * abs(med), 1e-12)
    dev = np.abs(x - med) / scale
    i = int(np.argmax(dev))
    return (i if dev[i] > thr else None), float(dev[i]), thr


def sibling_zscores(value: float, sib_values: np.ndarray) -> float:
    """Robust z of a value against the other traces of its condition (median/MAD)."""
    med = np.median(sib_values)
    mad = 1.4826 * np.median(np.abs(sib_values - med))
    scale = max(mad, C.QC_SIBLING_MAD_FLOOR_FRAC * abs(med), 1e-12)
    return float((value - med) / scale)
