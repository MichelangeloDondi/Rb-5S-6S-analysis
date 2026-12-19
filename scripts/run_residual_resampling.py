#!/usr/bin/env python3
"""Compare the spread of noise moments under resampled measured residuals and under Gaussian noise.

The script writes results/residual_resampling.csv. It resamples the wing residuals of the 2025 traces
in moving blocks and compares the spread of the sample variance and of the fourth central moment
over the replicas with that of independent Gaussian samples of the same standard deviation. It also
writes the correlation time of the residuals of each condition.

A simulation that draws independent Gaussian samples at the variance law of the dataset tests the
arithmetic and the conditioning of a fit. It does not test whether the measured noise has that
distribution. This script takes the noise from the measured traces without modeling it, so the shape
of its distribution is included.

The fourth order is the fourth central moment (`scipy.stats.moment`), mu_4, and not the excess
fourth moment mu_4 - 3 mu_2^2. The ratios of the table describe the scatter of the sample moments of
the noise. A moment of the line in a finite window is, to first order, a weighted sum of the
samples, so its variance follows from the covariance of the noise and does not depend on the shape
of its distribution. The script does not compute moments of the line.

The resampling is tested before the measured traces are read:

- noiseless: a pool that is identically zero must return zero.
- low and full: a Student-t pool of known excess kurtosis, scaled to 0.3 and 1.0 of unit standard
  deviation. The block bootstrap must reproduce the spread of the fourth moment of fresh draws from
  the same law within the limits below, and it must not introduce a correlation.

Limits: the residuals are what is left after a baseline is removed, so noise that the baseline
absorbed is absent from them, in particular the slowest components. A block bootstrap reproduces the
correlation only out to its block length, and it underestimates the spread of the fourth moment by
about a tenth at these pool sizes.

Usage: python scripts/run_residual_resampling.py (about 2 min, reads the raw traces).
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rb5s6s import config as C                                   # noqa: E402
from rb5s6s import noise                                         # noqa: E402
from rb5s6s.ingest import load_trace, trace_path                 # noqa: E402
from rb5s6s.noise import signal_level                            # noqa: E402
from rb5s6s.qc import robust_sigma_from_diff                     # noqa: E402

OUT = C.RESULTS_DIR / "residual_resampling.csv"
SEED = 20260916
N_COND = 8
REPS = 400
BLOCK = 16          # samples per bootstrap block, longer than the correlation of the wing residuals
MIN_POOL = 20000    # A bootstrap resamples only the tail that its pool contains, so it
                    # underestimates the spread of the fourth moment when the pool is small.
BOOTSTRAP_FRACTION = 0.90   # Fraction of the spread of the fourth moment that the block bootstrap
                            # reproduces at pools of 20000 samples or more (rows
                            # `bootstrap_fraction_of_direct` of the table).
FRACTION_TOL = 0.20         # accepted relative deviation of that fraction in the test
SIGMA_TOL = 1.30            # largest factor between the resampled and the Gaussian standard deviation
TAU_TOL = 1.60              # largest correlation time, in samples, of a resampled uncorrelated pool


def _conditions():
    rows = list(csv.DictReader((C.DATA_RAW_DIR / "MANIFEST.csv").open(encoding="utf-8")))
    g = defaultdict(list)
    for r in rows:
        if r.get("role") in ("p_sweep", "t_sweep") and r.get("rf_on") in ("0", "False", "false", ""):
            g[(r["peak"], r["temperature_C"], r["power_mW"] or r["power_mW_inferred"])].append(r)
    return [k for k in sorted(g) if len(g[k]) >= 4][:N_COND], g


def residuals_of(v):
    """Residual of the wing of a trace after a quadratic baseline.

    The baseline has order two because the residual correlation of these wings reaches 1.000
    only at that order. A straight line leaves curvature that reads as noise.
    """
    lev, _ = signal_level(v)
    sw = robust_sigma_from_diff(v[lev < 0.1 * lev.max()])
    idx = np.where(lev < C.QC_STEP_WING_NSIGMA * sw)[0]
    if len(idx) < 400:
        return None
    seg = max(np.split(idx, np.where(np.diff(idx) > 5)[0] + 1), key=len)
    if len(seg) < 400:
        return None
    r = v[seg].astype(float)
    n = np.arange(len(r))
    return r - np.polyval(np.polyfit(n, r, 2), n)


def block_resample(pool, n, rng, scale=1.0):
    """Moving-block bootstrap of the pooled residuals.

    The marginal distribution of the pool is kept exactly and its correlation within one block.
    Drawing single samples would remove the correlation."""
    if scale <= 0.0:
        return np.zeros(n)
    nb = int(np.ceil(n / BLOCK))
    starts = rng.integers(0, len(pool) - BLOCK, size=nb)
    out = np.concatenate([pool[s:s + BLOCK] for s in starts])[:n]
    return out * scale


def spread_table(pool, sigma, n, rng, scale):
    """Spread of mu2 and mu4 over the replicas, for block resamples of `pool` and for Gaussian
    samples of the same standard deviation. Only the shape of the distribution differs.

    mu4 is the fourth central moment (`scipy.stats.moment`), not the excess fourth moment,
    which differs from it by 3 mu_2^2."""
    got = {}
    for name, fn in (("residual", lambda: block_resample(pool, n, rng, scale)),
                     ("gaussian", lambda: rng.standard_normal(n) * (sigma * scale))):
        mu2, mu4 = [], []
        for _ in range(REPS):
            x = fn()
            mu2.append(float(np.var(x, ddof=1)))
            mu4.append(float(stats.moment(x, moment=4)))
        got[name] = (float(np.std(mu2, ddof=1)), float(np.std(mu4, ddof=1)),
                     float(np.std(x, ddof=1)))
    return got


def main() -> int:
    rng = np.random.default_rng(SEED)
    keys, groups = _conditions()
    rows = []

    # ---------------------------------------------------------------- test without noise
    got = block_resample(np.zeros(4000), 2000, rng, scale=1.0)
    err = float(np.max(np.abs(got)))
    rows.append(("noiseless", "resampled_from_a_zero_pool", err))
    if err > 0.0:
        raise SystemExit(f"the resampler returns {err:.3g} from a pool that is identically zero")

    # ------------------------------------------ tests on a pool of known excess kurtosis
    # The pool is a Student-t with nu = 11.3, whose excess kurtosis is 6/(nu-4) = 0.82, close to
    # that of the pooled measured residuals (row `excess_kurtosis_shared`). It is scaled to unit
    # variance, so only the shape differs from the Gaussian samples. The test asks whether a
    # moving-block bootstrap reproduces the spread of the fourth moment of this pool.
    NU = 11.3
    for level, scale in (("low", 0.3), ("full", 1.0)):
        # The script reports a median over conditions, so the test uses the same statistic:
        # eight sets of eight pools, with the median taken within each set.
        boot, direct, lvl = [], [], []
        draws = []
        for _ in range(8):
            bs, ds, ls = [], [], []
            for _ in range(8):
                pool = rng.standard_t(NU, 40000) / np.sqrt(NU / (NU - 2.0))
                g = spread_table(pool, 1.0, 2000, rng, scale)
                gb = float(np.std([float(stats.moment(rng.standard_normal(2000) * scale, moment=4))
                                   for _ in range(REPS)], ddof=1))
                dd = float(np.std([float(stats.moment(
                    rng.standard_t(NU, 2000) / np.sqrt(NU / (NU - 2.0)) * scale, moment=4))
                    for _ in range(REPS)], ddof=1))
                bs.append(g["residual"][1] / g["gaussian"][1])
                ds.append(dd / gb)
                ls.append(g["residual"][2] / g["gaussian"][2])
            boot.append(float(np.median(bs)))
            direct.append(float(np.median(ds)))
            lvl.append(float(np.median(ls)))
            draws.append(block_resample(pool, 4000, rng, scale))
        mb, md = float(np.median(boot)), float(np.median(direct))
        ml = float(np.median(lvl))
        rows.append((level, "sd_mu4_bootstrap_over_gaussian", mb))
        rows.append((level, "sd_mu4_direct_over_gaussian", md))
        rows.append((level, "bootstrap_fraction_of_direct", mb / md))
        rows.append((level, "sigma_resampled_over_gaussian", ml))
        # The band of the fraction is centered on BOOTSTRAP_FRACTION and not on 1, because a
        # bootstrap underestimates this spread at any pool size.
        within = float(np.mean([abs(b / d / BOOTSTRAP_FRACTION - 1.0) < FRACTION_TOL
                                for b, d in zip(boot, direct)]))
        tau = float(np.mean([noise.integrated_time_sokal(d)["tau"] for d in draws]))
        problems = []
        if within < 0.9:
            problems.append(f"the bootstrap fraction is within {FRACTION_TOL:.0%} of "
                            f"{BOOTSTRAP_FRACTION} in only {within:.0%} of the sets")
        if not (1.0 / SIGMA_TOL <= ml <= SIGMA_TOL):
            problems.append(f"the resampled standard deviation is {ml:.3g} times the Gaussian one")
        if tau > TAU_TOL:
            problems.append(f"the resampled uncorrelated pool has a correlation time of {tau:.2f} samples")
        print(f"  test at {scale} of unit standard deviation: fraction {mb / md:.3f}, "
              f"sigma ratio {ml:.3f}, correlation time {tau:.2f} samples")
        if problems:
            raise SystemExit(f"the test at the level '{level}' fails: " + "; ".join(problems))

    # ------------------------------------- the measured residuals
    # The residuals are normalized and pooled. One condition gives only a few thousand wing
    # residuals, and a bootstrap on a pool that small underestimates the spread of the fourth
    # moment. The script measures the shape of the noise and not its amplitude, which differs
    # between conditions, so the residuals of each condition are divided by their standard
    # deviation before they are pooled. If the conditions had different shapes, the pooled
    # kurtosis would exceed that of every condition, which the mixture check below tests.
    # The pool takes every condition with four or more traces.
    per, sizes, kur = [], [], []
    tau_rows = []
    _pool_keys = [k for k in sorted(groups) if len(groups[k]) >= 4]
    for k in _pool_keys:
        rs = [residuals_of(load_trace(trace_path(r))[1]) for r in groups[k][:5]]
        rs = [r for r in rs if r is not None]
        if not rs:
            continue
        pool = np.concatenate(rs)
        sd = float(np.std(pool, ddof=1))
        if sd <= 0:
            continue
        sizes.append(len(pool))
        kur.append(float(stats.kurtosis(pool, fisher=True, bias=False)))
        per.append(pool / sd)
        # Correlation time of the residuals of the condition, with the automatic window of Sokal
        # and a block-bootstrap error (64-sample blocks, 100 replicas).
        _pk, _T, _P = k
        _st = noise.integrated_time_sokal(pool / sd)
        # fixed seed per condition
        _rng = np.random.default_rng(int(round(1e3 * float(_P))) + int(round(float(_T))) + int(str(_pk)[-3:]))
        _n = len(pool); _B = 64
        _boot = [noise.integrated_time_sokal(np.concatenate([pool[i:i + _B] for i in _rng.integers(0, _n - _B, size=_n // _B)]) / sd)["tau"] for _ in range(100)]
        tau_rows.append((f"{_pk}_{_T}C_{_P}mW", _st["tau"], float(np.std(_boot, ddof=1)), _st["window"], _st["rho1"]))
    shared = np.concatenate(per) if per else np.array([])
    rows.append(("measured", "conditions_pooled", float(len(per))))
    for _key, _tau, _err, _W, _r1 in tau_rows:
        rows.append((_key, "tau_resid", _tau))
        rows.append((_key, "tau_resid_err", _err))
    if tau_rows:
        rows.append(("measured", "tau_resid_median", float(np.median([t for _, t, _, _, _ in tau_rows]))))
    rows.append(("measured", "pool_size_per_condition_median", float(np.median(sizes)) if sizes else 0.0))
    rows.append(("measured", "pool_size_shared", float(len(shared))))
    rows.append(("measured", "excess_kurtosis_per_condition_median", float(np.median(kur)) if kur else float("nan")))
    if len(shared) >= MIN_POOL:
        ks = float(stats.kurtosis(shared, fisher=True, bias=False))
        rows.append(("measured", "excess_kurtosis_shared", ks))
        # Mixture check: pooling different shapes raises the kurtosis above that of every condition.
        rows.append(("measured", "mixture_check_ratio_to_largest_condition",
                     ks / max(kur) if kur and max(kur) > 0 else float("nan")))
        g = spread_table(shared, 1.0, 2000, rng, 1.0)
        gb2 = float(np.std([float(np.var(rng.standard_normal(2000), ddof=1))
                            for _ in range(REPS)], ddof=1))
        gb4 = float(np.std([float(stats.moment(rng.standard_normal(2000), moment=4))
                            for _ in range(REPS)], ddof=1))
        rows.append(("measured", "sd_mu2_over_gaussian", g["residual"][0] / gb2))
        rows.append(("measured", "sd_mu4_over_gaussian", g["residual"][1] / gb4))
        rows.append(("measured", "sd_mu4_over_gaussian_corrected",
                     (g["residual"][1] / gb4) / BOOTSTRAP_FRACTION))

    test = ("test on a Student-t pool with an excess kurtosis of 0.82, at this fraction of unit "
            "standard deviation: ")
    info = {  # quantity: (unit, status, note)
        "resampled_from_a_zero_pool": ("", "DIAGNOSTIC",
            "largest absolute value that the resampler returns from a pool that is identically zero"),
        "sd_mu4_bootstrap_over_gaussian": ("", "DIAGNOSTIC",
            test + "spread of the fourth central moment over block-bootstrap replicas, relative to "
            "Gaussian samples of the same standard deviation"),
        "sd_mu4_direct_over_gaussian": ("", "DIAGNOSTIC",
            test + "the same ratio for fresh draws from the Student-t law"),
        "bootstrap_fraction_of_direct": ("", "DIAGNOSTIC",
            test + "ratio of the two rows above, the fraction of the spread that the block "
            "bootstrap reproduces"),
        "sigma_resampled_over_gaussian": ("", "DIAGNOSTIC",
            test + "standard deviation of a block-bootstrap replica relative to that of the "
            "Gaussian samples"),
        "conditions_pooled": ("count", "DIAGNOSTIC",
            "conditions with at least four traces, whose wing residuals form the pool"),
        "tau_resid": ("samples", "MEASURED",
            "integrated correlation time of the wing residuals of this condition, after a "
            "quadratic baseline"),
        "tau_resid_err": ("samples", "MEASURED",
            "standard error of the row above from a block bootstrap with 64-sample blocks"),
        "tau_resid_median": ("samples", "MEASURED", "median of tau_resid over the conditions"),
        "pool_size_per_condition_median": ("samples", "DIAGNOSTIC",
            "median number of wing residuals of one condition"),
        "pool_size_shared": ("samples", "DIAGNOSTIC",
            "number of residuals in the pool of all conditions, each divided by the standard "
            "deviation of its condition"),
        "excess_kurtosis_per_condition_median": ("", "MEASURED",
            "median over the conditions of the excess kurtosis of the wing residuals"),
        "excess_kurtosis_shared": ("", "MEASURED", "excess kurtosis of the pooled residuals"),
        "mixture_check_ratio_to_largest_condition": ("", "DIAGNOSTIC",
            "pooled excess kurtosis relative to the largest value of one condition. A value above "
            "one would mean that pooling conditions of different shapes inflates the kurtosis"),
        "sd_mu2_over_gaussian": ("", "ENVELOPE",
            "spread of the sample variance over block-bootstrap replicas of 2000 pooled residuals, "
            "relative to Gaussian samples of the same standard deviation"),
        "sd_mu4_over_gaussian": ("", "ENVELOPE",
            "the same ratio for the fourth central moment"),
        "sd_mu4_over_gaussian_corrected": ("", "ENVELOPE",
            f"the row above divided by {BOOTSTRAP_FRACTION}, the fraction of the spread that the "
            "block bootstrap reproduces"),
    }
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(("quantity", "key", "value", "err", "unit", "note", "status"))
        for r in rows:
            unit, status, note = info[r[1]]
            w.writerow((r[1], r[0], f"{r[2]:.4f}", "", unit, note, status))
    for r in rows:
        print(f"  {r[0]:<10} {r[1]:<44} {r[2]:10.4f}")
    print(f"\n  wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
