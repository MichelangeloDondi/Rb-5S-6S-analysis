"""The tables of the steps that need no raw traces are reproduced by the code."""

import importlib.util
from pathlib import Path

import pytest

from rb5s6s import tables
from rb5s6s.tables import read_table

ANALYSIS = Path(__file__).resolve().parents[1] / "analysis"


def step(name):
    spec = importlib.util.spec_from_file_location(name[2:], ANALYSIS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_collision_theory(tmp_path, monkeypatch):
    committed = read_table("collision_theory")
    monkeypatch.setattr(tables, "RESULTS", tmp_path)
    step("7_collision_theory").main()
    for new, old in zip(read_table("collision_theory"), committed, strict=True):
        assert new["quantity"] == old["quantity"] and new["value"] == pytest.approx(old["value"], rel=1e-5)


def test_forecast_of_the_campaign_of_2025():
    forecast = step("5_campaign_forecast")
    row = next(
        r for r in read_table("campaign_forecast") if r["design"] == "as in 2025" and r["sweeps_per_condition"] == 5
    )
    fit_error, _ = forecast.uncertainty(("as in 2025", 5, False))
    assert fit_error**2 == pytest.approx(row["noise_khz"] ** 2 + row["frequency_axis_khz"] ** 2, rel=1e-3)


def test_the_sidebands_in_the_forecast(lines):
    """With the modulator always on the forecast increases the statistical error by 10 percent. The sidebands of one
    sweep give the frequency scale to 0.2 percent."""
    forecast = step("5_campaign_forecast")
    for r in read_table("sideband_sweeps"):
        assert r["width_err_sidebands_khz"] / r["width_err_known_scale_khz"] == pytest.approx(
            forecast.SIDEBAND_COST, abs=0.05
        )
    median = sorted(r["scale_err_sidebands_percent"] for r in read_table("sideband_sweeps"))[16]
    assert 1e-2 * median == pytest.approx(forecast.SIDEBAND_SCALE, rel=0.1)
