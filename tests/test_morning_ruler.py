"""Frequency calibration of the session of 17 July 2025 (results/morning_ruler.csv)."""

import csv


from rb5s6s import config as C

CSV = C.RESULTS_DIR / "morning_ruler.csv"


def rows():
    return list(csv.DictReader(open(CSV)))


def test_def_group_present_and_full():
    g = [r for r in rows() if r["quantity"] == "group_rate" and r["key"] == "def"]
    assert len(g) == 1
    assert "10 traces" in g[0]["unit"]


def test_traces_at_the_bound_of_the_fit_are_excluded_from_the_group_rate():
    r = rows()
    railed = [x for x in r if x["quantity"] == "trace_railed"]
    assert len(railed) >= 5
    for x in railed:
        assert "excluded from the group rate" in x["unit"]


def test_the_measured_scale_factor_is_close_to_one():
    r = rows()
    s = next(x for x in r if x["quantity"] == "sweep_rate_scale_measured")
    val, err = float(s["value"]), float(s["err"])
    assert 0.98 < val < 1.02, val
    assert err < 0.005, "the measurement should be more precise than the allowed range of the fitted parameter"


def test_def_and_adjusted_initial_agree():
    """The traces of "Initial attempts" recorded after the adjustment of the scan agree with the Def group."""
    r = rows()
    g = {x["key"]: (float(x["value"]), float(x["err"]))
         for x in r if x["quantity"] == "group_rate"}
    d, i = g["def"], g["initial"]
    pull = abs(d[0] - i[0]) / (d[1] ** 2 + i[1] ** 2) ** 0.5
    assert pull < 4.0, pull
