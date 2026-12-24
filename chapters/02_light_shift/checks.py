"""Checks of chapter 2: the first three moments against their closed formulas. Writes results/checks.csv."""

import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s import closed  # noqa: E402
from rb5s6s.experiment import component  # noqa: E402
from rb5s6s.model import WEAK, Setting  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.spectrum import NU, area, moments, transform  # noqa: E402
from rb5s6s.vapor import table  # noqa: E402


def main():
    setting = Setting(strong=False)
    atom, s, b = table(component(85, 3)), setting.shift, setting.transit
    width = atom.atom.width

    def calculated(shift, transit):
        return np.array(moments(atom.line(shift, WEAK, transit)["line"], width, transit))

    found, formula = calculated(s, b), np.array(closed.moments(s, b))
    path = 4 / 9 * s * b**2
    small = 0.7  # MHz, a transit rate for which the table reaches the change of sign
    zero = brentq(lambda k: calculated(k * small, small)[2], 7.0, 8.5, xtol=1e-4)
    # a collision width of 1 MHz multiplies the transform by exp(-pi t) and leaves the phase
    t = np.array([0.02, 0.05, 0.1, 0.2])
    without, with_width = (transform(atom.line(s, WEAK, b, extra)["line"], t) for extra in (0.0, 1.0))
    ratio = with_width / without
    still = atom.line(0.0, WEAK, b)["line"]
    off = float(
        np.abs(still / area(still) - closed.transit_line(NU, b, width)).max() / closed.transit_line(0.0, b, width)
    )
    return write_checks(
        HERE,
        {
            "off: line of chapter 1 without shift": (off, 1e-5),
            "mean": (found[0] / formula[0] - 1, 2e-3),
            "variance": (found[1] / formula[1] - 1, 2e-3),
            "third moment": ((found[2] - formula[2]) / path, 2e-3),
            "change of sign": (zero / 60**0.5 - 1, 5e-3),
            "phase with collisions": (float(np.abs(np.angle(ratio)).max()), 1e-4),
            "modulus with collisions": (float(np.abs(np.abs(ratio) * np.exp(np.pi * t) - 1).max()), 1e-4),
        },
        {"shift independent of the path": ((-(s**3) / 135 - found[2]) / path, 2e-3)},
    )


if __name__ == "__main__":
    sys.exit(not main())
