"""Symbols of the optical elements for the drawings of the layout. Lengths are in units of the drawing."""

from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle
from style import INK, LIGHT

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


def beam(ax, points, color=LIGHT, alpha=0.42, zorder=2):
    """A beam along the horizontal axis, from a list of (x, half width)."""
    ax.add_patch(
        Polygon(
            [(x, h) for x, h in points] + [(x, -h) for x, h in reversed(points)],
            fc=color,
            ec="none",
            alpha=alpha,
            zorder=zorder,
        )
    )


def lens(ax, x, y=0.0, height=1.5, lying=False):
    size = (height, 0.16) if lying else (0.16, height)
    ax.add_patch(Ellipse((x, y), *size, fc=GLASS, ec=INK, lw=0.8, zorder=4))


def mirror(ax, x):
    ax.add_patch(Rectangle((x, -0.6), 0.16, 1.2, fc=INK, ec=INK, zorder=4))


def power_control(ax, x):
    """A half-wave plate and a polarizing beam splitter."""
    ax.add_patch(Rectangle((x, -0.5), 0.1, 1.0, fc=GLASS, ec=INK, lw=0.8, zorder=4))
    ax.add_patch(Rectangle((x + 0.35, -0.36), 0.72, 0.72, fc="#eef3fa", ec=INK, lw=0.8, zorder=4))
    ax.plot([x + 0.35, x + 1.07], [-0.36, 0.36], color=INK, lw=0.8, zorder=5)


def isolator(ax, x):
    box(ax, x, 0, 0.85, 0.84)
    arrow(ax, (x + 0.13, 0), (x + 0.72, 0), INK, 1.0, zorder=5)


def modulator(ax, x, width=1.2):
    box(ax, x, 0, width, 1.1)
    ax.add_patch(Rectangle((x, -HALF), width, 2 * HALF, fc=LIGHT, alpha=0.42, ec="none", zorder=4))
    for y in (-HALF - 0.05, HALF + 0.05):
        ax.plot([x, x + width], [y, y], color=INK, lw=0.7, zorder=5)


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


def collection(ax, x):
    """Lens, filter and photomultiplier above the focus at x."""
    ax.add_patch(
        Polygon(
            [(x, 0.05), (x - 0.33, 0.95), (x - 0.3, 1.33), (x, 1.72), (x + 0.3, 1.33), (x + 0.33, 0.95)],
            fc=GLOW,
            alpha=0.3,
            ec="none",
            zorder=2,
        )
    )
    lens(ax, x, 0.95, 0.95, lying=True)
    ax.add_patch(Rectangle((x - 0.45, 1.25), 0.9, 0.09, fc=GLOW, ec=INK, lw=0.6, zorder=4))
    box(ax, x - 1.1, 1.995, 2.2, 0.55, "photomultiplier")
