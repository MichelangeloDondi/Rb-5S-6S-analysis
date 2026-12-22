"""The apparatus of 2025 with the model of every part."""

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from optics import (
    GLASS,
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
from style import INK, LIGHT, MUTED, WIDTH, save


def main():
    fig = plt.figure(figsize=(WIDTH, 3.0))
    ax = fig.add_axes((0, 0, 1, 1))
    first, focus, second, end = 10.0, 12.0, 14.0, 15.75
    beam(ax, [(1.9, HALF), (first, HALF), (focus, 0.03), (second, HALF), (end, HALF)])
    box(ax, 0.0, 0, 2.0, 1.24, "Ti:sapphire\nlaser")
    power_control(ax, 2.95)
    isolator(ax, 5.1)
    modulator(ax, 7.1)
    lens(ax, first)
    cell(ax, focus, 2.2)
    lens(ax, second)
    mirror(ax, end)
    collection(ax, focus)
    box(ax, 7.5, 1.995, 2.0, 0.55, "amplifier")
    box(ax, 4.2, 1.995, 2.0, 0.55, "oscilloscope")
    ax.plot([9.5, focus - 1.1], [1.995, 1.995], color=INK, lw=0.8, zorder=2)
    ax.plot([6.2, 7.5], [1.995, 1.995], color=INK, lw=0.8, zorder=2)
    # generator of the modulator, pump and wavemeter of the laser
    box(ax, 6.7, -2.9, 2.0, 0.55, "generator")
    ax.plot([7.7, 7.7], [-0.55, -0.78], color=INK, lw=0.8, zorder=2)
    ax.plot([7.7, 7.7], [-2.2, -2.62], color=INK, lw=0.8, zorder=2)
    box(ax, 0.0, -2.9, 2.0, 0.55, "pump laser")
    ax.plot([1.0, 1.0], [-1.75, -2.62], color=INK, lw=0.8, zorder=2)
    box(ax, 0.0, 1.995, 2.0, 0.55, "wavemeter")
    ax.plot([1.0, 1.0], [0.62, 1.72], color=INK, lw=0.8, zorder=2)
    arrow(ax, (4.25, 0), (5.0, 0), LIGHT, 1.0, zorder=5)
    arrow(ax, (14.5, 0.12), (15.2, 0.12), LIGHT, 1.0, zorder=5)
    arrow(ax, (15.2, -0.12), (14.5, -0.12), LIGHT, 1.0, zorder=5)
    for x in (6.3, 6.62):
        ax.add_patch(Rectangle((x, -0.5), 0.1, 1.0, fc=GLASS, ec=INK, lw=0.8, zorder=4))
    text(ax, 6.51, 0.95, "polarizer,\nhalf-wave plate")

    names = (
        (3.55, "half-wave plate,\npolarizing cube", ""),
        (5.52, "isolator", "Isowave\nI-98T-5L"),
        (7.7, "modulator, 3 mm bore", "Photonics Technologies\nEOM-02-12.5-V"),
        (first, "lens", "f = 150 mm"),
        (focus, "vapor cell in copper", "25 mm × 100 mm\n4 thermocouples"),
        (second, "lens", "f = 150 mm"),
        (end + 0.08, "mirror", ""),
    )
    for x, name, model in names:
        text(ax, x, -0.85, name, va="top")
        lines = name.count("\n") + 1
        text(ax, x, -0.85 - 0.42 * lines, model, va="top", color=MUTED, size=6.5)
    text(ax, 1.0, -0.85, "M Squared SolsTiS\n993 nm", va="top", color=MUTED, size=6.5)
    text(ax, 1.0, -3.3, "Coherent Verdi V-18\n18.5 W", va="top", color=MUTED, size=6.5)
    text(ax, 1.0, 2.4, "HighFinesse WS8", va="bottom", color=MUTED, size=6.5)
    text(ax, 5.2, 2.4, "Agilent DSO-X 3054A", va="bottom", color=MUTED, size=6.5)
    text(ax, 8.5, 2.4, "10$^{6}$ V/A", va="bottom", color=MUTED, size=6.5)
    text(ax, focus, 2.4, "Hamamatsu R636-10 in Thorlabs PXT1/M", va="bottom", color=MUTED, size=6.5)
    text(ax, 7.7, -3.3, "Tektronix AFG31021\n12.5 MHz, 10 V peak to peak", va="top", color=MUTED, size=6.5)
    text(ax, focus + 0.62, 1.3, "795 nm filter", ha="left", color=GLOW)
    text(ax, focus + 0.62, 0.93, "lens, f = 18 mm", ha="left", color=GLOW)
    ax.set(xlim=(-0.15, 16.55), ylim=(-4.2, 2.95), aspect="equal")
    ax.axis("off")
    save(fig, "apparatus")


if __name__ == "__main__":
    main()
