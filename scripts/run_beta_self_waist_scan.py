#!/usr/bin/env python3
"""The self-broadening at each assumed waist, one quantity per row, re-filed from the joint
dataset fit.
"""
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
        sys.exit(f"run_beta_self_waist_scan REFUSED: {SRC.name} carries no w0_scan rows")
    rows = [["quantity", "key", "value", "err", "unit", "note"]]
    for r in src:
        if not r["err"].strip():
            sys.exit(f"run_beta_self_waist_scan REFUSED: {SRC.name} w0_scan {r['key']} has no beta_self in its err cell")
        rows.append(["beta_self_at_w0", r["key"], r["err"].strip(), "", "MHz per 1e12 cm^-3",
                     "beta_self fitted jointly at this assumed waist, copied digit for digit from the err cell of "
                     f"results/global_dataset_fit.csv row w0_scan {r['key']}, whose value is the withdrawn light-shift "
                     "bound. The waist was not measured"])
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(rows)
    print(f"wrote {OUT} ({len(rows) - 1} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
