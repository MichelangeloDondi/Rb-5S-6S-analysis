"""The proposed campaign: changes of the apparatus, one record of the frequency scan, and the schedule."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Rectangle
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
from scipy.special import jv
from style import BLUE, COLOR, INK, MUTED, WIDTH, peak_label, save

from rb5s6s.constants import MODULATION_MHZ, PEAKS
from rb5s6s.line import GRID, Line, Lines, interpolate

#: Magnetic dipole constants in MHz of 5S and 6S, the nuclear spin, and the isotope shift on the transition axis.
#: The values of 6S and the isotope shift are those of Ayachitula et al. (2024)
HYPERFINE = {85: (1011.911, 239.065, 2.5, 0.0), 87: (3417.341, 807.355, 1.5, 99.189)}
HEIGHTS = {"4192": 4.2, "4154": 2.7, "4207": 1.95, "4121": 1.0}  # V, measured in 2025 at 130 C and 225 mW
SPAN = (-3000.0, 4000.0)  # MHz, range of the scan on the transition axis
INDEX = 1.0  # modulation index of the two photons together


def center(peak: str) -> float:
    """Position of a component on the transition axis in MHz, from the center of gravity of the line of 85Rb."""
    a_ground, a_excited, spin, shift = HYPERFINE[PEAKS[peak]["isotope"]]
    f = PEAKS[peak]["F"]
    return shift + 0.5 * (a_excited - a_ground) * (f * (f + 1) - spin * (spin + 1) - 0.75)


def layout(ax):
    first, focus, second, end = 11.1, 13.0, 14.9, 16.4
    beam(ax, [(1.6, HALF), (7.05, HALF)])
    beam(ax, [(9.1, HALF), (first, HALF), (focus, 0.03), (second, HALF), (end, HALF)])
    box(ax, 0.0, 0, 1.7, 1.24, "Ti:sapphire\nlaser")
    power_control(ax, 2.2)
    isolator(ax, 3.95)
    modulator(ax, 5.4)
    # the fiber, with a coupler at each end
    for x in (6.95, 9.0):
        ax.add_patch(Rectangle((x, -0.35), 0.22, 0.7, fc=GLASS, ec=BLUE, lw=1.1, zorder=4))
    ax.plot([7.17, 9.0], [0, 0], color=BLUE, lw=1.6, zorder=3)
    for r in (0.42, 0.34, 0.26):
        ax.add_patch(Circle((8.08, 0.42), r, fc="none", ec=BLUE, lw=1.1, zorder=3))
    # mirror on a flip mount and camera for the profile of the beam
    ax.plot([10.0, 10.4], [-0.33, 0.33], color=BLUE, lw=2.0, zorder=5, ls=(0, (2, 1)))
    ax.plot([10.2, 10.2], [0.1, 1.55], color=BLUE, lw=1.0, ls=(0, (3, 2)), zorder=2)
    box(ax, 9.45, 1.85, 1.5, 0.55, "camera", ec=BLUE)
    lens(ax, first)
    cell(ax, focus)
    lens(ax, second)
    mirror(ax, end)
    collection(ax, focus)
    # weak beam along the cell, beside the drive beam. The vapor absorbs a part of it that depends on the density.
    enter, leave, side = focus - 1.35, focus + 1.35, -0.34
    ax.plot([enter, enter, leave, leave], [-1.9, side, side, -1.72], color=GLOW, lw=1.6, zorder=2)
    arrow(ax, (leave, -1.5), (leave, -1.95), GLOW, 1.4, zorder=2)
    for x, tilt in ((enter, 1), (leave, -1)):
        ax.plot([x - 0.13, x + 0.13], [side - 0.13 * tilt, side + 0.13 * tilt], color=BLUE, lw=2.0, zorder=5)
    box(ax, enter - 0.95, -2.2, 1.9, 0.6, "780 nm laser,\nweak beam", ec=BLUE)
    box(ax, leave - 0.72, -2.2, 1.44, 0.48, "photodiode", ec=BLUE)
    for x, words, color in (
        (8.08, "single-mode fiber", BLUE),
        (10.2, "beam profile", BLUE),
        (6.0, "modulator,\nalways on", BLUE),
        (4.37, "isolator", INK),
        (2.73, "power\ncontrol", INK),
        (end + 0.08, "mirror", INK),
    ):
        text(ax, x, -0.85, words, va="top", color=color)
    text(ax, focus, -0.8, "vapor density\nfrom the\nabsorption", va="top", color=BLUE)
    ax.set(xlim=(-0.05, 16.8), ylim=(-2.62, 2.35), aspect="equal")
    ax.axis("off")


def record(ax, inset):
    """The fluorescence during one upward and one downward sweep, without the Doppler-broadened background."""
    t = np.linspace(0, 2, 200_001)
    sweep = SPAN[0] + (SPAN[1] - SPAN[0]) * (1 - np.abs(1 - t))
    lines = Lines()
    for peak, height in HEIGHTS.items():
        profile = Line(lines(130, PEAKS[peak]["isotope"]).atoms).profile(0.2, 0.4)
        profile = profile / profile.max()

        def signal(nu):
            offset = nu - center(peak)
            return height * sum(
                jv(k, INDEX) ** 2
                * np.where(
                    np.abs(offset - k * MODULATION_MHZ) < 60, interpolate(profile, offset - k * MODULATION_MHZ), 0.0
                )
                for k in range(-3, 4)
            )

        v = signal(sweep)
        # Every 20 samples are drawn as their maximum, so that no line is lost between two points.
        ax.plot(t[:-1:20], v[:-1].reshape(-1, 20).max(axis=1), color=COLOR[peak], lw=0.9)
        ax.text(
            (center(peak) - SPAN[0]) / (SPAN[1] - SPAN[0]),
            v.max() + 0.1,
            peak_label(peak).replace("  ", "\n"),
            color=COLOR[peak],
            ha="center",
            va="bottom",
            size=6.5,
            linespacing=1.1,
        )
        if peak == "4192":
            nu = center(peak) + np.linspace(-45, 45, 1500)
            inset.plot(nu - center(peak), signal(nu), color=COLOR[peak], lw=1.1)
    ax.plot(t, -0.75 + 0.6 * (sweep - SPAN[0]) / (SPAN[1] - SPAN[0]), color=MUTED, lw=1.0)
    ax.text(1.0, -0.62, "scan ramp", color=MUTED, ha="center", va="top", size=7)
    ax.set(
        xlim=(0, 2),
        ylim=(-0.95, 4.4),
        xlabel="time (s)",
        ylabel="signal (V)",
        yticks=(0, 1, 2),
        xticks=(0, 0.5, 1, 1.5, 2),
    )
    top = 1.75
    inset.annotate(
        "",
        (0, top),
        (MODULATION_MHZ, top),
        arrowprops={
            "arrowstyle": "<|-|>,head_width=0.12,head_length=0.25",
            "color": INK,
            "lw": 0.8,
            "shrinkA": 0,
            "shrinkB": 0,
        },
    )
    inset.text(0.5 * MODULATION_MHZ, top + 0.08, f"{MODULATION_MHZ:g} MHz", ha="left", va="bottom", size=6.5)
    inset.set(xlim=(-45, 45), ylim=(0, 2.45), yticks=[], xticks=(-25, 0, 25))
    inset.tick_params(labelsize=6.5, length=2)
    inset.set_xlabel("two-photon detuning (MHz)", size=6, labelpad=1)


def schedule(ax):
    tasks = (
        ("laser, waist and frequency scale", 0, 1),
        ("temperature series, up and down", 1, 2),
        ("power series at two waists", 3, 2),
        ("low power at two waists", 5, 2),
        ("repetitions", 7, 1),
    )
    for i, (name, start, days) in enumerate(tasks):
        ax.barh(-i, days, left=start, height=0.42, color=BLUE, lw=0)
        ax.text(
            start if i < 3 else start + days, -i + 0.27, name, ha="left" if i < 3 else "right", va="bottom", size=7.5
        )
    for day in range(9):
        ax.axvline(day, color=MUTED, lw=0.4, alpha=0.5, zorder=0)
    ax.set(
        xlim=(0, 8),
        ylim=(-4.5, 0.85),
        yticks=[],
        xticks=[d + 0.5 for d in range(8)],
        xticklabels=range(1, 9),
        xlabel="day in the laboratory",
    )
    ax.tick_params(axis="x", length=0)
    ax.spines["left"].set_visible(False)


def main():
    fig = plt.figure(figsize=(WIDTH, 4.75))
    a = fig.add_axes((0.0, 0.5, 1.0, 0.47))
    b = fig.add_axes((0.065, 0.09, 0.5, 0.36))
    c = fig.add_axes((0.62, 0.09, 0.37, 0.36))
    layout(a)
    record(b, b.inset_axes((0.4, 0.61, 0.26, 0.39)))
    schedule(c)
    for name, x, y in (("a", 0.002, 0.96), ("b", 0.002, 0.46), ("c", 0.6, 0.46)):
        fig.text(x, y, name, weight="bold", size=9.5)
    save(fig, "campaign")
    print({p: round(center(p), 1) for p in PEAKS}, GRID.size)


if __name__ == "__main__":
    main()
