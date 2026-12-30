"""Chapter 15. Calibration of the experiment with its own spectra. Writes images/self_calibration.png and the tables."""

import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.background import HYPERFINE  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.design import QUANTITIES, Run, copies, errors  # noqa: E402
from rb5s6s.joint import JointFit  # noqa: E402
from rb5s6s.model import COMPLETE  # noqa: E402
from rb5s6s.reference import SAMPLES, STABILITY, STEP  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import BLUE, FAINT, GREEN, INK, MUTED, ORANGE, VIOLET, WIDTH, letter, save, technical  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402
from rb5s6s.wide import Wide, without_others  # noqa: E402

FULL = COMPLETE.with_(power=0.225, waist=25e-6)
BASE = COMPLETE.temperature
SPEED = 85.0  # MHz/s of the sweep
RATE_SCATTER = 0.0075  # relative change of the rate from sweep to sweep (chapter 8)
DRIFT = 0.003  # MHz, drift of the laser between two settings (chapter 13)
BOHR = 1.399624  # MHz/G, Bohr magneton over the Planck constant
OTHERS = (70.0, 90.0, 125.0)  # °C, the other temperatures of the day
#: Helium in borosilicate glass: two measured permeation constants in m^2/s with their temperatures in °C, for pressures
#: in units of 1 atm (Carlé et al. 2023, Dellis et al. 2016), and the activation energy in eV that Carlé et al. quote
PERMEATION, BARRIER = ((5.9e-19 * 101325.0, 70.0), (3e-14, 96.0)), 0.29
WALLS = (1e-3, 2e-3)  # m, thickness of the wall. That of the cell of 2025 is not known
HELIUM = 0.20  # MHz, width at the pressure in the air, 4 mTorr, as 5S-5D has it (Zameroski et al. 2014)

#: The series of one day: settings as (power, temperature, index of the modulator), the hours for all of them, and the
#: share of the light that a gray filter lets through to the detector
DEPTHS = [(0.225, BASE, both) for both in (0.0, 0.9, 1.43, 1.9, 2.405)]
SERIES = {
    "power": ([(0.075, BASE, 0.0), (0.15, BASE, 0.0)], 1.0, 1.0),
    "depth": (DEPTHS, 1.0, 1.0),
    "gray filter": (DEPTHS, 1.0, 0.3),
    "temperature": ([(0.225, t, 1.43) for t in OTHERS], 2.0, 1.0),
    "wide sweep": ([(0.225, BASE, 0.0)], 0.5, 1.0),
    "no modulator": ([(0.225, BASE, 0.0)], 1.0, 1.0),
    "no modulator, gray filter": ([(0.225, BASE, 0.0)], 1.0, 0.3),
    "no modulator, temperature": ([(0.12, t, 0.0) for t in OTHERS], 2.0, 1.0),
}
WITHOUT = ("no modulator", "no modulator, gray filter", "no modulator, temperature")
#: The whole day, and the same time without one of its parts. The factor is that of the hours of a series
PLANS = {
    "whole day": {"power": 1, "depth": 1, "gray filter": 1, "temperature": 1, "wide sweep": 1},
    "power series": {"depth": 1.5, "gray filter": 1.5, "temperature": 1, "wide sweep": 1},
    "modulator": {"power": 1, **dict.fromkeys(WITHOUT, 1), "wide sweep": 1},
    "gray filter": {"power": 1, "depth": 2, "temperature": 1, "wide sweep": 1},
    "temperatures": {"power": 1, "depth": 2, "gray filter": 2, "wide sweep": 1},
    "wide sweep": {"power": 1, "depth": 1.25, "gray filter": 1.25, "temperature": 1},
}
#: Quantities with their names on the page, first values, and units in which the errors are given
ROWS = {
    "gain": ("intensity", 1.0, "%"),
    "waist": ("waist", 1.0, "%"),
    "length": ("detected length", 1.0, "%"),
    "speed": ("temperature of the atoms", 1.0, "K"),
    "beta": ("self-broadening", QUANTITIES["beta"], "%"),
    "gas": ("constant width", QUANTITIES["gas"], "kHz"),
    "pressure": ("shift by collisions", 0.0, "kHz"),
    "sigma2": ("slow laser noise", QUANTITIES["sigma2"], "kHz"),
    "zero": ("frequency without light", 0.0, "kHz"),
    "rate": ("frequency scale", 0.0, "%"),
    "bend": ("bend of the sweep", 0.0, "kHz"),
    "index": ("modulation depth", 1.0, "%"),
    "loss": ("loss of the detector", 0.0, "%"),
    "mismatch": ("mismatch of the beams", 0.0, "%"),
    "trapped": ("light held in the vapor", 0.0, "%"),
    "alpha": ("polarizability", 1.0, "%"),
}


def conditions(name):
    """The sweeps of one series, with every quantity of ROWS in the place where it acts."""
    settings, hours, passed = SERIES[name]
    out = []
    for power, temperature, both in settings:
        reach = 290.0 if both else 50.0
        setting = FULL.with_(power=power, temperature=temperature)
        count = 3600 * SPEED * hours / len(settings) / reach
        c = Run(setting, count, both, passed=passed).condition(stable=True)
        c.reference = float(np.hypot(STABILITY / count**0.5, DRIFT))
        if name == "wide sweep":
            count = 3600 * SPEED * hours / 8200.0
            c.line = Wide(setting)
            c.sweeps, c.reference = [wide_sweep(c, count)], float(np.hypot(STABILITY / count**0.5, DRIFT))
            c.depends["mismatch"] = {"mismatch": 1.0}
        if both:
            c.fixed.pop("index")
            c.depends["index"] = {"index": both}
        c.scatter = RATE_SCATTER / count**0.5
        c.axis = {"bend": lambda x: (x / 25.0) ** 2}
        c.depends |= {"speed": {"speed": 1.0}, "stretch": {"rate": 1.0}, "bend": {"bend": 1.0}}
        c.depends["compression"], c.full_scale = {"loss": 1.0}, 4.4
        c.depends["trapped"] = {"trapped": 1.0}  # deviation of its effect from the calculated one (chapter 5)
        c.depends["alpha"] = {"alpha": 1.0, "mismatch": 0.25}  # the rule of a quarter of chapter 7
        c.depends["center"] = {"zero": 1.0, "pressure": density(temperature) / density(130.0)}
        out.append(c)
    return out


def wide_sweep(condition, count):
    """One sweep from -2600 to 5600 MHz, without the lines of the other components, as the mean of `count` sweeps."""
    x, v, _ = condition.sweeps[0]
    fine = np.arange(-30.0, 30.0, STEP)
    far = np.concatenate([np.arange(-2600.0, -35.0, 10.0), np.arange(35.0, 5600.0, 10.0)])
    nu = np.concatenate([far, fine])
    step = np.concatenate([np.full(far.size, 10.0), np.full(fine.size, STEP)])
    keep = without_others(nu)
    nu, step = nu[keep], step[keep]
    here = {k: q for k, q in condition.quantities(first()).items() if k != "center"}
    rows = condition.line.evaluate(nu, ["line", "detuning"], **here)
    unit = v.max() / rows["line"].max()
    noise = Noise().sigma(unit * rows["line"], unit * rows["detuning"], v.max())
    return nu, unit * rows["line"], noise / (count * SAMPLES * step) ** 0.5


def first():
    """First values of the quantities of the table, and of the coupling of every replica of the line."""
    depths = dict.fromkeys(both for settings, _, _ in SERIES.values() for _, _, both in settings if both)
    names = [name for both in depths for d in copies(both).values() for name in d]
    return {name: value for name, (_, value, _) in ROWS.items()} | dict.fromkeys(names, 1.0)


def information():
    """The Fisher matrix of every series. Their sum is that of the whole plan."""
    out, names = {}, None
    for name in SERIES:
        fit = JointFit(conditions(name), first())
        out[name], names = fit.information(), fit.names
    return names, out


def in_units(name, error):
    """An error in the unit of the page."""
    unit = ROWS[name][2]
    if name == "speed":
        return 2.0 * error * (BASE + 273.15)
    if name == "sigma2":  # of the standard deviation, in kHz
        return 1e3 * error / (2.0 * QUANTITIES["sigma2"] ** 0.5)
    return error * (100.0 if unit == "%" else 1e3) / (QUANTITIES["beta"] if name == "beta" else 1.0)


def table(names, parts):
    """Errors of all quantities for the whole plan and without each of its parts."""
    return {
        plan: errors(sum(factor * parts[name] for name, factor in series.items()), names)
        for plan, series in PLANS.items()
    }


def filling(temperature):
    """Shortest and longest time constant in years with which helium of the air fills a cell of 25 mm by 100 mm.

    It is V d / (K A), with the volume V, the wall of thickness d and area A, and the permeation constant K.
    """
    out = []
    for constant, measured in PERMEATION:
        grown = np.exp(-BARRIER / 8.617333e-5 * (1.0 / (temperature + 273.15) - 1.0 / (measured + 273.15)))
        for wall in WALLS:
            radius, length = 12.5e-3 - wall, 100e-3 - 2.0 * wall
            out.append(radius * length / (2.0 * (radius + length)) * wall / (constant * grown) / 3.156e7)
    return min(out), max(out)


def clock(years, tau=1.0, scatter=0.03):
    """Relative error of the time constant `tau` in years, from weekly widths of a new cell with the error `scatter`.

    The width in MHz is a constant plus HELIUM (1 - exp(-t / tau)).
    """
    t = np.arange(0.0, years, 7.0 / 365.25)
    decay = np.exp(-t / tau)
    rows = np.array([1.0 - decay, -HELIUM * decay * t / tau**2, np.ones(t.size)])
    return float(np.linalg.inv(rows @ rows.T / scatter**2)[1, 1] ** 0.5 / tau)


def free_laser():
    """Error of the polarizability after the whole day if every sweep has its own center and the laser may drift."""
    total = 0.0
    for name, factor in PLANS["whole day"].items():
        sweeps = conditions(name)
        for c in sweeps:
            c.reference = np.inf
        fit = JointFit(sweeps, first())
        total = total + factor * fit.information()
    return errors(total, fit.names)["alpha"]


def written(name, error) -> str:
    """The error with its unit, or that it is very small."""
    unit = ROWS[name][2]
    value, least = in_units(name, error), 0.01 if ROWS[name][2] == "%" else 0.1
    text = f"< {least}" if value < least else f"{value:.1g}" if value < 1 else f"{value:.2g}"
    return f"{text}{'' if unit == '%' else ' '}{unit}"


def read(name):
    with open(HERE / "results" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def zeeman():
    """Change of the distance between the lines F = 2 and F = 3 of 85Rb by a magnetic field, in kHz for 1 G squared.

    The linear shifts of the two S levels are equal and cancel. The quadratic ones go with the inverse of the hyperfine
    splitting. The populations of the levels m are equal.
    """
    ground, excited, spin, _ = HYPERFINE[85]
    splitting = [(spin + 0.5) * a for a in (ground, excited)]
    each = (2.0 * BOHR) ** 2 / 4.0 * (1.0 / splitting[1] - 1.0 / splitting[0])
    mean = [1.0 - F * (F + 1) / 3.0 / (spin + 0.5) ** 2 for F in (spin - 0.5, spin + 0.5)]
    return 1e3 * each * sum(mean)


#: The parts of the day with their colors and markers
PARTS = {
    "power series": (BLUE, "o"),
    "modulator": (ORANGE, "s"),
    "gray filter": (GREEN, "D"),
    "temperatures": (VIOLET, "^"),
    "wide sweep": (INK, "v"),
}


def draw(found):
    fig, (p, q) = plt.subplots(1, 2, figsize=(WIDTH, 3.9), width_ratios=(2.0, 1.0), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.05, wspace=0.05)
    full, lost = found["whole day"], 60.0
    p.axvspan(40.0, 90.0, color=FAINT, lw=0)
    p.axvline(1.0, color=MUTED, lw=0.7)
    for i, name in enumerate(ROWS):
        p.axhline(-i, color=FAINT, lw=0.5, zorder=0)
        for plan, (color, marker) in PARTS.items():
            if plan == "modulator" and name == "index":  # there is nothing to measure
                continue
            worse = min(found[plan][name] / full[name], lost)
            small = worse < 1.15
            look = {"color": MUTED, "marker": ".", "ms": 3} if small else {"color": color, "marker": marker, "ms": 5}
            p.plot(worse, -i, ls="none", clip_on=False, **look)
    for plan, (color, marker) in PARTS.items():
        text = {"temperatures": "one temperature", "gray filter": "no density filter"}.get(plan, f"no {plan}")
        p.plot([], [], ls="none", color=color, marker=marker, ms=5, label=text)
    fig.legend(
        *p.get_legend_handles_labels(), loc="outside upper center", ncols=5, columnspacing=1.0, handletextpad=0.2
    )
    p.set(xscale="log", xlim=(0.6, 90.0), ylim=(-len(ROWS) + 0.4, 0.6))
    p.set_xticks((1, 2, 5, 10, 20, lost), ("1", "2", "5", "10", "20", "∞"))
    p.get_xticklabels()[-1].set_size(11)
    p.set_xticks((0.7, 0.8, 0.9, 3, 4, 6, 7, 8, 9, 30), minor=True)
    p.xaxis.set_minor_formatter("")
    p.set_yticks(
        [-i for i in range(len(ROWS))], [f"{technical(row[0])}, {written(n, full[n])}" for n, row in ROWS.items()]
    )
    p.set_xlabel("uncertainty without one series / complete schedule")
    t = np.linspace(0, 6, 200)
    for temperature, color, place in ((130.0, BLUE, (5.9, 172)), (25.0, MUTED, (5.9, 40))):
        fast, slow = (1e3 * HELIUM * (1 - np.exp(-t / tau)) for tau in filling(temperature))
        q.fill_between(t, slow, fast, color=color, alpha=0.45, lw=0)
        q.text(*place, f"{temperature:.0f} °C", color=INK, ha="right")
    q.axhline(1e3 * HELIUM, color=INK, lw=0.7, ls=(0, (4, 2)))
    q.text(0.1, 1e3 * HELIUM + 4, "equilibrium", color=INK, size=7)
    q.set(xlim=(0, 6), ylim=(0, 225), xlabel="time (years)", ylabel="collisional width by helium (kHz)")
    letter(p, "a")
    letter(q, "b")
    save(fig, HERE / "images" / "self_calibration.png")


def of_the_coil():
    """Numbers of the page from the tables of field.py."""
    field, fits = read("field"), read("field_fits")
    error = {float(r["coil_G"]): float(r["field_error_mG"]) for r in field}
    off = np.array([(float(r["found_mG"]) - float(r["hidden_mG"])) / float(r["error_mG"]) for r in fits])
    return {
        "field, 20 G": f"{error[20.0]:.0f} mG",
        "field, 50 G": f"{error[50.0]:.1f} mG",
        "simulated hours": f"{off.size}",
        "scatter of the field": f"{np.mean(off**2) ** 0.5:.2f} ± {np.mean(off**2) ** 0.5 / (2 * off.size) ** 0.5:.2f}",
        "current, 50 G": f"{1e3 * 50.0 * 1e-4 / 2:.1f} mG",
    }


def main():
    names, parts = information()
    found = table(names, parts)
    draw(found)
    rows = [
        {"quantity": ROWS[n][0], "unit": ROWS[n][2]}
        | {column: f"{in_units(n, e[n]):.3g}" for column, e in found.items()}
        for n in ROWS
    ]
    write_rows(HERE / "results" / "errors.csv", rows)
    shown = ("gain", "waist", "speed", "loss", "trapped", "alpha")
    texts = {ROWS[n][0]: written(n, found["whole day"][n]) for n in shown}
    for name, plan in {"gain": "modulator", "loss": "gray filter", "trapped": "gray filter"}.items():
        texts[f"{ROWS[name][0]}, no {plan}"] = written(name, found[plan][name])
    texts |= {"distance in 0.5 G": f"{0.25 * zeeman():.1f} kHz"}
    texts["free laser"] = f"{100 * free_laser():.1f}%"
    for temperature, digits in ((130.0, 1), (25.0, 0)):
        few, more = filling(temperature)
        texts[f"filling, {temperature:.0f} °C"] = f"{few:.{digits}f} to {float(f'{more:.1g}'):.0f} years"
    texts["time constant, 2 years"] = f"{100 * clock(2):.0f}%"
    write_numbers(HERE, texts | of_the_coil())


if __name__ == "__main__":
    main()
