"""Closure tests for rb5s6s.resolving: inject a known answer and check that it is recovered."""

from __future__ import annotations


import numpy as np
import pandas as pd
import pytest

from rb5s6s.resolving import (
    averaging_test, block_noise, common_variance_fraction, dynamic_range,
    projection, variance_reduction, verdict,
)


def _independent(n_rows=4, n_cols=5, seed=0, scale=1.0):
    rng = np.random.default_rng(seed)
    m = rng.normal(0.0, scale, size=(n_rows, n_cols))
    return m - m.mean(axis=1, keepdims=True)          # rows mean-zero, as used


def _with_common(n_rows=4, n_cols=5, seed=0, common=3.0):
    rng = np.random.default_rng(seed)
    shared = rng.normal(0.0, common, size=(1, n_cols))
    m = rng.normal(0.0, 1.0, size=(n_rows, n_cols)) + shared
    return m - m.mean(axis=1, keepdims=True)


def test_variance_reduction_recovers_sqrt_n_for_independent_rows():
    """Independent rows average down as sqrt(n)."""
    vals = [variance_reduction(_independent(seed=s)) for s in range(400)]
    assert 1.7 < float(np.median(vals)) < 2.4, float(np.median(vals))


def test_variance_reduction_collapses_toward_one_when_rows_share_a_component():
    vals = [variance_reduction(_with_common(seed=s, common=6.0)) for s in range(400)]
    assert float(np.median(vals)) < 1.4, float(np.median(vals))


def test_averaging_test_does_not_cry_wolf_on_independent_data():
    """The null hypothesis is not rejected more often than expected for independent data."""
    ps = [averaging_test(_independent(seed=s), n_perm=400, seed=s)["p_common"]
          for s in range(25)]
    assert sum(p < 0.05 for p in ps) <= 4, ps      # ~5% false positives, allow slack


def test_averaging_test_detects_a_strong_common_component():
    """Injection-recovery: a large shared per-condition term must be caught."""
    ps = [averaging_test(_with_common(seed=s, common=8.0), n_perm=400, seed=s)["p_common"]
          for s in range(15)]
    assert sum(p < 0.05 for p in ps) >= 11, ps

def test_averaging_test_reports_a_null_band_of_sufficient_width():
    """The null band is returned and brackets the median; it limits how far a small p-value
    can be interpreted.
    """
    r = averaging_test(_independent(seed=3), n_perm=2000, seed=3)
    assert r["null_lo90"] < r["null_median"] < r["null_hi90"]


def test_common_variance_fraction_round_trips():
    for f in (0.0, 0.25, 0.5, 0.9):
        n = 4
        # invert the definition: 1/R^2 = f + (1-f)/n
        R = 1.0 / np.sqrt(f + (1.0 - f) / n)
        assert common_variance_fraction(R, n) == pytest.approx(f, abs=1e-9)


def test_dynamic_range_and_block_noise_on_known_input():
    df = pd.DataFrame({"T": [70, 70, 130, 130], "peak": [1, 2, 1, 2],
                       "x": [1.0, 1.0, np.e, np.e]})
    assert dynamic_range(df, "x", "T") == pytest.approx(1.0)
    flat = pd.DataFrame({"peak": [1, 1, 2, 2], "x": [1.0, 1.0, 2.0, 2.0]})
    assert block_noise(flat, "x") == pytest.approx(0.0)


def test_verdict_bands():
    assert verdict(45.0) == "RESOLVES"
    assert verdict(5.0) == "MARGINAL"
    assert verdict(1.5) == "CANNOT_RESOLVE"


def test_projection_scales_with_the_noise_cut():
    a, = projection([0.25], 0.1)
    b, = projection([0.25], 0.1, noise_cut=4.0)
    assert b == pytest.approx(4.0 * a)


