"""What the profiles of a campaign share in the joint fit, and what is free in each of them."""

import matplotlib.pyplot as plt
import numpy as np
from optics import box, text
from style import BLUE, GREEN, INK, MUTED, ORANGE, WIDTH, save

from rb5s6s.line import Lines, interpolate

CONDITIONS = ("130 °C, 225 mW", "130 °C, 25 mW", "70 °C, 225 mW")


def main():
    fig = plt.figure(figsize=(WIDTH, 3.3))
    ax = fig.add_axes((0, 0, 1, 1))
    centers = (5.0, 8.9, 12.8)
    top, middle, low = 5.55, 3.85, 1.75

    box(ax, centers[1] - 3.1, top, 6.2, 0.9, ec=BLUE, lw=1.3)
    text(ax, centers[1], top, "self-broadening coefficient\nand width at zero density", size=8)
    profile = Lines()(130, 85).profile(0.2, 0.4)
    profile = profile / profile.max()
    x = np.linspace(-16, 16, 150)
    rng = np.random.default_rng(3)
    for i, (center, name) in enumerate(zip(centers, CONDITIONS)):
        ax.plot([center, centers[1]], [middle + 0.45, top - 0.45], color=MUTED, lw=0.9, zorder=1)
        box(ax, center - 1.6, middle, 3.2, 0.9, ec=ORANGE, lw=1.3)
        text(ax, center, middle + 0.2, name, size=7.5, color=MUTED)
        text(ax, center, middle - 0.2, "laser linewidth", size=8)
        for j in range(3):
            left = center + 1.18 * (j - 1)
            ax.plot([left, center], [low + 0.8, middle - 0.45], color=MUTED, lw=0.7, zorder=1)
            height, shift, noise = (
                (1.0, 0.55, 0.75)[i] * rng.uniform(0.75, 1.0),
                rng.uniform(-3, 3),
                (0.03, 0.1, 0.05)[i],
            )
            v = height * interpolate(profile, x - shift)
            ax.plot(
                left + 0.031 * x, low - 0.55 + 1.05 * (v + noise * rng.normal(size=x.size)), ".", ms=1.0, color=GREEN
            )
            ax.plot(left + 0.031 * x, low - 0.55 + 1.05 * v, color=INK, lw=0.7)
    for y, words, number, color in (
        (top, "campaign", "1", BLUE),
        (middle, "condition", "32", ORANGE),
        (low, "sweep", "159", GREEN),
    ):
        text(ax, 0.25, y + 0.17, words, color=color, weight="bold", ha="left", size=8.5)
        text(ax, 0.25, y - 0.22, number, color=color, ha="left", size=8.5)
    text(ax, centers[1], 0.55, "height, center, background and scale of the frequency axis of each sweep", size=8)
    ax.set(xlim=(0, 14.9), ylim=(0.2, 6.15))
    ax.axis("off")
    save(fig, "wiki_joint_fit")


if __name__ == "__main__":
    main()
