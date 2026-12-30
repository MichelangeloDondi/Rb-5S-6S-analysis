"""Chapter 7. Background of the line and standing wave. Writes images/background.png and the numbers of the page.

The effect of the atoms with low axial velocity is tabulated in rb5s6s/standing_wave.npz. The program
rb5s6s/background.py calculates this table in a quarter of an hour on five processors.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.special import jv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.background import (  # noqa: E402
    COMPONENTS,
    area_ratio,
    background,
    doppler_sigma,
    place,
    population,
)
from rb5s6s.beams import shift_over_coupling  # noqa: E402
from rb5s6s.constants import COLLECTION_HALF_LENGTH, WAVELENGTH  # noqa: E402
from rb5s6s.experiment import speed  # noqa: E402
from rb5s6s.model import Line, Setting, curves  # noqa: E402
from rb5s6s.modulator import meeting  # noqa: E402
from rb5s6s.reference import WIDTHS, three_ways  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import area, at  # noqa: E402
from rb5s6s.style import BLUE, GREEN, LIGHT, MUTED, ORANGE, VIOLET, WIDTH, letter, save  # noqa: E402

SETTING = Setting(length=COLLECTION_HALF_LENGTH)


class WithBackground(Line):
    """The line with the Doppler background."""

    def __init__(self, power):
        super().__init__(SETTING.with_(power=power))

    def evaluate(self, nu, names, **quantities):
        out = super().evaluate(nu, names, **quantities)
        weak = area(curves(self.setting.with_(strong=False))["line"])
        out["line"] = out["line"] + background(nu, weak, self.setting.temperature)
        return out


def slow_atoms(nu):
    """Change of the line at 225 mW by the atoms with low axial velocity."""
    whole, without = (Line(SETTING.with_(wave=wave)).evaluate(nu, ["line"], **WIDTHS)["line"] for wave in (True, False))
    return whole - without


def two_copies(waist):
    """Relative loss of height of the central of three equal replicas at 40 MHz by atoms resonant with two replicas."""
    setting, index = SETTING.with_(waist=waist, wave=True), 1.43
    met = meeting(0, index, 40.0, doppler_sigma(setting.temperature))
    with_it, without = (curves(setting, share=jv(0, index), met=v, **WIDTHS)["line"].max() for v in (met, None))
    return 1.0 - with_it / without


def draw(found):
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.4), width_ratios=(1.35, 1, 1, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    line = curves(SETTING, **WIDTHS)["line"]
    weak, height = area(curves(SETTING.with_(strong=False))["line"]), line.max()
    nu = np.unique(np.concatenate([np.linspace(-2600, 5600, 1500), *(c + np.linspace(-40, 40, 400) for c in places())]))
    total = background(nu, weak, 130.0)
    for (isotope, F), x in zip(COMPONENTS, places()):
        size = population(isotope, F) / population(85, 3)
        total = total + at(line, nu - x) * size
        side = {(85, 3): "left", (87, 2): "right"}.get((isotope, F), "center")
        name = f"$^{{{isotope}}}$Rb" + chr(10) + f"F = {F}"
        p.text(x, 1.3 * size, name, ha=side, va="bottom", linespacing=1.0, size=7)
    p.semilogy(nu, total / height, color=LIGHT, lw=1.0)

    x = np.linspace(0, 0.4, 100)
    for name, kind, color in (
        ("offset", {"offset": x}, LIGHT),
        ("width", {"width": 1 + x}, GREEN),
        ("angle", {"angle": x}, VIOLET),
    ):
        excess = 2 * area_ratio(**kind) - 1
        q.plot(100 * excess, 100 * (shift_over_coupling(**kind) - 1), color=color, lw=3.2 if name == "offset" else 1.4)
    q.text(13, 7.3, "polarization", color=VIOLET, ha="right")
    q.text(19.5, 1.6, "position, waist", color=LIGHT, ha="right", va="top")

    z = np.linspace(0, 1.5, 400)
    r.fill_between(z, 1 + np.cos(4 * np.pi * z / (1e6 * WAVELENGTH)), color=LIGHT, alpha=0.15, lw=0)
    for start, way, y, color, name in ((0.2, 0.07, 0.6, BLUE, "slow"), (0.06, 1.3, 1.3, ORANGE, "fast")):
        arrow = {"arrowstyle": "-|>,head_width=0.18,head_length=0.35", "color": color, "lw": 1.5, "shrinkA": 0}
        r.annotate("", (start + way, y), (start, y), arrowprops=arrow | {"shrinkB": 0})
        r.text(start + 0.5 * way, y + 0.1, name, color=color, ha="center")

    around = np.linspace(-25, 27, 400)
    change = slow_atoms(around)
    s.axhline(0, color=MUTED, lw=0.6)
    s.plot(around, 1e3 * change / height, color=BLUE)

    p.set(xlim=(-2600, 5600), ylim=(1e-3, 9), xlabel="detuning (MHz)", ylabel="signal / highest peak")
    q.set(xlim=(0, 20), ylim=(0, 10), xlabel="excess of the background (%)", ylabel="increase of $S/\\Omega$ (%)")
    r.set(xlim=(0, 1.5), ylim=(0, 2.1), xlabel="position along the beam (µm)", ylabel="intensity / mean")
    s.set(xlim=(-25, 27), xlabel="detuning (MHz)", ylabel="change of the line (‰)")
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "background.png")


def places():
    return [place(*c) - place(85, 3) for c in COMPONENTS]


def main():
    found = {"background": three_ways(WithBackground, SETTING), "slow": three_ways(SETTING.with_(wave=True), SETTING)}
    draw(found)
    names = ("usual", "shape", "joint")
    rows = [{"ignored": case} | {k: round(v[k][0], 4) for k in names} for case, v in found.items()]
    write_rows(HERE / "results" / "polarizability.csv", rows)
    line = curves(SETTING, **WIDTHS)["line"].max()
    weak = area(curves(SETTING.with_(strong=False))["line"])
    sigma = doppler_sigma(130)
    crossing = 2 * 43e-6 / speed(130)  # s, time in the beam
    slowest = 0.5 * WAVELENGTH / crossing  # m/s, an atom that crosses one period of the standing wave in this time
    percent = lambda v, digits=1: f"{100 * v:+.{digits}f}%".replace("-", "−")  # noqa: E731
    texts = {
        "width of the background": f"{2.3548 * sigma:.0f} MHz",
        "height of the background": f"{100 * background(0.0, weak, 130.0) / line:.1f}%",
        "slow speed": f"{slowest:.1f} m/s",
        "share of slow atoms": f"{100 * 2 * slowest / (np.sqrt(np.pi) * speed(130)):.1f}%",
        "excess for 0.2 waists": f"{100 * (2 * area_ratio(offset=0.2) - 1):.1f}%",
        "two copies, 43 µm": f"{100 * two_copies(43e-6):.2f}%",
        "two copies, 25 µm": f"{100 * two_copies(25e-6):.2f}%",
    }
    for case, v in found.items():
        texts |= {f"{case}, {k}": percent(v[k][0]) for k in names}
    write_numbers(HERE, texts)


if __name__ == "__main__":
    main()
