"""Chapter 4. Imperfect beams.

python run.py lines     results/lines.csv, the lines of imperfect beams path by path, five minutes
python run.py           images/beams.png, images/returning_beam.png and the numbers of the page
"""

import csv
import sys
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.beam import ClippedBeam  # noqa: E402
from rb5s6s.beams import Clipped, Fields, Pair, shift_over_coupling  # noqa: E402
from rb5s6s.constants import COLLECTION_HALF_LENGTH, WAVELENGTH  # noqa: E402
from rb5s6s.experiment import component, speed  # noqa: E402
from rb5s6s.model import Line, Setting, curves  # noqa: E402
from rb5s6s.paths import path_line  # noqa: E402
from rb5s6s.reference import POWERS, WIDTHS, three_ways  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import at, jitter, nodes, refine, slope  # noqa: E402
from rb5s6s.style import BLUE, GREEN, INK, LIGHT, MUTED, ORANGE, VIOLET, WIDTH, letter, save, technical  # noqa: E402
from rb5s6s.two_beams import RealLine, changes, ring_of_fiber  # noqa: E402

COARSE = nodes(64)
SMALL = 0.1  # magnitude of each of the four differences between the two beams, a loss of 1%
DIFFERENCES = {"distance": "displacement", "angle": "tilt", "width": "waist", "focus": "axial focus position"}
ANALYSES = (("usual", MUTED), ("shape", ORANGE), ("joint", BLUE))


def calculate(names=(*DIFFERENCES, "clipped")):
    """Differences of the lines from those of equal Gaussian beams, with the same paths, so that errors cancel."""
    kept, atom = [], component(85, 3)
    if (HERE / "results" / "lines.csv").exists():
        with open(HERE / "results" / "lines.csv", encoding="utf-8") as f:
            kept = [r for r in csv.DictReader(f) if r["beam"] not in names]

    def line(light, setting, atom=atom, **options):
        return path_line(atom, light, setting.waist, speed(setting.temperature), COARSE, n_x=28, **options)

    def rows(name, power, change):
        print(name, power, flush=True)
        head = {"beam": name, "power_W": power}
        return [head | {"detuning_MHz": f"{x:.5f}", "change": f"{y:.6e}"} for x, y in zip(COARSE, change)]

    full, out = Setting(), []
    for name in DIFFERENCES:
        if name in names:
            options = {"directions": 1, "n_r": 16} if name in ("width", "focus") else {"directions": 2, "n_r": 24}
            real = [line(Fields(full, **{name: v}), full, **options) for v in (SMALL, -SMALL)]
            out += rows(name, full.power, 0.5 * (real[0] + real[1]) - line(Fields(full), full, **options))
    for power in POWERS if "clipped" in names else ():
        here, broader = Setting(power=power), replace(atom, extra=WIDTHS["lorentz"])
        cut, whole = (line(light(here), here, broader, n_r=14, edge=4.0) for light in (Clipped, Pair))
        out += rows("clipped", power, cut - whole)
    write_rows(HERE / "results" / "lines.csv", kept + out)


def path_by_path(name, power):
    """The change of one beam at the detunings COARSE, from results/lines.csv."""
    with open(HERE / "results" / "lines.csv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["beam"] == name and float(r["power_W"]) == power]
    return np.array([float(r["change"]) for r in rows])


class Imperfect(Line):
    """The line of an imperfect beam at one power, for the simulation of sweeps."""

    def __init__(self, name, power):
        super().__init__(Setting(power=power))
        self.change = refine(path_by_path(name, power))

    def curves(self, lorentz, sigma2):
        line = jitter(curves(self.setting, lorentz=lorentz)["line"] + self.change, sigma2**0.5)
        return {"line": line, "detuning": slope(line)}


def draw(found):
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.35), width_ratios=(1, 1, 1, 1.25), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    x = np.linspace(0, 0.4, 100)
    for name, ratio, color in (
        ("displacement", shift_over_coupling(offset=x), LIGHT),
        ("waist", shift_over_coupling(width=1 + x), GREEN),
        ("power", shift_over_coupling(power=1 + x), ORANGE),
        ("polarization", shift_over_coupling(angle=x), VIOLET),
    ):
        p.plot(x, 100 * (ratio - 1), color=color)
        if name == "polarization":
            p.text(0.27, 4.6, name, color=color, ha="right")
        else:
            p.text(0.407, 100 * (ratio[-1] - 1), name, color=color, va="center")
    clipped = ClippedBeam.with_waist(43e-6)
    rayleigh = np.pi * 43e-6**2 / WAVELENGTH
    radius = np.linspace(0, 160e-6, 400)
    q.semilogy(1e6 * radius, np.exp(-2 * (radius / 43e-6) ** 2), color=MUTED)
    q.semilogy(1e6 * radius, np.maximum(clipped.intensity(radius, np.zeros(400)), 1e-9), color=BLUE)
    z = np.linspace(-7.5e-3, 7.5e-3, 301)
    r.axvspan(-1e3 * COLLECTION_HALF_LENGTH, 1e3 * COLLECTION_HALF_LENGTH, color=BLUE, alpha=0.1, lw=0)
    r.plot(1e3 * z, 1 / (1 + (z / rayleigh) ** 2), color=MUTED, label="Gaussian")
    r.plot(1e3 * z, clipped.intensity(np.zeros(301), z), color=BLUE, label="clipped")
    r.legend(loc="lower center", handlelength=1.2, borderpad=0)
    cases = ("length", "clipped")
    for i, case in enumerate(cases):
        for k, (analysis, color) in enumerate(ANALYSES):
            value = 100 * found[case][analysis][0]
            y = -i - 0.26 * (k - 1)
            s.barh(y, value, height=0.22, color=color, lw=0, label=technical(analysis) if i == 0 else None)
    s.axvline(0, color=INK, lw=0.6)
    s.legend(loc="center left", bbox_to_anchor=(0.0, 0.62), handlelength=0.8, borderpad=0, labelspacing=0.25)

    p.set(xlim=(0, 0.4), ylim=(0, 5), xlabel="relative mismatch", ylabel="increase of $S/\\Omega$ (%)")
    q.set(xlim=(0, 160), ylim=(1e-5, 1.3), xlabel="distance from the axis (µm)", ylabel="intensity at the focus")
    r.set(xlim=(-7.5, 7.5), ylim=(0, 1.05), xlabel="distance from the focus (mm)", ylabel="intensity on the axis")
    s.set(xlabel="polarizability bias (%)", yticks=[0, -1], ylim=(-1.6, 0.55))
    s.set_yticklabels(("detected\nlength", "clipping"))
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "beams.png")


def draw_returning():
    """The four types of misalignment of the retroreflected beam, and the change of the line by each."""
    fig, axes = plt.subplots(2, 4, figsize=(WIDTH, 3.0), height_ratios=(0.8, 1), layout="constrained", sharey="row")
    fig.get_layout_engine().set(w_pad=0.03, h_pad=0.03, wspace=0.04, hspace=0.06)
    z = np.linspace(-2.6, 2.6, 201)
    shown = {"distance": (1.2, 0, 0, 0), "angle": (0, 1.1, 0, 0), "width": (0, 0, 0.7, 0), "focus": (0, 0, 0, 0.9)}
    height = curves(Setting(), **WIDTHS)["line"].max()
    for i, (name, label) in enumerate(DIFFERENCES.items()):
        top, below = axes[:, i]
        distance, angle, width, focus = shown[name]
        for half, color in ((0.5, BLUE), (-0.5, ORANGE)):
            waist = 1 + half * width
            axis = half * (distance + angle * z)
            radius = waist * np.sqrt(1 + ((z + 2 * half * focus) / waist**2) ** 2)
            top.fill_between(z, axis - radius, axis + radius, color=color, alpha=0.18, lw=0)
            top.plot(z, axis + radius, color=color, lw=0.9)
            top.plot(z, axis - radius, color=color, lw=0.9)
            top.plot(z, axis, color=color, lw=0.6, ls=(0, (4, 3)))
        top.set(xlim=(-2.6, 2.6), ylim=(-5.2, 4.1), xticks=[], yticks=[])
        top.set_title(label)
        for side in ("left", "bottom"):
            top.spines[side].set_visible(False)
        nu = np.linspace(-12, 12, 241)
        below.plot(nu, 1e3 * at(SMALL**2 * changes(Setting(length=0.0))[name], nu) / height, color=BLUE)
        below.plot(COARSE, 1e3 * path_by_path(name, 0.225) / height, "o", color=INK, ms=2.2, mew=0)
        below.axhline(0, color=MUTED, lw=0.5)
        below.set(xlim=(-12, 12), xticks=(-10, 0, 10), xlabel="detuning (MHz)")
        letter(top, "abcd"[i])
    axes[0, 0].text(-2.5, -5.0, "forward →", color=BLUE, size=7)
    axes[0, 0].text(2.5, -5.0, "← retroreflected", color=ORANGE, size=7, ha="right")
    axes[1, 0].set_ylabel("change (0.1% of the height)")
    save(fig, HERE / "images" / "returning_beam.png")


def main():
    thin, long = Setting(), Setting(length=COLLECTION_HALF_LENGTH)
    found = {"length": three_ways(long, thin), "shorter": three_ways(long, long.with_(length=0.9 * long.length))}
    found["clipped"] = three_ways(lambda power: Imperfect("clipped", power), thin)
    for name in DIFFERENCES:
        found[name] = three_ways(lambda power: RealLine(thin.with_(power=power)), thin, true={name: SMALL**2})
    right = three_ways(long)
    draw(found)
    draw_returning()
    names = [k for k, _ in ANALYSES]
    rows = [{"ignored": case} | {k: round(found[case][k][0], 4) for k in names} for case in found]
    rows.append({"ignored": "nothing, statistical error"} | {k: round(right[k][1], 4) for k in names})
    write_rows(HERE / "results" / "polarizability.csv", rows)
    percent = lambda v, digits=1: f"{100 * v:+.{digits}f}%".replace("-", "−")
    rayleigh, divergence = np.pi * thin.waist**2 / WAVELENGTH, WAVELENGTH / np.pi / thin.waist
    texts = {
        "ratio, 1% lost": percent(shift_over_coupling(offset=SMALL) - 1, 2),
        "angle 5°": percent(shift_over_coupling(angle=np.radians(5)) - 1, 2),
        "power 0.94": percent(shift_over_coupling(power=0.94) - 1, 2),
        "distance": f"{1e6 * SMALL * thin.waist:.1f} µm",
        "angle": f"{1e3 * SMALL * divergence:.1f} mrad",
        "focus": f"{2e3 * SMALL * rayleigh:.1f} mm",
        "clipped peak": f"{100 * Clipped(thin).peak:.0f}%",
        "ring of a fiber": f"{100 * ring_of_fiber(2.2):.0f}%",
    }
    found["returning"] = {k: max((found[name][k] for name in DIFFERENCES), key=lambda v: abs(v[0])) for k in names}
    for case in ("length", "shorter", "clipped", "returning"):
        texts |= {f"{case}, {k}": percent(found[case][k][0]) for k in names}
    texts |= {f"clipped, {k}, whole": f"{100 * abs(found['clipped'][k][0]):.0f}%" for k in ("usual", "shape")}
    write_numbers(HERE, texts | {f"error, {k}": f"{100 * right[k][1]:.1f}%" for k in names})


if __name__ == "__main__":
    calculate() if "lines" in sys.argv else main()
