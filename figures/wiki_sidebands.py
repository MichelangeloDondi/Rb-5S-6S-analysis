"""Modulation sidebands and a two-photon line: the light, the pairs of photons, and the replicas on both axes."""

import matplotlib.pyplot as plt
import numpy as np
from scipy.special import jv
from style import BLUE, INK, LIGHT, MUTED, WIDTH, letter, save

from rb5s6s.constants import MODULATION_MHZ
from rb5s6s.line import Lines, interpolate

DEPTH = 0.85  # modulation index of the light, close to that of the calibration sweeps of 2025
ORDERS = np.arange(-2, 3)
SHADE = {0: INK, 1: BLUE, 2: "#7fb0e8"}  # color of a replica by the size of its order


def name(k: int) -> str:
    """Order of a replica with its sign."""
    return f"{k:+d}".replace("-", "−") if k else "0"


def main():
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(WIDTH, 2.6), width_ratios=(1, 0.95, 1.35), layout="constrained")
    fig.get_layout_engine().set(wspace=0.05)

    for k in ORDERS:
        a.plot([k * MODULATION_MHZ] * 2, [0, jv(k, DEPTH) ** 2], color=LIGHT, lw=2.2, solid_capstyle="butt")
    y = 0.42
    a.annotate(
        "",
        (0, y),
        (MODULATION_MHZ, y),
        arrowprops={"arrowstyle": "<|-|>", "color": INK, "lw": 0.8, "shrinkA": 0, "shrinkB": 0},
    )
    a.text(0.5 * MODULATION_MHZ + 1.0, y + 0.02, "12.5", ha="left", va="bottom")
    a.set(
        xlim=(-32, 32),
        ylim=(0, 0.78),
        xticks=(-25, 0, 25),
        yticks=(0, 0.3, 0.6),
        xlabel="light: distance from\nthe carrier (MHz)",
        ylabel="fraction of the power",
    )

    # Every pair (m, n) of sidebands on a diagonal has the same sum and feeds the same replica.
    for k in ORDERS:
        color = SHADE[abs(k)]
        ends = [(m, k - m) for m in ORDERS if abs(k - m) <= 2]
        b.plot(*zip(ends[0], ends[-1]), color=color, lw=1.0, alpha=0.6, zorder=1)
        for m, n in ends:
            b.scatter(m, n, s=420 * abs(jv(m, DEPTH) * jv(n, DEPTH)), color=color, lw=0, zorder=2)
        edge = min(2, k + 2)
        b.text(edge + 0.32, k - edge - 0.28, name(k), color=color, ha="center", va="center", weight="bold")
    b.set(
        xlim=(-2.6, 2.75),
        ylim=(-2.75, 2.6),
        xticks=ORDERS,
        yticks=ORDERS,
        aspect="equal",
        xlabel="sideband of the\nforward photon",
        ylabel="sideband of the\nretroreflected photon",
    )

    profile = Lines()(130, 85).profile(0.2, 0.4)
    nu = np.linspace(-38, 38, 3000)  # of the two photons
    copies = {k: jv(k, 2 * DEPTH) ** 2 * interpolate(profile, nu - k * MODULATION_MHZ) for k in range(-3, 4)}
    total = sum(copies.values())
    top = total.max()
    for k in ORDERS:
        c.fill_between(nu / 2, 0, copies[k] / top, color=SHADE[abs(k)], alpha=0.35, lw=0)
    c.plot(nu / 2, total / top, color=INK, lw=1.1)
    for k in ORDERS:
        c.text(
            k * MODULATION_MHZ / 2,
            total[np.argmin(np.abs(nu - k * MODULATION_MHZ))] / top + 0.03,
            name(k),
            color=SHADE[abs(k)],
            ha="center",
            va="bottom",
            weight="bold",
        )
    ticks = ORDERS * MODULATION_MHZ
    c.set(
        xlim=(-19, 19),
        ylim=(0, 1.16),
        yticks=(0, 0.5, 1),
        xticks=ticks / 2,
        xlabel="detuning of the laser (MHz)",
        ylabel="signal",
    )
    c.set_xticklabels([f"{t:g}".replace("-", "−") for t in ticks / 2])
    upper = c.secondary_xaxis("top", functions=(lambda x: 2 * x, lambda x: x / 2))
    upper.set_xticks(ticks, [f"{t:g}".replace("-", "−") for t in ticks])
    upper.set_xlabel("detuning of the two photons (MHz)")
    upper.spines["top"].set_visible(True)
    c.axhline(0, color=MUTED, lw=0.6)
    letter(a, "a")
    letter(b, "b")
    letter(c, "c", x=-0.12, y=1.0, pad=14)
    save(fig, "wiki_sidebands")


if __name__ == "__main__":
    main()
