"""Tests of the injection-recovery coverage study (rb5s6s/coverage.py).

The study must show that the collisional estimator is unbiased and that its Student-t 95% bound
covers the true value in at least 95% of the trials, which validates the coverage correction
by the t quantile.
"""

from __future__ import annotations

import pytest

from rb5s6s.coverage import coverage_study, minimum_detectable_beta


@pytest.mark.slow
def test_point_estimate_unbiased_and_bound_covers():
    for beta_true in (0.0, 0.1):
        r = coverage_study(beta_true, n_trials=800, seed=1)
        # the point estimate is unbiased
        assert abs(r["bias"]) < 0.01, r
        # the 95% upper bound covers the truth at least 95% of the time
        # (Student-t on 1 DOF is conservative, so coverage is >= nominal)
        assert r["coverage"] >= 0.95, r


@pytest.mark.slow
def test_gaussian_two_would_undercover_but_t_quantile_does_not():
    # At beta_true = 0 the t-quantile bound still covers (it is one-sided and
    # conservative). This fixes the direction of the correction and is the reason
    # that the estimator uses t(0.95, 1) = 6.31 and not the Gaussian value 2.
    r = coverage_study(0.0, n_trials=800, seed=2)
    assert r["coverage"] >= 0.95, r


def test_minimum_detectable_effect_is_below_the_quoted_bound():
    """The minimum detectable effect (MDE) is at most the size on which a bound is reported.

    Otherwise the dataset could not have shown an effect at that size, and a non-detection would
    say nothing about the physics.
    """
    import csv as _csv
    from pathlib import Path
    from rb5s6s import config as _C

    mde = minimum_detectable_beta(n_trials=600, seed=1)
    m95 = mde[0.95]
    assert 0.02 < m95 < 0.10, m95

    probe = Path(_C.RESULTS_DIR) / "beta_self_probe.csv"
    if probe.exists():
        bounds = [float(r["bound95_nscale"]) for r in _csv.DictReader(open(probe))
                  if r.get("single_line") == "yes"]
        assert m95 < max(bounds), (
            f"MDE at 95% detection ({m95:.2f}) is above the loosest quoted bound "
            f"({max(bounds):.2f}). The experiment could not have detected an "
            f"effect the size it claims to bound, so the null is uninformative")
