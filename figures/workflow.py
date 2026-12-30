"""The seven steps of the analysis, their results, and the modules of the library that they use."""

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from style import BLUE, GREEN, INK, MUTED, ORANGE, WIDTH, save

#: Center (x, y), color, title, result and modules of each step
STEPS = {
    1: ((2.9, 4.3), BLUE, "1  Frequency calibration", "sweep rate of each block", "calibration, noise"),
    2: ((5.5, 4.3), BLUE, "2  Line fits", "widths in 32 conditions", "beam, line, fit, campaign"),
    3: ((8.1, 4.3), BLUE, "3  Self-broadening", "coefficient and uncertainty", "density, light_shift"),
    4: ((5.5, 2.5), ORANGE, "4  Twin recovery", "test of the analysis", "twin"),
    5: ((8.1, 2.5), ORANGE, "5  Campaign forecast", "design of the next campaign", "twin"),
    6: ((5.5, 0.7), GREEN, "6  Polarizability", "light shift, magic wavelengths", "polarizability, matrix_elements"),
    7: ((8.1, 0.7), GREEN, "7  Collision theory", "theoretical coefficient", "collisions"),
}
SIZE = (2.2, 1.2)


def box(ax, center, color, title, result, modules):
    x, y = center[0] - 0.5 * SIZE[0], center[1] - 0.5 * SIZE[1]
    style = "round,pad=0,rounding_size=0.1"
    ax.add_patch(FancyBboxPatch((x, y), *SIZE, boxstyle=style, fc="white", ec=color, lw=1.3, zorder=3))
    ax.text(center[0], center[1] + 0.32, title, ha="center", va="center", weight="bold", size=7.5, zorder=4)
    ax.text(center[0], center[1] + 0.0, result, ha="center", va="center", size=7.2, zorder=4)
    ax.text(center[0], center[1] - 0.33, modules, ha="center", va="center", size=6.5, color=MUTED, zorder=4)


def arrow(ax, start, end, **options):
    look = {"arrowstyle": "-|>,head_width=0.18,head_length=0.35", "color": MUTED, "lw": 1.1, "shrinkA": 0, "shrinkB": 0}
    ax.annotate("", end, start, arrowprops=look | options)


def main():
    fig = plt.figure(figsize=(WIDTH, 3.35))
    ax = fig.add_axes((0, 0, 1, 1))
    for step in STEPS.values():
        box(ax, *step)
    half, tall = 0.5 * SIZE[0], 0.5 * SIZE[1]
    ax.text(0.72, 4.3, "raw traces\n(on request)", ha="center", va="center", linespacing=1.2, color=INK)
    arrow(ax, (1.35, 4.3), (2.9 - half, 4.3))
    arrow(ax, (2.9 + half, 4.3), (5.5 - half, 4.3))
    arrow(ax, (5.5 + half, 4.3), (8.1 - half, 4.3))
    arrow(ax, (5.5, 4.3 - tall), (5.5, 2.5 + tall))
    arrow(ax, (5.5 + half, 2.5), (8.1 - half, 2.5))
    # the theory is compared with the measured coefficient
    ax.plot([8.1 + half, 9.55, 9.55], [0.7, 0.7, 4.3], color=MUTED, lw=1.1, zorder=1)
    arrow(ax, (9.55, 4.3), (8.1 + half, 4.3))
    for y, words, color in ((4.3, None, BLUE), (2.5, "digital twin", ORANGE), (0.7, "atomic physics", GREEN)):
        if words:
            ax.text(4.2, y, words, ha="right", va="center", color=color, weight="bold")
    ax.text(2.9, 4.3 + tall + 0.12, "measured data", ha="center", va="bottom", color=BLUE, weight="bold")
    ax.set(xlim=(0, 9.75), ylim=(-0.05, 5.3))
    ax.axis("off")
    save(fig, "workflow")


if __name__ == "__main__":
    main()
