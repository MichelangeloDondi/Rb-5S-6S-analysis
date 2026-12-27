"""Chapter 17. A proposal for a new campaign, shown on simulated records.

python run.py blind    results/blind.csv and blind_deviations.csv, the campaign of the figure and 200 further ones with
                       hidden values and their joint fits, an hour on four processors ("blind 16" makes the first 16)
python run.py anomaly  results/anomaly.csv, the campaign if the lines change with the power as in 2025, half an hour
python run.py beams    results/real_beams.csv, the campaign with the lines of real beams (real_beams.py), five minutes
python run.py size     results/size.csv, the campaign if the strong drive is weaker than calculated, two minutes
python run.py          images/settings.png, new_campaign.png, real_beams.png and the numbers of the page, two minutes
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
from scipy.special import eval_laguerre, jv

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
from rb5s6s.background import COMPONENTS, background, place, population  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.design import QUANTITIES, copies, errors  # noqa: E402
from rb5s6s.experiment import speed  # noqa: E402
from rb5s6s.imperfections import AXIS, SIZES  # noqa: E402
from rb5s6s.joint import Condition, JointFit, lowest  # noqa: E402
from rb5s6s.model import COMPLETE, Copies, Line, Sized, curves  # noqa: E402
from rb5s6s.reference import LABORATORIES, SAMPLES, VOLTS, length_effect  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import area, at, jitter, refine  # noqa: E402
from rb5s6s.style import BLUE, FAINT, INK, LIGHT, MUTED, ORANGE, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402
from rb5s6s.two_beams import SIZES as BEAMS  # noqa: E402
from rb5s6s.two_beams import RealCopies, RealLine, RealWide  # noqa: E402
from rb5s6s.two_beams import modes_of_fiber, ring_of_fiber, seen_by_background  # noqa: E402
from rb5s6s.wide import without_others  # noqa: E402
from real_beams import DIFFERENCES  # noqa: E402

POWER, WAIST = 0.225, 25e-6
POINTS, SECONDS, PASSES = 500_000, 5.0, 6  # one record: three times up and down
FROM, TO = -2800.0, 5800.0  # MHz, range of a pass
RATE = (TO - FROM) * PASSES / SECONDS  # MHz/s
COPY = 40.0  # MHz, modulation frequency
STEP = 0.2  # MHz of the averaged sweeps
FAR = 10.0  # MHz, step of the averages over the background, more than CORE away from a line
CORE = 100.0  # MHz
DRIFT = SIZES["laser"]  # MHz, drift of the laser between two settings
WANDER = 0.1  # MHz, scatter of the laser frequency from pass to pass
SETTINGS_HOURS = 0.5  # hours at each setting, and twice as long at the first one
SHOWN, MORE = 2026, 200  # seed of the hidden values of the figure, and number of further campaigns
RIPPLES = [name for name in AXIS if name != "bend"]
SHAPES = {name: AXIS[name] for name in RIPPLES} | {
    "bend": lambda x: np.where(np.abs(x) < 150.0, x / 100.0, 0.0) ** 2
}  # MHz
OF_SWEEP = ("center", "stretch", "compression", *SHAPES)
#: What may change from setting to setting without a known reason, and by how much: widths in MHz and MHz^2, waist and
#: intensity relative to their values. The forecast is repeated with these changes as further quantities of the fit.
UNSTEADY = {"lorentz": 0.3, "sigma2": 0.3, "waist": 0.1, "gain": 0.1}
#: The differences between real and ideal beams, as they are known beforehand with their errors. Most are squares of
#: numbers whose standard deviation is known, which have this mean and this error. The halo holds 0 to 2% of the power.
#: The beams come from a fiber, whose ring mode follows from its data.
OF_BEAMS = {name: (size, 2**0.5 * size) for name, size in BEAMS.items()}
OF_BEAMS |= {"halo": (BEAMS["halo"], BEAMS["halo"] / 3**0.5), "ring": (ring_of_fiber(2.2), BEAMS["ring"])}


def constant_carrier(power):
    """Modulation index of the pair of photons that keeps the drive of the central copy at a third of the power."""
    return brentq(lambda both: jv(0, both) * power - POWER / 3, 0, 2.4) if power > POWER / 3 * 1.0001 else 0.0


#: The settings as (power in W, temperature in °C, modulation index of the pair of photons). The first one has the
#: strongest drive and tells most of the polarizability.
BASE = 95.0  # °C, where the light that stays in the vapor changes the line by one percent only
SERIES = {
    "modulation depth": [(POWER, BASE, both) for both in (0.0, 0.9, 1.43, 1.9, 2.405)],
    "constant carrier": [(p, BASE, constant_carrier(p)) for p in np.linspace(POWER / 3, POWER, 4)[:3]],
    "temperature": [(POWER, t, 1.43) for t in (110.0, 125.0)],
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
    out |= {"alpha": {"alpha": 1.0}, "gain": {"gain": 1.0, f"meter {power:.3f}": 1.0}}
    out |= {"lorentz": {"beta": grown, "gas": 1.0}, "compression": {"loss": 1.0}}
    out |= {"trapped": {"trapped": 1.0}, "stretch": {f"rate {way:+d}": 1.0}} | {name: {name: 1.0} for name in BEAMS}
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


@lru_cache(None)
def line_of(setting, component):
    """The line that the sweeps in both directions share, so that it is calculated once for both."""
    power, temperature, both = setting
    here = COMPLETE.with_(power=power, waist=WAIST, temperature=temperature, isotope=component[0], F=component[1])
    if setting == every_setting()[0] and component == (85, 3):
        return RealWide(here)
    return RealCopies(here, COPY, 4) if both else RealLine(here)


def averaged(setting, component, way, own, hours, truth=None, rng=None, unsteady=()):
    """All passes of one setting over one component in one direction as one sweep, for the values `truth`.

    The sweeps of the strongest line without modulation go on over the background around the lines and between them.
    All records of all settings show this background, so it has their noise together.
    """
    _, temperature, both = setting
    line = line_of(setting, component)
    reach = 3 * COPY + 25.0 if both else 25.0
    x, step, shown = np.arange(-reach, reach, STEP), STEP, 1  # MHz, MHz, and hours that show a sample over `hours`
    depends = quantities(setting, component, way, own, unsteady)
    if isinstance(line, RealWide):
        x = np.concatenate([np.arange(FROM, -150.0, FAR), x, np.arange(150.0, TO, FAR)])
        x = x[without_others(x, away=150.0)]
        step, shown = np.where(np.abs(x) < CORE, STEP, FAR), np.where(np.abs(x) < CORE, 1, day(hours) / hours)
        depends["mismatch"] = seen_by_background(line.setting)
    condition = Condition(line, [(x, np.zeros(x.size), np.ones(x.size))], depends)
    condition.axis = dict(SHAPES)
    condition.full_scale = 4.4  # V, the signal at which the detector loses the share "loss"
    passes = 3600.0 * hours / SECONDS * PASSES / 2
    condition.reference = WANDER / passes**0.5
    values = condition.quantities({**first(unsteady), **(truth or {})})
    of_line = {k: v for k, v in values.items() if k not in OF_SWEEP}
    offset = values["center"] + (condition.reference * rng.normal() if rng else 0.0)
    nu = x * (1 + values["stretch"]) + sum(values[k] * f(x) for k, f in SHAPES.items()) - offset
    rows = line.evaluate(nu, ["line", "detuning"], **of_line)
    volts = volts_of(temperature, component)
    v, slope = volts * rows["line"], volts * rows["detuning"]
    noise = noise_of(v, slope, height_of(setting)) / (passes * shown * POINTS / PASSES / (TO - FROM) * step) ** 0.5
    v = v * (1.0 - values["compression"] / condition.full_scale * v)
    condition.sweeps = [(x, v + (noise * rng.normal(size=x.size) if rng else 0.0), noise)]
    return condition


def noise_of(v, slope, height):
    """Noise of one sample. The law of 2025 holds for samples of 0.5 ms, and the variance goes with the bandwidth.

    The range of the oscilloscope follows the `height` in V of the strongest line of the record.
    """
    faster = (1.0 / SAMPLES / 85.0) / (SECONDS / POINTS)
    return Noise().sigma(v, slope, height) * faster**0.5


def first(unsteady=()):
    """First values of all quantities of the campaign."""
    names = dict(SHARED) | {"trapped": 0.0} | {name: value for name, (value, _) in OF_BEAMS.items()}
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
    """What is known beforehand: the sizes of laser drift, power meter, trapped light, beams and ripples of the sweep.

    The couplings of the copies are known to 5%, which matters only for copies that are hardly visible.
    """
    out = {"trapped": (0.0, SIZES["trapped"])} | OF_BEAMS | dict.fromkeys(copy_names(), (1.0, 0.05))
    out |= {f"{name} {way}": (0.0, SIZES[name]) for name in RIPPLES for way in ("+1", "-1")}
    for number, setting in enumerate(every_setting()):
        out |= {f"meter {setting[0]:.3f}": (0.0, SIZES["meter"]), f"laser {number}": (0.0, DRIFT)}
        out |= {f"{q} {number}": (0.0, UNSTEADY[q]) for q in unsteady}
    return out


def every_setting():
    return [s for series in SERIES.values() for s in series]


def day(first_hours=2 * SETTINGS_HOURS):
    """Hours of the whole campaign, from those of the first setting."""
    return first_hours * (len(every_setting()) + 1) / 2


def campaign(hours=SETTINGS_HOURS, truth=None, rng=None, unsteady=()):
    """All averaged sweeps of the campaign: for every setting, component and direction one."""
    cases = [(setting, c, way, n) for n, setting in enumerate(every_setting()) for c in COMPONENTS for way in (1, -1)]
    return [averaged(*case, hours if case[-1] else 2 * hours, truth, rng, unsteady) for case in cases]


def hidden(seed=SHOWN):
    """Hidden values of a simulated campaign, drawn from their expected ranges."""
    rng = np.random.default_rng(seed)
    out = {"alpha": rng.uniform(0.7, 1.4), "loss": rng.uniform(0.0, 0.005)}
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
    out |= {name: 1.0 + 0.02 * rng.normal() for name in copy_names()}  # a real modulator, 2% off
    out |= {name: size * rng.normal() ** 2 for name, size in BEAMS.items()}
    return out | {"halo": rng.uniform(0.0, 2.0 * BEAMS["halo"]), "ring": rng.normal(*OF_BEAMS["ring"])}


def best_fit(conditions):
    """The joint fit of a campaign, from both sides of the modulation depth if the first end is unlikely.

    At the largest depth the carrier vanishes, and the line shows only the square of its coupling. The depth therefore
    has a second and higher minimum of chi squared on the other side of its first value. There the sweeps are not
    described, or the copies differ from the Bessel functions by more than a modulator can explain.
    """
    fit, known = JointFit(conditions, first(), priors()).run(iterations=60), priors()
    copies = [(fit[name] - known[name][0]) / known[name][1] for name in copy_names()]
    likely = [s < n + 4.0 * (2.0 * n) ** 0.5 for s, n in ((fit.chi2, fit.dof), (np.square(copies).sum(), len(copies)))]
    if all(likely):
        return fit
    there = dict(zip(fit.names, fit.values)) | {"index": 2.0 - fit["index"]}
    return min(fit, JointFit(conditions, there, priors()).run(iterations=60), key=lambda f: f.chi2)


def blind_campaign(seed):
    """Joint fit of one simulated campaign with its own hidden values and noise. Returns the fit and the values."""
    truth = hidden(seed)
    fit = best_fit(campaign(truth=truth, rng=np.random.default_rng(seed + 1000)))
    return seed, fit.chi2 / fit.dof, [(n, truth[n], fit[n], fit.error(n)) for n in fit.names]


def mean_square(values):
    return np.mean([((value - true) / error) ** 2 for n, true, value, error in values if n not in copy_names()])


def calculate_blind(more=MORE):
    """The campaign of the figure, and `more` further ones that test the error bars.

    The copies are left out of the mean square, since they scatter by less than what is known of them beforehand.
    """
    with ProcessPoolExecutor(4) as pool:
        found = list(pool.map(blind_campaign, (SHOWN, *range(1, more + 1))))
    rows = [
        {"quantity": n, "hidden": f"{true:.6g}", "found": f"{value:.6g}", "error": f"{error:.3g}"}
        for n, true, value, error in found[0][2]
    ]
    write_rows(HERE / "results" / "blind.csv", rows)
    rows = [
        {"campaign": seed, "chi2_per_dof": f"{chi2:.4f}"}
        | {"mean_square": f"{mean_square(values):.3f}"}
        | {n: f"{(value - true) / error:.3f}" for n, true, value, error in values if n in NAMES}
        for seed, chi2, values in found[1:]
    ]
    write_rows(HERE / "results" / "blind_deviations.csv", rows)
    for row in rows:
        print(row)


#: First values that differ from the calculated ones. A fit whose model lacks something has several minima.
STARTS = ({}, {"gain": 1.2, "alpha": 0.9})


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
    made, unsteady = campaign(truth=truth, unsteady=UNSTEADY), UNSTEADY if free else ()
    conditions = campaign(unsteady=unsteady)
    for condition, other in zip(conditions, made):
        condition.sweeps = other.sweeps
    starts = [first(unsteady) | at for at in STARTS]
    fit = lowest(conditions, starts, priors(unsteady), iterations=300, tolerance=0.1)
    row = {"cause": cause, "own quantities for every setting": free}
    row |= {"polarizability": f"{fit['alpha'] - 1:.4f}", "error": f"{fit.error('alpha'):.4f}"}
    return row | {"chi2_of_the_misfit": f"{fit.chi2:.0f}", "dof": fit.dof}


def sized(conditions, size=1.0):
    """The conditions with the size of the strong drive as a further quantity, and with the lines of this size.

    The size multiplies the effects of saturation, loss of atoms and trapped light together.
    """
    for condition in conditions:
        line, kind = condition.line, type(condition.line)
        condition.line = Sized(line, kind(line.setting.with_(strong=False), *((COPY, 4) if kind is RealCopies else ())))
        condition.depends["size"] = {"size": 1.0}
        x, v, noise = condition.sweeps[0]
        values = {k: q for k, q in condition.quantities(first() | {"size": 1.0}).items() if k not in OF_SWEEP}
        full, here = (condition.line.evaluate(x, ["line"], **(values | {"size": s}))["line"] for s in (1.0, size))
        condition.sweeps = [(x, v.max() / full.max() * here, noise)]
    return conditions


def with_weaker_drive(settings):
    """Joint fit of a campaign without noise whose strong drive is 10% weaker than that of the model.

    `settings` is "all", or "without the first" for the campaign without the setting of the strongest drive.
    """
    made, conditions = sized(campaign(), 0.9), campaign()
    for condition, other in zip(conditions, made):
        condition.sweeps = other.sweeps
    if settings != "all":
        conditions = conditions[2 * len(COMPONENTS) :]
    fit = JointFit(conditions, first(), priors()).run(iterations=300, tolerance=0.1)
    row = {"settings": settings, "polarizability": f"{fit['alpha'] - 1:.4f}", "error": f"{fit.error('alpha'):.4f}"}
    return row | {"intensity": f"{fit['gain'] - 1:.4f}", "chi2_of_the_misfit": f"{fit.chi2:.0f}", "dof": fit.dof}


def calculate_size():
    with ProcessPoolExecutor(2) as pool:
        write_rows(HERE / "results" / "size.csv", list(pool.map(with_weaker_drive, ("all", "without the first"))))


def free_size(intensity=None):
    """Errors of all quantities if the size of the strong drive is free, with a measured `intensity` or without."""
    known = priors() | ({"gain": (1.0, intensity)} if intensity else {})
    fit = JointFit(sized(campaign()), first() | {"size": 1.0}, known)
    return errors(fit.information(), fit.names)


def calculate_anomaly():
    with ProcessPoolExecutor(4) as pool:
        cases = [(c, free) for c in ("laser", "focus") for free in (False, True)] + [("detector", False)]
        rows = list(pool.map(with_anomaly, cases))
    write_rows(HERE / "results" / "anomaly.csv", rows)


def changes_by_real_beams(beams):
    """Lines of real beams minus those of equal Gaussian ones, by the setting of the line (real_beams.py)."""
    out = {}
    with open(HERE / "results" / "real_lines.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["beams"] == beams:
                key = tuple(float(r[k]) for k in ("power_W", "temperature_C", "coupling"))
                out.setdefault(key, []).append(float(r["change"]))
    return {key: jitter(refine(np.array(v)), SHARED["sigma2"] ** 0.5) for key, v in out.items()}


def with_real_beams(arguments):
    """Joint fit of a campaign without noise whose lines were calculated path by path for real beams.

    With `gaussian` the fit takes the beams as equal and Gaussian, and leaves the area of the background free. Without
    it, the fit has the quantities of two_beams.py with what is known of them beforehand.
    """
    beams, gaussian = arguments
    true, ideal = changes_by_real_beams(beams), dict.fromkeys(BEAMS, 0.0)
    conditions = campaign(truth=ideal)
    for number, condition in enumerate(conditions):
        power, temperature, both = every_setting()[number // (2 * len(COMPONENTS))]
        component = COMPONENTS[number // 2 % len(COMPONENTS)]
        x, v, noise = condition.sweeps[0]
        if "mismatch" in condition.depends and beams == "different":  # what the background shows of the difference
            seen = condition.depends["mismatch"]
            excess = {"mismatch": sum(seen.get(name, 0.0) * size**2 for name, size in DIFFERENCES.items())}
            here = {k: q for k, q in condition.quantities(first() | ideal).items() if k not in OF_SWEEP}
            v = volts_of(temperature) * condition.line.evaluate(x, ["line"], **(here | excess))["line"]
        for k in range(-3, 4) if both else (0,):
            key = tuple(round(q, 6) for q in (power, temperature, abs(jv(k, both)) if both else 1.0))
            if key in true:
                near = np.abs(x - k * COPY) < 100.0
                v = v + near * volts_of(temperature, component) * at(true[key], x - k * COPY)
        condition.sweeps = [(x, v, noise)]
    start, known = first(), priors()
    if gaussian:
        start, known = ({k: v for k, v in d.items() if k not in BEAMS} for d in (start, known))
        for condition in conditions:
            background = "mismatch" in condition.depends
            condition.depends = {k: v for k, v in condition.depends.items() if k not in BEAMS}
            condition.depends["alpha"] = {"alpha": 1.0, "mismatch": 0.25}  # what the area of the background tells
            condition.depends |= {"mismatch": {"mismatch": 1.0}} if background else {}
        start |= {"mismatch": 0.0}
    fit = lowest(conditions, [start | at for at in STARTS], known, iterations=300, tolerance=0.1, keep=True)
    row = {"beams": beams, "fit": "equal Gaussian beams" if gaussian else "real beams"}
    row |= {"polarizability": f"{fit['alpha'] - 1:.4f}", "error": f"{fit.error('alpha'):.4f}"}
    row |= {"intensity": f"{fit['gain'] - 1:.4f}", "chi2_of_the_misfit": f"{fit.chi2:.0f}", "dof": fit.dof}
    strongest = COMPONENTS.index((85, 3)) * 2
    x, rest = conditions[strongest].sweeps[0][0], fit.residuals[strongest][1]
    return row | {"ring": "" if gaussian else f"{fit['ring']:.4f}"}, x[abs(x) < CORE], rest[abs(x) < CORE]


def calculate_real_beams():
    """Fits of the lines of real beams, and what they leave of the strongest line without modulation, over its noise."""
    with ProcessPoolExecutor(4) as pool:
        found = list(pool.map(with_real_beams, [(b, g) for b in ("fiber", "different") for g in (True, False)]))
    write_rows(HERE / "results" / "real_beams.csv", [row for row, _, _ in found])
    rests = [
        {"detuning_MHz": f"{x:.1f}"} | {f"{row['beams']}, {row['fit']}": f"{rest[i]:.3f}" for row, _, rest in found}
        for i, x in enumerate(found[0][1])
    ]
    write_rows(HERE / "results" / "real_beams_rest.csv", rests)
    for row, _, _ in found:
        print(row)


def draw_real_beams():
    fig, (p, q, r) = plt.subplots(1, 3, figsize=(WIDTH, 2.3), width_ratios=(1, 1.25, 1.1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, wspace=0.05)
    radius = np.linspace(0.0, 50.0, 300)
    t = (radius / (1e6 * WAIST)) ** 2
    field = sum(m * eval_laguerre(k, 2.0 * t) for k, m in enumerate(modes_of_fiber(2.2)))
    p.plot(radius, np.exp(-2.0 * t), color=MUTED)
    p.plot(radius, field**2 * np.exp(-2.0 * t), color=BLUE)
    with open(HERE / "results" / "real_beams_rest.csv", encoding="utf-8") as f:
        rests = list(csv.DictReader(f))
    x = np.array([float(v["detuning_MHz"]) for v in rests])
    with open(HERE / "results" / "real_beams.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for fit, color in (("equal Gaussian beams", ORANGE), ("real beams", BLUE)):
        q.plot(x, [float(v[f"different, {fit}"]) for v in rests], color=color)
        for i, row in enumerate(v for v in rows if v["fit"] == fit):
            value, error = 1.0 + float(row["polarizability"]), float(row["error"])
            r.errorbar(i + (0.12 if color == BLUE else -0.12), value, error, fmt="o", color=color, ms=4, lw=1.2)
    r.axhline(1.0, color=MUTED, lw=0.8)
    q.axhline(0.0, color=MUTED, lw=0.6)
    q.text(0.03, 0.17, "equal Gaussian beams", color=ORANGE, transform=q.transAxes, va="top", size=7)
    q.text(0.03, 0.09, "twelve numbers more", color=BLUE, transform=q.transAxes, va="top", size=7)
    p.text(0.95, 0.9, "beam of a fiber", color=BLUE, transform=p.transAxes, ha="right", size=7)
    p.text(0.95, 0.8, "Gaussian beam", color=MUTED, transform=p.transAxes, ha="right", size=7)
    p.set(xlim=(0, 50), ylim=(0, 1.2), xlabel="distance from the axis (µm)", ylabel="intensity in the focus")
    q.set(xlim=(-20, 20), ylim=(-0.23, 0.17), xlabel="detuning (MHz)", ylabel="residual / noise")
    r.set(xlim=(-0.6, 1.6), ylabel="polarizability / true value")
    r.set_xticks((0, 1), ("both beams\nequal", "returning beam\ndifferent"))
    for ax, name in zip((p, q, r), "abc"):
        letter(ax, name)
    save(fig, HERE / "images" / "real_beams.png")
    return rows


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
    here = COMPLETE.with_(waist=WAIST, temperature=BASE)
    per_watt = 2 / 3 * here.shift / here.power
    slope = DRIFT / np.sqrt(((powers - powers.mean()) ** 2).sum()) / per_watt
    length = length_effect(here)
    return float(np.sqrt(slope**2 + SIZES["meter"] ** 2 + length**2 + intensity**2))


def shares():
    """What each imperfection adds to the error of the polarizability after the whole campaign, in quadrature.

    "poor beams" is the error of the whole campaign if the differences of the beams are known five times worse.
    """
    fit = JointFit(campaign(), first(), priors())
    matrix, names, out = fit.information(), fit.names, {}
    total = errors(matrix, names)["alpha"]
    starts = {
        "trapped light": "trapped",
        "laser": "laser ",
        "meter": "meter",
        "ripples": "ripple",
        "beams": tuple(BEAMS),
    }
    for group, start in starts.items():
        exact = matrix.copy()
        for i, name in enumerate(names):
            exact[i, i] += 1e14 * (name.startswith(start) and name in priors())
        out[group] = np.sqrt(total**2 - errors(exact, names)["alpha"] ** 2)
    for name, (_, known) in OF_BEAMS.items():
        matrix[names.index(name), names.index(name)] += (5.0 * known) ** -2 - known**-2
    return out | {"poor beams": errors(matrix, names)["alpha"]}


def forecast(hours):
    """Error of the polarizability and of the intensity against the hours of recording."""
    fit = JointFit(campaign(), first(), priors())
    known = np.zeros(len(fit.names))
    for name, (_, error) in priors().items():
        known[fit.names.index(name)] = error**-2
    swept = (fit.information() - np.diag(known)) / day()
    out = [errors(swept * h + np.diag(known), fit.names) for h in hours]
    noise = [errors(swept * h + np.diag(1e12 * (known > 0)), fit.names) for h in hours]
    return out, noise


def free_laser(drift=100.0):
    """Errors of all quantities if the laser drifts by `drift` in MHz between the settings.

    With the default the laser is free, and the centers say nothing.
    """
    free = {f"laser {number}": (0.0, drift) for number in range(len(every_setting()))}
    fit = JointFit(campaign(), first(), priors() | free)
    return errors(fit.information(), fit.names)


def weaker_drive():
    """Errors of all quantities without the setting of the strongest drive."""
    fit = JointFit(campaign()[2 * len(COMPONENTS) :], first(), priors())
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
    "ring": "profile of the beams",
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
    p.set(xlim=(0, SECONDS), ylim=(-0.25 * shorter.max(), 1.35 * shorter.max()), xlabel="time (s)", ylabel="signal (V)")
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
    s.text(9, 1.2, "joint fit", color=BLUE, size=7)
    s.text(1.5, 0.25, "its noise", color=BLUE, size=7, ha="center")
    s.yaxis.set_major_locator(FixedLocator((0.1, 0.2, 0.5, 1, 2, 5)))
    s.yaxis.set_major_formatter("{x:g}")
    s.yaxis.set_minor_locator(NullLocator())
    s.xaxis.set_major_locator(FixedLocator((1, 10)))
    s.xaxis.set_major_formatter("{x:g}")
    q.set(xlim=(-145, 145), ylim=(1e-3, 1), xlabel="detuning (MHz)", ylabel="signal (V)")
    r.set(xlim=(-3.6, 3.6), xlabel="(found − hidden) / error")
    s.set(xlabel="recording time (hours)", ylabel="error of the polarizability (%)", ylim=(0.1, 7))
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "new_campaign.png")


def draw_settings():
    """The settings of the campaign: total power, and coupling of the central copy at the center of the focus."""
    fig, ax = plt.subplots(figsize=(0.62 * WIDTH, 2.5), layout="constrained")
    full = COMPLETE.with_(power=POWER, waist=WAIST).coupling
    at = lambda p, both: full * p / POWER * abs(jv(0, both))  # noqa: E731
    ax.plot([0, 240], [0, full * 240 / 225], color=FAINT, lw=1.0)
    ax.axvline(1e3 * POWER, color=FAINT, lw=1.0, zorder=0)
    ax.axhline(full / 3, color=FAINT, lw=1.0, zorder=0)
    first, *depths = SERIES["modulation depth"]
    ax.plot(1e3 * first[0], at(first[0], first[2]), "o", color=BLUE, ms=9)
    ax.plot([1e3 * p for p, _, _ in depths], [at(p, both) for p, _, both in depths], "o", color=BLUE, ms=5)
    constant = SERIES["constant carrier"]
    ax.plot([1e3 * p for p, _, _ in constant], [at(p, both) for p, _, both in constant], "s", color=ORANGE, ms=5)
    p, _, both = SERIES["temperature"][0]
    ax.plot(1e3 * p, at(p, both), "D", color=INK, ms=10, mfc="none", mew=1.0)
    for x, y, words, color, side in (
        (214, 0.97 * full, "one hour, without modulation", BLUE, "right"),
        (214, 0.1 * full, "modulation depth", BLUE, "right"),
        (125, 0.21 * full, "constant carrier", ORANGE, "center"),
        (212, 0.55 * full, "also at 110 and 125 °C", INK, "right"),
        (46, 0.47 * full, "no modulation", MUTED, "center"),
    ):
        ax.text(x, y, words, color=color, ha=side, va="center")
    ax.set(xlim=(0, 240), ylim=(-0.05 * full, 1.12 * full), xticks=(0, 75, 125, 175, 225))
    ax.set(xlabel="power (mW)", ylabel="coupling of the central copy (MHz)")
    save(fig, HERE / "images" / "settings.png")


def main():
    draw_settings()
    hours = np.geomspace(0.5, 60, 25)
    total, noise = forecast(hours)
    blind, further = read_blind(), deviations()
    draw(hours, total, noise, further)
    real = draw_real_beams()
    wrong, right = ([r for r in real if r["fit"] == fit] for fit in ("equal Gaussian beams", "real beams"))
    percent = lambda v, digits=1: f"{100 * v:.{digits}f}%"  # noqa: E731
    worst = lambda rows, name: percent(max(abs(float(r[name])) for r in rows))  # noqa: E731
    (here,), (alone,) = forecast([day()])
    with open(HERE / "results" / "anomaly.csv", encoding="utf-8") as f:
        cases = {(r["cause"], r["own quantities for every setting"] == "True"): r for r in csv.DictReader(f)}
    fixed = {cause: r for (cause, free), r in cases.items() if not free}
    with open(HERE / "results" / "size.csv", encoding="utf-8") as f:
        size, loose = list(csv.DictReader(f)), free_size()
    seen = lambda cause: "{:.0f}".format(  # noqa: E731
        float(fixed[cause]["chi2_of_the_misfit"]) - float(cases[cause, True]["chi2_of_the_misfit"])
    )
    pulls, chance = further[:, 0], len(further) ** -0.5  # of the polarizability, and the error of their mean
    write_numbers(
        HERE,
        {
            "hours": f"{day():.1f}",
            "settings": str(len(every_setting())),
            "polarizability": percent(here["alpha"]),
            "noise": percent(alone["alpha"]),
            "intensity": percent(here["gain"]),
            "unsteady": percent(unsteady_error()),
            "free laser": percent(free_laser()["alpha"]),
            "drift of 10 kHz": percent(free_laser(0.010)["alpha"]),
            "drift of 30 kHz": percent(free_laser(0.030)["alpha"]),
            "size, wrong": percent(abs(float(size[0]["polarizability"]))),
            "size, chi2": size[0]["chi2_of_the_misfit"],
            "size, moved": percent(abs(float(size[0]["polarizability"]) - float(size[1]["polarizability"]))),
            "size, scatter": percent((weaker_drive()["alpha"] ** 2 - here["alpha"] ** 2) ** 0.5),
            "size, free": percent(loose["alpha"]),
            "size, error": percent(loose["size"], 0),
            "size, measured intensity": percent(free_size(LABORATORIES["very good"])["alpha"]),
            "noisier laser": percent(float(fixed["laser"]["polarizability"])),
            "smaller focus": percent(abs(float(fixed["focus"]["polarizability"]))),
            "noisier laser, chi2": seen("laser"),
            "smaller focus, chi2": seen("focus"),
            "smaller focus, fitted": percent(abs(float(cases["focus", True]["polarizability"]))),
            **{f"share, {k}": percent(v) for k, v in shares().items() if k != "trapped light"},
            "real beams, gaussian fit": worst(wrong, "polarizability"),
            "real beams, gaussian fit, intensity": worst(wrong, "intensity"),
            "real beams, chi2": f"{max(float(r['chi2_of_the_misfit']) for r in wrong):.0f}",
            "real beams, full fit": worst(right, "polarizability"),
            "usual, average": percent(usual(LABORATORIES["average"])),
            "usual, very good": percent(usual(LABORATORIES["very good"])),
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
        modes = {"anomaly": calculate_anomaly, "beams": calculate_real_beams, "size": calculate_size}
        next((run for name, run in modes.items() if name in sys.argv), main)()
