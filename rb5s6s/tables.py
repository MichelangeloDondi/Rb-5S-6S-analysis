"""Reading and writing of the result tables."""

from __future__ import annotations

import csv

from .traces import RESULTS


def _cell(value):
    return f"{value:.6g}" if isinstance(value, float) else value


def write_table(name: str, rows: list[dict]) -> None:
    """Write `rows` to results/<name>.csv, with six significant digits."""
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(
            {k: _cell(float(v) if hasattr(v, "dtype") and v.dtype.kind == "f" else v) for k, v in row.items()}
            for row in rows
        )
    print(f"wrote {RESULTS / name}.csv, {len(rows)} rows")


def read_table(name: str) -> list[dict]:
    """The rows of results/<name>.csv. Cells that are numbers are converted."""

    def convert(cell):
        try:
            return float(cell)
        except ValueError:
            return cell

    with open(RESULTS / f"{name}.csv", newline="", encoding="utf-8") as f:
        return [{k: convert(v) for k, v in row.items()} for row in csv.DictReader(f)]
