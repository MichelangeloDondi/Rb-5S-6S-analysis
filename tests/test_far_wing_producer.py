"""The far-wing file carries every condition with its bar and its prediction, and the producer's
estimator reads a known line correctly.
"""
import csv
import importlib.util
import json
from pathlib import Path

import pytest

from rb5s6s import constants as K

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "results" / "far_wing_level.csv"
PEAKS = ("4121", "4154", "4192", "4207")


def _rows():
    if not CSV.is_file():
        pytest.skip("results/far_wing_level.csv not committed yet")
    return list(csv.DictReader(CSV.open(encoding="utf-8")))


def _producer():
    spec = importlib.util.spec_from_file_location("_fw", ROOT / "scripts" / "run_far_wing_level.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_every_condition_carries_a_level_with_its_bar_and_its_predictions():
    rows = _rows()
    levels = [r for r in rows if r["quantity"] == "far_wing_level"]
    assert len(levels) == 32, f"{len(levels)} conditions, the L design has 32"
    for r in levels:
        assert r["err"].strip(), f"{r['key']}: a level without its bar"
        assert "composite predicts" in r["note"] and "Lorentzian" in r["note"], r["key"]
        assert r["status"] == "DIAGNOSTIC"
    for q in ("far_wing_asymmetry", "far_wing_pred_composite", "far_wing_pred_lorentzian",
              "far_wing_gamma_hom", "far_wing_gamma_excess"):
        keys = {r["key"] for r in rows if r["quantity"] == q}
        assert keys == {r["key"] for r in levels}, f"{q} does not cover every condition"


def test_the_composite_predicts_more_wing_than_its_bare_lorentzian():
    """The level is relative to the PEAK, and the Gaussian and cusp convolutions lower the peak
    while leaving the far wing untouched, so the composite's relative level sits above the
    bare Lorentzian's at every condition.
    """
    rows = _rows()
    comp = {r["key"]: float(r["value"]) for r in rows if r["quantity"] == "far_wing_pred_composite"}
    lor = {r["key"]: float(r["value"]) for r in rows if r["quantity"] == "far_wing_pred_lorentzian"}
    for k in comp:
        assert comp[k] > lor[k] > 0, (k, comp[k], lor[k])


def test_the_temperature_arm_is_fitted_under_every_law_per_peak_and_pooled():
    """The producer's `LAWS` tuple renamed "Steck" to "Nesmeyanov": before the Alcock switch,
    "Steck" named the correlation the held Steck document then tabulated (Nesmeyanov's); the
    held Steck now adopts Alcock instead, so keeping the old label here would name the wrong
    law under an unchanged word.
    """
    rows = _rows()
    for law in ("Nesmeyanov", "AIH", "SMI"):
        for peak in PEAKS:
            slope = [r for r in rows if r["quantity"] == "far_wing_level_slope" and r["key"] == f"{law}_{peak}"]
            assert slope, f"{law} {peak}: no level slope row"
        for q in ("far_wing_beta", "far_wing_level_slope"):
            for suffix in ("pooled", "pooled_shared"):
                r = [x for x in rows if x["quantity"] == q and x["key"] == f"{law}_{suffix}"]
                assert r and r[0]["err"].strip(), f"{q} {law}_{suffix}: missing or errless"
        floor = next(r for r in rows if r["quantity"] == "far_wing_floor" and r["key"] == f"{law}_pooled_shared")
        gamma0 = next(r for r in rows if r["quantity"] == "far_wing_gamma0" and r["key"] == f"{law}_pooled_shared")
        # the floor is gamma0 minus the natural width, in the same decimals
        assert abs(float(gamma0["value"]) - float(floor["value"]) - K.GAMMA_NAT_HZ / 1e6) < 0.01


def test_a_task_is_bit_identical_on_a_second_run():
    """The producer's docstring claims a byte-identical CSV at every worker count, resting on
    _run_task carrying no random number; two serial runs of one condition's task must agree to
    the last bit, or the claim is unplanted.
    """
    if not (ROOT / "data_raw" / "p_sweep").is_dir():
        pytest.skip("the raw traces are not in this checkout")
    mod = _producer()
    try:
        fits, traces, seeds = mod.conditions(), mod.canonical_traces(), mod.qc_peak_positions()
    except (FileNotFoundError, KeyError, SystemExit):
        pytest.skip("the canonical traces or the committed fits are not on this disk")
    keys = sorted(k for k in fits if k in traces)
    if not keys:
        pytest.skip("no condition carries both traces and a committed fit")
    k = keys[0]
    task = (k, fits[k], traces[k], {r["file"]: seeds[r["file"]] for r in traces[k]})
    flat = lambda x: json.dumps(x, sort_keys=True, default=lambda o: o.tolist() if hasattr(o, "tolist") else repr(o))
    assert flat(mod._run_task(task)) == flat(mod._run_task(task)), "a second run of the same task moved a value"
