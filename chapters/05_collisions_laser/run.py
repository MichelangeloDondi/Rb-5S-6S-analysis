"""Chapter 5. Collisions, radiation trapping and laser noise.

python run.py photons    results/photons.csv, atoms that the trapped radiation excites, a minute
python run.py            the images common_broadening, trapped_light and detected, and the tables of the page, a minute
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
from rb5s6s.constants import COLLECTION_HALF_LENGTH, GAMMA_NAT, TAU_6S  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.infrared import LIMIT, gain_exponent, stimulated  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import Line, Setting, curves  # noqa: E402
from rb5s6s.reference import COUNT, SAMPLES, STEP, VOLTS, WIDTHS, X, three_ways  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402
from rb5s6s.style import BLUE, GREEN, INK, LIGHT, MUTED, ORANGE, VIOLET, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise, sweeps  # noqa: E402
from rb5s6s.trapped import RINGS, absorption_length, follow, infrared_light, trapped_light  # noqa: E402
from rb5s6s.window import SHARES, seen  # noqa: E402
from rb5s6s.window import _distances as distances  # noqa: E402

SETTING = Setting(length=COLLECTION_HALF_LENGTH)
SIGMA2 = WIDTHS["sigma2"]


def fwhm(line):
    nu = np.linspace(-1, 3, 801)
    values = at(line, nu)
    top, half = nu[values.argmax()], 0.5 * values.max()
    right, left = (brentq(lambda x: at(line, [x])[0] - half, top, top + side) for side in (20, -20))
    return right - left


def contributions(temperature):
    """Natural width, and the width that every other mechanism adds to the line, in MHz.

    The transit is added to the natural width. Each of the other mechanisms is added to the line with these two.
    """
    weak = Setting(temperature=temperature, strong=False)
    width = lambda setting, **quantities: fwhm(curves(setting, alpha=0.0, **quantities)["line"])  # noqa: E731
    bare, seen = width(weak), SETTING.with_(temperature=temperature, soft=True)
    return {
        "natural width": GAMMA_NAT,
        "transit": bare - GAMMA_NAT,
        "saturation": width(weak.with_(strong=True)) - bare,
        "laser noise": width(weak, sigma2=SIGMA2) - bare,
        "radiation trapping": width(seen.with_(trapped=True)) - width(seen),
        "collisions": width(weak, lorentz=collision_width(temperature)) - bare,
    }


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
    """Atoms that the trapped radiation excites, in rings around the beam, for three temperatures."""
    area, rows = np.diff(RINGS**2), []
    with ProcessPoolExecutor(3) as pool:
        for temperature, counts, errors_ in pool.map(one_temperature, SHOWN):
            for ring in np.split(np.arange(area.size), WIDER):
                w = area[ring] / area[ring].sum()
                radius = 1e6 * np.sqrt(0.5 * (RINGS[ring[0]] ** 2 + RINGS[ring[-1] + 1] ** 2))
                row = {"temperature_C": temperature, "radius_um": f"{radius:.2f}"}
                for name, count, error in zip(("lost", "stored", "gained"), counts, errors_):
                    row |= {name: f"{w @ count[ring]:.5g}", f"{name}_error": f"{np.hypot.reduce(w * error[ring]):.2g}"}
                rows.append(row)
    write_rows(HERE / "results" / "photons.csv", rows)


def height_lost(setting):
    """Relative loss of height of a line by radiation trapping."""
    with_it, without = (curves(setting.with_(trapped=v), **WIDTHS)["line"].max() for v in (True, False))
    return 1.0 - with_it / without


def width_added(setting):
    """Full width at half maximum in MHz that the light in the vapor adds to a line."""
    with_it, without = (fwhm(curves(setting.with_(trapped=v), **WIDTHS)["line"]) for v in (True, False))
    return with_it - without


def infrared_share(setting):
    """Stimulated over spontaneous decays of 6S on the axis, at the top of the line of a slice at the focus."""
    size, _ = infrared_light((setting.isotope, setting.F), setting.temperature, setting.waist, setting.transit)
    excitations = 2.0e6 * np.pi * setting.transit * curves(setting.with_(length=0.0))["line"].max()  # rate over n w^2
    return size.sum() * excitations * TAU_6S


def draw_trapped_light():
    """First figure of the appendix: shelving and optical pumping by the trapped radiation, and the change of the
    line."""
    fig, (p, q, r) = plt.subplots(1, 3, figsize=(WIDTH, 2.35), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    with open(HERE / "results" / "photons.csv", encoding="utf-8") as f:
        rows = [v for v in csv.DictReader(f) if float(v["temperature_C"]) == 130.0 and 3 < float(v["radius_um"]) < 120]
    middle = 4 / np.pi  # excitations at the center, per area of the square waist
    x, nu = np.linspace(0, 120, 200), np.linspace(-15, 15, 401)
    at_r = [float(v["radius_um"]) for v in rows]
    for kind, color in KIND_COLORS.items():
        count, error = (np.array([float(v[k]) for v in rows]) / middle for k in (kind, f"{kind}_error"))
        p.errorbar(at_r, 100 * count, 100 * error, fmt="o", color=color, mfc="white", ms=2.5, lw=0.8)
        curve = trapped_light().profile((85, 3), 130.0, 43e-6, 1e-6 * x, kind) / middle
        p.plot(x, 100 * curve, color=color)
    for x_, y, text, color in ((50, 26, "shelved in 5P", BLUE), (52, 7.6, "removed", ORANGE), (3, 2.8, "added", GREEN)):
        p.text(x_, y, text, color=color, va="center")
    p.plot(x, 50 * np.exp(-4 * (x / 43) ** 2), color=LIGHT, lw=0.9, ls=(0, (4, 2)))
    for t, color in zip(SHOWN, ("#0f4c94", BLUE, "#8dbdf0")):
        lines = [curves(SETTING.with_(temperature=t, trapped=v), **WIDTHS)["line"] for v in (True, False)]
        q.plot(nu, 100 * at(lines[0] - lines[1], nu) / lines[1].max(), color=color, label=f"{t:.0f} °C")
    q.legend(loc="lower right", handlelength=0.9, borderpad=0, labelspacing=0.25)
    temperatures = np.linspace(70, 135, 14)
    for waist, color in ((43e-6, INK), (25e-6, GREEN)):
        settings = [SETTING.with_(temperature=t, waist=waist) for t in temperatures]
        r.plot(temperatures, [100 * height_lost(v) for v in settings], color=color, label=f"{1e6 * waist:.0f} µm")
    r.legend(loc="upper left", handlelength=0.9, borderpad=0, labelspacing=0.25)
    p.set(xlim=(0, 120), ylim=(0, 60), xlabel="distance from the axis (µm)", ylabel="atoms (% of the excitations)")
    q.set(xlim=(-15, 15), xlabel="detuning (MHz)", ylabel="change of the line (% of the height)")
    r.set(xlabel="temperature (°C)", ylabel="loss of height (%)", xlim=(70, 135), ylim=(0, None))
    for ax, name in zip((p, q, r), "abc"):
        letter(ax, name)
    save(fig, HERE / "images" / "trapped_light.png")


def draw_detected():
    """Second figure of the appendix: gain and detection efficiency along the beam."""
    fig, (p, q, r) = plt.subplots(1, 3, figsize=(WIDTH, 2.35), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    temperatures = np.linspace(70, 135, 14)
    for waist, color in ((43e-6, INK), (25e-6, GREEN)):
        # the excited fractions depend only weakly on the temperature, so one calculation is sufficient
        one = gain_exponent(SETTING.with_(waist=waist, temperature=110.0)) / density(110.0)
        p.plot(temperatures, [one * density(t) for t in temperatures], color=color, label=f"{1e6 * waist:.0f} µm")
    p.axhline(LIMIT, color=MUTED, lw=0.9, ls=(0, (4, 2)))
    p.legend(loc="upper left", handlelength=0.9, borderpad=0, labelspacing=0.25)
    z = np.linspace(0, 10, 400)
    for t, color in zip((60.0, 80.0, 110.0), ("#8dbdf0", BLUE, "#0f4c94")):
        q.plot(z, np.interp(1e-3 * z, distances(t), SHARES, left=0.0), color=color, label=f"{t:.0f} °C")
        r.plot(z, seen(1e-3 * z, COLLECTION_HALF_LENGTH, t), color=color)
    r.plot((0, 1e3 * COLLECTION_HALF_LENGTH, 1e3 * COLLECTION_HALF_LENGTH, 10), (1, 1, 0, 0), color=MUTED, lw=0.8)
    q.legend(loc="lower right", handlelength=0.9, borderpad=0, labelspacing=0.25)
    p.set(xlabel="temperature (°C)", ylabel="infrared gain exponent", xlim=(70, 135), ylim=(0, 20))
    p.set_yticks((0, 5, 10, 15, 20))
    q.set(xlabel="distance along the beam (mm)", ylabel="cumulative fraction of photons", xlim=(0, 10), ylim=(0, 1.02))
    r.set(xlabel="distance from the focus (mm)", ylabel="detection efficiency", xlim=(0, 10), ylim=(0, 1.05))
    for ax, name in zip((p, q, r), "abc"):
        letter(ax, name)
    save(fig, HERE / "images" / "detected.png")


SHOWN = (130.0, 110.0, 90.0)  # °C, in the figure of the trapped radiation
WIDER = (8, 11, 13, *range(15, 44, 2))  # first ones of the rings that are taken together in the figure
KIND_COLORS = {"stored": BLUE, "lost": ORANGE, "gained": GREEN}


def main():
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.35), width_ratios=(1.15, 1, 1, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)

    temperatures = np.linspace(60, 145, 18)
    n = np.array([density(t) for t in temperatures])
    parts = [contributions(t) for t in temperatures]
    for name, color, x, y, style in (
        ("natural width", MUTED, 0.45, 4.2, "-"),
        ("transit", BLUE, 0.45, 1.75, "-"),
        ("saturation", GREEN, 0.45, 0.175, "-"),
        ("laser noise", ORANGE, 0.45, 0.076, (0, (3, 3))),
        ("radiation\ntrapping", LIGHT, 0.45, 0.0178, "-"),
        ("collisions", VIOLET, 11, 0.0125, "-"),
    ):
        p.plot(n, [v[name.replace("\n", " ")] for v in parts], color=color, ls=style)
        p.text(x, y, name, color=color)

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
    ellipse(s, four, center, color=INK)
    s.plot(*center, "+", color=INK)
    s.text(3.475, 0.1413, "130 °C only", color=MUTED, ha="center")
    s.text(3.41, 0.1322, "four\ntemperatures", color=INK, ha="left")
    alone, series = one[0, 0] ** 0.5, four[0, 0] ** 0.5

    p.set(
        xscale="log",
        xlim=(n[0], n[-1]),
        yscale="log",
        ylim=(1e-3, 9),
        xlabel="density (10¹² cm$^{-3}$)",
        ylabel="contribution to the width (MHz)",
    )
    p.set_xticks((1, 10), ("1", "10"))
    p.set_yticks((0.001, 0.01, 0.1, 1), ("0.001", "0.01", "0.1", "1"))
    q.set(xlim=(0, 0.6), ylim=(0.35, 1.02), xlabel="time (µs)", ylabel="factor of the transform")
    r.set(xlim=(-15, 15), xlabel="detuning (MHz)", ylabel="change of the line (% of the height)")
    s.set(xlabel="β (kHz per 10¹² cm$^{-3}$)", ylabel="variance of the laser frequency (MHz²)")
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
        "width added at 130 °C": f"{width_added(SETTING.with_(soft=True)):.2f} MHz",
        "height lost at 100 °C": f"{100 * height_lost(SETTING.with_(temperature=100.0)):.1f}%",
        "height lost, 25 µm": f"{100 * height_lost(focus.with_(temperature=110.0)):.1f}%",
        "height lost, 25 µm, 95 °C": f"{100 * height_lost(focus.with_(temperature=95.0)):.1f}%",
        "infrared, 43 µm": f"{100 * infrared_share(SETTING):.1f}%",
        "infrared, 25 µm": f"{100 * infrared_share(focus.with_(temperature=110.0)):.1f}%",
        "seen from closer": f"{1e3 * np.interp(0.5, SHARES, distances(110.0)):.1f} mm",
        "gain, 43 µm": f"{gain_exponent(SETTING):.0f}",
        "gain, 25 µm": f"{gain_exponent(focus):.0f}",
        "stimulated, 43 µm": f"{100 * stimulated(SETTING):.2f}%",
        "stimulated, 25 µm": f"{stimulated(focus):.0f}",
        "error of the coefficient, 130 °C": f"{100 * alone / center[0]:.1f}%",
        "error of the coefficient, four temperatures": f"{100 * series / center[0]:.1f}%",
    }
    for case, v in wrong.items():
        texts |= {f"{case}, {k}": f"{100 * v[k][0]:+.1f}%".replace("-", "−") for k in names}
    texts |= {f"error, {k}": f"{100 * right[k][1]:.1f}%" for k in names}
    write_numbers(HERE, texts)
    write_numbers(HERE, texts, "APPENDIX.md")
    draw_trapped_light()
    draw_detected()


if __name__ == "__main__":
    count_photons() if "photons" in sys.argv else main()
