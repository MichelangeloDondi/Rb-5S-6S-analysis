"""Fig. 3. The line of a vapor in a focused beam, built from the lines of the single atoms."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from style import BLUE, INK, LIGHT, MUTED, WIDTH, letter, save

from rb5s6s.constants import GAMMA_NAT
from rb5s6s.line import GRID, Line, Lines, atomic_line, fwhm
from rb5s6s.tables import read_table

#: Three atoms: distance of the path from the axis (µm), speed (m/s), direction of the path (degrees), color, and the
#: places of their numbers in the panels a, b and c
ATOMS = (
    (0.0, 150.0, 25.0, "#6d1a17", (-73, -26), (-0.19, 0.9), (3.45, 0.75)),
    (24.0, 240.0, 155.0, LIGHT, (72, -58), (0.13, 0.5), (-1.45, 0.5)),
    (-40.0, 80.0, 82.0, "#e8978f", (22, -73), (0.42, 0.17), (0.4, 1.04)),
)
SHIFT = 3.0  # MHz, light shift at the center of the focus. An illustration, not a value of the experiment
PEAK, TEMPERATURE, POWER = 4192, 130, 225


def path(beam, b, v, t):
    """Intensity seen by an atom at the times t (s), relative to the center of the focus."""
    return beam.intensity(np.hypot(b * 1e-6, v * t), np.zeros_like(t))


def main():
    lines = Lines()
    beam = lines.beam
    fig, (a, b, c, d) = plt.subplots(
        1, 4, figsize=(WIDTH, 2.25), width_ratios=(1.1, 0.95, 1.15, 1.25), layout="constrained"
    )
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)

    x = np.linspace(-80, 80, 321)
    X, Y = np.meshgrid(x, x)
    r = np.hypot(X, Y)
    a.imshow(
        beam.intensity(1e-6 * r, np.zeros_like(r)),
        extent=(-80, 80, -80, 80),
        origin="lower",
        cmap=LinearSegmentedColormap.from_list("beam", ["#ffffff", "#f6cfca", "#e0776f"]),
    )
    angle = np.linspace(0, 2 * np.pi, 200)
    a.plot(43 * np.cos(angle), 43 * np.sin(angle), color=MUTED, lw=0.7, ls=(0, (4, 3)))
    t = np.linspace(-0.8e-6, 0.8e-6, 8192)
    nu = np.fft.fftshift(np.fft.fftfreq(8 * t.size, t[1] - t[0])) * 1e-6
    for i, (offset, v, direction, color, *places) in enumerate(ATOMS, 1):
        along = np.radians(direction)
        n, e = np.array([np.cos(along), np.sin(along)]), np.array([-np.sin(along), np.cos(along)])
        start, end = offset * e - 74 * n, offset * e + 74 * n
        a.annotate(
            "",
            end,
            start,
            arrowprops={
                "arrowstyle": "-|>,head_width=0.2,head_length=0.4",
                "color": color,
                "lw": 1.5,
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )
        u = path(beam, offset, v, t)
        b.plot(1e6 * t, u, color=color)
        phase = 2 * np.pi * SHIFT * 1e6 * np.cumsum(u) * (t[1] - t[0])
        spectrum = np.fft.fftshift(np.abs(np.fft.fft(u * np.exp(1j * phase), 8 * t.size)) ** 2)
        c.plot(nu, spectrum / spectrum.max(), color=color)
        for ax, place in zip((a, b, c), places):
            ax.text(*place, str(i), color=color, weight="bold", ha="center", va="center")
        print(f"atom {i}: largest relative intensity {u.max():.2f}, width {fwhm(spectrum, nu):.2f} MHz")
    everything = atomic_line(beam, TEMPERATURE, 85, SHIFT)
    c.fill_between(GRID, everything / everything.max(), color=INK, alpha=0.12, lw=0)
    c.plot(GRID, everything / everything.max(), color=INK, lw=1.0)
    c.annotate(
        "all atoms", (4.2, 0.19), (5.4, 0.42), ha="center", arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.7}
    )
    a.set(xlim=(-80, 80), ylim=(-80, 80), xticks=(-50, 0, 50), yticks=(-50, 0, 50), xlabel="x (µm)", ylabel="y (µm)")
    b.set(xlim=(-0.6, 0.6), ylim=(0, 1.12), xlabel="time (µs)", ylabel="intensity seen by the atom", yticks=(0, 0.5, 1))
    c.set(xlim=(-3, 7), ylim=(0, 1.12), xlabel="detuning (MHz)", ylabel="spectrum (peak = 1)", yticks=(0, 0.5, 1))

    row = next(
        r
        for r in read_table("line_fits")
        if (r["peak"], r["temperature_C"], r["power_mW"]) == (PEAK, TEMPERATURE, POWER)
    )
    atoms = lines(TEMPERATURE, 85).atoms
    collisional, laser = row["collisional_mhz"], row["laser_mhz"]
    # The line after each step, from the paths alone to the fitted line. The natural width is a constant of the library.
    steps = [
        ("transit through the beam", fwhm(atoms)),
        ("natural width", fwhm(Line(atoms).profile())),
        ("collisions", fwhm(Line(atoms).profile(collisional))),
        ("laser linewidth", fwhm(Line(atoms).profile(collisional, laser))),
    ]
    before = 0.0
    for i, (name, width) in enumerate(steps):
        d.barh(-i, before, height=0.5, color=BLUE, alpha=0.16, lw=0)
        d.barh(-i, width - before, left=before, height=0.5, color=BLUE, lw=0)
        d.text(0.05, -i + 0.33, name, va="bottom", ha="left")
        d.text(width + 0.1, -i, f"{width:.2f}", va="center", ha="left")
        before = width
        print(f"{name}: {width:.3f} MHz")
    print(f"natural width {GAMMA_NAT:.3f} MHz")
    d.set(xlim=(0, 6.4), ylim=(-3.45, 0.75), yticks=[], xlabel="FWHM of the line (MHz)", xticks=(0, 2, 4, 6))
    d.spines["left"].set_visible(False)
    for ax, name in zip((a, b, c, d), "abcd"):
        letter(ax, name)
    save(fig, "fig3_line_model")


if __name__ == "__main__":
    main()
