"""Chapter 5. What the density of the vapor and the laser do to the line.

python run.py photons    results/photons.csv, atoms that trapped light takes from the driven level, a minute
python run.py            images/common_broadening.png, images/trapped_light.png and the tables of the page, a minute
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.collisions import SHIFT_OVER_WIDTH, collision_width, self_broadening  # noqa: E402
from rb5s6s.constants import COLLECTION_HALF_LENGTH, GAMMA_NAT  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.infrared import LIMIT, gain_exponent, stimulated  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import Line, Setting, curves  # noqa: E402
from rb5s6s.reference import COUNT, SAMPLES, STEP, VOLTS, WIDTHS, X, three_ways  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402
from rb5s6s.style import BLUE, GREEN, INK, LIGHT, MUTED, ORANGE, VIOLET, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise, sweeps  # noqa: E402
from rb5s6s.trapped import RINGS, absorption_length, follow, trapped_light  # noqa: E402

SETTING = Setting(length=COLLECTION_HALF_LENGTH)
SIGMA2 = WIDTHS["sigma2"]


def fwhm(line):
    nu = np.linspace(-1, 3, 801)
    values = at(line, nu)
    top, half = nu[values.argmax()], 0.5 * values.max()
    right, left = (brentq(lambda x: at(line, [x])[0] - half, top, top + side) for side in (20, -20))
    return right - left


def budget(temperature):
    """Width of the line when its parts are switched on one after the other."""
    weak = SETTING.with_(temperature=temperature, strong=False)
    strong, collisions = weak.with_(strong=True), collision_width(temperature)
    steps = [curves(weak, alpha=0.0), curves(strong), curves(strong, sigma2=SIGMA2)]
    steps.append(curves(strong, sigma2=SIGMA2, lorentz=collisions))
    return [GAMMA_NAT] + [fwhm(step["line"]) for step in steps]


def errors(temperatures):
    """Covariance of self-broadening coefficient and laser variance, from 100 sweeps at each temperature."""
    conditions = []
    for t in temperatures:
        line, n = Line(SETTING.with_(temperature=t)), density(t)
        volts = VOLTS * n / density(130)
        x, signal, noise = sweeps(line, 1, X, volts, Noise(), None, lorentz=collision_width(t), sigma2=SIGMA2)[0]
        grown = 1e-3 * n * ((t + 273.15) / 403.15) ** 0.3
        depends = {"lorentz": {"beta": grown}, "sigma2": {"sigma2": 1.0}}
        conditions.append(Condition(line, [(x, signal, noise / (COUNT * SAMPLES * STEP) ** 0.5)], depends))
    fit = JointFit(conditions, {"beta": 3.5, "sigma2": SIGMA2}).run()
    return fit.covariance


def ellipse(ax, covariance, center, **style):
    values, vectors = np.linalg.eigh(covariance)
    angle = np.linspace(0, 2 * np.pi, 200)
    points = vectors @ (np.sqrt(values)[:, None] * np.array([np.cos(angle), np.sin(angle)]))
    ax.plot(center[0] + points[0], center[1] + points[1], **style)


def one_temperature(temperature):
    return temperature, *follow(85, 3, temperature, 43e-6, 150_000, seed=int(temperature))


def count_photons():
    """Atoms of F = 3 that the trapped light takes away, in rings around the beam, for three temperatures."""
    area, rows = np.diff(RINGS**2), []
    with ProcessPoolExecutor(3) as pool:
        for temperature, loss, error in pool.map(one_temperature, SHOWN):
            for ring in np.split(np.arange(area.size), WIDER):
                w = area[ring] / area[ring].sum()
                radius = 1e6 * np.sqrt(0.5 * (RINGS[ring[0]] ** 2 + RINGS[ring[-1] + 1] ** 2))
                row = {"temperature_C": temperature, "radius_um": f"{radius:.2f}", "loss": f"{w @ loss[ring]:.5g}"}
                rows.append(row | {"error": f"{np.hypot.reduce(w * error[ring]):.2g}"})
    write_rows(HERE / "results" / "photons.csv", rows)


def height_lost(setting):
    """Share of the height that a line loses by the trapped light."""
    with_it, without = (curves(setting.with_(trapped=v), **WIDTHS)["line"].max() for v in (True, False))
    return 1.0 - with_it / without


def draw_trapped_light():
    """The figure of the appendix. Returns the share of the height lost at 130 °C and the gain exponents there."""
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.35), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    with open(HERE / "results" / "photons.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    shades, middle = ("#0f4c94", BLUE, "#8dbdf0"), 4 / np.pi  # excitations at the center, per area of the square waist
    x, nu = np.linspace(0, 120, 200), np.linspace(-15, 15, 401)
    for t, color in zip(SHOWN, shades):
        here = [v for v in rows if float(v["temperature_C"]) == t and 3 < float(v["radius_um"]) < 120]
        at_r, loss, error = (np.array([float(v[k]) for v in here]) for k in ("radius_um", "loss", "error"))
        p.errorbar(at_r, 100 * loss / middle, 100 * error / middle, fmt="o", color=color, mfc="white", ms=2.5, lw=0.8)
        p.plot(x, 100 * trapped_light().profile((85, 3), t, 43e-6, 1e-6 * x) / middle, color=color, label=f"{t:.0f} °C")
        lines = [curves(SETTING.with_(temperature=t, trapped=v), **WIDTHS)["line"] for v in (True, False)]
        q.plot(nu, 100 * at(lines[0] - lines[1], nu) / lines[1].max(), color=color)
    p.plot(x, 8 * np.exp(-4 * (x / 43) ** 2), color=LIGHT, lw=0.9, ls=(0, (4, 2)))
    p.legend(loc="upper right", handlelength=0.9, borderpad=0, labelspacing=0.25)
    temperatures = np.linspace(70, 135, 14)
    for waist, color in ((43e-6, INK), (25e-6, GREEN)):
        settings = [SETTING.with_(temperature=t, waist=waist) for t in temperatures]
        r.plot(temperatures, [100 * height_lost(v) for v in settings], color=color, label=f"{1e6 * waist:.0f} µm")
        # the shares of the excited atoms hardly depend on the temperature, so one calculation gives all of them
        one = gain_exponent(SETTING.with_(waist=waist, temperature=110.0)) / density(110.0)
        s.plot(temperatures, [one * density(t) for t in temperatures], color=color)
    s.axhline(LIMIT, color=MUTED, lw=0.9, ls=(0, (4, 2)))
    r.legend(loc="upper left", handlelength=0.9, borderpad=0, labelspacing=0.25)
    p.set(xlim=(0, 120), ylim=(-0.3, 8.5), xlabel="distance from the axis (µm)", ylabel="loss (% of the excitations)")
    q.set(xlim=(-15, 15), xlabel="detuning (MHz)", ylabel="change of the line (% of the height)")
    r.set(xlabel="temperature (°C)", ylabel="height lost (%)", xlim=(70, 135), ylim=(0, None))
    s.set(xlabel="temperature (°C)", ylabel="exponent of the infrared gain", xlim=(70, 135), ylim=(0, 20))
    s.set_yticks((0, 5, 10, 15, 20))
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "trapped_light.png")


SHOWN = (130.0, 110.0, 90.0)  # °C, in the figure of the trapped light
WIDER = (8, 11, 13, *range(15, 44, 2))  # first ones of the rings that are taken together in the figure


def main():
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.35), width_ratios=(1.15, 1, 1, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)

    temperatures = np.linspace(60, 160, 26)
    n = np.array([density(t) for t in temperatures])
    parts = np.array([budget(t) for t in temperatures]).T
    names = ("natural width", "transit", "light", "laser", "collisions")
    colors = ("#dcdbd6", "#9cc3ef", LIGHT, ORANGE, VIOLET)
    lower = np.zeros(n.size)
    for name, color, upper in zip(names, colors, parts):
        p.fill_between(n, lower, upper, color=color, lw=0)
        lower = upper
    for name, y, color in (("natural width", 3.2, INK), ("transit", 4.2, INK)):
        p.text(0.7, y, name, color=color, va="center")
    for name, color, x, y, place in (("light", LIGHT, 0.9, 4.97, 0.45), ("laser", ORANGE, 5.0, 5.14, 3.0)):
        p.annotate(name, (x, y), (place, 5.6), color=color, arrowprops={"arrowstyle": "-", "color": color, "lw": 0.7})
    p.text(70, 5.95, "collisions", color=VIOLET, ha="right")

    t = np.linspace(0, 0.6, 100)
    q.plot(t, np.exp(-np.pi * WIDTHS["lorentz"] * t), color=VIOLET)
    q.plot(t, np.exp(-2 * np.pi**2 * SIGMA2 * t**2), color=ORANGE)
    q.text(0.34, 0.93, "collisions", color=VIOLET)
    q.text(0.05, 0.62, "laser", color=ORANGE)

    nu = np.linspace(-15, 15, 601)
    c = curves(SETTING, **WIDTHS)
    height = c["line"].max()
    for name, step, color in (("lorentz", 0.10, VIOLET), ("sigma2", SIGMA2, ORANGE)):
        r.plot(nu, 100 * step * at(c[name], nu) / height, color=color)
    r.axhline(0, color=MUTED, lw=0.6)

    one, four = errors([130]), errors([70, 90, 110, 130])
    center = (self_broadening(130.0)["value"], SIGMA2)
    ellipse(s, one, center, color=MUTED, ls=(0, (4, 2)))
    ellipse(s, four, center, color=GREEN)
    s.plot(*center, "+", color=INK)
    s.text(3.475, 0.1413, "130 °C alone", color=MUTED, ha="center")
    s.text(3.41, 0.1322, "four\ntemperatures", color=GREEN, ha="left")
    alone, series = one[0, 0] ** 0.5, four[0, 0] ** 0.5

    p.set(
        xscale="log",
        xlim=(n[0], n[-1]),
        ylim=(2.8, 6.2),
        xlabel="density (10¹² cm$^{-3}$)",
        ylabel="width of the line (MHz)",
    )
    q.set(xlim=(0, 0.6), ylim=(0.35, 1.02), xlabel="time (µs)", ylabel="factor of the transform")
    r.set(xlim=(-15, 15), xlabel="detuning (MHz)", ylabel="change of the line (% of the height)")
    s.set(xlabel="β (kHz per 10¹² cm$^{-3}$)", ylabel="variance of the laser (MHz²)")
    s.set(xlim=(3.40, 3.60), ylim=(0.1315, 0.1425))
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "common_broadening.png")

    width, wrong = collision_width(130), {}
    right = three_ways(SETTING)
    for case, ignored in (("collisions", "lorentz"), ("laser", "sigma2")):
        wrong[case] = three_ways(SETTING, ignored=(ignored,))
    dense, focus = SETTING.with_(trapped=True), SETTING.with_(waist=25e-6)
    wrong["trapped"] = three_ways(dense, SETTING)
    names = ("usual", "shape", "joint")
    rows = [{"ignored": case} | {k: round(v[k][0], 4) for k in names} for case, v in wrong.items()]
    rows.append({"ignored": "nothing, statistical error"} | {k: round(right[k][1], 4) for k in names})
    write_rows(HERE / "results" / "polarizability.csv", rows)
    texts = {
        "coefficient": f"{self_broadening(130.0)['value']:.1f} ± {self_broadening(130.0)['error']:.1f} kHz",
        "density at 130 °C": f"{density(130):.0f} × 10¹² cm⁻³",
        "width at 130 °C": f"{width:.2f} MHz",
        "width at 70 °C": f"{1e3 * collision_width(70):.0f} kHz",
        "shift at 130 °C": f"{abs(1e3 * width * SHIFT_OVER_WIDTH):.0f} kHz",
        "path of a photon": f"{1e6 * absorption_length(130.0):.0f} µm",
        "height lost at 130 °C": f"{100 * height_lost(SETTING):.1f}%",
        "height lost at 100 °C": f"{100 * height_lost(SETTING.with_(temperature=100.0)):.1f}%",
        "gain, 43 µm": f"{gain_exponent(SETTING):.0f}",
        "gain, 25 µm": f"{gain_exponent(focus):.0f}",
        "stimulated, 43 µm": f"{100 * stimulated(SETTING):.2f}%",
        "stimulated, 25 µm": f"{stimulated(focus):.0f}",
        "error of the coefficient, 130 °C": f"{100 * alone / center[0]:.1f}%",
        "error of the coefficient, four temperatures": f"{100 * series / center[0]:.1f}%",
    }
    for case, v in wrong.items():
        texts |= {f"{case}, {k}": f"{100 * v[k][0]:+.1f}%".replace("-", "−") for k in names}
    write_numbers(HERE, texts | {f"error, {k}": f"{100 * right[k][1]:.1f}%" for k in names})
    draw_trapped_light()


if __name__ == "__main__":
    count_photons() if "photons" in sys.argv else main()
