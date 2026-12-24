"""Chapter 13. The total error.

python run.py beams    results/beams.csv, the lines of four other beams at five powers, five minutes
python run.py blind    results/blind.csv, analysis of the hidden lines of the second program
python run.py          images/total_error.png and the numbers of the page
"""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator
from scipy.interpolate import CubicSpline

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.beams import Clipped, Halo, Pair, oval_line  # noqa: E402
from rb5s6s.design import QUANTITIES, Run  # noqa: E402
from rb5s6s.experiment import component, speed  # noqa: E402
from rb5s6s.imperfections import GROUPS, SIZES, OtherBeams, add_imperfections, budget  # noqa: E402
from rb5s6s.joint import JointFit  # noqa: E402
from rb5s6s.model import COMPLETE, Setting  # noqa: E402
from rb5s6s.paths import path_line  # noqa: E402
from rb5s6s.reference import (  # noqa: E402
    LABORATORIES,
    LENGTH,
    POWERS,
    SAMPLES,
    SIGNAL,
    STABILITY,
    START,
    STEP,
    length_effect,
    series,
    volts,
    widths,
)
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import at, jitter, nodes, refine  # noqa: E402
from rb5s6s.style import BLUE, INK, LIGHT, MUTED, ORANGE, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402
from rb5s6s.three_ways import by_center, information_of_moments  # noqa: E402
from rb5s6s.vapor import table  # noqa: E402

HOUR = 6000  # sweeps of 50 MHz in one hour, at 85 MHz per second
SHARE = 0.01  # power in a halo that is twice as wide as the beam
APART, WIDER, OVAL = 0.2, 0.1, 0.2  # distance and difference of the two beams, difference between the axes of the focus
OLD = COMPLETE.with_(temperature=130.0, trapped=False)  # what the lines of the second program contain


def calculate_beams():
    """Changes of the line by four other beams, from two lines with the same paths, so that errors cancel."""
    t, rows = COMPLETE.temperature, []
    atom = replace(component(85, 3), extra=widths(t)["lorentz"])
    for power in POWERS:
        setting = Setting(power=power, temperature=t)

        def line(light, directions=1, edge=4.0):
            options = {"directions": directions, "n_x": 28, "n_r": 14, "edge": edge}
            return path_line(atom, light, setting.waist, speed(t), nodes(64), **options)

        plain, q = line(Pair(setting)), 1.0 + WIDER
        # with a wider returning beam the power grows, so that the mean intensity at the center stays
        more = setting.with_(power=power * (1.0 + setting.retro) / (1.0 + setting.retro / q**2))
        changes = {
            "halo": line(Halo(setting, SHARE)) - plain,
            "apart": line(Pair(setting, offset=APART), 4, 2.9) - line(Pair(setting), 4, 2.9),
            "wider": line(Pair(more, width=q)) - plain,
            "cut": line(Clipped(setting)) - plain,
        }
        for name, change in changes.items():
            rows += [
                {"beam": name, "power_W": power, "detuning_MHz": f"{x:.5f}", "change": f"{y:.6e}"}
                for x, y in zip(nodes(64), change)
            ]
        print(power, flush=True)
    write_rows(HERE / "results" / "beams.csv", rows)


@lru_cache(None)
def changes(power):
    """Changes of the line at one power by other beams, for the value 1 of their sizes in imperfections.BEAMS.

    "cut" is the change by the bore that cut the beam of 2025.
    """
    unit = {"halo": SHARE, "apart": APART**2, "wider": WIDER, "cut": 1.0}
    rows = [r for r in read("beams") if float(r["power_W"]) == power]
    out = {k: refine(np.array([float(r["change"]) for r in rows if r["beam"] == k])) / v for k, v in unit.items()}
    s = COMPLETE.with_(power=power)
    extra, vapor = widths(s.temperature)["lorentz"], table(component(s.isotope, s.F))

    def line(transit):
        return vapor.line(s.shift, s.coupling, transit, extra, s.slices())["line"]

    out["oval"] = (oval_line(line, s.transit, 1.0 + OVAL) - line(s.transit)) / OVAL**2
    return {k: jitter(v, QUANTITIES["sigma2"] ** 0.5) for k, v in out.items()}


def cut_beam():
    """Result of the joint fit, which knows only Gaussian beams, for sweeps of the beam that the bore cut in 2025."""
    conditions = []
    for power in POWERS:
        c = Run(COMPLETE.with_(power=power), HOUR / len(POWERS)).condition(stable=True)
        x, v, noise = c.sweeps[0]
        c.sweeps = [(x, v + volts(c.line.setting) * at(changes(power)["cut"], x), noise)]
        c.depends["lorentz"] = {"lorentz": 1.0}
        conditions.append(c)
    start = {n: QUANTITIES.get(n, 0.1) for n in ("alpha", "gain", "waist", "length", "lorentz", "sigma2", "zero")}
    return JointFit(conditions, start, {"length": (1.0, LENGTH)}).run(iterations=100)


def experiment(count, stable=True):
    """The conditions of five powers with all imperfections, and the first values of all quantities."""
    conditions = []
    for power in POWERS:
        c = Run(COMPLETE.with_(power=power), count / len(POWERS)).condition(stable)
        c.line = OtherBeams(COMPLETE.with_(power=power), {k: v for k, v in changes(power).items() if k in SIZES})
        conditions.append(c)
    top = max(c.sweeps[0][1].max() for c in conditions)
    for c in conditions:
        add_imperfections(c, top, f"{1e3 * c.line.setting.power:.0f}")
    names = dict.fromkeys(n for c in conditions for d in c.depends.values() for n in d)
    return conditions, {n: QUANTITIES.get(n, 0.0) for n in names}


def total(count, stable=True, known=None):
    """The budget of the polarizability for `count` sweeps, with the intensity known to the relative error `known`."""
    conditions, start = experiment(count, stable)
    fit = JointFit(conditions, start)
    matrix, i, k = fit.information(), fit.names.index("gain"), fit.names.index("length")
    matrix[i, i] += 0.0 if known is None else known**-2
    matrix[k, k] += LENGTH**-2
    return fit, matrix, budget(fit.names, matrix, known=("beta",))


def read(name):
    with open(HERE / "results" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


#: The imperfections with their sizes as the figure shows them
SHOWN = {
    "detector": "detector, 0.3%",
    "trapped light": "trapped light, 20%",
    "ripple of the sweep": "ripples, 1 kHz",
    "drift of the laser": "laser drift, 3 kHz",
    "bend of the sweep": "bend, 20 kHz",
    "halo of the beam": "halo, 1%",
    "distance of the two beams": "beams apart, 0.1 waists",
    "widths of the two beams": "beam widths, 3%",
    "oval focus": "oval focus, 10%",
    "ratios of the powers": "power ratios, 0.3%",
}


def draw(parts, times, curves, bars, blind):
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.5), width_ratios=(1.15, 1, 1, 0.9), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    groups = sorted(GROUPS, key=lambda g: -parts[g][0])
    for i, group in enumerate(groups):
        ignored, fitted = parts[group]
        p.barh(-i + 0.2, 100 * ignored, height=0.36, color=MUTED, lw=0, label="ignored" if i == 0 else None)
        p.barh(-i - 0.2, 100 * fitted, height=0.36, color=BLUE, lw=0, label="fitted" if i == 0 else None)
    p.set_yticks([-i for i in range(len(groups))], [SHOWN[g] for g in groups], size=7)
    p.legend(loc="lower right", handlelength=0.8, borderpad=0, labelspacing=0.25)
    minutes = times / HOUR * 60
    for name, color, style in (
        ("noise", BLUE, (0, (1, 1.5))),
        ("fitted", BLUE, "-"),
        ("usual, average", MUTED, "-"),
        ("usual, very good", MUTED, (0, (4, 2))),
    ):
        q.loglog(minutes, 100 * np.array(curves[name]), color=color, ls=style)
    for i, (laboratory, values) in enumerate(bars.items()):
        for k, (value, color) in enumerate(zip(values, (MUTED, BLUE, LIGHT))):
            r.bar(i + 0.28 * (k - 1), 100 * value, width=0.26, color=color, lw=0)
            r.text(i + 0.28 * (k - 1), 100 * value + 0.06, f"{100 * value:.1f}", ha="center", size=7)
    r.set_xticks(range(len(bars)), [f"{name}{chr(10)}laboratory" for name in bars])
    for name, color in (("alpha", BLUE), ("gain", ORANGE)):
        x, y, e = (np.array([b[k] for b in blind if b["quantity"] == name]) for k in ("true", "found", "error"))
        s.errorbar(x, y, e, fmt="o", color=color, ms=3, mfc="white", lw=1)
    s.plot((0.6, 1.5), (0.6, 1.5), color=INK, lw=0.7)
    q.yaxis.set_major_locator(FixedLocator((0.5, 1, 2, 5)))
    q.xaxis.set_major_locator(FixedLocator((1, 10, 100)))
    for axis in (q.xaxis, q.yaxis):
        axis.set_major_formatter("{x:g}")
        axis.set_minor_locator(NullLocator())
    p.set(xlabel="error of the polarizability (%)")
    q.set(xlabel="recording time (min)", ylabel="error of the polarizability (%)")
    r.set(ylabel="total error after one hour (%)")
    s.set(xlabel="hidden value", ylabel="value found", xlim=(0.6, 1.5), ylim=(0.6, 1.5))
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "total_error.png")


def usual(count, intensity):
    """Total error of the usual analysis: noise, laser drift, ratios of the powers, detected length and intensity."""
    each = count / len(POWERS)
    laser = np.hypot(STABILITY / each**0.5, SIZES["laser"])
    found = by_center(series(COMPLETE, COMPLETE, count=each), reference=laser, start=dict(START))
    others = SIZES["meter"] ** 2 + length_effect() ** 2
    return float(np.sqrt((found.error / found.alpha) ** 2 + others + intensity**2))


def hidden_lines():
    """The lines of the second program, {set: {power: (detuning, signal)}}, scaled to the heights of 2025."""
    out = {}
    with open(HERE / "blind" / "lines.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            here = out.setdefault((r["set"], r["standing_wave"] == "True"), {})
            here.setdefault(float(r["power_W"]), []).append((float(r["detuning_MHz"]), float(r["signal"])))
    for lines in out.values():
        top = max(v for rows in lines.values() for _, v in rows)
        for power, rows in lines.items():
            x, v = np.array(rows).T
            lines[power] = x, v * SIGNAL / top
    return out


def hidden_experiment(arguments):
    """Joint fit of one hour of sweeps of one hidden set. Without a seed there is no noise.

    The noise is that of the detector and that of the laser frequency. The laboratory also measures the detected length,
    with an error of LENGTH. This is the only hidden value that enters, and it enters with this error.
    """
    name, wave, lines, seed, length = arguments
    rng, conditions = np.random.default_rng(seed), []
    draw = (lambda *size: rng.normal(size=size)) if seed is not None else (lambda *size: np.zeros(size))
    for power, (x, v) in lines.items():
        run = Run(OLD.with_(power=power, wave=wave), HOUR / len(lines))
        c = run.condition(stable=True)
        v = CubicSpline(x, v)(x - c.reference * draw(1))
        each = Noise().sigma(v, np.gradient(v, x)) / (run.count * SAMPLES * STEP) ** 0.5
        c.sweeps = [(x, v + each * draw(x.size), each)]
        c.depends["lorentz"] = {"lorentz": 1.0}
        conditions.append(c)
    start = {"alpha": 1.0, "gain": 1.0, "waist": 1.0, "length": 1.0, "lorentz": 0.2, "sigma2": 0.14, "zero": 0.0}
    measured = {"length": (length + LENGTH * float(draw(1)[0]), LENGTH)}
    fit = JointFit(conditions, start, measured).run(iterations=100)
    row = {"set": name, "seed": "" if seed is None else seed, "chi2": f"{fit.chi2:.4g}"}
    return row | {f"{k}{e}": f"{v:.6g}" for k in start for e, v in (("", fit[k]), (" error", fit.error(k)))}


def hidden_values():
    """The hidden values of each set. The program that wrote them kept them back until the fits were done."""
    truth = json.loads((HERE / "blind" / "hidden.json").read_text(encoding="utf-8"))
    return {name: values for name, values in truth.items() if name.startswith("set")}


def calculate_blind(count=100):
    """All hidden sets, without noise and with `count` draws of it. No two sets share their random numbers."""
    lines = hidden_lines()
    lengths = {name: values["h"] for name, values in hidden_values().items()}
    jobs = []
    for i, ((name, wave), one) in enumerate(lines.items()):
        jobs += [(name, wave, one, seed, lengths[name]) for seed in (None, *range(1000 * i, 1000 * i + count))]
    with ProcessPoolExecutor(5) as pool:
        write_rows(HERE / "results" / "blind.csv", list(pool.map(hidden_experiment, jobs, chunksize=5)))


def compare():
    """Values found in the hidden sets against the true ones, for polarizability and intensity."""
    out = []
    for name, hidden in hidden_values().items():
        rows = [r for r in read("blind") if r["set"] == name]
        values = {"alpha": hidden["a"], "gain": hidden["g"] / hidden["q"] ** 2}  # the intensity follows from both
        for key, true in (values | {"waist": hidden["q"], "length": hidden["h"]}).items():
            still = next(float(r[key]) for r in rows if not r["seed"]) / true - 1
            found, error = (np.array([float(r[k]) for r in rows if r["seed"]]) for k in (key, f"{key} error"))
            inside = np.mean(np.abs(found - true) < error)
            scatter = found.std(ddof=1) / true
            out.append({"set": name, "quantity": key, "true": true, "found": found[0], "error": error[0]})
            out[-1] |= {"without_noise": still, "scatter": scatter, "inside": inside, "experiments": found.size}
    return out


def main():
    fit, matrix, parts = total(HOUR)
    names, known = fit.names, np.zeros_like(fit.information())
    k = names.index("length")
    known[k, k] = LENGTH**-2
    counts = np.geomspace(HOUR / 60, 10 * HOUR, 30)
    curves = {k: [] for k in ("noise", "fitted", "usual, average", "usual, very good")}
    for count in counts:
        swept = (matrix - known) * count / HOUR + known
        here = budget(names, swept, known=("beta",))
        for k in ("noise", "fitted"):
            curves[k].append(here[k])
        for k, v in LABORATORIES.items():
            curves[f"usual, {k}"].append(usual(count, v))
    bars = {k: (usual(HOUR, v), parts["fitted"], total(HOUR, known=v)[2]["fitted"]) for k, v in LABORATORIES.items()}
    blind = compare()
    draw(parts, counts, curves, bars, blind)
    write_rows(
        HERE / "results" / "budget.csv",
        [{"imperfection": g, "ignored": f"{parts[g][0]:.4g}", "fitted": f"{parts[g][1]:.4g}"} for g in GROUPS],
    )
    write_rows(
        HERE / "results" / "compared.csv",
        [{k: f"{v:.5g}" if isinstance(v, float) else v for k, v in r.items()} for r in blind],
    )
    percent = lambda v: f"{100 * v:.1f}%"  # noqa: E731
    texts = {k: percent(parts[k]) for k in ("noise", "ignored", "fitted")}
    better = budget(names, matrix, known=("beta",), sizes={"compression": 0.0005})
    texts["with a calibrated detector"] = percent(better["fitted"])
    filtered = budget(names, matrix, known=("beta",), sizes={"compression": 0.0014})  # the gray filter of chapter 15
    texts["with the loss from one day"] = percent(filtered["fitted"])
    nothing = budget(names, matrix, known=("beta",), sizes={"trapped": 1.0})  # the model lacks this light
    texts["trapped light, left out"] = percent(nothing["trapped light"][0])
    texts["cut beam"] = f"{100 * abs(cut_beam()['alpha'] - 1.0):.0f}%"
    five = information_of_moments(*experiment(HOUR)) + known  # the center and four moments of each line
    texts["five numbers"] = percent(budget(names, five, known=("beta",))["fitted"])
    passed = [c for c, a, b in zip(counts, curves["fitted"], curves["usual, very good"]) if a < b]
    texts["hours to pass a very good laboratory"] = f"{passed[0] / HOUR:.0f}"
    texts["limit of the intensity"] = f"{100 * np.sqrt(parts['fitted'] ** 2 - usual(HOUR, 0.0) ** 2):.0f}%"
    for k, v in bars.items():
        texts |= {f"{k}, usual": percent(v[0]), f"{k}, both": percent(v[2])}
    ours = [r for r in blind if r["quantity"] in ("alpha", "gain")]
    texts["blind, difference"] = f"{100 * max(abs(r['without_noise']) for r in ours):.2g}%"
    texts["blind, inside"] = f"{100 * np.mean([r['inside'] for r in ours]):.0f}%"
    texts["blind, experiments"] = f"{sum(r['experiments'] for r in blind if r['quantity'] == 'alpha')}"
    write_numbers(HERE, texts)


if __name__ == "__main__":
    modes = {"beams": calculate_beams, "blind": calculate_blind}
    next((run for name, run in modes.items() if name in sys.argv), main)()
