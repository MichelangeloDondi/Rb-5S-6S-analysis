import os
from collections import Counter

import numpy as np
import pytest

from rb5s6s.traces import LOG, acquisition_log, groups, load_trace, traces_folder

with_traces = pytest.mark.skipif(not os.environ.get("RB5S6S_TRACES"), reason="the raw traces are not public")


def test_the_log_counts_the_campaign():
    rows = acquisition_log()
    used = Counter(r["kind"] for r in rows if r["used"] == "yes")
    assert used == {"line": 159, "calibration": 105}
    assert len(rows) == 297 and len({r["md5"] for r in rows}) == 297
    assert all(r["reason"] for r in rows if r["used"] == "no")
    assert len(groups("line")) == 32


def test_the_data_folder_holds_no_traces():
    """Only the acquisition log and published lines of other groups."""
    files = {str(p.relative_to(LOG.parent)) for p in LOG.parent.rglob("*") if p.is_file()}
    published = {
        "published/README.md",
        "published/hydrogen_1s2s/gustafson_robicheaux_2021_fig2.csv",
        "published/hydrogen_2s6p/example_line.csv",
        "published/positronium_1s2s/one_speed.csv",
        "published/positronium_1s2s/simulation.csv",
        "published/positronium_1s2s/spectrum.csv",
    }
    assert files == {LOG.name} | published


def test_missing_traces_give_a_clear_message(monkeypatch):
    monkeypatch.delenv("RB5S6S_TRACES", raising=False)
    with pytest.raises(FileNotFoundError, match="available on request"):
        traces_folder()


@with_traces
def test_a_measured_trace_is_read_completely():
    rows = groups("line")[("power", "4192", 130, 225, "")]
    t, v = load_trace(rows[0])
    assert t.size == v.size >= 1990  # a few samples of some files have no voltage
    assert np.allclose(np.diff(t) % 0.5, 0.0) and np.ptp(t) == pytest.approx(999.5, abs=5.0)


@with_traces
def test_every_sweep_of_2025_is_read_around_a_whole_line():
    from rb5s6s.campaign import load_campaign
    from rb5s6s.noise import around_line, signal_level

    sweeps = [(x, v) for r in load_campaign() for x, v, _ in r.traces]
    assert len(sweeps) == 159
    for x, v in sweeps:
        keep = around_line(x, v, 18.0)
        level = signal_level(v)[keep]
        assert np.ptp(x[keep]) > 35.8 and max(level[:40].mean(), level[-40:].mean()) < 0.1 * level.max()


@with_traces
def test_a_condition_is_reproduced_from_the_traces(lines):
    from rb5s6s.campaign import fit_campaign, load_campaign
    from rb5s6s.tables import read_table

    records = load_campaign(lambda peak, temperature, power: (peak, temperature, power) == ("4192", 130, 225))
    fit = fit_campaign(records, lines)
    row = next(r for r in read_table("line_fits") if (r["peak"], r["temperature_C"], r["power_mW"]) == (4192, 130, 225))
    assert fit["collisional", records[0].key] == pytest.approx(row["collisional_mhz"], abs=1e-4)
