"""Fig. 1. The optical layout, the transition and two photographs of the experiment."""

import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from optics import GLOW, arrow
from layout import setup
from style import FOLDER, INK, LIGHT, MUTED, WIDTH, save

PHOTO = FOLDER.parent / "docs" / "photographs" / "2025-07-29_setup_from_the_front.jpg"
CELL = FOLDER.parent / "docs" / "photographs" / "2025-07-01_cell_in_copper_block.jpg"
CROP = (330, 1530, 20, 1200)  # left, right, top and bottom of the part of the cell that is shown, in pixels


def levels(ax):
    """Energy levels, with the energy in units of 1000 cm^-1."""
    s5, p12, p32, s6 = 0.0, 12.58, 14.0, 20.13  # 5P3/2 is drawn higher than its 12.82
    for x0, x1, y in ((0.0, 1.5, s5), (0.0, 1.5, s6), (1.8, 2.5, p12), (3.0, 3.7, p32)):
        ax.plot([x0, x1], [y, y], color=INK, lw=1.8, solid_capstyle="butt")
    ax.text(0.0, s6 + 0.5, "6S$_{1/2}$", va="bottom")
    ax.text(0.0, s5 - 0.5, "5S$_{1/2}$", va="top")
    ax.text(1.74, p12 - 0.1, "5P$_{1/2}$", va="center", ha="right")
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


def photograph(ax):
    """The setup from the front of the table, with the path of the 993 nm light."""
    ax.imshow(mpimg.imread(PHOTO), interpolation="lanczos")
    ax.set(xticks=[], yticks=[])
    for s in ax.spines.values():
        s.set_visible(False)
    label = {
        "color": "white",
        "size": 6.5,
        "ha": "center",
        "va": "center",
        "linespacing": 1.1,
        "bbox": {"boxstyle": "round,pad=0.22", "fc": "black", "alpha": 0.68, "ec": "none"},
    }
    line = {"arrowstyle": "-", "color": "white", "lw": 0.8}
    ax.plot([1173, 707, 766], [1055, 1082, 600], color="#ff5a50", lw=1.4, solid_joinstyle="round")
    for words, point, place in (
        ("vapor cell\nin its oven", (640, 420), (440, 700)),
        ("photomultiplier", (1000, 520), (1130, 395)),
        ("lens", (745, 805), (930, 770)),
        ("modulator", (735, 905), (970, 890)),
        ("polarizer\nand λ/2", (680, 985), (450, 960)),
        ("mirrors", (690, 1110), (900, 1290)),
        ("temperature\ncontroller", (270, 350), (270, 135)),
    ):
        ax.annotate(words, point, place, arrowprops=line, **label)
    ax.annotate("", (1165, 1075), (905, 1262), arrowprops=line)


def cell_photograph(ax):
    """The cell in its copper block, before the block was wrapped."""
    left, right, top, bottom = CROP
    ax.imshow(mpimg.imread(CELL), interpolation="lanczos")
    ax.set(xlim=(left, right), ylim=(bottom, top), xticks=[], yticks=[])
    for s in ax.spines.values():
        s.set_visible(False)


def main():
    fig = plt.figure(figsize=(WIDTH, 5.0))
    axes = {
        "a": fig.add_axes((0.0, 0.515, 1.0, 0.47)),
        "b": fig.add_axes((0.005, 0.0, 0.27, 0.47)),
        "c": fig.add_axes((0.31, 0.0, 0.335, 0.47)),
        "d": fig.add_axes((0.66, 0.0, 0.335, 0.47)),
    }
    setup(axes["a"])
    levels(axes["b"])
    photograph(axes["c"])
    cell_photograph(axes["d"])
    for name, x, y in (("a", 0.002, 0.97), ("b", 0.002, 0.485), ("c", 0.31, 0.485), ("d", 0.66, 0.485)):
        fig.text(x, y, name, weight="bold", size=9.5)
    save(fig, "experiment")


if __name__ == "__main__":
    main()
