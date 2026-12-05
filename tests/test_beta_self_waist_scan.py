"""Results/beta_self_waist_scan.csv re-files beta_self per assumed waist from the err cells of
the joint fit's `w0_scan` rows (scripts/run_beta_self_waist_scan.py).
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _rows(name):
    with (ROOT / "results" / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def test_every_waist_is_refiled_digit_for_digit():
    src = {r["key"]: r for r in _rows("global_dataset_fit.csv") if r["quantity"] == "w0_scan"}
    out = {r["key"]: r for r in _rows("beta_self_waist_scan.csv") if r["quantity"] == "beta_self_at_w0"}
    assert src, "the joint fit's table carries no w0_scan rows"
    assert set(out) == set(src)
    for k, r in src.items():
        assert out[k]["value"] == r["err"].strip(), k


def test_the_status_follows_the_number_quoted():
    for r in _rows("global_dataset_fit.csv"):
        if r["quantity"] == "w0_scan":
            assert r["status"] == "WITHDRAWN", r["key"]
    for r in _rows("beta_self_waist_scan.csv"):
        assert r["status"] == "PRELIM", r["key"]
