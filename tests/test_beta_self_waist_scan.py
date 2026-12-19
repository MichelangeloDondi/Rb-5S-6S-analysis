"""The table results/beta_self_waist_scan.csv lists beta_self for each assumed waist of the joint fit."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _rows(name):
    with (ROOT / "results" / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_every_waist_has_the_value_of_the_joint_fit():
    src = {r["key"]: r for r in _rows("global_dataset_fit.csv") if r["quantity"] == "w0_scan"}
    out = {r["key"]: r for r in _rows("beta_self_waist_scan.csv") if r["quantity"] == "beta_self_at_w0"}
    assert src
    assert set(out) == set(src)
    for k, r in src.items():
        assert out[k]["value"] == r["value"].strip(), k


def test_both_tables_have_the_status_of_a_preliminary_value():
    for name in ("global_dataset_fit.csv", "beta_self_waist_scan.csv"):
        for r in _rows(name):
            assert r["status"] == "PRELIM", (name, r["key"])
