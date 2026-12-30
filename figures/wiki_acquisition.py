"""Slow sweeps over one line against fast sweeps over all lines: frequency in time, and error of the polarizability."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator
from style import BLUE, FAINT, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.background import COMPONENTS, place
from rb5s6s.design import Run, errors, information
from rb5s6s.model import COMPLETE

POWERS = (0.075, 0.15, 0.225)
SWEEP_2025 = 50.0 / 85.0  # s, time of a slow sweep over 50 MHz around one line
RECORD, RANGE, PASSES = 5.0, 8600.0, 6  # s, MHz and passes of a fast record over all four lines


def error(count, index=0.0):
    """Error of the polarizability in % for this number of slow sweeps at each of three powers, at a waist of 25 µm."""
    names, matrix = information([Run(COMPLETE.with_(power=p, waist=25e-6), count, index) for p in POWERS])
    return 100 * errors(matrix, names)["alpha"]


def main():
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.6), width_ratios=(1.25, 1), layout="constrained")
    for component in COMPONENTS:
        a.axhline(1e-3 * (place(*component) - place(85, 3)), color=FAINT, lw=2.5)
    t = np.linspace(0, 5, 2001)
    phase = (t / 5 * 3) % 1
    a.plot(t, -2.8 + 8.6 * np.where(phase < 0.5, 2 * phase, 2 - 2 * phase), color=ORANGE)
    a.plot(t, 1e-3 * (-150 + 300 * np.abs((t / 3.5) % 2 - 1)), color=BLUE)
    a.text(0.32, -0.62, "slow, one line", color=BLUE)
    a.text(1.0, 5.55, "fast, all lines", color=ORANGE)
    hours = np.geomspace(0.1, 30, 30)
    slow = 3600 * hours / SWEEP_2025 / len(POWERS)
    each = 50.0 / (RANGE * PASSES / RECORD)  # s, time of a fast pass over 50 MHz
    fast = 3600 * hours / RECORD * PASSES * each / SWEEP_2025 / len(POWERS) * len(COMPONENTS)
    one, copies = error(1000.0), error(1000.0, 1.43)
    b.loglog(hours, one * (1000 / slow) ** 0.5, color=BLUE)
    b.loglog(hours, one * (1000 / fast) ** 0.5, color=ORANGE)
    b.loglog(hours, copies * (1000 / fast) ** 0.5, color=ORANGE, ls=(0, (4, 2)))
    b.axhline(0.6, color=MUTED, lw=0.8)
    b.text(0.78, 0.63, "instrumental imperfections", color=MUTED, va="bottom", size=7)
    b.text(0.12, 10.5, "fast", color=ORANGE)
    b.text(0.105, 2.3, "fast, with modulator", color=ORANGE, ha="left", va="top", size=7)
    b.text(0.12, 0.85, "slow", color=BLUE)
    a.set(xlim=(0, 5), ylim=(-3.2, 6.6), xlabel="time (s)", ylabel="detuning (GHz)")
    b.set(xlabel="recording time (hours)", ylabel="polarizability uncertainty (%)", ylim=(0.06, 16))
    for axis, ticks in ((b.xaxis, (0.1, 1, 10)), (b.yaxis, (0.1, 1, 10))):
        axis.set_major_locator(FixedLocator(ticks))
        axis.set_major_formatter("{x:g}")
    letter(a, "a")
    letter(b, "b")
    save(fig, "wiki_acquisition")


if __name__ == "__main__":
    main()
