"""A calculation that stops early leaves the stored results as they were."""

import csv
import importlib.util
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from rb5s6s.report import write_rows

CAMPAIGN = Path(__file__).resolve().parents[1] / "chapters" / "17_new_campaign"


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_a_table_stays_until_the_new_one_is_complete(tmp_path):
    path = tmp_path / "table.csv"
    write_rows(path, [{"a": 1}, {"a": 2}])
    with pytest.raises(ValueError):  # the second row does not fit into the table
        write_rows(path, [{"a": 3}, {"a": 4, "b": 5}])
    assert [r["a"] for r in read(path)] == ["1", "2"]
    assert list(tmp_path.iterdir()) == [path]


def test_a_measurement_stays_until_it_is_repeated(tmp_path, monkeypatch):
    """The first of three stored measurements is repeated, and the second one fails."""
    monkeypatch.syspath_prepend(str(CAMPAIGN))
    spec = importlib.util.spec_from_file_location("run_of_chapter_17", CAMPAIGN / "run.py")
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)
    table = tmp_path / "results" / "measurements.csv"
    write_rows(table, [{"measurement": seed, "found": "stored"} for seed in (1, 2, 3)])

    def one_measurement(seed):
        if seed == 2:
            raise ArithmeticError
        return [{"measurement": seed, "found": "repeated"}]

    monkeypatch.setattr(run, "HERE", tmp_path)
    monkeypatch.setattr(run, "one_measurement", one_measurement)
    monkeypatch.setattr(run, "ProcessPoolExecutor", ThreadPoolExecutor)
    monkeypatch.setattr(run, "as_completed", list)  # in their order
    with pytest.raises(ArithmeticError):
        run.calculate_measurements(1, 3)
    rows = [(r["measurement"], r["found"]) for r in read(table)]
    assert rows == [("1", "repeated"), ("2", "stored"), ("3", "stored")]
