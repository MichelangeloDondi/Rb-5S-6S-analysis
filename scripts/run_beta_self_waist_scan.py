#!/usr/bin/env python3
"""Write the self-broadening coefficient at each assumed waist, one row per waist, from the joint dataset fit."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rb5s6s import config as C  # noqa: E402

SRC = C.RESULTS_DIR / "global_dataset_fit.csv"
OUT = C.RESULTS_DIR / "beta_self_waist_scan.csv"


def main() -> int:
    with SRC.open(encoding="utf-8", newline="") as fh:
        src = [r for r in csv.DictReader(fh) if r["quantity"] == "w0_scan"]
    if not src:
        sys.exit(f"run_beta_self_waist_scan: {SRC.name} has no w0_scan rows")
    rows = [["quantity", "key", "value", "err", "unit", "note", "status"]]
    for r in src:
        rows.append(["beta_self_at_w0", r["key"], r["value"].strip(), "", "MHz per 1e12 cm^-3",
                     "The waist was not measured", "PRELIM"])
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    print(f"wrote {OUT} ({len(rows) - 1} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
