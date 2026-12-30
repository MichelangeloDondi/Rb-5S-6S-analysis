"""Chapter 14. Measurement of the intensity with the atoms.

python run.py experiments    results/experiments.csv, simulated experiments with light that is 10% weaker than assumed
python run.py choices        results/choices.csv and temperatures.csv, uncertainties against power, waist, power of the
                             retroreflected beam and temperature of the vapor, a minute or two
python run.py                images/intensity.png, images/choices.png and the numbers of the page
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq
from scipy.special import jv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.design import QUANTITIES, Run, errors, first_values, information  # noqa: E402
from rb5s6s.imperfections import BEAMS, SIZES, add_imperfections, budget  # noqa: E402
from rb5s6s.infrared import LIMIT, gain_exponent  # noqa: E402
from rb5s6s.joint import JointFit  # noqa: E402
from rb5s6s.model import COMPLETE  # noqa: E402
from rb5s6s.reference import LABORATORIES, LENGTH, POWERS, length_effect  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import BLUE, GREEN, INK, LIGHT, MUTED, ORANGE, WIDTH, letter, save, technical  # noqa: E402

POWER = 0.225  # W, the highest power
HOUR = 6000 * 50.0  # MHz, range of all sweeps of one hour at 85 MHz per second
DEPTHS = (0.0, 0.9, 1.43, 1.9, 2.405)  # indices of the pair of photons
WEAKER = 0.9  # intensity at the atoms over the assumed one, in the simulated experiments


def carrier_kept(power):
    """Index at which the central replica at this power is driven like the full light at one third of the highest
    one."""
    return brentq(lambda both: jv(0, both) * power - POWER / 3, 0, 2.4) if power > POWER / 3 * 1.0001 else 0.0


SERIES = {
    "power": [(POWER * k / 9, 0.0) for k in (1, 3, 5, 7, 9)],
    "depth": [(POWER, both) for both in DEPTHS],
    "constant carrier": [(p, carrier_kept(p)) for p in np.linspace(POWER / 3, POWER, 5)],
    "power and depth": [(POWER * k / 9, 0.0) for k in (3, 7)] + [(POWER, both) for both in (0.0, 1.43, 2.405)],
    "one spectrum": [(POWER, 1.43)],
}


def runs(name, waist, metered=True):
    """The runs of a series, each with the same share of the hour."""
    out = []
    for power, both in SERIES[name]:
        reach = 290.0 if both else 50.0  # MHz, range of one sweep
        setting = COMPLETE.with_(power=power, waist=waist)
        out.append(Run(setting, HOUR / len(SERIES[name]) / reach, both, 40.0, metered))
    return out


def forecast(name, waist, metered=True):
    """Errors of polarizability and intensity after one hour, with everything else fitted too."""
    names, matrix = information(runs(name, waist, metered))
    found = errors(matrix, names)
    return found["alpha"], found.get("gain", found.get(f"gain at {1e3 * POWER:.0f} mW"))


THERMOMETER = 2.0  # K, error of the temperature of the atoms


def rulers(name, waist, powers, element=0.002):
    """Errors of the polarizability after one hour if the power at the atoms is known to each of the errors `powers`.

    The light has two rulers. The saturation gives the intensity if the two-photon matrix element is known, here to the
    relative error `element`. The transit gives the waist if the speed of the atoms is known, here from a temperature
    with the error THERMOMETER, and with the waist the intensity follows from the power. The rows are
    the errors of the polarizability with both rulers and with the second one alone, and that of the matrix element
    from the second one.
    """
    conditions = [run.condition(stable=True) for run in runs(name, waist)]
    for c in conditions:  # the line depends on element x intensity and polarizability x intensity, "element" is a
        # deviation
        c.depends |= {"gain": {"gain": 1.0, "element": 1.0}, "alpha": {"alpha": 1.0, "element": -1.0}}
        c.depends["speed"] = {"speed": 1.0}
    fit = JointFit(conditions, first_values(conditions) | {"element": 0.0})
    matrix, i = fit.information(), {n: k for k, n in enumerate(fit.names)}
    matrix[i["length"], i["length"]] += LENGTH**-2
    matrix[i["speed"], i["speed"]] += (0.5 * THERMOMETER / (COMPLETE.temperature + 273.15)) ** -2
    row = np.zeros(len(i))  # the power is the intensity times the square of the waist
    row[i["gain"]], row[i["waist"]] = 1.0, 2.0
    both = np.zeros_like(matrix)
    both[i["element"], i["element"]] = element**-2
    out = []
    for power in powers:
        here = matrix + np.outer(row, row) / power**2
        alone = errors(here, fit.names)
        out.append((errors(here + both, fit.names)["alpha"], alone["alpha"], alone["element"]))
    return np.array(out).T


def five_powers(arguments):
    """Errors after one hour at five powers up to `power`, with the centers and from the shape alone."""
    waist, power, retro = arguments
    top = COMPLETE.with_(waist=waist, power=power, retro=retro)
    out = {"waist_um": f"{1e6 * waist:.0f}", "power_mW": f"{1e3 * power:.0f}", "return": f"{retro:g}"}
    out |= {"light_shift_MHz": f"{top.shift:.3f}", "coupling_MHz": f"{top.coupling:.3f}"}
    series = [Run(top.with_(power=power * k / 9), HOUR / 5 / 50.0) for k in (1, 3, 5, 7, 9)]
    for kind, stable in (("joint", True), ("shape", False)):
        names, matrix = information(series, stable)
        k = names.index("length")
        matrix[k, k] += LENGTH**-2
        found = errors(matrix, names)
        out |= {f"{kind}_polarizability": f"{found['alpha']:.5f}", f"{kind}_intensity": f"{found['gain']:.5f}"}
    return out | {"gain_exponent": f"{gain_exponent(top):.2f}"}


def at_temperature(temperature):
    """Errors of the polarizability after one hour at five powers. Of chapter 13 only the other beams are left out."""
    conditions, setting = [], COMPLETE.with_(temperature=temperature)
    for power in POWERS:
        run = Run(setting.with_(power=power), HOUR / len(POWERS) / 50.0)
        conditions.append(run.condition(stable=True))
    top = max(c.sweeps[0][1].max() for c in conditions)
    for c, power in zip(conditions, POWERS):
        add_imperfections(c, top, f"{1e3 * power:.0f}", tuple(name for name in SIZES if name not in BEAMS))
    names = dict.fromkeys(n for c in conditions for d in c.depends.values() for n in d)
    fit = JointFit(conditions, {n: QUANTITIES.get(n, 0.0) for n in names})
    matrix, k = fit.information(), fit.names.index("length")
    matrix[k, k] += LENGTH**-2
    out = budget(fit.names, matrix, known=("beta",))
    calibrated = budget(fit.names, matrix, known=("beta",), sizes={"compression": 0.0005})
    found = {"noise": out["noise"], "total": out["fitted"], "calibrated_detector": calibrated["fitted"]}
    found = {"temperature_C": f"{temperature:.0f}", "signal_V": f"{top:.3f}"} | {
        k: f"{v:.5f}" for k, v in found.items()
    }
    return found | {"gain_exponent": f"{gain_exponent(setting):.2f}"}


def calculate_choices():
    jobs = [(w, p, 0.94) for w in WAISTS for p in HIGHEST if COMPLETE.with_(waist=w, power=p).coupling < 6.0]
    jobs += [(w, POWER * (0.94 / rho) ** 0.5, rho) for w in (43e-6, 25e-6) for rho in RETURNS]
    with ProcessPoolExecutor(4) as pool:
        temperatures = pool.map(at_temperature, (130.0, 120.0, 110.0, 100.0, 90.0, 80.0))
        write_rows(HERE / "results" / "choices.csv", list(pool.map(five_powers, jobs)))
        write_rows(HERE / "results" / "temperatures.csv", list(temperatures))


WAISTS, HIGHEST = (25e-6, 32e-6, 43e-6, 60e-6), (0.1, 0.15, 0.225, 0.3, 0.4, 0.55)
RETURNS = (0.94, 0.5, 0.25, 0.1, 0.05)


def experiment(seed):
    """Fit of one hour of the power and depth series at 25 µm, with light that is 10% weaker than assumed."""
    rng, conditions = np.random.default_rng(seed), []
    for run in runs("power and depth", 25e-6):
        c = run.condition(stable=True)
        x, believed, noise = c.sweeps[0]
        width = c.depends["lorentz"]["beta"] * QUANTITIES["beta"] + QUANTITIES["gas"]
        here = {"lorentz": width, "sigma2": QUANTITIES["sigma2"]} | c.fixed
        volts = believed.max() / c.line.evaluate(x, ["line"], **here)["line"].max()
        line = c.line.evaluate(x - c.reference * rng.normal(), ["line"], gain=WEAKER, **here)["line"]
        c.sweeps = [(x, volts * line + noise * rng.normal(size=x.size), noise)]
        c.depends["lorentz"] = {"lorentz": 1.0}
        conditions.append(c)
    fit = JointFit(conditions, first_values(conditions) | {"lorentz": 0.15}).run(iterations=60)
    keep = ("gain", "alpha")
    return {k: fit[k] for k in keep} | {f"{k}_error": fit.error(k) for k in keep}


def calculate(count=60):
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(experiment, range(count)))
    write_rows(HERE / "results" / "experiments.csv", [{k: f"{v:.6g}" for k, v in r.items()} for r in rows])


def draw_choices(two):
    """Figure of the appendix: power and waist, retroreflected beam, absolute intensity, and temperature."""
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 4.6), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.05, h_pad=0.05, wspace=0.05, hspace=0.05)
    p, q, r, s = axes.flat
    rows, warm = read_rows("choices"), read_rows("temperatures")
    for waist, color in zip(WAISTS, (INK, GREEN, BLUE, ORANGE)):
        here = [v for v in rows if v["waist_um"] == f"{1e6 * waist:.0f}" and v["return"] == "0.94"]
        here = {float(v["power_mW"]): v for v in here}
        x = sorted(here)
        y = [100 * float(here[k]["joint_polarizability"]) for k in x]
        p.loglog(x, y, color=color, lw=1.0, label=f"{1e6 * waist:.0f} µm")
        for a, b in zip(x, y):
            safe = float(here[a]["gain_exponent"]) <= LIMIT
            p.plot(a, b, "o", color=color, mfc=color if safe else "white", ms=4)
    for (name, known), style in zip(LABORATORIES.items(), ("-", (0, (4, 2)))):
        level = 100 * np.hypot(known, length_effect())
        p.axhline(level, color=MUTED, lw=1.0, ls=style)
        p.text(560, 1.06 * level, f"line center, {technical(name)}", color=MUTED, size=7, ha="right", va="bottom")
    p.legend(loc="lower left", handlelength=0.8, borderpad=0, labelspacing=0.25)
    for waist, face in ((43, "white"), (25, None)):
        here = [
            v
            for v in rows
            if float(v["waist_um"]) == waist
            and abs(float(v["coupling_MHz"]) / COMPLETE.with_(waist=1e-6 * waist).coupling - 1) < 1e-3
        ]
        here = {float(v["return"]): v for v in here}
        for kind, color in (("shape", ORANGE), ("joint", BLUE)):
            y = [100 * float(here[k][f"{kind}_polarizability"]) for k in here]
            q.semilogx(list(here), y, "o-", color=color, mfc=face or color, ms=4, lw=1.0)
    known, (both, alone, _) = two
    r.loglog(100 * known, 100 * np.hypot(known, 0.02), color=MUTED, ls=(0, (4, 2)))
    r.loglog(100 * known, 100 * alone, color=ORANGE)
    r.loglog(100 * known, 100 * both, color=BLUE)
    r.text(0.11, 2.25, "camera to 1%", color=MUTED, size=7, va="bottom")
    r.text(3.2, 1.35, "transit time", color=ORANGE, size=7, ha="right", va="center")
    r.text(9, 0.4, "saturation and transit time", color=BLUE, size=7, ha="right", va="top")
    x = [float(v["temperature_C"]) for v in warm]
    for key, color, style in (
        ("total", BLUE, "-"),
        ("calibrated_detector", GREEN, "-"),
        ("noise", BLUE, (0, (1, 1.5))),
    ):
        y = [100 * float(v[key]) for v in warm]
        s.plot(x, y, color=color, ls=style, lw=1.0)
        if key != "noise":
            for a, b, v in zip(x, y, warm):
                safe = float(v["gain_exponent"]) <= LIMIT
                s.plot(a, b, "o", color=color, mfc=color if safe else "white", ms=4)
    s.text(104, 3.5, "with imperfections", color=BLUE, size=7)
    s.text(96, 2.48, "calibrated detector", color=GREEN, size=7)
    s.text(107, 0.75, "statistical", color=BLUE, size=7)
    s.set(xlabel="vapor temperature (°C)", ylabel="polarizability uncertainty (%)", ylim=(0, 4), xlim=(77, 133))
    p.set(xlabel="highest power (mW)", ylabel="polarizability uncertainty (%)", xlim=(90, 600), ylim=(0.15, 20))
    q.set(xlabel="retroreflected / forward power", ylabel="polarizability uncertainty (%)", ylim=(0, 2.6))
    r.set(xlabel="power uncertainty (%)", ylabel="polarizability uncertainty (%)", xlim=(0.1, 10), ylim=(0.2, 12))
    r.set_xticks((0.1, 1, 10), ("0.1", "1", "10"))
    r.set_yticks((0.2, 0.5, 1, 2, 5, 10), ("0.2", "0.5", "1", "2", "5", "10"))
    r.minorticks_off()
    p.set_xticks((100, 200, 500), ("100", "200", "500"))
    p.set_yticks((0.2, 0.5, 1, 2, 5, 10), ("0.2", "0.5", "1", "2", "5", "10"))
    p.minorticks_off()
    q.set_xticks((0.05, 0.1, 0.3, 1), ("0.05", "0.1", "0.3", "1"))
    q.minorticks_off()
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "choices.png")


def read_rows(name):
    with open(HERE / "results" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read():
    with open(HERE / "results" / "experiments.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {name: np.array([float(r[name]) for r in rows]) for name in rows[0]}


def draw(table, found):
    fig, (p, q, r) = plt.subplots(1, 3, figsize=(WIDTH, 2.6), width_ratios=(1, 1.35, 0.9), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, wspace=0.05)
    full = COMPLETE.with_(power=POWER)
    colors = {"power": BLUE, "depth": LIGHT, "constant carrier": GREEN}
    for name, color in colors.items():
        places = [(full.coupling * w / POWER * abs(jv(0, both)), full.shift * w / POWER) for w, both in SERIES[name]]
        p.plot(*zip(*places), "o-", color=color, mfc="white", ms=4)
    side = [(full.coupling * abs(jv(k, both)), full.shift) for both in DEPTHS[1:] for k in (1, 2, 3)]
    p.plot(*zip(*side), "o", color=LIGHT, ms=2)
    p.text(0.66, 0.4, "power", color=BLUE)
    p.text(0.5, 0.835, "modulation depth", color=LIGHT, ha="center")
    p.text(0.36, 0.52, f"constant{chr(10)}carrier", color=GREEN, va="center")
    names = list(SERIES)
    for i, name in enumerate(names):
        for k, (waist, dark) in enumerate(((43e-6, False), (25e-6, True))):
            alpha, gain = (100 * v for v in table[name, waist])
            y = -i - 0.4 * k
            q.barh(y, alpha, height=0.36, color=BLUE if dark else "#a9caf1", lw=0)
            q.plot([gain, gain], [y - 0.18, y + 0.18], color=INK, lw=2.0)
            q.text(1.1 * max(alpha, gain), y, f"{alpha:.2g}%", va="center", size=7)
    r.hist(found["gain"], np.linspace(0.892, 0.908, 17), color=BLUE)
    r.axvline(WEAKER, color=INK, lw=0.8, ls=(0, (4, 2)))
    p.set(xlim=(0, 1.1), ylim=(0, 0.95), xlabel="Rabi frequency of a replica (MHz)", ylabel="light shift (MHz)")
    q.set(
        xscale="log",
        xlim=(0.08, 12),
        xlabel="uncertainty after one hour (%)",
        yticks=[-i - 0.2 for i in range(len(names))],
    )
    q.set_yticklabels([technical(name) for name in names])
    q.set_xticks((0.1, 1, 10), ("0.1", "1", "10"))
    r.set(xlabel="intensity / assumed intensity", ylabel="experiments")
    for ax, name in zip((p, q, r), "abc"):
        letter(ax, name)
    save(fig, HERE / "images" / "intensity.png")


def main():
    table = {(name, waist): forecast(name, waist) for name in SERIES for waist in (43e-6, 25e-6)}
    found = read()
    draw(table, found)
    rows = [
        {"series": n, "waist_um": round(1e6 * w), "polarizability": f"{a:.4g}", "intensity": f"{g:.4g}"}
        for (n, w), (a, g) in table.items()
    ]
    write_rows(HERE / "results" / "series.csv", rows)
    percent = lambda v: f"{100 * v:.2g}%"  # noqa: E731
    texts = {}
    for name, waist in (("power", 43e-6), *((n, 25e-6) for n in ("power", "power and depth", "one spectrum"))):
        texts[f"{name}, {1e6 * waist:.0f}, polarizability"] = percent(table[name, waist][0])
    texts["power and depth, 25, intensity"] = percent(table["power and depth", 25e-6][1])
    without = forecast("power and depth", 25e-6, metered=False)
    texts |= {"no meter, polarizability": percent(without[0]), "no meter, intensity": percent(without[1])}
    texts |= {
        "found intensity": f"{found['gain'].mean():.4f}",
        "scatter of the intensity": f"{found['gain'].std(ddof=1):.4f}",
    }
    known = np.geomspace(1e-3, 0.1, 25)
    two = rulers("power", 25e-6, known)
    _, alone, element = rulers("power", 25e-6, [0.01])[:, 0]
    texts |= {"transit, polarizability": percent(alone), "transit, matrix element": percent(element)}
    write_numbers(HERE, texts)
    draw_choices((known, two))


if __name__ == "__main__":
    if "choices" in sys.argv:
        calculate_choices()
    else:
        calculate() if "experiments" in sys.argv else main()
