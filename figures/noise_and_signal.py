"""Noise against signal, height of the lines against the power, and the mean residual. Needs the raw traces."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, COLOR, INK, MARKER, MUTED, ORDER, WIDTH, letter, peak_label, save

from rb5s6s.campaign import fit_campaign, load_campaign
from rb5s6s.line import Lines
from rb5s6s.noise import noise_against_signal
from rb5s6s.tables import read_table

BINS = np.arange(-18.0, 18.01, 0.5)


def main():
    records = load_campaign()
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(WIDTH, 2.55), width_ratios=(1.1, 1, 1.15), layout="constrained")
    fig.get_layout_engine().set(wspace=0.05)

    table = read_table("line_fits")
    for r in records:
        # The part of the variance above that of the baseline, where it is at least half as large as the latter
        level, variance = noise_against_signal([v for _, v, _ in r.traces])
        use = variance > 1.5 * r.noise[0]
        a.plot(
            level[use], variance[use] - r.noise[0], MARKER[r.key[0]], color=COLOR[r.key[0]], ms=3.2, alpha=0.8, mew=0
        )
    slope = np.median([r["noise_b"] for r in table])
    x = np.geomspace(1.5e-3, 5, 50)
    a.plot(x, slope * x, color=INK, lw=1.0)
    a.set(
        xscale="log",
        yscale="log",
        xlabel="signal (V)",
        ylabel="variance above the baseline (V²)",
        xlim=(1.5e-3, 6),
        ylim=(9e-7, 6e-3),
    )
    a.text(0.05, 0.95, f"{1e3 * slope:.2f} mV · signal", transform=a.transAxes, va="top")

    for peak in ORDER:
        rows = sorted(
            (r["power_mW"], r["height_V"]) for r in table if r["peak"] == float(peak) and r["temperature_C"] == 130
        )
        p, height = np.array(rows).T
        b.plot(p, height, MARKER[peak], color=COLOR[peak], ms=4.5, mec="white", mew=0.5, label=peak_label(peak))
        # The square law through the point of the highest power.
        grid = np.geomspace(20, 280, 20)
        b.plot(grid, height[-1] * (grid / p[-1]) ** 2, color=COLOR[peak], lw=0.9)
    b.set(
        xscale="log",
        yscale="log",
        xlabel="drive power (mW)",
        ylabel="height of the line (V)",
        xlim=(20, 280),
        ylim=(6e-3, 9),
        xticks=(25, 75, 125, 225),
        xticklabels=("25", "75", "125", "225"),
    )
    b.minorticks_off()
    b.legend(loc="lower right", handletextpad=0.1, borderaxespad=0.0, fontsize=6.8, labelspacing=0.3)

    lines, total, count = Lines(), np.zeros(BINS.size - 1), np.zeros(BINS.size - 1)
    for r in records:
        for t in fit_campaign([r], lines).traces.values():
            i = np.digitize(t["detuning"], BINS) - 1
            inside = (i >= 0) & (i < total.size)
            np.add.at(total, i[inside], t["residuals"][inside])
            np.add.at(count, i[inside], 1.0)
    center = 0.5 * (BINS[1:] + BINS[:-1])
    c.axhspan(-1, 1, color=MUTED, alpha=0.15, lw=0)
    c.axhline(0, color=MUTED, lw=0.6)
    c.plot(center, total / np.sqrt(count), "o", color=BLUE, ms=3.2, mec="white", mew=0.4)
    c.set(
        xlim=(-18, 18),
        ylim=(-6, 6),
        xlabel="detuning (MHz)",
        ylabel="mean residual / its standard error",
        xticks=(-10, 0, 10),
    )
    print("chi-squared of the mean residuals:", round(float(np.sum(total**2 / count)), 1), "for", total.size, "bins")
    for ax, name in zip((a, b, c), "abc"):
        letter(ax, name)
    save(fig, "noise_and_signal")


if __name__ == "__main__":
    main()
