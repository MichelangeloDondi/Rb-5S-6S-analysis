#!/usr/bin/env python3
"""Write the registry of model terms to results/model_terms.csv.

The table is generated from `rb5s6s/model_registry.py`, which is the single source, so the table is
never edited directly. `tests/test_model_registry.py` checks that the table equals what the module
produces.

    python scripts/make_model_terms.py        about 1 s
"""
from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rb5s6s import config as C  # noqa: E402
from rb5s6s import model_registry as MR  # noqa: E402


def csv_text() -> str:
    """Return the exact content of `results/model_terms.csv`. Every row has the status DIAGNOSTIC."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=[*MR.CSV_COLUMNS, "status"], lineterminator="\n")
    writer.writeheader()
    writer.writerows({**row, "status": "DIAGNOSTIC"} for row in MR.to_csv_rows())
    return buf.getvalue()


def main() -> int:
    out = Path(C.RESULTS_DIR) / "model_terms.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(csv_text())
    print(f"  wrote {out} ({len(MR.REGISTRY)} terms)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
