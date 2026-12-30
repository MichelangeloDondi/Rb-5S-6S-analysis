"""Chapter 8. Noise, detector response and frequency axis. Writes images/recording.png and the tables of the page.

One panel shows a measured sweep and needs the raw traces. `data.py` writes the tables of 2025 that this script reads.
"""

import csv
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.campaign import load_campaign  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import COMPLETE, Line  # noqa: E402
from rb5s6s.noise import running_mean, signal_level  # noqa: E402
from rb5s6s.reference import POWERS, VOLTS, WIDTHS, X, three_ways  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import BLUE, INK, MUTED, ORANGE, WIDTH, letter, save, technical  # noqa: E402
from rb5s6s.sweeps import Noise, sweeps  # noqa: E402
from rb5s6s.wander import RATE, growth  # noqa: E402

HOT = COMPLETE.with_(temperature=130.0)  # the strongest line of 2025
WINDOW = 18.0  # MHz
#: Errors of the recording: loss of the detector at the highest signal, deviation of the sweep from a straight line at
#: its ends in MHz, and amplitude and period of a ripple of the sweep in MHz
COMPRESSION, BEND, RIPPLE = 0.003, 0.02, (0.001, 9.0)


class Recorded(Line):
    """The line on a frequency axis that the analysis takes as straight."""

    def __init__(self, power, bend=0.0, ripple=0.0):
        super().__init__(COMPLETE.with_(power=power))
        self.bend, self.ripple = bend, ripple

    def evaluate(self, nu, names, **quantities):
        moved = self.bend * (nu / X[-1]) ** 2 + self.ripple * np.sin(2 * np.pi * nu / RIPPLE[1] + 0.7)
        return super().evaluate(nu + moved, names, **quantities)


def fitted(x, v, alpha):
    """Best line and residuals of one sweep, for |x| below WINDOW."""
    keep = np.abs(x) < WINDOW
    x, v = x[keep], v[keep]
    noise = Noise().sigma(signal_level(v), np.gradient(running_mean(v, 9), x), signal_level(v).max())
    shape = {"lorentz": {"lorentz": 1.0}, "sigma2": {"sigma2": 1.0}}
    fit = JointFit([Condition(Line(HOT), [(x, v, noise)], shape, {"alpha": alpha})], {"lorentz": 0.1, "sigma2": 0.1})
    nu, rest, line, height = fit.run(keep=True).residuals[0]
    return x, v - height[1], line - height[1], rest


def draw(found):
    fig, axes = plt.subplot_mosaic("prst;qust", figsize=(WIDTH, 2.6), height_ratios=(2.2, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05, hspace=0.02)
    record = load_campaign(lambda *key: key == ("4192", 130, 225))[0]
    x, v, _ = record.traces[0]
    x = x - x[np.argmax(signal_level(v))]
    rng = np.random.default_rng(8)
    twin = sweeps(Line(HOT), 1, x - 0.5, VOLTS, Noise(), rng, background=(0.02, 0.0), **WIDTHS)[0]
    for top, bottom, (a, b), alpha, color in (("p", "q", (x, v), 0.0, BLUE), ("r", "u", (x, twin[1]), 1.0, ORANGE)):
        nu, signal, line, rest = fitted(a, b, alpha)
        axes[top].plot(nu, signal, ".", color=color, ms=1.6)
        axes[top].plot(nu, line, color=INK, lw=0.8)
        axes[bottom].plot(nu, rest, ".", color=color, ms=1.2)
        axes[bottom].axhline(0, color=MUTED, lw=0.5)
        axes[top].set(xlim=(-18, 18), ylim=(-0.3, 5), xticks=(-10, 0, 10), xticklabels=(), ylabel="signal (V)")
        axes[bottom].set(
            xlim=(-18, 18), ylim=(-5, 5), xlabel="detuning (MHz)", ylabel="residual / noise", xticks=(-10, 0, 10)
        )
    axes["p"].text(-16, 4.5, "2025", color=BLUE)
    axes["r"].text(-16, 4.5, "twin", color=ORANGE)

    s, t = axes["s"], axes["t"]
    rows = noise_table()
    ratio = rows["variance"] ** 0.5 * 1e3
    law = law_of(rows) ** 0.5 * 1e3
    s.loglog(law, ratio, ".", color=BLUE, ms=3, alpha=0.7)
    s.plot((1, 100), (1, 100), color=INK, lw=0.8)
    s.set(xlim=(1.1, 80), ylim=(1.1, 80), xlabel="noise of the model (mV)", ylabel="noise of 2025 (mV)")
    for axis in (s.xaxis, s.yaxis):
        axis.set_major_locator(FixedLocator((2, 5, 10, 20, 50)))
        axis.set_major_formatter("{x:g}")
        axis.set_minor_locator(NullLocator())

    cases = (("compression", "compression"), ("bend", "curvature"), ("ripple", "ripple"))
    for i, (case, _) in enumerate(cases):
        for k, (analysis, color) in enumerate((("usual", MUTED), ("shape", ORANGE), ("joint", BLUE))):
            value = 100 * found[case][analysis][0]
            t.barh(
                -i - 0.26 * (k - 1),
                value,
                height=0.22,
                color=color,
                lw=0,
                label=technical(analysis) if i == 0 else None,
            )
    t.axvline(0, color=INK, lw=0.6)
    t.legend(loc="lower left", handlelength=0.8, borderpad=0, labelspacing=0.25)
    t.set(xlabel="polarizability bias (%)", yticks=[-i for i in range(3)], xlim=(-3.7, 2.3), ylim=(-3.4, 0.55))
    t.set_yticklabels([name for _, name in cases])
    for ax, name in zip("prst", "abcd"):
        letter(axes[ax], name)
    save(fig, HERE / "images" / "recording.png")


def noise_table():
    with open(HERE / "results" / "noise_2025.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    keys = {"height_V": "height", "signal_V": "signal", "slope2_V2_per_MHz2": "slope2", "variance_V2": "variance"}
    out = {short: np.array([float(r[name]) for r in rows]) for name, short in keys.items()}
    return out | {"condition": [(r["component"], r["temperature_C"], r["power_mW"]) for r in rows]}


def law_of(rows):
    """Variance from the noise law for every row of the table."""
    law = [Noise().sigma(s, d**0.5, h) ** 2 for s, d, h in zip(rows["signal"], rows["slope2"], rows["height"])]
    return np.array(law)


def repeated_widths():
    """Widths of the repeated sweeps of 2025 with their errors, for every condition."""
    out = {}
    with open(HERE / "results" / "repeats_2025.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (r["component"], r["temperature_C"], r["power_mW"])
            out.setdefault(key, []).append((float(r["width_MHz"]), float(r["error_MHz"])))
    return {key: np.array(v).T for key, v in out.items()}


def spread(widths, rate=0.0, per_rate=6.0):
    """Scatter of repeated widths over the expected one, if the rate of the sweep changes by `rate` between sweeps.

    A sweep that is faster by one percent makes the Lorentzian width of a fit smaller by 0.06 MHz (`per_rate`).
    """
    total, count = 0.0, 0
    for width, error in widths.values():
        weight = 1.0 / (error**2 + (per_rate * rate) ** 2)
        total += weight @ (width - weight @ width / weight.sum()) ** 2
        count += width.size - 1
    return math.sqrt(total / count)


def rate_scatter(widths):
    """The change of the rate from sweep to sweep that explains the scatter, with its error over the conditions."""
    find = lambda some: brentq(lambda rate: spread(some, rate) - 1.0, 0.0, 0.1) if spread(some) > 1.0 else 0.0  # noqa: E731
    keys, rng = list(widths), np.random.default_rng(1)
    again = [
        find({i: widths[keys[k]] for i, k in enumerate(rng.integers(0, len(keys), len(keys)))}) for _ in range(200)
    ]
    return find(widths), float(np.std(again))


def main():
    bent = lambda **kind: lambda power: Recorded(power, **kind)  # noqa: E731
    found = {
        "compression": three_ways(COMPLETE, COMPLETE, loss=COMPRESSION),
        "bend": three_ways(bent(bend=BEND), COMPLETE),
        "ripple": three_ways(bent(ripple=RIPPLE[0]), COMPLETE),
    }
    right = three_ways(COMPLETE)
    draw(found)
    names = ("usual", "shape", "joint")
    table = [{"ignored": case} | {k: round(v[k][0], 4) for k in names} for case, v in found.items()]
    write_rows(HERE / "results" / "polarizability.csv", table)
    rows = noise_table()
    ratio = (rows["variance"] / law_of(rows)) ** 0.5
    each = {}
    for key, value in zip(rows["condition"], ratio):
        each.setdefault(key, []).append(value)
    off = np.array([np.mean(v) - 1 for v in each.values()])
    percent = lambda v: f"{100 * v:+.1f}%".replace("-", "−")  # noqa: E731
    top = max(POWERS)
    height = VOLTS * Line(HOT.with_(power=top)).curves(**WIDTHS)["line"].max()
    texts = {
        "scatter of the conditions": f"{100 * off.std():.0f}%",
        "largest deviation": f"{100 * np.abs(off).max():.0f}%",
        "conditions within 10%": f"{int((np.abs(off) < 0.105).sum())}",
        "noise at the top": f"{1e3 * Noise().sigma(height, 0.0, height):.0f} mV",
        "noise at the background": f"{1e3 * Noise().sigma(0.0, 0.0, height):.0f} mV",
    }
    widths = repeated_widths()
    rate, error = rate_scatter(widths)
    texts |= {
        "scatter of repeated widths": f"{spread(widths):.1f}",
        "rate from sweep to sweep": f"{100 * rate:.2f} ± {100 * error:.2f}%",
    }
    moved = lambda size: math.sqrt(growth(1e-3 * size) * 0.06 * RATE)  # noqa: E731  MHz in 60 ms
    with open(HERE / "results" / "wander_2025.csv", encoding="utf-8") as f:
        size = {(r["power_mW"], r["temperature_C"]): float(r["size"]) for r in csv.DictReader(f)}
    texts |= {"wander": f"{1e3 * moved(size['all', 'all']):.0f} kHz"}
    texts |= {f"wander at {p} mW": f"{1e3 * moved(size[p, '130']):.0f} kHz" for p in ("225", "125")}
    for case, v in found.items():
        texts |= {f"{case}, {k}": percent(v[k][0]) for k in names}
    write_numbers(HERE, texts | {f"error, {k}": f"{100 * right[k][1]:.1f}%" for k in names})


if __name__ == "__main__":
    main()
