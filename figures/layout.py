"""The optical setup of 2025, drawn once for every figure that shows it.

The order of the parts is that of the author: laser, optical isolator, half-wave plate and polarizing beam splitter,
whose other output feeds the nanofiber experiment, mirror, polarizer, second half-wave plate, modulator,
lens, cell, lens, mirror. The lens and the 795 nm filter stand in one tube on the photomultiplier, and an
amplifier follows it.
"""

from matplotlib.patches import Polygon, Rectangle
from optics import GLASS, GLOW, HALF, arrow, box, cell, lens, text
from style import INK, LIGHT, MUTED

TOP, LOW = 4.35, 1.15  # heights of the row of the cell and of the row of the laser
SPLIT, FIRST, FOCUS, SECOND, END = 1.3, 7.25, 10.0, 12.75, 15.35


def plate(ax, x, y, color=GLASS, height=1.0):
    ax.add_patch(Rectangle((x - 0.06, y - 0.5 * height), 0.12, height, fc=color, ec=INK, lw=0.8, zorder=4))


def splitter(ax, x, y, size=0.8):
    s = 0.5 * size
    ax.add_patch(Rectangle((x - s, y - s), size, size, fc="#eef3fa", ec=INK, lw=0.8, zorder=4, alpha=0.9))
    ax.plot([x - s, x + s], [y + s, y - s], color=INK, lw=0.8, zorder=5)


def fold(ax, x, y, size=0.62):
    """A mirror at 45 degrees that sends light from below to the right."""
    ax.plot([x - size, x + size], [y - size, y + size], color=INK, lw=2.6, solid_capstyle="butt", zorder=4)


def setup(ax, models=False):
    small = {"color": MUTED, "size": 6.5}
    # the light from the laser to the first lens, in one piece, and the part that the splitter lets through
    h = HALF
    path = [
        (5.4, LOW - h),
        (SPLIT + h, LOW - h),
        (SPLIT - h, LOW + h),
        (SPLIT - h, TOP - h),
        (SPLIT + h, TOP + h),
        (FIRST, TOP + h),
        (FIRST, TOP - h),
        (SPLIT + h, TOP - h),
        (SPLIT + h, LOW + h),
        (5.4, LOW + h),
    ]
    ax.add_patch(Polygon(path, fc=LIGHT, ec="none", alpha=0.42, zorder=2))
    through = [(SPLIT + h, LOW - h), (-0.75, LOW - h), (-0.75, LOW + h), (SPLIT - h, LOW + h)]
    ax.add_patch(Polygon(through, fc=LIGHT, ec="none", alpha=0.2, zorder=2))
    box(ax, 5.35, LOW, 2.25, 1.25, "Ti:sapphire\nlaser, 993 nm")
    box(ax, 3.5, LOW, 1.15, 0.86)
    arrow(ax, (4.45, LOW), (3.7, LOW), INK, 1.0, zorder=5)
    text(ax, 4.07, LOW + 0.72, "optical isolator")
    plate(ax, 2.6, LOW)
    text(ax, 2.6, LOW + 0.72, "λ/2")
    splitter(ax, SPLIT, LOW)
    text(ax, SPLIT + 0.05, LOW - 0.68, "polarizing\nbeam splitter", va="top")
    arrow(ax, (-0.05, LOW), (-0.95, LOW), LIGHT, 1.0, zorder=5)
    text(ax, -0.98, LOW - 0.42, "to the nanofiber\nexperiment", va="top", ha="center")
    # the row of the cell, from left to right and back
    beam_at(ax, [(FIRST, HALF), (FOCUS, 0.03), (SECOND, HALF), (END, HALF)], TOP)
    fold(ax, SPLIT, TOP)
    text(ax, SPLIT - 0.75, TOP + 0.25, "mirror", ha="right")
    plate(ax, 2.45, TOP, color="#b9b8b2")
    text(ax, 2.55, TOP + 0.9, "polarizer")
    plate(ax, 3.45, TOP)
    text(ax, 3.45, TOP + 0.9, "λ/2")
    if not models:
        text(ax, 3.45, TOP - 0.72, "adjusts the\nsidebands", va="top", **small)
        text(ax, 2.6, LOW - 0.68, "sets the\npower", va="top", **small)
    box(ax, 4.25, TOP, 1.75, 1.15)
    ax.add_patch(Rectangle((4.25, TOP - HALF), 1.75, 2 * HALF, fc=LIGHT, alpha=0.42, ec="none", zorder=4))
    for y in (-HALF - 0.05, HALF + 0.05):
        ax.plot([4.25, 6.0], [TOP + y] * 2, color=INK, lw=0.7, zorder=5)
    text(ax, 5.12, TOP + 0.98, "modulator\n12.5 MHz")
    lens(ax, FIRST, TOP)
    text(ax, FIRST, TOP + 1.18, "lens\n150 mm")
    cell_at(ax, FOCUS, TOP, 2.7, 1.15)
    text(ax, FOCUS, TOP + 0.98, "Rb vapor cell in its oven\n70 to 130 °C")
    lens(ax, SECOND, TOP)
    text(ax, SECOND, TOP + 1.18, "lens\n150 mm")
    ax.add_patch(Rectangle((END, TOP - 0.6), 0.16, 1.2, fc=INK, ec=INK, zorder=4))
    text(ax, END + 0.08, TOP + 0.85, "mirror")
    arrow(ax, (1.55, TOP), (2.2, TOP), LIGHT, 1.0, zorder=5)
    arrow(ax, (SPLIT, 1.85), (SPLIT, 2.55), LIGHT, 1.0, zorder=5)
    arrow(ax, (SECOND + 0.75, TOP + 0.12), (SECOND + 1.55, TOP + 0.12), LIGHT, 1.0, zorder=5)
    arrow(ax, (SECOND + 1.55, TOP - 0.12), (SECOND + 0.75, TOP - 0.12), LIGHT, 1.0, zorder=5)
    # the detection: lens and filter in one tube, screwed to the photomultiplier
    ax.add_patch(
        Polygon(
            [(FOCUS, TOP - 0.05), (FOCUS - 0.4, 2.95), (FOCUS - 0.12, 1.75), (FOCUS + 0.12, 1.75), (FOCUS + 0.4, 2.95)],
            fc=GLOW,
            alpha=0.3,
            ec="none",
            zorder=2,
        )
    )
    ax.add_patch(Rectangle((FOCUS - 0.62, 1.75), 1.24, 1.5, fc="#f1f0ec", ec=INK, lw=0.9, zorder=1))
    lens(ax, FOCUS, 2.95, 1.05, lying=True)
    ax.add_patch(Rectangle((FOCUS - 0.52, 2.42), 1.04, 0.13, fc=GLOW, ec=INK, lw=0.6, zorder=4))
    box(ax, FOCUS - 1.25, 1.4, 2.5, 0.7, "photomultiplier")
    text(ax, FOCUS + 0.78, 2.95, "lens, 18 mm", ha="left", color=GLOW)
    text(ax, FOCUS + 0.78, 2.48, "795 nm filter", ha="left", color=GLOW)
    text(ax, FOCUS - 0.78, 2.7, "in one tube", ha="right", color=MUTED)
    box(ax, 12.0, 1.4, 1.75, 0.9, "amplifier\n10$^{6}$ V/A")
    box(ax, 14.5, 1.4, 1.9, 0.9, "oscilloscope")
    for x0, x1 in ((FOCUS + 1.25, 12.0), (13.75, 14.5)):
        ax.plot([x0, x1], [1.4, 1.4], color=INK, lw=0.8, zorder=2)
    low = -0.35
    if models:
        low = -0.55
        text(ax, 6.48, LOW - 0.75, "M Squared SolsTiS\npumped by a Verdi V-18", va="top", **small)
        text(ax, 4.07, LOW - 0.6, "Isowave\nI-98T-5L", va="top", **small)
        text(ax, 4.68, TOP - 0.7, "EOM-02-12.5-V\n3 mm bore", va="top", **{**small, "ha": "left"})
        box(ax, 4.15, 2.55, 1.95, 0.5, "generator")
        ax.plot([4.5, 4.5], [2.8, TOP - 0.575], color=INK, lw=0.7, zorder=2)
        text(ax, FOCUS, 0.92, "Hamamatsu R636-10\nin Thorlabs PXT1/M", va="top", **small)
        text(ax, 15.45, 0.82, "Agilent\nDSO-X 3054A", va="top", **small)
        box(ax, 13.45, TOP - 1.35, 1.55, 0.5, "power meter", ls=(0, (3, 2)))
        ax.plot([14.22, 14.22], [TOP - 1.1, TOP - HALF], color=INK, lw=0.7, ls=(0, (3, 2)), zorder=2)
        box(ax, 6.25, 2.55, 1.5, 0.5, "wavemeter")
        ax.plot([7.0, 7.0], [LOW + 0.63, 2.3], color=INK, lw=0.7, zorder=2)
        text(ax, 7.15, 2.9, "HighFinesse WS8", va="bottom", **small)
    ax.set(xlim=(-2.05, 16.55), ylim=(low, 6.05), aspect="equal")
    ax.axis("off")


def beam_at(ax, points, y):
    """A focused beam at the height y, from a list of (x, half width)."""
    edge = [(x, y + h) for x, h in points] + [(x, y - h) for x, h in reversed(points)]
    ax.add_patch(Polygon(edge, fc=LIGHT, ec="none", alpha=0.42, zorder=2))


def cell_at(ax, x, y, width, height):
    before = len(ax.patches)
    cell(ax, x, width, height)
    for p in ax.patches[before:]:
        p.set_y(y - 0.5 * height)
