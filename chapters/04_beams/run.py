"""Chapter 4. Real beams.

python run.py lines     results/lines.csv, the lines of three imperfect beams at five powers, ten minutes
python run.py           images/beams.png and the numbers of the page, from these lines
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
from rb5s6s.beams import Clipped, Pair, shift_over_coupling  # noqa: E402
from rb5s6s.constants import COLLECTION_HALF_LENGTH, WAVELENGTH  # noqa: E402
from rb5s6s.experiment import component, speed  # noqa: E402
from rb5s6s.model import Line, Setting, curves  # noqa: E402
from rb5s6s.paths import path_line  # noqa: E402
from rb5s6s.reference import POWERS, WIDTHS, three_ways  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import jitter, nodes, refine, slope  # noqa: E402
from rb5s6s.style import BLUE, GREEN, INK, LIGHT, MUTED, ORANGE, VIOLET, WIDTH, letter, save  # noqa: E402

COARSE = nodes(64)
OFFSET, WIDER = 0.2, 1.1
ANALYSES = (("usual", MUTED), ("shape", ORANGE), ("joint", BLUE))


def calculate():
    """Differences of the lines from those of equal Gaussian beams, with the same paths, so that errors cancel."""
    rows = []
    for power in POWERS:
        setting = Setting(power=power)
        atom = replace(component(85, 3), extra=WIDTHS["lorentz"])

        def line(light, directions, edge):
            options = {"directions": directions, "n_x": 28, "n_r": 14, "edge": edge}
            return path_line(atom, light, setting.waist, speed(setting.temperature), COARSE, **options)

        flat, round_ = line(Pair(setting), 4, 2.9), line(Pair(setting), 1, 4.0)
        beams = {
            "offset": line(Pair(setting, offset=OFFSET), 4, 2.9) - flat,
            "wider": line(Pair(setting, width=WIDER), 1, 4.0) - round_,
            "clipped": line(Clipped(setting), 1, 4.0) - round_,
        }
        for name, change in beams.items():
            rows += [
                {"beam": name, "power_W": power, "detuning_MHz": f"{x:.5f}", "change": f"{y:.6e}"}
                for x, y in zip(COARSE, change)
            ]
        print(power, flush=True)
    write_rows(HERE / "results" / "lines.csv", rows)


class Imperfect(Line):
    """The line of an imperfect beam at one power, for the simulation of sweeps."""

    def __init__(self, name, power):
        super().__init__(Setting(power=power))
        with open(HERE / "results" / "lines.csv", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["beam"] == name and float(r["power_W"]) == power]
        self.change = refine(np.array([float(r["change"]) for r in rows]))

    def curves(self, lorentz, sigma2):
        line = jitter(curves(self.setting, lorentz=lorentz)["line"] + self.change, sigma2**0.5)
        return {"line": line, "detuning": slope(line)}


def draw(found):
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.35), width_ratios=(1, 1, 1, 1.25), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    x = np.linspace(0, 0.4, 100)
    for name, ratio, color in (
        ("offset", shift_over_coupling(offset=x), LIGHT),
        ("width", shift_over_coupling(width=1 + x), GREEN),
        ("power", shift_over_coupling(power=1 + x), ORANGE),
        ("angle", shift_over_coupling(angle=x), VIOLET),
    ):
        p.plot(x, 100 * (ratio - 1), color=color)
        if name == "angle":
            p.text(0.24, 4.3, name, color=color, ha="right")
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
    cases = ("length", "clipped", "offset", "wider")
    for i, case in enumerate(cases):
        for k, (analysis, color) in enumerate(ANALYSES):
            value = 100 * found[case][analysis][0]
            y = -i - 0.26 * (k - 1)
            s.barh(y, value, height=0.22, color=color, lw=0, label=analysis if i == 0 else None)
    s.axvline(0, color=INK, lw=0.6)
    s.legend(loc="lower left", handlelength=0.8, borderpad=0, labelspacing=0.25)

    p.set(xlim=(0, 0.4), ylim=(0, 5), xlabel="difference between the beams", ylabel="shift / coupling (+%)")
    q.set(xlim=(0, 160), ylim=(1e-5, 1.3), xlabel="distance from the axis (µm)", ylabel="intensity in the focus")
    r.set(xlim=(-7.5, 7.5), ylim=(0, 1.05), xlabel="distance from the focus (mm)", ylabel="intensity on the axis")
    s.set(xlabel="error of the polarizability (%)", yticks=[0, -1, -2, -3], ylim=(-3.9, 0.55))
    s.set_yticklabels(("length", "clipping", "offset", "width"))
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "beams.png")


def main():
    thin, long = Setting(), Setting(length=COLLECTION_HALF_LENGTH)
    found = {"length": three_ways(long, thin), "shorter": three_ways(long, long.with_(length=0.9 * long.length))}
    for name in ("clipped", "offset", "wider"):
        found[name] = three_ways(lambda power, name=name: Imperfect(name, power), thin)
    right = three_ways(long)
    draw(found)
    names = [k for k, _ in ANALYSES]
    rows = [{"ignored": case} | {k: round(found[case][k][0], 4) for k in names} for case in found]
    rows.append({"ignored": "nothing, statistical error"} | {k: round(right[k][1], 4) for k in names})
    write_rows(HERE / "results" / "polarizability.csv", rows)
    percent = lambda v, digits=1: f"{100 * v:+.{digits}f}%".replace("-", "−")
    texts = {
        "offset 0.2": percent(shift_over_coupling(offset=0.2) - 1),
        "width 10%": percent(shift_over_coupling(width=1.1) - 1, 2),
        "angle 5°": percent(shift_over_coupling(angle=np.radians(5)) - 1, 2),
        "power 0.94": percent(shift_over_coupling(power=0.94) - 1, 2),
        "clipped peak": f"{100 * Clipped(thin).peak:.0f}%",
    }
    for case in ("length", "shorter", "clipped", "offset", "wider"):
        texts |= {f"{case}, {k}": percent(found[case][k][0]) for k in names}
    whole = lambda v: f"{100 * abs(v):.0f}%"  # noqa: E731
    for case in ("clipped", "length"):
        texts |= {f"{case}, {k}, whole": whole(found[case][k][0]) for k in ("usual", "shape")}
    write_numbers(HERE, texts | {f"error, {k}": f"{100 * right[k][1]:.1f}%" for k in names})


if __name__ == "__main__":
    calculate() if "lines" in sys.argv else main()
