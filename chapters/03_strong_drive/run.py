"""Chapter 3. Saturation and optical pumping. Writes images/strong_drive.png and the tables of the page."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s import hydrogen  # noqa: E402
from rb5s6s.atom import PATH, cross, excitations  # noqa: E402
from rb5s6s.experiment import component, speed  # noqa: E402
from rb5s6s.model import WEAK, Setting, curves  # noqa: E402
from rb5s6s.reference import three_ways  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import NU, area, at  # noqa: E402
from rb5s6s.style import BLUE, GREEN, INK, LIGHT, MUTED, ORANGE, WIDTH, letter, save  # noqa: E402
from rb5s6s.vapor import direct_line  # noqa: E402

PUBLISHED = HERE.parents[1] / "data/published/hydrogen_1s2s/gustafson_robicheaux_2021_fig2.csv"
ATOM = component(85, 3)
POWERS = ((0.075, "#9cc3ef"), (0.225, BLUE), (0.5, "#123f7a"))  # W


def by_speed(arguments):
    """Signal of the atoms with the speed v, summed over their distances from the axis and over the detunings."""
    v, shift, coupling = arguments
    r, w = np.polynomial.legendre.leggauss(20)
    a = np.exp(-2 * (1.15 * (r + 1)) ** 2)[:, None]
    signal = w @ excitations(ATOM, a * shift, a * coupling, v / 43e-6, NU[None])
    return v**2 * np.exp(-((v / speed(130)) ** 2)) * area(signal)


def hydrogen_line(arguments):
    """Line of hydrogen 1S-2S at 10 mK in a beam with a waist of 200 µm, in cm²/s."""
    power, detunings = arguments
    h = hydrogen.setting(power, 200e-6, 0.010)
    line = direct_line(hydrogen.ATOM, h["shift"], h["coupling"], h["transit"], 1e-3 * detunings, 40, 20)
    return line * h["speed"] * 200e-6 * 1e4


def shape(setting):
    """Highest point and width of the line, and its height."""
    line = curves(setting)["line"]
    slope = curves(setting)["detuning"]
    top = brentq(lambda nu: at(slope, [nu])[0], -2, 6)
    height = at(line, [top])[0]
    right, left = (brentq(lambda nu: at(line, [nu])[0] - height / 2, top, top + side) for side in (15, -15))
    return top, right - left, height


def levels(ax):
    """The levels and the path of the atom through them."""
    for x0, x1, y, name, place in (
        (0.0, 0.9, 0.0, "F = 3", (0.45, -0.42)),
        (1.6, 2.5, -0.35, "F = 2", (2.05, -0.77)),
        (0.0, 0.9, 5.0, "6S", (0.45, 5.15)),
        (1.6, 2.5, 3.1, "5P", (2.28, 3.25)),
    ):
        ax.plot((x0, x1), (y, y), color=INK, lw=1.6, solid_capstyle="butt")
        ax.text(*place, name, ha="center")
    ax.text(1.25, 0.1, "5S", ha="center")
    arrow = {"arrowstyle": "-|>,head_width=0.18,head_length=0.35", "shrinkA": 0, "shrinkB": 0}
    for start, end, color, width in (
        ((0.25, 0.0), (0.25, 2.45), LIGHT, 1.6),
        ((0.25, 2.55), (0.25, 4.95), LIGHT, 1.6),
        ((0.7, 5.0), (1.8, 3.15), MUTED, 1.0),
        ((1.75, 3.1), (0.7, 0.05), MUTED, 1.0),
        ((2.1, 3.1), (2.1, -0.3), MUTED, 1.0),
    ):
        ax.annotate("", end, start, arrowprops=arrow | {"color": color, "lw": width})
    ax.text(0.17, 2.5, "2 × 993 nm", color=LIGHT, rotation=90, ha="right", va="center")
    ax.text(1.02, 1.45, "75%", color=INK, ha="right", va="bottom")
    ax.text(2.18, 1.45, "25%", color=INK, ha="left", va="bottom")
    ax.set(xlim=(-0.35, 2.75), ylim=(-0.95, 5.7))
    ax.axis("off")


def main():
    strong = Setting()
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.35), width_ratios=(0.8, 1, 1, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    levels(p)

    n, x = 1500, speed(130) / 43e-6
    u = np.exp(-2 * np.linspace(-PATH, PATH, 2 * n + 1) ** 2)[:, None]
    big = strong.with_(power=0.5)
    history = []
    cross(ATOM, big.shift * u[1::2], big.coupling * u[::2], np.array([big.shift]), 2 * PATH / x / n, history)
    low, up, between = np.array(history)[:, :, 0].T
    time = np.linspace(-PATH, PATH, n + 1)[1:] / x * 1e6
    for curve, color, name, place in (
        (up, BLUE, "6S", (0.13, 0.175)),
        (between, GREEN, "5P", (0.25, 0.04)),
        (1 - low - up - between, ORANGE, "lost", (0.34, 0.175)),
    ):
        q.plot(time, curve, color=color)
        q.text(*place, name, color=color, ha="center")
    q.fill_between(time, 0.4 * u[2::2, 0], color=LIGHT, alpha=0.12, lw=0)

    nu = np.linspace(-10, 12, 441)
    rows = []
    for power, color in POWERS:
        setting = strong.with_(power=power)
        line, weak = (curves(v)["line"] for v in (setting, setting.with_(strong=False)))
        r.plot(nu, at(line, nu) / at(weak, nu), color=color, label=f"{1e3 * power:.0f} mW")
        a, b = shape(setting), shape(setting.with_(strong=False))
        rows.append(
            {
                "power_mW": round(1e3 * power),
                "highest_point_MHz": round(a[0], 4),
                "highest_point_weak_MHz": round(b[0], 4),
                "width_MHz": round(a[1], 4),
                "width_weak_MHz": round(b[1], 4),
                "height_over_weak": round(a[2] / b[2], 4),
            }
        )
    write_rows(HERE / "results" / "strong_drive.csv", rows)
    r.legend(loc="lower left", handlelength=1.0, borderpad=0, labelspacing=0.25)

    kilohertz = np.linspace(-60, 60, 121)
    published = np.genfromtxt(PUBLISHED, delimiter=",", names=True)
    published = published[(published["temperature_mK"] == 10) & (np.abs(published["laser_detuning_kHz"]) <= 30)]
    v = np.linspace(5, 800, 40)
    with ProcessPoolExecutor(5) as pool:
        powers = (0.1, 0.2, 0.5, 1.0)
        for power, line in zip(powers, pool.map(hydrogen_line, [(k, kilohertz) for k in powers])):
            rows_h = published[published["power_W"] == power][::3]
            s.semilogy(2 * rows_h["laser_detuning_kHz"], rows_h["rate_cm2_per_s"], "o", color=ORANGE, mfc="white", ms=3)
            s.semilogy(kilohertz, line, color=INK, lw=0.9)
            s.text(59, line[108] * 1.35, f"{power:g} W", color=INK, size=7, ha="right")
        speeds = []
        for power in (None, 0.5):
            setting = strong.with_(power=power or 0.5)
            coupling = setting.coupling if power else WEAK
            signal = np.array(list(pool.map(by_speed, [(k, setting.shift, coupling) for k in v])))
            speeds.append(np.trapezoid(signal * v, v) / np.trapezoid(signal, v))

    q.set(xlim=(-0.4, 0.45), ylim=(0, 0.42), xlabel="time (µs)", ylabel="share of the atoms", yticks=(0, 0.2, 0.4))
    r.set(xlim=(-10, 12), ylim=(0.5, 1.02), xlabel="detuning (MHz)", ylabel="line / line of a weak drive")
    s.set(xlim=(-60, 60), xlabel="detuning (kHz)", ylabel="hydrogen 1S-2S (cm²/s)")
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "strong_drive.png")

    found = three_ways(strong, strong.with_(strong=False))
    right = three_ways(strong)
    names = ("usual", "shape", "joint")
    table = [{"analysis": k, "without": round(found[k][0], 4), "error": round(right[k][1], 4)} for k in names]
    write_rows(HERE / "results" / "polarizability.csv", table)
    middle = rows[1]
    lower = 1 - middle["highest_point_MHz"] / middle["highest_point_weak_MHz"]
    write_numbers(
        HERE,
        {
            "coupling at 225 mW": f"{strong.coupling:.2f} MHz",
            "light shift over coupling": f"{strong.shift / strong.coupling:.2f}",
            "share that returns": f"{100 * ATOM.back:.0f}%",
            "height at 225 mW": f"{100 * (1 - middle['height_over_weak']):.0f}%",
            "width at 225 mW": f"{middle['width_MHz'] - middle['width_weak_MHz']:.2f} MHz",
            "center at 225 mW": f"{100 * lower:.0f}%",
            "mean speed, weak drive": f"{speeds[0]:.0f} m/s",
            "mean speed, 500 mW": f"{speeds[1]:.0f} m/s",
            **{f"without, {k}": f"{100 * found[k][0]:+.1f}%".replace("-", "−") for k in names},
            **{f"error, {k}": f"{100 * right[k][1]:.1f}%" for k in names},
        },
    )


if __name__ == "__main__":
    main()
