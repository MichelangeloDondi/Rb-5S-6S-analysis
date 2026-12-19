"""The guides of results/, scripts/, tests/ and rb5s6s/ list exactly the files present, and each table names the script that writes it."""
from __future__ import annotations

import fnmatch
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ROW = re.compile(r"^\| `([^`]+)` \|", re.M)


def _listed(guide: str, pattern: str) -> list[str]:
    names = ROW.findall((ROOT / guide).read_text(encoding="utf-8"))
    return [name for name in names if fnmatch.fnmatch(name, pattern)]


@pytest.mark.parametrize("directory, pattern", [("results", "*.csv"), ("scripts", "*.py"), ("tests", "test_*.py"),
                                                ("rb5s6s", "*.py")])
def test_each_guide_lists_exactly_the_files_present(directory, pattern):
    listed = _listed(f"{directory}/README.md", pattern)
    present = sorted(p.name for p in (ROOT / directory).glob(pattern) if p.name != "__init__.py")
    assert sorted(listed) == present, (sorted(set(listed) - set(present)), sorted(set(present) - set(listed)))
    assert len(listed) == len(set(listed))


def test_each_table_names_an_existing_script_that_writes_it():
    """The script of a table contains the file name of the table, or calls the package function that writes it."""
    writers_in_package = {"ruler_rate_model.csv": "write_models", "cavity_scan_integrals.csv": "cavity_scan"}
    text = (ROOT / "results" / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `([^`]+\.csv)` \|[^|]*\| `([^`]+\.py)` \|", text, re.M)
    assert len(rows) == len(list((ROOT / "results").glob("*.csv")))
    for table, script in rows:
        source = (ROOT / "scripts" / script).read_text(encoding="utf-8")
        assert table in source or writers_in_package.get(table, "\0") in source, (table, script)
