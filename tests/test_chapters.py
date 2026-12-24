"""Every chapter passes its checks, and its page quotes the numbers that its script wrote."""

import csv
import re
import subprocess
import sys
from pathlib import Path

import pytest

CHAPTERS = sorted(p for p in (Path(__file__).resolve().parents[1] / "chapters").glob("[0-9]*") if p.is_dir())


@pytest.mark.parametrize("folder", CHAPTERS, ids=lambda p: p.name)
def test_the_checks_pass(folder):
    run = subprocess.run([sys.executable, "checks.py"], cwd=folder, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr


@pytest.mark.parametrize("folder", CHAPTERS, ids=lambda p: p.name)
def test_the_page_quotes_the_numbers(folder):
    page = (folder / "README.md").read_text(encoding="utf-8")
    with open(folder / "results" / "numbers.csv", encoding="utf-8") as f:
        numbers = {row["number"]: row["text"] for row in csv.DictReader(f)}
    quoted = dict(re.findall(r"<!--v:(.*?)-->(.*?)<!--/v-->", page))
    assert quoted == numbers


def test_the_other_pages_quote_the_chapters():
    run = [sys.executable, "-c", "import quote; print([(p.name, q) for p in quote.PAGES for q in quote.wrong(p)])"]
    found = subprocess.run(run, cwd=CHAPTERS[0].parent, capture_output=True, text=True, check=True)
    assert found.stdout.strip() == "[]"
