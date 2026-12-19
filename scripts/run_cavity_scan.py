#!/usr/bin/env python3
"""Integrate the digitized 2025-06-12 cavity-scan record into results/cavity_scan_integrals.csv.

The table holds the eight spike integrals, the ramp apex and the two up-sweep ratios.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s import cavity_scan  # noqa: E402


def main():
    out = C.RESULTS_DIR / "cavity_scan_integrals.csv"
    out.write_text(cavity_scan.render_results_csv())
    print(f"wrote {out}")
    cavity_scan.main()


if __name__ == "__main__":
    main()
