"""Chapter 1. The line of atoms that cross a focused beam. Writes images/transit.png and results/numbers.csv."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.closed import transit_width  # noqa: E402
from rb5s6s.constants import TAU_6S  # noqa: E402
from rb5s6s.experiment import component, speed, transit_rate  # noqa: E402
from rb5s6s.report import write_numbers  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402
from rb5s6s.style import BLUE, LIGHT, MUTED, ORANGE, WIDTH, letter, save  # noqa: E402
from rb5s6s.vapor import table  # noqa: E402

WAIST, TEMPERATURE = 43.0, 130.0  # µm, °C
WEAK = 1e-3  # MHz, a coupling that changes nothing
#: Distance of the path from the axis (µm), speed (m/s), direction (degrees), color, place of the number in panel a
ATOMS = (
    (0.0, 150.0, 25.0, "#6d1a17", (-66, -45)),
    (24.0, 280.0, 155.0, LIGHT, (72, -58)),
    (-32.0, 90.0, 82.0, "#e8978f", (31, -70)),
)


def total_width(waist, temperature):
    """Width of the line with the natural decay, from the calculation of the vapor."""
    atom = table(component(85, 3))
    line = atom.line(0.0, WEAK, transit_rate(waist * 1e-6, temperature))["line"]
    half = 0.5 * at(line, [0.0])[0]
    return 2 * brentq(lambda nu: at(line, [nu])[0] - half, 0, 10)


def main():
    fig, (a, b, c, d) = plt.subplots(1, 4, figsize=(WIDTH, 2.3), width_ratios=(1.05, 1, 1, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)

    x = np.linspace(-80, 80, 321)
    intensity = np.exp(-2 * np.add.outer(x**2, x**2) / WAIST**2)
    red = LinearSegmentedColormap.from_list("beam", ["#ffffff", "#f6cfca", "#e0776f"])
    a.imshow(intensity, extent=(-80, 80, -80, 80), origin="lower", cmap=red)
    angle = np.linspace(0, 2 * np.pi, 200)
    a.plot(WAIST * np.cos(angle), WAIST * np.sin(angle), color=MUTED, lw=0.7, ls=(0, (4, 3)))
    nu = np.linspace(-6, 6, 2401)
    for i, (distance, v, direction, color, place) in enumerate(ATOMS, 1):
        along = np.radians(direction)
        n, e = np.array([np.cos(along), np.sin(along)]), np.array([-np.sin(along), np.cos(along)])
        arrow = {"arrowstyle": "-|>,head_width=0.2,head_length=0.4", "color": color, "lw": 1.5, "shrinkA": 0}
        a.annotate("", distance * e + 74 * n, distance * e - 74 * n, arrowprops=arrow | {"shrinkB": 0})
        a.text(*place, str(i), color=color, weight="bold", ha="center", va="center")
        # the squared Fourier transform of the intensity on the path
        spectrum = np.exp(-4 * (distance / WAIST) ** 2 - (np.pi * nu * WAIST / v) ** 2) / v**2 * 150**2
        b.plot(nu, spectrum, color=color)
        width = 2 * np.sqrt(np.log(2)) * v / (np.pi * WAIST)
        print(f"atom {i}: height {spectrum.max():.2f}, width {width:.2f} MHz")
    for i, place in enumerate(((0.95, 0.72), (2.0, 0.1), (-0.65, 0.31))):
        b.text(*place, str(i + 1), color=ATOMS[i][3], weight="bold", ha="center", va="center")

    rate = transit_rate(WAIST * 1e-6, TEMPERATURE)
    atom = table(component(85, 3))
    line = at(atom.line(0.0, WEAK, rate)["line"], nu)
    c.plot(nu, np.exp(-np.abs(nu) / rate), color=ORANGE, label="without decay")
    c.plot(nu, line / line.max(), color=BLUE, label="with decay")
    c.legend(loc="upper left", bbox_to_anchor=(-0.02, 1.02), handlelength=1.0, borderpad=0, labelspacing=0.25)

    waists = np.linspace(18, 60, 43)
    for temperature, color in ((130, BLUE), (70, "#8db8ea")):
        closed = [transit_width(transit_rate(waist * 1e-6, temperature), atom.atom.width) for waist in waists]
        d.plot(waists, closed, color=color, label=f"{temperature} °C")
        points = np.array([20, 30, 43, 55])
        d.plot(points, [total_width(w, temperature) for w in points], "o", color=color, mfc="white")
    d.axhline(atom.atom.width, color=MUTED, lw=0.8, ls=(0, (4, 3)))
    d.text(59, atom.atom.width - 0.06, "natural width", ha="right", va="top", color=MUTED)
    d.legend(loc="upper right", handlelength=1.2)

    a.set(xlim=(-80, 80), ylim=(-80, 80), xticks=(-50, 0, 50), yticks=(-50, 0, 50), xlabel="x (µm)", ylabel="y (µm)")
    b.set(xlim=(-3, 3), ylim=(0, 1.1), xlabel="detuning (MHz)", ylabel="spectrum of one atom", yticks=(0, 0.5, 1))
    c.set(xlim=(-6, 6), ylim=(0, 1.32), xlabel="detuning (MHz)", ylabel="line of the vapor", yticks=(0, 0.5, 1))
    d.set(xlim=(15, 60), ylim=(3, 8), xlabel="waist (µm)", ylabel="width of the line (MHz)", yticks=range(3, 9))
    for ax, name in zip((a, b, c, d), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "transit.png")

    u = speed(TEMPERATURE)
    write_numbers(
        HERE,
        {
            "most probable speed": f"{u:.0f} m/s",
            "time to cross two radii": f"{2 * WAIST / u:.1f} µs",
            "lifetime of 6S": f"{1e9 * TAU_6S:.1f} ns",
            "b": f"{rate:.2f} MHz",
            "width without decay": f"{2 * rate * np.log(2):.2f} MHz",
            "natural width": f"{atom.atom.width:.2f} MHz",
            "width with decay": f"{total_width(43, 130):.2f} MHz",
            "width at 70 °C": f"{total_width(43, 70):.2f} MHz",
            "width at 22 µm": f"{total_width(22, 130):.1f} MHz",
        },
    )


if __name__ == "__main__":
    main()
