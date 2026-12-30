"""The experiment and its digital twin side by side: both give sweeps, and the sweeps go through the same analysis."""

import matplotlib.pyplot as plt
import numpy as np
from optics import arrow, box, text
from style import BLUE, GREEN, INK, MUTED, ORANGE, WIDTH, save

from rb5s6s.calibration import sweep_rates
from rb5s6s.noise import signal_level
from rb5s6s.traces import groups, load_trace
from rb5s6s.twin import Truth, settings_2025, simulate

CONDITION = ("4192", 130, 225)


def measured_sweep():
    (series, peak, temperature, *_), rows = next(
        (key, rows) for key, rows in groups("line").items() if (key[1], key[2], key[3]) == CONDITION
    )
    t, v = load_trace(rows[0])
    return t * sweep_rates()[series, peak, temperature][0], v


def simulated_sweep():
    setting = next(s for s in settings_2025() if s.key == CONDITION)
    x, v, _ = simulate([setting], Truth(), np.random.default_rng(1))[0].traces[0]
    return x, v


def main():
    fig = plt.figure(figsize=(WIDTH, 2.9))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(0, 14), ylim=(0, 5.8))
    ax.axis("off")
    rows = (
        (4.2, BLUE, "Experiment", "atoms cross\nthe laser beam", "photomultiplier\nand oscilloscope", measured_sweep()),
        (
            1.55,
            ORANGE,
            "Digital twin",
            "sum over the\natomic trajectories",
            "noise and errors of\nthe frequency axis",
            simulated_sweep(),
        ),
    )
    for y, color, name, first, second, (x, v) in rows:
        text(ax, 0.1, y + 1.05, name, color=color, weight="bold", size=9, ha="left")
        box(ax, 0.1, y, 2.35, 1.15, first, ec=color, lw=1.2)
        arrow(ax, (2.45, y), (2.9, y), MUTED)
        box(ax, 2.9, y, 2.45, 1.15, second, ec=color, lw=1.2)
        arrow(ax, (5.35, y), (5.8, y), MUTED)
        inset = ax.inset_axes((5.95, y - 0.85, 2.6, 1.95), transform=ax.transData)
        inset.plot(x - x[np.argmax(signal_level(v))], v, ".", ms=1.2, color=color, alpha=0.6)
        inset.set(xlim=(-17, 17), ylim=(-0.4, 4.9), xticks=(-10, 0, 10), yticks=[])
        inset.spines["left"].set_visible(False)
        inset.tick_params(labelsize=6.5, length=2)
        arrow(ax, (8.65, y), (9.2, y), MUTED)
    text(ax, 7.25, 0.0, "detuning (MHz)", size=6.5, va="bottom")
    box(ax, 9.2, 2.88, 1.95, 3.9, "noise model\nand\njoint fit", ec=GREEN, lw=1.4)
    for y, words in (
        (4.2, "coefficient\nwith uncertainty"),
        (1.55, "recovered value,\ncompared with\nthe injected one"),
    ):
        arrow(ax, (11.15, y), (11.65, y), MUTED)
        text(ax, 11.75, y, words, ha="left", color=INK, size=7.5)
    save(fig, "wiki_twin")


if __name__ == "__main__":
    main()
