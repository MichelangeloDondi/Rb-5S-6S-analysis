"""The two radiation-environment producers, and the contract they carry."""
import csv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VOCAB = {"BOUND", "NULL", "MEASURED", "PRELIM", "ARTIFACT", "DIAGNOSTIC",
         "CALIB", "CALCULATED", "ENVELOPE", "WITHDRAWN"}
FILES = ("trapping_channels.csv", "blackbody_channels.csv",
         "cascade_branching.csv")


def _rows(name):
    with open(ROOT / "results" / name, newline="") as fh:
        return list(csv.DictReader(fh))


@pytest.mark.parametrize("name", FILES)
def test_schema_and_vocabulary(name):
    rows = _rows(name)
    assert rows, f"{name} is empty"
    for r in rows:
        assert set(r) >= {"quantity", "key", "value", "err", "err_kind",
                          "unit", "status"}, f"{name}: schema"
        assert r["status"] in VOCAB, f"{name}: {r['status']!r} not in vocab"
        float(r["value"])                       # parses, or the test fails here
        for col in ("err", "err_lo", "err_hi"):
            if r.get(col):
                assert float(r[col]) >= 0.0
                assert r["err_kind"], (
                    f"{name}: {r['quantity']} has {col}, no err_kind")


# cascade_branching carries no error bars: every row is exact given the line
# list, which is the claim its blank err column makes
@pytest.mark.parametrize("name", FILES[:2])
def test_every_error_bar_names_what_kind_it_is(name):
    """An err_kind of its own is the point of this schema: 'geometry' and 'polarizability' are
    different claims about what is uncertain, and a reader who cannot tell them apart cannot
    use either.
    """
    kinds = {r["err_kind"] for r in _rows(name)
             if r["err"] or r.get("err_lo") or r.get("err_hi")}
    assert kinds, f"{name}: no row carries an error bar at all"
    assert all(k for k in kinds), f"{name}: an error bar with no kind"


def test_the_cascade_sum_rule_is_in_the_committed_csv():
    """Every leg ratio is exactly 8/9 or 4/9, and every line has a blocked intermediate level."""
    rows = _rows("cascade_branching.csv")
    ratios = {r["key"]: float(r["value"]) for r in rows
              if r["quantity"].startswith("leg_ratio_")}
    assert len(ratios) == 4, "expected four lines"
    for r in rows:
        if r["quantity"] == "leg_ratio_5P12":
            assert float(r["value"]) == pytest.approx(8 / 9, rel=1e-6)
        if r["quantity"] == "leg_ratio_5P32":
            assert float(r["value"]) == pytest.approx(4 / 9, rel=1e-6)
    blocked = [r for r in rows
               if r["quantity"] == "resolved_branch_5P32"
               and float(r["value"]) == 0.0]
    assert len(blocked) == 4, (
        "each of the four lines feeds exactly one 5P3/2 level that cannot "
        f"reach the undriven ground level, found {len(blocked)}")
