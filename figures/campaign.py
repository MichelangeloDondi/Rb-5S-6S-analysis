"""The proposed campaign: changes of the apparatus, one record of the frequency scan, and the schedule."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle
from optics import GLASS, GLOW, HALF, arrow, box, lens, text
from scipy.special import jv
from layout import LOW, SPLIT, TOP, beam_at, cell_at, fold, plate, splitter
from style import BLUE, COLOR, INK, LIGHT, MUTED, WIDTH, peak_label, save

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
    """The setup of 2025 with the parts to add in blue.

    Its polarizer is left out, because the beam splitter already polarizes the light. The end of the fiber, the focus,
    the camera and the last mirror stand in the focal planes of the lenses next to them.
    """
    modulator, into, tips, out, first = 3.1, 4.95, (5.4, 6.75), 7.2, 8.15
    flip, focus, second, eye, end = 8.68, 10.5, 12.4, 13.75, 15.35
    wide, narrow = 2.15, 3.15  # heights of the two lenses of the telescope
    h, n, new = HALF, 0.09, {"color": BLUE}  # half widths of the beam before and after the telescope
    # the light from the laser to the fiber in one piece, and the part for the nanofiber experiment
    path = [(5.4, LOW - h), (SPLIT + h, LOW - h), (SPLIT - h, LOW + h), (SPLIT - h, wide), (SPLIT - n, narrow)]
    path += [(SPLIT - n, TOP - n), (SPLIT + n, TOP + n), (into, TOP + n), (tips[0], TOP), (into, TOP - n)]
    path += [(SPLIT + n, TOP - n), (SPLIT + n, narrow), (SPLIT + h, wide), (SPLIT + h, LOW + h), (5.4, LOW + h)]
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
    text(ax, -0.98, LOW - 0.42, "to the nanofiber\nexperiment", va="top")
    fold(ax, SPLIT, TOP)
    for y in (wide, narrow):
        ax.add_patch(Ellipse((SPLIT, y), 1.0, 0.16, fc=GLASS, ec=BLUE, lw=1.1, zorder=4))
    text(ax, SPLIT - 0.65, 0.5 * (wide + narrow), "telescope", ha="right", **new)
    plate(ax, 2.5, TOP)
    text(ax, 2.5, TOP + 0.72, "λ/2")
    box(ax, modulator, TOP, 1.4, 1.15)
    text(ax, modulator + 0.7, TOP, "modulator")
    text(ax, modulator + 0.7, TOP + 0.85, "always on", **new)
    # the fiber, with a lens at each end
    for x in (into, out):
        ax.add_patch(Ellipse((x, TOP), 0.14, 1.0, fc=GLASS, ec=BLUE, lw=1.1, zorder=4))
    ax.plot(tips, [TOP, TOP], color=BLUE, lw=1.6, zorder=3)
    middle = 0.5 * sum(tips)
    for r in (0.4, 0.32, 0.24):
        ax.add_patch(Circle((middle, TOP + 0.4), r, fc="none", ec=BLUE, lw=1.1, zorder=3))
    text(ax, middle, TOP - 0.6, "single-mode fiber\nbetween two lenses", va="top", **new)
    beam_at(ax, [(tips[1], 0.02), (out, h), (first, h), (focus, 0.03), (second, h), (eye, h), (end, 0.03)], TOP)
    # mirror on a flip mount after the first lens, and the camera in the focal plane of this lens
    ax.plot([flip - 0.22, flip + 0.22], [TOP + 0.33, TOP - 0.33], color=BLUE, lw=2.0, zorder=5, ls=(0, (2, 1)))
    half, sensor = h * (focus - flip) / (focus - first), TOP - (focus - flip)
    for side in (-1, 1):
        ax.plot(
            [flip + side * half, flip + 0.03 * side], [TOP - 0.1, sensor], color=BLUE, lw=0.9, ls=(0, (3, 2)), zorder=2
        )
    box(ax, flip - 0.75, sensor - 0.25, 1.5, 0.5, "camera", ec=BLUE)
    lens(ax, first, TOP)
    cell_at(ax, focus, TOP, 2.2, 1.15)
    lens(ax, second, TOP)
    # the cat's eye: a lens with the mirror in its focus
    ax.add_patch(Ellipse((eye, TOP), 0.16, 1.5, fc=GLASS, ec=BLUE, lw=1.1, zorder=4))
    ax.add_patch(Rectangle((end, TOP - 0.6), 0.16, 1.2, fc=BLUE, ec=BLUE, zorder=4))
    text(ax, 0.5 * (eye + end) + 0.05, TOP + 1.05, "cat's eye", **new)
    # the detection: two lenses, the filter between them and a slit, in one tube on the photomultiplier
    glow = [(focus, TOP - 0.05), (focus - 0.36, 3.2), (focus - 0.36, 2.5), (focus - 0.07, 1.98), (focus + 0.07, 1.98)]
    glow += [(focus + 0.36, 2.5), (focus + 0.36, 3.2)]
    ax.add_patch(Polygon(glow, fc=GLOW, alpha=0.3, ec="none", zorder=2))
    ax.add_patch(Rectangle((focus - 0.6, 1.72), 1.2, 1.72, fc="#f1f0ec", ec=BLUE, lw=1.0, zorder=1))
    lens(ax, focus, 3.2, 1.0, lying=True)
    ax.add_patch(Rectangle((focus - 0.5, 2.82), 1.0, 0.11, fc=GLOW, ec=INK, lw=0.6, zorder=4))
    ax.add_patch(Ellipse((focus, 2.48), 1.0, 0.16, fc=GLASS, ec=BLUE, lw=1.1, zorder=4))
    for side in (-1, 1):
        ax.plot([focus + 0.1 * side, focus + 0.55 * side], [1.95, 1.95], color=BLUE, lw=1.8, zorder=4)
    for y, words, color in (
        (3.22, "lens, 18 mm", GLOW),
        (2.86, "795 nm filter", GLOW),
        (2.46, "second lens", BLUE),
        (1.98, "slit", BLUE),
    ):
        text(ax, focus + 0.75, y, words, ha="left", color=color)
    box(ax, focus - 1.25, 1.37, 2.5, 0.66, "photomultiplier")
    box(ax, 12.35, 1.37, 1.55, 0.9, "amplifier\n10$^{6}$ V/A")
    box(ax, 14.55, 1.37, 1.9, 0.9, "oscilloscope")
    for x0, x1 in ((focus + 1.25, 12.35), (13.9, 14.55)):
        ax.plot([x0, x1], [1.37, 1.37], color=INK, lw=0.8, zorder=2)
    ax.plot([6.48, 6.48, 15.5, 15.5], [LOW - 0.63, 0.15, 0.15, 0.92], color=BLUE, lw=0.9, zorder=2)
    text(ax, 10.6, 0.4, "ramp of the laser, recorded", **new)
    # weak beam along the cell, beside the drive beam. The vapor absorbs a part of it that depends on the density.
    enter, leave, side, top = focus - 1.45, focus + 1.45, TOP + 0.36, TOP + 1.5
    ax.plot([enter, enter, leave, leave], [top, side, side, top - 0.1], color=GLOW, lw=1.6, zorder=2)
    arrow(ax, (leave, top - 0.35), (leave, top + 0.02), GLOW, 1.4, zorder=2)
    for x, tilt in ((enter, -1), (leave, 1)):
        ax.plot([x - 0.13, x + 0.13], [side - 0.13 * tilt, side + 0.13 * tilt], color=BLUE, lw=2.0, zorder=5)
    box(ax, enter - 0.95, top + 0.3, 1.9, 0.6, "780 nm laser,\nweak beam", ec=BLUE)
    box(ax, leave - 0.72, top + 0.3, 1.44, 0.5, "photodiode", ec=BLUE)
    text(ax, focus, TOP + 1.05, "vapor density\nfrom the absorption", **new)
    ax.set(xlim=(-2.05, 16.55), ylim=(-0.35, 6.5), aspect="equal")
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
        # the white ground keeps the lines of the days out of the words
        ax.text(
            start if i < 3 else start + days,
            -i + 0.27,
            name,
            ha="left" if i < 3 else "right",
            va="bottom",
            size=7.5,
            bbox={"fc": "white", "ec": "none", "pad": 0.6},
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
    a = fig.add_axes((0.0, 0.455, 1.0, 0.54))
    b = fig.add_axes((0.065, 0.09, 0.5, 0.34))
    c = fig.add_axes((0.62, 0.09, 0.37, 0.34))
    layout(a)
    record(b, b.inset_axes((0.4, 0.61, 0.26, 0.39)))
    schedule(c)
    for name, x, y in (("a", 0.002, 0.965), ("b", 0.002, 0.44), ("c", 0.6, 0.44)):
        fig.text(x, y, name, weight="bold", size=9.5)
    save(fig, "campaign")
    print({p: round(center(p), 1) for p in PEAKS}, GRID.size)


if __name__ == "__main__":
    main()
