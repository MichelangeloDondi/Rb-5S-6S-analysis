"""Symbols of the optical elements for the drawings of the layout. Lengths are in units of the drawing."""

from matplotlib.patches import Ellipse, FancyBboxPatch
from style import INK

GLOW = "#8f1d3f"  # the 795 nm light
GLASS = "#dbe8f7"
HALF = 0.24  # half of the width of the collimated beam


def arrow(ax, start, end, color=INK, lw=1.2, **options):
    ax.annotate(
        "",
        end,
        start,
        arrowprops={
            "arrowstyle": "-|>,head_width=0.18,head_length=0.35",
            "color": color,
            "lw": lw,
            "shrinkA": 0,
            "shrinkB": 0,
        },
        **options,
    )


def text(ax, x, y, words, **options):
    ax.text(x, y, words, **{"size": 7, "linespacing": 1.15, "zorder": 6, "ha": "center", "va": "center", **options})


def box(ax, x, y, width, height, words="", **options):
    """A rectangle with round corners, given by its left edge and the height of its center."""
    ax.add_patch(
        FancyBboxPatch(
            (x, y - 0.5 * height),
            width,
            height,
            boxstyle="round,pad=0,rounding_size=0.08",
            **{"fc": "white", "ec": INK, "lw": 0.9, "zorder": 3, **options},
        )
    )
    if words:
        text(ax, x + 0.5 * width, y, words)


def lens(ax, x, y=0.0, height=1.5, lying=False):
    size = (height, 0.16) if lying else (0.16, height)
    ax.add_patch(Ellipse((x, y), *size, fc=GLASS, ec=INK, lw=0.8, zorder=4))


def cell(ax, x, width=1.9, height=1.0):
    """The heated cell, centered at x."""
    ax.add_patch(
        FancyBboxPatch(
            (x - 0.5 * width, -0.5 * height),
            width,
            height,
            boxstyle="round,pad=0,rounding_size=0.12",
            fc="#f3e9d8",
            ec=INK,
            lw=0.9,
            alpha=0.75,
            zorder=1,
        )
    )
