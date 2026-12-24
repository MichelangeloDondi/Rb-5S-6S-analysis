"""Chapter 17. A proposal for a new campaign, shown on simulated records.

python run.py blind    results/blind.csv and blind_deviations.csv, the campaign of the figure and 200 further ones with
                       hidden values and their joint fits, 80 minutes on four processors ("blind 16" makes the first 16)
python run.py anomaly  results/anomaly.csv, the campaign if the lines change with the power as in 2025, five minutes
python run.py          images/new_campaign.png and the numbers of the page, two minutes
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator
from scipy.optimize import brentq
from scipy.special import jv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.background import COMPONENTS, background, place, population  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.design import QUANTITIES, copies, errors  # noqa: E402
from rb5s6s.experiment import speed  # noqa: E402
from rb5s6s.imperfections import AXIS, SIZES  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import COMPLETE, Copies, Line, curves  # noqa: E402
from rb5s6s.reference import LABORATORIES, SAMPLES, VOLTS, length_effect  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import area  # noqa: E402
from rb5s6s.style import BLUE, INK, LIGHT, MUTED, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402
from rb5s6s.wide import Wide, without_others  # noqa: E402

POWER, WAIST = 0.225, 25e-6
POINTS, SECONDS, PASSES = 500_000, 5.0, 6  # one record: three times up and down
FROM, TO = -2800.0, 5800.0  # MHz, range of a pass
RATE = (TO - FROM) * PASSES / SECONDS  # MHz/s
COPY = 40.0  # MHz, modulation frequency
STEP = 0.2  # MHz of the averaged sweeps
DRIFT = SIZES["laser"]  # MHz, drift of the laser between two settings
WANDER = 0.1  # MHz, scatter of the laser frequency from pass to pass
SETTINGS_HOURS = 0.5  # hours at each setting
SHOWN, MORE = 2026, 200  # seed of the hidden values of the figure, and number of further campaigns
RIPPLES = [name for name in AXIS if name != "bend"]
SHAPES = {name: AXIS[name] for name in RIPPLES} | {"bend": lambda x: (x / 100.0) ** 2}  # MHz for the value 1
OF_SWEEP = ("center", "stretch", "compression", *SHAPES)
#: What may change from setting to setting without a known reason, and by how much: widths in MHz and MHz^2, waist and
#: intensity relative to their values. The forecast is repeated with these changes as further quantities of the fit.
UNSTEADY = {"lorentz": 0.3, "sigma2": 0.3, "waist": 0.1, "gain": 0.1}


def constant_carrier(power):
    """Modulation index of the pair of photons that keeps the drive of the central copy at a third of the power."""
    return brentq(lambda both: jv(0, both) * power - POWER / 3, 0, 2.4) if power > POWER / 3 * 1.0001 else 0.0


#: The settings as (power in W, temperature in °C, modulation index of the pair of photons)
BASE = COMPLETE.temperature
SERIES = {
    "modulation depth": [(POWER, BASE, both) for both in (0.0, 0.9, 1.43, 1.9, 2.405)],
    "constant carrier": [(p, BASE, constant_carrier(p)) for p in np.linspace(POWER / 3, POWER, 4)[:3]],
    "temperature": [(POWER, t, 1.43) for t in (70.0, 90.0, 125.0)],
}
SHARED = {
    "alpha": 1.0,
    "gain": 1.0,
    "waist": 1.0,
    "length": 1.0,
    "speed": 1.0,
    "beta": QUANTITIES["beta"],
    "gas": QUANTITIES["gas"],
    "sigma2": QUANTITIES["sigma2"],
    "index": 1.0,
    "mismatch": 0.0,
    "loss": 0.0,
    "delay": 0.0,
    "pressure": 0.0,
}


def quantities(setting, component, way, own, unsteady=()):
    """How the line of one component depends on the shared quantities. `way` is 1 for a sweep up and -1 down.

    `own` is the number of the setting, and `unsteady` names the quantities that may change from setting to setting.
    """
    power, temperature, both = setting
    grown = 1e-3 * density(temperature) * ((temperature + 273.15) / 403.15) ** 0.3
    name = f"{component[0]} F = {component[1]}"
    out = {q: {q: 1.0} for q in ("waist", "length", "sigma2", "speed")}
    out |= {"alpha": {"alpha": 1.0, "mismatch": 0.25}, "gain": {"gain": 1.0, f"meter {power:.3f}": 1.0}}
    out |= {"lorentz": {"beta": grown, "gas": 1.0}, "compression": {"loss": 1.0}}
    out |= {"trapped": {"trapped": 1.0}, "stretch": {f"rate {way:+d}": 1.0}}
    out |= {shape: {f"{shape} {way:+d}": 1.0} for shape in SHAPES}
    out["center"] = {f"place {name}": 1.0, "delay": float(way), f"laser {own}": 1.0}
    out["center"] |= {"pressure": density(temperature) / density(130.0)}
    for name in unsteady:
        out[name] = out[name] | {f"{name} {own}": 1.0}
    return out | ({"index": {"index": both}} | copies(both) if both else {})


def volts_of(temperature, component=(85, 3)):
    """Signal in V for one unit of the line."""
    grown = density(temperature) / density(130.0) * speed(temperature) / speed(130.0)
    return VOLTS * grown * WAIST / 43e-6 * population(*component) / population(85, 3)


@lru_cache(None)
def height_of(setting):
    """Signal in V at the top of the strongest line of a record."""
    power, temperature, both = setting
    here = COMPLETE.with_(power=power, waist=WAIST, temperature=temperature)
    line = Copies(here, COPY, 4) if both else Line(here)
    x = np.concatenate([np.arange(-2.0, 4.0, 0.2) + k * COPY for k in ((0, 1) if both else (0,))])
    rows = line.evaluate(x, ["line"], sigma2=QUANTITIES["sigma2"], **({"index": both} if both else {}))
    return float(volts_of(temperature) * rows["line"].max())


def averaged(setting, component, way, own, hours, truth=None, rng=None, unsteady=()):
    """All passes of one setting over one component in one direction as one sweep, for the values `truth`."""
    power, temperature, both = setting
    here = COMPLETE.with_(power=power, waist=WAIST, temperature=temperature, isotope=component[0], F=component[1])
    line = Copies(here, COPY, 4) if both else Line(here)
    reach = 3 * COPY + 25.0 if both else 25.0
    x = np.arange(-reach, reach, STEP)
    depends = quantities(setting, component, way, own, unsteady)
    condition = Condition(line, [(x, np.zeros(x.size), np.ones(x.size))], depends)
    condition.axis = dict(SHAPES)
    condition.full_scale = 4.4  # V, the signal at which the detector loses the share "loss"
    passes = 3600.0 * hours / SECONDS * PASSES / 2
    condition.reference = WANDER / passes**0.5
    values = {**first(unsteady), **(truth or {})}
    of_line = {k: v for k, v in condition.quantities(values).items() if k not in OF_SWEEP}
    of_sweep = {k: condition.quantities(values)[k] for k in OF_SWEEP}
    offset = condition.reference * rng.normal() if rng else 0.0
    nu = (
        x * (1 + of_sweep["stretch"]) + sum(of_sweep[k] * f(x) for k, f in SHAPES.items()) - of_sweep["center"] - offset
    )
    rows = line.evaluate(nu, ["line", "detuning"], **of_line)
    volts = volts_of(temperature, component)
    v, slope = volts * rows["line"], volts * rows["detuning"]
    noise = noise_of(v, slope, height_of(setting)) / (passes * POINTS / PASSES / (TO - FROM) * STEP) ** 0.5
    v = v * (1.0 - of_sweep["compression"] / condition.full_scale * v)
    condition.sweeps = [(x, v + (noise * rng.normal(size=x.size) if rng else 0.0), noise)]
    return condition


def noise_of(v, slope, height):
    """Noise of one sample. The law of 2025 holds for samples of 0.5 ms, and the variance goes with the bandwidth.

    The range of the oscilloscope follows the `height` in V of the strongest line of the record.
    """
    faster = (1.0 / SAMPLES / 85.0) / (SECONDS / POINTS)
    return Noise().sigma(v, slope, height) * faster**0.5


def wide(setting, own, hours):
    """The background between the lines, from the same records."""
    condition = averaged((*setting[:2], 0.0), (85, 3), 1, own, hours)
    x, v, _ = condition.sweeps[0]
    nu = np.concatenate([np.arange(FROM, -150.0, 10.0), np.arange(-25.0, 25.0, STEP), np.arange(150.0, TO, 10.0)])
    step = np.where(np.abs(nu) < 100.0, STEP, 10.0)
    keep = without_others(nu, away=150.0)
    nu, step = nu[keep], step[keep]
    condition.line = Wide(condition.line.setting)
    condition.depends["mismatch"] = {"mismatch": 1.0}
    here = {k: q for k, q in condition.quantities(first()).items() if k not in OF_SWEEP}
    rows = condition.line.evaluate(nu, ["line", "detuning"], **here)
    unit = v.max() / rows["line"].max()
    passes = 3600.0 * hours / SECONDS * PASSES
    noise = noise_of(unit * rows["line"], unit * rows["detuning"], height_of(setting))
    noise = noise / (passes * POINTS / PASSES / (TO - FROM) * step) ** 0.5
    condition.sweeps = [(nu, unit * rows["line"], noise)]
    return condition


def first(unsteady=()):
    """First values of all quantities of the campaign."""
    names = dict(SHARED) | {"trapped": 0.0}
    for way in ("+1", "-1"):
        names |= {f"rate {way}": 0.0} | {f"{shape} {way}": 0.0 for shape in SHAPES}
    names |= {f"place {i} F = {F}": 0.0 for i, F in COMPONENTS}
    names |= dict.fromkeys(copy_names(), 1.0)
    for number, setting in enumerate(every_setting()):
        names |= {f"meter {setting[0]:.3f}": 0.0, f"laser {number}": 0.0} | {f"{q} {number}": 0.0 for q in unsteady}
    return names


def copy_names():
    """The couplings of the copies at all modulation indices."""
    return list(dict.fromkeys(n for *_, both in every_setting() if both for d in copies(both).values() for n in d))


def priors(unsteady=()):
    """What is known beforehand: the sizes of laser drift, power meter, trapped light and ripples of the sweep.

    The couplings of the copies are known to 5%, which matters only for copies that are hardly visible.
    """
    out = {"trapped": (0.0, SIZES["trapped"])} | dict.fromkeys(copy_names(), (1.0, 0.05))
    out |= {f"{name} {way}": (0.0, SIZES[name]) for name in RIPPLES for way in ("+1", "-1")}
    for number, setting in enumerate(every_setting()):
        out |= {f"meter {setting[0]:.3f}": (0.0, SIZES["meter"]), f"laser {number}": (0.0, DRIFT)}
        out |= {f"{q} {number}": (0.0, UNSTEADY[q]) for q in unsteady}
    return out


def every_setting():
    return [s for series in SERIES.values() for s in series]


def campaign(hours=SETTINGS_HOURS, truth=None, rng=None, background=True, unsteady=()):
    """All averaged sweeps of the campaign."""
    out = []
    for number, setting in enumerate(every_setting()):
        for component in COMPONENTS:
            for way in (1, -1):
                out.append(averaged(setting, component, way, number, hours, truth, rng, unsteady))
    if background:
        out.append(wide(every_setting()[0], 0, hours * len(every_setting())))
    return out


def hidden(seed=SHOWN):
    """Hidden values of a simulated campaign, drawn from their expected ranges."""
    rng = np.random.default_rng(seed)
    out = {"alpha": rng.uniform(0.7, 1.4), "mismatch": rng.uniform(0.0, 0.05), "loss": rng.uniform(0.0, 0.005)}
    out |= {k: rng.uniform(0.9, 1.1) for k in ("gain", "length")} | {"waist": rng.uniform(0.95, 1.05)}
    out |= {"speed": rng.uniform(0.98, 1.02), "beta": rng.uniform(2.0, 6.0), "gas": rng.uniform(0.0, 0.1)}
    out |= {"sigma2": rng.uniform(0.05, 0.25), "index": rng.uniform(0.98, 1.02), "delay": rng.uniform(0.0, 0.2)}
    out |= {"pressure": 0.03 * rng.normal(), "trapped": SIZES["trapped"] * rng.normal()}
    for way in ("+1", "-1"):
        out |= {f"rate {way}": 0.005 * rng.normal(), f"bend {way}": 0.02 * rng.normal()}
        out |= {f"{name} {way}": SIZES[name] * rng.normal() for name in RIPPLES}
    out |= {f"place {i} F = {F}": 0.1 * rng.normal() for i, F in COMPONENTS}
    for number, setting in enumerate(every_setting()):
        out |= {f"meter {setting[0]:.3f}": SIZES["meter"] * rng.normal(), f"laser {number}": DRIFT * rng.normal()}
    return out | {name: 1.0 + 0.02 * rng.normal() for name in copy_names()}  # a real modulator, 2% off


def blind_campaign(seed):
    """Joint fit of one simulated campaign with its own hidden values and noise. Returns the fit and the values."""
    truth = hidden(seed)
    first_, second = (7, 8) if seed == SHOWN else (seed + 1000, seed + 2000)  # seeds of the noise
    sweeps = campaign(truth=truth, rng=np.random.default_rng(first_), background=False)
    background = wide(every_setting()[0], 0, SETTINGS_HOURS * len(every_setting()))
    x, _, noise = background.sweeps[0]
    values = background.quantities(first() | truth)
    of_line = {k: q for k, q in values.items() if k not in OF_SWEEP}
    height = background.sweeps[0][1].max()
    signal = background.line.evaluate(x - values["center"], ["line"], **of_line)["line"]
    signal = height * signal / signal.max()
    background.sweeps = [(x, signal + noise * np.random.default_rng(second).normal(size=x.size), noise)]
    of_far = ("compression", "stretch", *SHAPES)  # the axis is known well enough for the broad background
    background.depends = {k: v for k, v in background.depends.items() if k not in of_far}
    background.axis = {}
    fit = JointFit([*sweeps, background], first(), priors()).run(iterations=60)
    return seed, fit.chi2 / fit.dof, [(n, truth[n], fit[n], fit.error(n)) for n in fit.names]


def calculate_blind(more=MORE):
    """The campaign of the figure, and `more` further ones that test the error bars."""
    with ProcessPoolExecutor(4) as pool:
        found = list(pool.map(blind_campaign, (SHOWN, *range(1, more + 1))))
    rows = [
        {"quantity": n, "hidden": f"{true:.6g}", "found": f"{value:.6g}", "error": f"{error:.3g}"}
        for n, true, value, error in found[0][2]
    ]
    write_rows(HERE / "results" / "blind.csv", rows)
    rows = [
        {"campaign": seed, "chi2_per_dof": f"{chi2:.4f}"}
        | {n: f"{(value - true) / error:.3f}" for n, true, value, error in values if n in NAMES}
        for seed, chi2, values in found[1:]
    ]
    write_rows(HERE / "results" / "blind_deviations.csv", rows)
    for row in rows:
        print(row)


def with_anomaly(arguments):
    """Joint fit of a campaign without noise whose lines change with the power as those of 2025, for one of 3 causes.

    "laser" is a faster laser noise at low power, which adds up to 0.21 MHz, "focus" a waist that is up to 14% smaller
    at low power, and "detector" a gain that grows by 15% up to a signal of 4.4 V. If the fit is `free`, every setting
    has its own widths, waist and intensity. The gain of the detector is a quantity of every fit.
    """
    cause, free = arguments
    truth = {"loss": -0.15} if cause == "detector" else {}
    for number, (power, *_) in enumerate(every_setting()):
        low = (POWER - power) / 0.150  # one at 75 mW
        narrow = 1.0 - 0.14 * low
        truth |= {f"lorentz {number}": 0.21 * low} if cause == "laser" else {}
        truth |= {f"waist {number}": narrow - 1.0, f"gain {number}": narrow**-2 - 1.0} if cause == "focus" else {}
    made, unsteady = campaign(truth=truth, background=False, unsteady=UNSTEADY), UNSTEADY if free else ()
    conditions = campaign(background=False, unsteady=unsteady)
    for condition, other in zip(conditions, made):
        condition.sweeps = other.sweeps
    background = wide(every_setting()[0], 0, SETTINGS_HOURS * len(every_setting()))
    background.depends = {k: v for k, v in background.depends.items() if k not in ("compression", "stretch", *SHAPES)}
    background.axis = {}
    fit = JointFit([*conditions, background], first(unsteady), priors(unsteady)).run(iterations=80)
    row = {"cause": cause, "own quantities for every setting": free}
    row |= {"polarizability": f"{fit['alpha'] - 1:.4f}", "error": f"{fit.error('alpha'):.4f}"}
    return row | {"chi2_of_the_misfit": f"{fit.chi2:.0f}", "dof": fit.dof}


def calculate_anomaly():
    with ProcessPoolExecutor(4) as pool:
        cases = [(c, free) for c in ("laser", "focus") for free in (False, True)] + [("detector", False)]
        rows = list(pool.map(with_anomaly, cases))
    write_rows(HERE / "results" / "anomaly.csv", rows)


def record(setting, rng):
    """One simulated record: time in s, frequency in MHz and signal in V of its 500,000 points."""
    power, temperature, both = setting
    t = np.arange(POINTS) * SECONDS / POINTS
    phase = (t / SECONDS * PASSES / 2) % 1.0
    nu = FROM + (TO - FROM) * np.where(phase < 0.5, 2 * phase, 2 - 2 * phase)
    volts = volts_of(temperature)
    widths = {
        "lorentz": 1e-3 * density(temperature) * QUANTITIES["beta"] + QUANTITIES["gas"],
        "sigma2": SHARED["sigma2"],
    }
    here = COMPLETE.with_(power=power, waist=WAIST, temperature=temperature)
    v = volts * background(nu, area(curves(here.with_(strong=False, wave=False))["line"]), temperature)
    slope = np.zeros(nu.size)
    for component in COMPONENTS:
        line = Copies(here.with_(isotope=component[0], F=component[1]), COPY, 4)
        x = nu - (place(*component) - place(85, 3))
        near = np.abs(x) < 200.0
        rows = line.evaluate(x[near], ["line", "detuning"], index=both, **widths)
        share = volts * population(*component) / population(85, 3)
        v[near] += share * rows["line"]
        slope[near] += share * rows["detuning"]
    return t, nu, v + noise_of(v, slope, height_of(setting)) * rng.normal(size=v.size)


def read_blind():
    with open(HERE / "results" / "blind.csv", encoding="utf-8") as f:
        return {r["quantity"]: {k: float(r[k]) for k in ("hidden", "found", "error")} for r in csv.DictReader(f)}


def deviations():
    """(found - hidden) / error in the further campaigns, one row for each campaign and one column for each of NAMES."""
    with open(HERE / "results" / "blind_deviations.csv", encoding="utf-8") as f:
        return np.array([[float(row[n]) for n in NAMES] for row in csv.DictReader(f)])


def usual(intensity):
    """Error of the usual analysis of the same days by laser drift, power ratios, detected length and intensity."""
    powers = np.array([s[0] for s in SERIES["constant carrier"]] + [POWER])
    per_watt = 2 / 3 * COMPLETE.with_(waist=WAIST).shift / COMPLETE.power
    slope = DRIFT / np.sqrt(((powers - powers.mean()) ** 2).sum()) / per_watt
    length = length_effect(COMPLETE.with_(waist=WAIST))
    return float(np.sqrt(slope**2 + SIZES["meter"] ** 2 + length**2 + intensity**2))


def shares():
    """What each imperfection adds to the error of the polarizability after the whole campaign, in quadrature."""
    fit = JointFit(campaign(), first(), priors())
    matrix, out = fit.information(), {}
    total = errors(matrix, fit.names)["alpha"]
    for group, start in {"trapped light": "trapped", "laser": "laser ", "meter": "meter", "ripples": "ripple"}.items():
        exact = matrix.copy()
        for i, name in enumerate(fit.names):
            exact[i, i] += 1e14 * (name.startswith(start) and name in priors())
        out[group] = np.sqrt(total**2 - errors(exact, fit.names)["alpha"] ** 2)
    return out


def forecast(hours):
    """Error of the polarizability and of the intensity against the hours of recording."""
    fit = JointFit(campaign(), first(), priors())
    known = np.zeros(len(fit.names))
    for name, (_, error) in priors().items():
        known[fit.names.index(name)] = error**-2
    day = SETTINGS_HOURS * len(every_setting())
    swept = (fit.information() - np.diag(known)) / day
    out = [errors(swept * h + np.diag(known), fit.names) for h in hours]
    noise = [errors(swept * h + np.diag(1e12 * (known > 0)), fit.names) for h in hours]
    return out, noise


def free_laser():
    """Errors of all quantities if the laser drifts freely between the settings, so that the centers say nothing."""
    free = {f"laser {number}": (0.0, 100.0) for number in range(len(every_setting()))}
    fit = JointFit(campaign(), first(), priors() | free)
    return errors(fit.information(), fit.names)


def unsteady_error():
    """Error of the polarizability if widths, waist and intensity may change from setting to setting."""
    fit = JointFit(campaign(unsteady=UNSTEADY), first(UNSTEADY), priors(UNSTEADY))
    return errors(fit.information(), fit.names)["alpha"]


NAMES = {
    "alpha": "polarizability",
    "gain": "intensity",
    "waist": "waist",
    "length": "detected length",
    "speed": "speed of the atoms",
    "beta": "self-broadening",
    "gas": "foreign gas",
    "sigma2": "laser noise",
    "index": "modulation depth",
    "mismatch": "match of the beams",
    "loss": "loss of the detector",
    "delay": "delay of the detector",
}


def draw(hours, total, noise, pulls):
    fig = plt.figure(figsize=(WIDTH, 4.3), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.03, wspace=0.05, hspace=0.05)
    axes = fig.subplot_mosaic("aaa;bcd", height_ratios=(1, 1.35), width_ratios=(1.15, 1.2, 1))
    p, q, r, s = (axes[k] for k in "abcd")
    t, nu, v = record((POWER, BASE, 1.43), np.random.default_rng(3))
    each = 20
    shorter = v[: v.size // each * each].reshape(-1, each).mean(1)
    p.plot(t[::each][: shorter.size], shorter, color=BLUE, lw=0.5)
    top = p.twinx()
    top.plot(t[::100], 1e-3 * nu[::100], color=LIGHT, lw=0.8, alpha=0.7)
    p.set(xlim=(0, SECONDS), ylim=(-0.3, 1.35 * shorter.max()), xlabel="time (s)", ylabel="signal (V)")
    top.set(ylim=(-3, 8), ylabel="detuning (GHz)")
    top.spines["right"].set_visible(True)

    c = averaged((POWER, BASE, 1.43), (85, 3), 1, 0, SETTINGS_HOURS, None, np.random.default_rng(5))
    x, y, _ = c.sweeps[0]
    q.semilogy(x, np.maximum(y, 1e-3), ".", color=BLUE, ms=1.2)
    model = averaged((POWER, BASE, 1.43), (85, 3), 1, 0, SETTINGS_HOURS)
    q.semilogy(x, model.sweeps[0][1], color=INK, lw=0.6)
    height = np.random.default_rng(0).uniform(-0.3, 0.3, pulls.shape) - np.arange(len(NAMES))  # dots do not cover dots
    r.plot(pulls, height, ".", color=BLUE, ms=1.6, alpha=0.6, mew=0)
    low, middle, high = np.percentile(pulls, (15.9, 50, 84.1), axis=0)
    r.hlines(-np.arange(len(NAMES)), low, high, color=INK, lw=1.4)
    r.plot(middle, -np.arange(len(NAMES)), "o", color=INK, ms=3)
    r.axvspan(-1, 1, color=BLUE, alpha=0.12, lw=0)
    r.axvspan(-2, 2, color=BLUE, alpha=0.08, lw=0)
    r.set_yticks([-i for i in range(len(NAMES))], list(NAMES.values()), size=7)
    s.loglog(hours, [100 * e["alpha"] for e in total], color=BLUE)
    s.loglog(hours, [100 * e["alpha"] for e in noise], color=BLUE, ls=(0, (1, 1.5)))
    for (name, known), style, side in zip(LABORATORIES.items(), ("-", (0, (4, 2))), (1.07, 0.92)):
        s.axhline(100 * usual(known), color=MUTED, ls=style, lw=1.2)
        above = "bottom" if side > 1 else "top"
        s.text(55, 100 * side * usual(known), f"usual, {name}", color=MUTED, ha="right", va=above, size=7)
    s.text(12, 0.75, "joint fit", color=BLUE, size=7)
    s.text(1.5, 0.25, "its noise", color=BLUE, size=7, ha="center")
    s.yaxis.set_major_locator(FixedLocator((0.1, 0.2, 0.5, 1, 2, 5)))
    s.yaxis.set_major_formatter("{x:g}")
    s.yaxis.set_minor_locator(NullLocator())
    s.xaxis.set_major_locator(FixedLocator((1, 10)))
    s.xaxis.set_major_formatter("{x:g}")
    q.set(xlim=(-145, 145), ylim=(3e-3, 10), xlabel="detuning (MHz)", ylabel="signal (V)")
    r.set(xlim=(-3.6, 3.6), xlabel="(found − hidden) / error")
    s.set(xlabel="recording time (hours)", ylabel="error of the polarizability (%)", ylim=(0.1, 7))
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "new_campaign.png")


def main():
    hours = np.geomspace(0.5, 60, 25)
    total, noise = forecast(hours)
    blind, further = read_blind(), deviations()
    draw(hours, total, noise, further)
    day = SETTINGS_HOURS * len(every_setting())
    (here,), (alone,) = forecast([day])
    percent = lambda v: f"{100 * v:.1f}%"  # noqa: E731
    alpha = blind["alpha"]
    with open(HERE / "results" / "anomaly.csv", encoding="utf-8") as f:
        fixed = {r["cause"]: r for r in csv.DictReader(f) if r["own quantities for every setting"] == "False"}
    pulls, chance = further[:, 0], len(further) ** -0.5  # of the polarizability, and the error of their mean
    write_numbers(
        HERE,
        {
            "hours": f"{day:.1f}",
            "settings": str(len(every_setting())),
            "polarizability": percent(here["alpha"]),
            "noise": percent(alone["alpha"]),
            "intensity": percent(here["gain"]),
            "unsteady": percent(unsteady_error()),
            "free laser": percent(free_laser()["alpha"]),
            "noisier laser": percent(float(fixed["laser"]["polarizability"])),
            "smaller focus": percent(abs(float(fixed["focus"]["polarizability"]))),
            **{f"share, {k}": percent(v) for k, v in shares().items()},
            "usual, average": percent(usual(LABORATORIES["average"])),
            "usual, very good": percent(usual(LABORATORIES["very good"])),
            "hidden": f"{alpha['hidden']:.3f}",
            "found": f"{alpha['found']:.3f} ± {alpha['error']:.3f}",
            "quantities": str(len(blind)),
            "campaigns": str(len(further)),
            "inside": f"{100 * np.mean(np.abs(further) < 1):.0f}%",
            "mean deviation": f"{pulls.mean():.2f} ± {chance:.2f}".replace("-", "−"),
            "scatter": f"{pulls.std(ddof=1):.2f} ± {chance / 2**0.5:.2f}",
        },
    )
    rows = [
        {"hours": f"{h:.2f}", "total": f"{a['alpha']:.4g}", "noise": f"{b['alpha']:.4g}"}
        for h, a, b in zip(hours, total, noise)
    ]
    write_rows(HERE / "results" / "forecast.csv", rows)


if __name__ == "__main__":
    if "blind" in sys.argv:
        calculate_blind(*map(int, sys.argv[2:]))
    else:
        calculate_anomaly() if "anomaly" in sys.argv else main()
