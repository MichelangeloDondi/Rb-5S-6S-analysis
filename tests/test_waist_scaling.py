"""Tests for `scripts/run_waist_scaling.py`."""
from __future__ import annotations

import csv
import importlib.util
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_waist_scaling.py"


def _load():
    spec = importlib.util.spec_from_file_location("_wl", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _rows(kind):
    with (ROOT / "results" / "waist_scaling.csv").open(encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh) if r["row_kind"] == kind]


def test_every_fitted_exponent_matches_the_derivation():
    """Each fitted exponent equals the exponent derived analytically."""
    rows = _rows("exponent")
    assert rows, "no exponent rows"
    for r in rows:
        assert float(r["fitted_exponent"]) == pytest.approx(
            float(r["predicted_exponent"]), abs=1e-6), r["term"]


def test_the_collected_signal_follows_the_closed_form_and_not_the_inverse_square():
    """The collected signal follows the closed form and not the inverse square of the
    magnification.
    """
    waists = _rows("waist")
    ref = waists[0]
    for r in waists:
        want = math.atan(float(r["z_ratio"])) / math.atan(float(ref["z_ratio"]))
        assert float(r["signal_rel"]) == pytest.approx(want, abs=5e-6)
    tight = min(waists, key=lambda r: float(r["magnification"]))
    naive = float(tight["magnification"]) ** -2
    assert float(tight["signal_rel"]) < 0.5 * naive


