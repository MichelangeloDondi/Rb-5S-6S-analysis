"""The centre channel is a NULL, and the null must stay stated."""

from __future__ import annotations

import csv

import pytest

from rb5s6s.config import RESULTS_DIR

CSV = RESULTS_DIR / "stark_centres.csv"
pytestmark = pytest.mark.skipif(not CSV.exists(), reason="stark_centres.csv not built")


def _rows():
    return {r["drift_model"]: r for r in csv.DictReader(open(CSV))}


# The three drift-form rows are one family (the free-offset fit); the
# knob_immune_linearity row is a different construction and is asserted
# separately at the bottom of this file.
DRIFT_MODELS = ("linear", "exp", "exp2")


def _drift_rows():
    return {k: v for k, v in _rows().items() if k in DRIFT_MODELS}


def test_all_three_drift_models_are_present_and_tagged_null():
    r = _drift_rows()
    assert set(r) == set(DRIFT_MODELS), sorted(_rows())
    for k, v in r.items():
        assert v["status"] == "NULL", (k, v["status"])


def test_the_pull_is_consistent_with_zero_in_every_drift_model():
    for k, v in _drift_rows().items():
        lo, hi = float(v["pull_lo95"]), float(v["pull_hi95"])
        assert lo < 0.0 < hi, f"{k}: 95% interval [{lo}, {hi}] excludes zero"


def test_the_bound_degrades_as_the_drift_model_gains_freedom():
    """The signature of unidentifiability."""
    r = _drift_rows()
    ub = [float(r[k]["S0_abs_ub95"]) for k in DRIFT_MODELS]
    assert ub[0] < ub[1] < ub[2], (
        f"|S0| bounds {ub} no longer degrade monotonically with drift freedom; "
        "the parameter was unidentifiable and this is how that showed")


def test_the_pull_sign_flips_between_linear_and_exponential_drift():
    r = _drift_rows()
    a = float(r["linear"]["pull_mhz_per_w_laser"])
    b = float(r["exp"]["pull_mhz_per_w_laser"])
    assert a * b < 0, (
        f"pull is {a} (linear) and {b} (exp); the sign flip is the evidence that "
        "the centre channel does not determine it. If both signs now agree, "
        "re-derive before claiming a measurement.")


def test_the_centre_channel_stays_far_weaker_than_the_width_channel():
    """The paper's claim is that the WIDTH channel carries the light-shift information and the
    centres cannot.
    """
    r = _drift_rows()
    best = min(float(v["S0_abs_ub95"]) for v in r.values())
    width = float(r["linear"]["width_channel_bound_mhz"])
    assert best > 5.0 * width, (
        f"best centre bound {best:.2f} MHz is within 5x of the width channel's "
        f"{width} MHz -- if real, the centre channel is no longer negligible and "
        "the vapour-cell narrative needs updating")


def test_the_pull_must_be_linear_in_power_and_is_not():
    """The pull must be linear in power and is not."""
    r = _rows().get("knob_immune_linearity")
    assert r is not None, "stark_centres.csv lost the knob-immune linearity row"
    F, p = float(r["linearity_F"]), float(r["linearity_p"])
    assert p < 0.05, (
        f"linearity in power is no longer rejected (F = {F:.2f}, p = {p:.4f}). "
        "The centre channel's power dependence was a step at the bottom rung, "
        "not a pull. If this has genuinely changed, re-derive it -- do not "
        "simply restore the +0.89 MHz that this rejection retired.")
    drop = abs(float(r["S0_drop_lowest_rung"]))
    err = float(r["S0_drop_lowest_rung_err"])
    assert drop < 2.0 * err, (
        f"dropping the lowest power rung now gives {drop:.2f} +- {err:.2f} MHz, "
        "which is no longer consistent with zero -- the whole effect used to "
        "live in that one rung, so this needs re-deriving")
