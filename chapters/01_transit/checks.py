"""Checks of chapter 1 against the closed formulas of the appendix. Writes results/checks.csv."""

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.closed import transit_line  # noqa: E402
from rb5s6s.experiment import component, transit_rate  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.spectrum import NU, area  # noqa: E402
from rb5s6s.vapor import table  # noqa: E402

WEAK = 1e-3  # MHz


def main():
    atom = table(component(85, 3))
    rate = transit_rate(43e-6, 130)
    line = atom.line(0.0, WEAK, rate)["line"]

    def difference(b):
        closed = transit_line(NU, b, atom.atom.width)
        return float(np.abs(line / line.max() - closed / closed.max()).max())

    return write_checks(
        HERE,
        {
            "closed transit line": (difference(rate), 1e-4),
            "area": (area(line) / (math.pi**2 * WEAK**2 / (8 * rate)) - 1, 1e-4),
        },
        {"speed wrong by the square root of two": (difference(rate * math.sqrt(2)), 1e-4)},
    )


if __name__ == "__main__":
    sys.exit(not main())
