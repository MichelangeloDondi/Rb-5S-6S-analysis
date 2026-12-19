"""The forecast table of the vapor-cell campaign and the script that writes it."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_campaign_twin_forecast as forecast_script  # noqa: E402

TABLE = ROOT / "results" / "campaign_twin_forecast.csv"


def _table() -> dict:
    with open(TABLE, newline="", encoding="utf-8") as fh:
        return {r["quantity"]: r for r in csv.DictReader(fh)}


def test_the_table_holds_five_rows_for_each_trace_count():
    rows = _table()
    expected = [f"{name}_{n}traces{tail}" for n in forecast_script.TRACE_COUNTS
                for name, tail in (("gamma_coll", "_err"), ("gamma_coll", "_err_spread"), ("gamma_coll", "_scatter"), ("sigma_laser", "_err"),
                                   ("corr_laser_coll", ""))]
    assert list(rows) == expected
    assert all(r["status"] in ("ENVELOPE", "DIAGNOSTIC") for r in rows.values())


def test_the_reported_uncertainty_does_not_understate_the_scatter_of_the_fitted_width():
    """The scatter of the fitted width is 78 to 89 percent of the uncertainty that the fit reports.

    For 200 datasets a standard deviation has a relative uncertainty of 5 percent.
    """
    rows = _table()
    for n in forecast_script.TRACE_COUNTS:
        ratio = float(rows[f"gamma_coll_{n}traces_scatter"]["value"]) / float(rows[f"gamma_coll_{n}traces_err"]["value"])
        assert 0.70 < ratio < 1.00, (n, ratio)


def test_the_truth_is_the_fit_of_the_reference_condition():
    from rb5s6s.reference_point import reference_point
    ref = reference_point()
    assert forecast_script.truth() == {k: round(ref[k], 6) for k in ("gamma_coll", "sigma_laser", "transit_fwhm")}


def test_the_uncertainty_falls_as_the_inverse_square_root_of_the_trace_count():
    rows = _table()
    err = {n: float(rows[f"gamma_coll_{n}traces_err"]["value"]) for n in forecast_script.TRACE_COUNTS}
    for n in forecast_script.TRACE_COUNTS:
        assert err[n] * (n / 5) ** 0.5 == pytest.approx(err[5], rel=0.01)


def test_the_correlation_does_not_depend_on_the_trace_count():
    rows = _table()
    corr = [float(rows[f"corr_laser_coll_{n}traces"]["value"]) for n in forecast_script.TRACE_COUNTS]
    assert max(corr) - min(corr) < 1e-3
    assert -0.95 < corr[0] < -0.92


def test_two_datasets_give_the_tabulated_uncertainty_within_five_percent():
    """Two synthetic datasets of 5 traces, generated and fitted as in the script."""
    from rb5s6s.forecast import forecast_precision
    out = forecast_precision(forecast_script.truth(), dict(forecast_script.DESIGN, n_traces=5), n_trials=2, scalings=False,
                             registry=forecast_script.STUDY)
    assert out["gamma_coll_err"] == pytest.approx(float(_table()["gamma_coll_5traces_err"]["value"]), rel=0.05)


@pytest.mark.slow
def test_the_script_reproduces_the_rows_of_five_traces():
    """The 200 datasets of 5 traces take about 2 minutes on one core."""
    rows = _table()
    for r in forecast_script.unit_rows(5):
        assert str(r["value"]) == rows[r["quantity"]]["value"], r["quantity"]
