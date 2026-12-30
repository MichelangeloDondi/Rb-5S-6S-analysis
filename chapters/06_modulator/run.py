"""Chapter 6. Replicas of the line behind a phase modulator. Writes images/modulator.png and the tables of the page."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.special import jv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s import model as line_model  # noqa: E402
from rb5s6s.constants import COLLECTION_HALF_LENGTH  # noqa: E402
from rb5s6s.experiment import component  # noqa: E402
from rb5s6s.model import Copies, Setting, curves  # noqa: E402
from rb5s6s.modulator import index, modulated_line, push  # noqa: E402
from rb5s6s.reference import COUNT, STEP, WIDTHS, X, three_ways  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402
from rb5s6s.style import BLUE, GREEN, INK, LIGHT, MUTED, ORANGE, VIOLET, WIDTH, letter, save  # noqa: E402

SETTING = Setting(length=COLLECTION_HALF_LENGTH)
EQUAL = 1.43  # two-photon modulation index at which the replicas -1, 0 and +1 have the same height
FREE = {f"share:{k}": 1.0 for k in range(-3, 4) if k}  # the couplings of all replicas but the central one
COLORS = (INK, BLUE, GREEN, VIOLET)
AROUND = np.linspace(-6, 7, 14)  # MHz


class WithoutPush(Copies):
    """Replicas that do not shift each other."""

    def curves(self, **quantities):
        kept, line_model.push = line_model.push, lambda *_: 0.0
        try:
            return super().curves(**quantities)
        finally:
            line_model.push = kept


def displacement(frequency, full):
    """Shift of the first replica by the others in kHz, from the closed-form expression or from the modulated field."""
    s = Setting()
    without = at(curves(s, share=jv(1, EQUAL))["line"], AROUND)
    if full:
        nu = AROUND + frequency
        modulated, copies = modulated_line(component(85, 3), s.shift, s.coupling, EQUAL, frequency, s.transit, nu)
        difference = modulated - copies
    else:
        difference = 0.0
    moved = curves(s, share=jv(1, EQUAL), square=push(1, s.coupling, EQUAL, frequency))
    difference = difference + at(moved["line"], AROUND) - without
    design = np.column_stack([without, at(moved["detuning"], AROUND), np.ones(AROUND.size), AROUND])
    return -1e3 * np.linalg.lstsq(design, difference, rcond=None)[0][1]


def draw(points):
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.4), width_ratios=(1.25, 1, 1, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    nu = np.linspace(-45, 47, 921)
    comb = Copies(SETTING, 12.5, reach=6)
    top = curves(SETTING, **WIDTHS)["line"].max()
    for i, both in enumerate((0.85, EQUAL, 2.405)):
        line = comb.evaluate(nu, ["line"], index=both, **WIDTHS)["line"] / top
        p.plot(nu, line - 0.8 * i, color=LIGHT, lw=1.2)
        p.text(46, 0.17 - 0.8 * i, f"{both:g}", ha="right", color=INK)
    x = np.linspace(0, 4, 200)
    for k, color in enumerate(COLORS):
        q.plot(x, jv(k, x) ** 2, color=color)
    for k, place in enumerate(((0.62, 0.93), (1.75, 0.36), (3.0, 0.255), (3.55, 0.03))):
        q.text(*place, f"k = {k}" if k == 0 else f"±{k}", color=COLORS[k], ha="left")
    q.axvline(2.405, color=MUTED, lw=0.7, ls=(0, (4, 3)))
    share = np.linspace(0.02, 1, 30)
    for power, color in ((0.225, BLUE), (0.5, "#123f7a")):
        setting = SETTING.with_(power=power)
        weak = curves(setting.with_(strong=False), **WIDTHS)["line"].max()
        height = lambda v: curves(setting, share=v, **WIDTHS)["line"].max() / (v**2 * weak)  # noqa: B023, E731
        r.plot(share, [height(v) for v in share], color=color)
        places = [abs(jv(k, EQUAL)) for k in range(4)]
        r.plot(places, [height(v) for v in places], "o", color=color, mfc="white")
        r.text(0.03, height(0.75) - 0.012, f"{1e3 * power:.0f} mW", color=color, va="top")
    frequencies = np.linspace(10, 60, 61)
    s.plot(frequencies, [displacement(f, False) for f in frequencies], color=ORANGE)
    s.plot(*zip(*points.items()), "o", color=INK, mfc="white")

    p.set(xlim=(-45, 47), ylim=(-1.7, 0.85), xlabel="detuning (MHz)", ylabel="signal", yticks=())
    q.set(xlim=(0, 4), ylim=(0, 1.02), xlabel="two-photon modulation index", ylabel="height of a replica")
    r.set(xlim=(0, 1.02), ylim=(0.7, 1.01), xlabel="Rabi frequency of the replica", ylabel="height / weak-field height")
    s.set(xlim=(10, 60), ylim=(-11, 0), xlabel="modulation frequency (MHz)", ylabel="shift of the replica (kHz)")
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "modulator.png")


def main():
    points = {f: displacement(f, True) for f in (12.5, 25.0, 40.0)}
    draw(points)
    s = Setting()
    frequency = 40.0
    x = np.arange(-3 * frequency - 15, 3 * frequency + 15, STEP)
    copies = lambda power: Copies(SETTING.with_(power=power), frequency, 4)  # noqa: E731
    without = lambda power: WithoutPush(SETTING.with_(power=power), frequency, 4)  # noqa: E731
    options = {"x": x, "count": COUNT * X.size / x.size, "fixed": {"index": EQUAL}}
    right = three_ways(copies, copies, free=FREE, **options)
    ignored = three_ways(copies, without, free=FREE, **options)
    bessel = three_ways(copies, copies, true={"index": EQUAL, "share:0": 1.01}, **options)
    names = ("usual", "shape", "joint")
    rows = [
        {"analysis": k, "push ignored": round(ignored[k][0], 5), "copy 0 wrong by 1%": round(bessel[k][0], 5)}
        for k in names
    ]
    write_rows(
        HERE / "results" / "polarizability.csv", [r | {"error": round(right[r["analysis"]][1], 4)} for r in rows]
    )
    percent = lambda v: f"{100 * v:+.1f}%".replace("-", "−")  # noqa: E731
    texts = {
        "push at the center": f"{abs(1e3 * push(1, s.coupling, EQUAL, 12.5)):.0f} kHz",
        "shift at 12.5 MHz": f"{abs(points[12.5]):.1f} kHz",
        "shift at 40 MHz": f"{abs(points[40.0]):.1f} kHz",
        "height of three copies": f"{100 * jv(0, EQUAL) ** 2:.0f}%",
        "index with delay, 12.5 MHz": f"{100 * (1 - index(1, 12.5, 2e-3) / 2):.1f}%",
        "index with delay, 40 MHz": f"{100 * (1 - index(1, 40.0, 2e-3) / 2):.1f}%",
    }
    for k in names:
        texts |= {f"push, {k}": percent(ignored[k][0]), f"bessel, {k}": percent(bessel[k][0])}
        texts[f"error, {k}"] = f"{100 * right[k][1]:.1f}%"
    write_numbers(HERE, texts)


if __name__ == "__main__":
    main()
