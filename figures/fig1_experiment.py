"""Fig. 1. The transition, the optical layout and a photograph of the experiment."""

import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from optics import (
    GLOW,
    HALF,
    arrow,
    beam,
    box,
    cell,
    collection,
    isolator,
    lens,
    mirror,
    modulator,
    power_control,
    text,
)
from style import FOLDER, INK, LIGHT, MUTED, WIDTH, save

PHOTO = FOLDER.parent / "docs" / "photographs" / "2025-07-18_detection_region.jpg"
CROP = (575, 1435, 441, 801)  # left, right, top and bottom of the part that is shown, in pixels


def levels(ax):
    """Energy levels, with the energy in units of 1000 cm^-1."""
    s5, p12, p32, s6 = 0.0, 12.58, 14.0, 20.13  # 5P3/2 is drawn higher than its 12.82
    for x0, x1, y in ((0.0, 1.5, s5), (0.0, 1.5, s6), (1.8, 2.5, p12), (3.0, 3.7, p32)):
        ax.plot([x0, x1], [y, y], color=INK, lw=1.8, solid_capstyle="butt")
    ax.text(0.0, s6 + 0.5, "6S$_{1/2}$", va="bottom")
    ax.text(0.0, s5 - 0.5, "5S$_{1/2}$", va="top")
    ax.text(2.56, p12, "5P$_{1/2}$", va="center")
    ax.text(3.35, p32 + 0.45, "5P$_{3/2}$", va="bottom", ha="left")
    ax.plot([0.0, 0.95], [s6 / 2] * 2, color=MUTED, lw=0.8, ls=(0, (4, 3)))
    arrow(ax, (0.35, s5), (0.35, s6 / 2), LIGHT, 2.0)
    arrow(ax, (0.6, s6 / 2), (0.6, s6), LIGHT, 2.0)
    ax.text(0.24, s6 / 4, "993 nm", color=LIGHT, rotation=90, ha="right", va="center")
    ax.text(0.49, 3 * s6 / 4, "993 nm", color=LIGHT, rotation=90, ha="right", va="center")
    arrow(ax, (1.1, s6), (1.98, p12), MUTED, 0.9)
    arrow(ax, (1.35, s6), (3.2, p32), MUTED, 0.9)
    ax.text(1.42, 15.6, "1.32 µm", color=MUTED, ha="right", va="center", size=7)
    ax.text(2.45, 17.7, "1.37 µm", color=MUTED, ha="left", va="center", size=7)
    arrow(ax, (2.1, p12), (1.2, s5), GLOW, 1.8)
    arrow(ax, (3.3, p32), (1.42, s5), MUTED, 0.9)
    ax.text(1.42, 6.6, "795 nm\ndetected", color=GLOW, ha="right", va="center", linespacing=1.1)
    ax.text(2.5, 6.6, "780 nm", color=MUTED, ha="left", va="center", size=7)
    ax.set(xlim=(-0.05, 4.15), ylim=(-2.2, 22.3))
    ax.axis("off")


def layout(ax):
    """Path of the drive beam from the laser to the retroreflecting mirror, drawn along a straight line."""
    first, focus, second, end = 7.55, 9.25, 10.95, 12.25
    beam(ax, [(1.6, HALF), (first, HALF), (focus, 0.03), (second, HALF), (end, HALF)])
    box(ax, 0.0, 0, 1.7, 1.24, "Ti:sapphire\nlaser")
    power_control(ax, 2.2)
    isolator(ax, 3.95)
    modulator(ax, 5.4)
    lens(ax, first)
    cell(ax, focus)
    lens(ax, second)
    mirror(ax, end)
    collection(ax, focus)
    for x, words in (
        (2.73, "power\ncontrol"),
        (4.37, "isolator"),
        (6.0, "modulator\n12.5 MHz"),
        (first, "150 mm\nlens"),
        (focus, "Rb vapor cell\n70 to 130 °C"),
        (second, "150 mm\nlens"),
        (end + 0.08, "mirror"),
    ):
        text(ax, x, -0.85, words, va="top")
    text(ax, focus + 0.62, 1.12, "lens and 795 nm filter", ha="left", color=GLOW)
    box(ax, 5.05, 1.995, 1.9, 0.55, "oscilloscope")
    ax.plot([6.95, focus - 1.1], [1.995, 1.995], color=INK, lw=0.8, zorder=2)
    arrow(ax, (3.38, 0), (3.86, 0), LIGHT, 1.0, zorder=5)
    arrow(ax, (second + 0.35, 0.12), (second + 0.95, 0.12), LIGHT, 1.0, zorder=5)
    arrow(ax, (second + 0.95, -0.12), (second + 0.35, -0.12), LIGHT, 1.0, zorder=5)
    ax.set(xlim=(-0.05, 12.75), ylim=(-1.75, 2.35), aspect="equal")
    ax.axis("off")


def photograph(ax):
    left, right, top, bottom = CROP
    ax.imshow(mpimg.imread(PHOTO), extent=(0, 1600, 1200, 0), interpolation="lanczos")
    ax.set(xlim=(left, right), ylim=(bottom, top), xticks=[], yticks=[])
    for s in ax.spines.values():
        s.set_visible(False)
    label = {
        "color": "white",
        "size": 7,
        "ha": "center",
        "va": "center",
        "bbox": {"boxstyle": "round,pad=0.25", "fc": "black", "alpha": 0.65, "ec": "none"},
    }
    line = {"arrowstyle": "-", "color": "white", "lw": 0.9}
    ax.plot([612, 975], [606, 606], color="#ff5a50", lw=1.6)
    ax.plot([975, 1383], [606, 611], color="#ff5a50", lw=1.6, ls=(0, (3, 2)))
    ax.text(870, 575, "993 nm beam", **label)
    for words, point, place in (
        ("modulator", (735, 625), (700, 760)),
        ("lens", (826, 625), (815, 760)),
        ("vapor cell in its oven", (1110, 540), (1010, 470)),
        ("photomultiplier", (1060, 745), (930, 770)),
        ("mirror", (1375, 630), (1350, 740)),
    ):
        ax.annotate(words, point, place, arrowprops=line, **label)


def main():
    fig = plt.figure(figsize=(WIDTH, 3.75))
    axes = {
        "a": fig.add_axes((0.0, 0.0, 0.31, 0.93)),
        "b": fig.add_axes((0.335, 0.555, 0.665, 0.4)),
        "c": fig.add_axes((0.335, 0.0, 0.665, 0.52)),
    }
    levels(axes["a"])
    layout(axes["b"])
    photograph(axes["c"])
    for name, x, y in (("a", 0.002, 0.955), ("b", 0.335, 0.955), ("c", 0.335, 0.535)):
        fig.text(x, y, name, weight="bold", size=9.5)
    save(fig, "fig1_experiment")


if __name__ == "__main__":
    main()
