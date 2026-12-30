"""Tables that the chapters write."""

from __future__ import annotations

import csv
import re
from pathlib import Path


def write_rows(path, rows) -> None:
    """Write dictionaries with the same keys as a CSV table. An older table stays until the new one is complete."""
    path = Path(path)
    path.parent.mkdir(exist_ok=True)
    unfinished = path.with_name(f"{path.name}.unfinished")
    try:
        with open(unfinished, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        unfinished.replace(path)
    finally:
        unfinished.unlink(missing_ok=True)


def write_checks(folder, checks: dict, breaks: dict | None = None) -> bool:
    """Write results/checks.csv of a chapter and tell whether all its checks pass.

    `checks` holds the value of every check and its limit. `breaks` holds the same for planted mistakes, which must
    exceed their limit.
    """
    rows = [(name, value, limit, abs(value) <= limit) for name, (value, limit) in checks.items()]
    rows += [(f"planted: {name}", v, limit, abs(v) > limit) for name, (v, limit) in (breaks or {}).items()]
    keys = ("check", "value", "limit", "pass")
    table = [dict(zip(keys, (name, f"{value:.3g}", limit, ok))) for name, value, limit, ok in rows]
    write_rows(Path(folder) / "results" / "checks.csv", table)
    for name, value, limit, ok in rows:
        print(f"{'pass' if ok else 'FAIL'}  {name}: {value:.2g} (limit {limit:g})")
    return all(ok for *_, ok in rows)


def write_numbers(folder, texts: dict, name: str = "README.md") -> None:
    """Write results/numbers.csv with the numbers of the page `name` of the chapter, and bring the page up to date.

    The page holds a number as <!--v:name-->text<!--/v-->, and the text between the marks is replaced. An appendix has
    a table of its own, results/numbers_appendix.csv, with all numbers of `texts`.
    """
    folder, main = Path(folder), name == "README.md"
    file = "numbers.csv" if main else f"numbers_{Path(name).stem.lower()}.csv"
    page = folder / name
    before = page.read_text(encoding="utf-8") if page.exists() else ""
    rows = [{"number": k, "text": v} for k, v in texts.items() if not main or f"<!--v:{k}-->" in before]
    write_rows(folder / "results" / file, rows)
    after = re.sub(r"<!--v:(.*?)-->.*?<!--/v-->", lambda m: f"<!--v:{m[1]}-->{texts.get(m[1], '?')}<!--/v-->", before)
    if after != before:
        page.write_text(after, encoding="utf-8")
    for key, text in texts.items():
        print(f"{key}: {text}" + ("" if f"<!--v:{key}-->" in after else "   (not on the page)"))
