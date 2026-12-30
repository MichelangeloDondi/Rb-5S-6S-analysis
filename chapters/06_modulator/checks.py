"""Checks of chapter 6. Writes results/checks.csv. Takes a minute."""

import sys
from pathlib import Path

import numpy as np
from scipy.special import jv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.experiment import component  # noqa: E402
from rb5s6s.model import Copies, Setting, curves  # noqa: E402
from rb5s6s.modulator import modulated_line, push  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402

BOTH = 1.43  # two-photon modulation index at which the replicas -1, 0 and +1 have the same height
AROUND = np.linspace(-6, 7, 14)  # MHz


def compare(frequency):
    """Residual of the closed-form shift of the first replica, and of its shape, against the modulated field."""
    setting = Setting()
    shift, coupling, transit = setting.shift, setting.coupling, setting.transit
    nu = AROUND + frequency
    modulated, copies = modulated_line(component(85, 3), shift, coupling, BOTH, frequency, transit, nu)
    share = jv(1, BOTH)
    with_push, without = (curves(setting, share=share, square=p) for p in (push(1, coupling, BOTH, frequency), 0.0))
    slope = at(with_push["detuning"], AROUND)
    line = at(with_push["line"], AROUND)
    design = np.column_stack([line, slope, np.ones(AROUND.size), AROUND])

    def fitted(difference):
        found = np.linalg.lstsq(design, difference, rcond=None)[0]
        return -found[1], np.abs(difference - design @ found).max() / line.max()

    seen = fitted(line - at(without["line"], AROUND))[0]
    wrong, left = fitted(modulated - copies)
    return wrong / seen, left


def main():
    setting = Setting(strong=False)
    weak = curves(setting)["line"]
    nu = np.linspace(-45, 55, 101)
    comb = Copies(setting, 12.5, reach=6)
    orders = np.arange(-6, 7)
    by_hand = sum(jv(k, BOTH) ** 2 * at(weak, nu - 12.5 * k) for k in orders)
    without_push = {k: curves(setting, share=abs(jv(k, BOTH)))["line"] for k in orders}
    found = sum(at(line, nu - 12.5 * k) for k, line in without_push.items())
    slow, fast = compare(12.5), compare(40.0)
    return write_checks(
        HERE,
        {
            "off: no modulation": (
                float(np.abs(comb.evaluate(nu, ["line"], index=1e-9)["line"] / at(weak, nu) - 1).max()),
                1e-6,
            ),
            "heights of the copies": (float(np.abs(found - by_hand).max() / weak.max()), 1e-6),
            "sum of the heights": (float((jv(np.arange(-20, 21), BOTH) ** 2).sum()) - 1, 1e-12),
            "shift between copies": (max(slow[0], fast[0], key=abs), 0.05),
            "line with the modulated drive": (fast[1], 2e-5),
        },
        {"index of one photon in place of two": (float((jv(1, BOTH / 2) / jv(1, BOTH)) ** 2 - 1), 1e-6)},
    )


if __name__ == "__main__":
    sys.exit(not main())
