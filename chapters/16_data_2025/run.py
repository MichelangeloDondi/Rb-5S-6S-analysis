"""Chapter 16. The sweeps of 2025, read with the complete model.

python run.py beam      results/beam.csv, change of the line by the aperture that cut the beam, a quarter of an hour
python run.py fit       results/widths.csv and results/joint.csv from the raw traces, two minutes
python run.py copies    results/copies.csv, the same analysis of simulated copies of the data, five minutes
python run.py           images/data_2025.png and the numbers of the page
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.beams import Clipped  # noqa: E402
from rb5s6s.collisions import self_broadening  # noqa: E402
from rb5s6s.constants import COLLECTION_HALF_LENGTH, PEAKS, WAVELENGTH  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.experiment import component, speed  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import Line, Setting, evaluate  # noqa: E402
from rb5s6s.noise import signal_level  # noqa: E402
from rb5s6s.paths import path_line  # noqa: E402
from rb5s6s.reference import WIDTHS  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import jitter, nodes, refine, slope  # noqa: E402
from rb5s6s.style import BLUE, COLOR, INK, MARKER, MUTED, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402

WINDOW = 18.0  # MHz on each side of the line
SIGMA2 = 0.37**2  # MHz^2, slow laser noise
RATE = 0.0075  # relative change of the rate from sweep to sweep (chapter 8)
TOP = 4.4  # V, height of the strongest line, at which the loss of the detector is given
NAMES = {"4192": "$^{85}$Rb F = 3", "4154": "$^{85}$Rb F = 2", "4207": "$^{87}$Rb F = 2", "4121": "$^{87}$Rb F = 1"}


POWERS = (0.025, 0.075, 0.125, 0.175, 0.225)  # W


class Symmetric:
    """The coupling of a beam at the distance z from the focus, without a light shift. `cut` for the beam of 2025."""

    def __init__(self, setting, z, cut):
        self.setting, self.clipped = setting, Clipped(setting, z) if cut else None
        self.wide = 1.0 + (z * WAVELENGTH / (np.pi * setting.waist**2)) ** 2

    def __call__(self, x, y):
        if self.clipped:
            return 0.0 * x, self.clipped(x, y)[1]
        u = np.exp(-2.0 * (x**2 + y**2) / (self.setting.waist**2 * self.wide)) / self.wide
        return 0.0 * x, self.setting.coupling * u


def calculate_beam():
    """Change of the line if the bore of the modulator cuts the beam, summed over the detected length, at 130 °C.

    It is the difference of two sums over the same paths, so that their errors cancel. The line has no light shift
    here and is symmetric, so one side is enough.
    """
    atom, half = replace(component(85, 3), extra=WIDTHS["lorentz"]), nodes(64)[nodes(64) > 0.0]
    x, weight = np.polynomial.legendre.leggauss(6)
    options = {"n_x": 28, "n_r": 16, "reach": 2.6, "edge": 4.4}
    rows = []
    for power in POWERS:
        setting, change = Setting(power=power), np.zeros(half.size)
        line = lambda z, cut, s=setting: path_line(atom, Symmetric(s, z, cut), s.waist, speed(130.0), half, **options)
        for z, w in zip(COLLECTION_HALF_LENGTH * x[3:], weight[3:]):
            change += w * (0.5 * (line(z, True) + line(-z, True)) - line(z, False))  # the focus is not quite symmetric
        rows += [{"power_W": power, "detuning_MHz": f"{d:.5f}", "change": f"{c:.6e}"} for d, c in zip(half, change)]
        print(power, flush=True)
    write_rows(HERE / "results" / "beam.csv", rows)


@lru_cache(None)
def by_the_aperture():
    """The change over the square of the power, as a polynomial of the power for every detuning of the model."""
    rows = read("beam")
    half = np.array([[float(r["change"]) for r in rows if float(r["power_W"]) == p] for p in POWERS])
    both = np.array([refine(np.concatenate([v[::-1], v])) / p**2 for v, p in zip(half, POWERS)])
    return np.polynomial.polynomial.polyfit(POWERS, both, 3)


class Cut(Line):
    """The line of the beam that the bore of the modulator cut, as in 2025. The light shift is left out.

    The change by the aperture is that at 130 °C, for the intensity `gain` over the calculated one.
    """

    def curves(self, **quantities):
        found = dict(super().curves(**quantities))
        power = self.setting.power * quantities.get("gain", 1.0)
        at_power = power if self.setting.strong else 0.0
        change = power**2 * np.polynomial.polynomial.polyval(at_power, by_the_aperture())
        found["line"] = found["line"] + jitter(change, max(quantities.get("sigma2", 0.0), 0.0) ** 0.5)
        found["detuning"] = slope(found["line"])
        return found | {"sigma2": 0.5 * slope(found["detuning"])}


def grown(temperature):
    """Density in 1e12 cm^-3, times the slow growth of the collision rate with the temperature."""
    return density(float(temperature)) * ((temperature + 273.15) / 403.15) ** 0.3


def measured():
    """The sweeps as {(peak, temperature, power): (block, error of the axis, sweeps)}. Needs the raw traces."""
    from rb5s6s.campaign import load_campaign

    out = {}
    for r in load_campaign():
        sweeps = []
        for x, v, noise in r.traces:
            keep = np.abs(x - x[np.argmax(signal_level(v))]) < WINDOW
            sweeps.append((x[keep] - x[keep].mean(), v[keep], noise[keep]))
        out[r.key] = r.block, r.axis_error, sweeps
    return out


def line_of(key, strong=True) -> Line:
    peak = PEAKS[key[0]]
    here = {"isotope": peak["isotope"], "F": peak["F"], "length": COLLECTION_HALF_LENGTH}
    return Cut(
        Setting(power=1e-3 * key[2], temperature=float(key[1]), strong=strong, wave=strong, trapped=strong, **here)
    )


def fit(data, widths, strong=True, own_laser=True, detector=False):
    """Joint fit. `widths` gives for every condition its Lorentzian width as {parameter: factor}, or None to skip it.

    With `detector` the relative loss of the detector at the signal TOP is free, and negative for a gain that grows.
    """
    conditions, start, priors = [], {}, {}
    for key, (block, error, sweeps) in data.items():
        terms = widths(key)
        if terms is None:
            continue
        rate = f"rate {block[1]} {block[2]}"
        laser = "sigma2" + (f" {key}" if own_laser else "")
        start |= dict.fromkeys(terms, 0.1) | {rate: 0.0, laser: SIGMA2}
        priors[rate] = 0.0, error
        depends = {"lorentz": terms, "stretch": {rate: 1.0}, "sigma2": {laser: 1.0}}
        if detector:
            depends["compression"], start["loss"] = {"loss": 1.0}, 0.0
        # the light shift is left out, because the direction of the sweeps was not recorded
        line = line_of(key, strong)
        conditions.append(Condition(line, sweeps, depends, {"alpha": 0.0}, scatter=RATE, full_scale=TOP))
    positive = tuple(n for n in start if n.startswith("sigma2"))
    return JointFit(conditions, start, priors, positive).run(iterations=100)


def self_broadened(powers):
    """Widths that follow the density, with a width at no density, for the conditions with these powers."""
    return lambda key: {"beta": 1e-3 * grown(key[1]), "gas": 1.0} if key[2] in powers else None


class FixedPower(Cut):
    """The line for a focus of another size at the same power, so that the intensity falls with the area."""

    def curves(self, waist=1.0, **quantities):
        found = dict(super().curves(waist=waist, gain=waist**-2, **quantities))
        found["waist"] = found["waist"] - 2.0 * waist**-3 * found["gain"]
        tilts = dict(found["tilts"])
        tilts["waist"] = tilts["waist"] - 2.0 * waist**-3 * tilts["gain"]
        return found | {"tilts": tilts}


#: What may change with the power in the lines at 130 °C, as {name: (quantity of the line, first value)}
CHANGING = {"nothing": None, "width": ("lorentz", 0.2), "laser noise": ("sigma2", 0.14), "focus": ("waist", 1.0)}
#: Further cases: a laser noise for each line at each power, since each line has its own series, the same with one waist
#: for all powers, and a loss of the detector that all sweeps share
CHANGING["laser noise of each line"] = CHANGING["laser noise of each line, free waist"] = CHANGING["laser noise"]
CHANGING["detector"] = None
LIGHT = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0)  # intensity at the atoms over the calculated one


def explanation(arguments):
    """Joint fit of the lines at 130 °C with one free quantity for each power, at a given intensity at the atoms.

    The last columns give the measured height over that of the model at 25 and 75 mW, relative to 225 mW. It should be
    one.
    """
    here, name, light = arguments
    conditions, start = [], {}
    for key, (_, _, sweeps) in here.items():
        depends, fixed = {"lorentz": {"width": 1.0}, "sigma2": {"noise": 1.0}}, {"alpha": 0.0, "gain": light}
        line = line_of(key)
        if CHANGING[name]:
            depends[CHANGING[name][0]] = {f"{key[2]} mW" + (f" {key[0]}" if "each line" in name else ""): 1.0}
        if name == "focus":  # the same power in another focus, so that the intensity follows from its size
            line, fixed = FixedPower(line.setting), {"alpha": 0.0}
        if "waist" in name:
            depends["waist"] = {"waist": 1.0}
        if "detector" in name:
            depends["compression"] = {"loss": 1.0}
        value = CHANGING[name][1] if CHANGING[name] else 0.0
        first = {"width": 0.15, "noise": SIGMA2, "waist": 1.0, "loss": 0.0}
        start |= {n: first.get(n, value) for d in depends.values() for n in d}
        conditions.append(Condition(line, sweeps, depends, fixed, scatter=RATE, full_scale=TOP))
    positive = tuple(n for n in start if n == "noise" or ("laser" in name and "mW" in n))
    found = JointFit(conditions, start, positive=positive).run(iterations=120, keep=True)
    sizes = iter(found.residuals)
    height = {key: np.mean([next(sizes)[3][0] for _ in v[2]]) for key, v in here.items()}
    row = {"changes": name, "light": light, "chi2": f"{found.chi2:.1f}", "dof": found.dof}
    at = lambda p: f"{found[f'{p} mW']:.4f}" if f"{p} mW" in found.names else ""  # noqa: E731
    row |= {f"at {p} mW": at(p) for p in (25, 75, 125, 175, 225)}
    for one in ("waist", "loss"):
        value = (f"{found[one]:.4f}", f"{found.error(one):.4f}") if one in found.names else ("", "")
        row |= dict(zip((one, f"{one}_error"), value))
    pairs = [(c, p) for p in (25, 75) for c in COLOR]
    return row | {f"height {c} {p} mW": f"{height[c, 130, p] / height[c, 130, 225]:.3f}" for c, p in pairs}


def explanations(data, pool):
    here = {key: v for key, v in data.items() if key[1] == 130}
    each = "laser noise of each line"
    jobs = [(here, name, light) for name in ("nothing", each, f"{each}, free waist") for light in LIGHT]
    jobs += [(here, name, 1.0) for name in ("width", "laser noise", "focus", "detector")]
    write_rows(HERE / "results" / "explanations.csv", list(pool.map(explanation, jobs)))


def calculate():
    data = measured()
    with ProcessPoolExecutor(4) as pool:
        explanations(data, pool)
    each = fit(data, lambda key: {f"width {key}": 1.0}, own_laser=False)
    rows = [
        {"component": k[0], "temperature_C": k[1], "power_mW": k[2]}
        | {"width_MHz": f"{each[f'width {k}']:.4f}", "error_MHz": f"{each.error(f'width {k}'):.4f}"}
        for k in data
    ]
    write_rows(HERE / "results" / "widths.csv", rows)
    high, every = (225,), (25, 75, 125, 175, 225)
    cases = {
        "complete model, 225 mW": (high, True, False),
        "complete model, all powers": (every, True, False),
        "weak drive, 225 mW": (high, False, False),
        "weak drive, all powers": (every, False, False),
        "free detector, all powers": (every, True, True),
    }
    rows = []
    for name, (powers, strong, detector) in cases.items():
        found = fit(data, self_broadened(powers), strong, detector=detector)
        row = {"case": name, "beta": f"{found['beta']:.3f}", "beta_error": f"{found.error('beta'):.3f}"}
        row |= {"gas_MHz": f"{found['gas']:.4f}", "gas_error_MHz": f"{found.error('gas'):.4f}"}
        rows.append(row | {"chi2": f"{found.chi2:.1f}", "dof": found.dof})
        print(row, flush=True)
    write_rows(HERE / "results" / "joint.csv", rows)
    rows = []
    for key, (block, error, sweeps) in data.items():
        if key[2] == 225:
            heights = [np.quantile(signal_level(v), 0.999) for _, v, _ in sweeps]
            rows.append(
                {"component": key[0], "temperature_C": key[1], "block": f"{block[1]} {block[2]}"}
                | {"height_V": f"{np.mean(heights):.4f}", "axis_error": f"{error:.5f}", "sweeps": len(sweeps)}
                | {"step_MHz": f"{np.mean([x[1] - x[0] for x, _, _ in sweeps]):.5f}"}
            )
    write_rows(HERE / "results" / "conditions.csv", rows)


def copy_of_the_data(arguments):
    """The sweeps at 225 mW, simulated with a known self-broadening, and what the analysis finds in them."""
    seed, beta, gas = arguments
    rng, data, rates = np.random.default_rng(seed), {}, {}
    for r in read("conditions"):
        key = r["component"], int(r["temperature_C"]), 225
        height, step, error = float(r["height_V"]), float(r["step_MHz"]), float(r["axis_error"])
        rate = rates.setdefault(r["block"], error * rng.normal())
        line, sweeps = line_of(key), []
        found = line.curves(alpha=0.0, lorentz=1e-3 * grown(key[1]) * beta + gas, sigma2=SIGMA2)
        x = np.arange(-WINDOW, WINDOW, step)
        for _ in range(int(r["sweeps"])):
            nu = x * (1.0 + rate + RATE * rng.normal()) - 0.3 * rng.normal()
            rows = evaluate(found, nu, ["line", "detuning"])
            v = height / found["line"].max() * rows["line"]
            noise = Noise().sigma(v, height / found["line"].max() * rows["detuning"], height)
            sweeps.append((x, v + noise * rng.normal(size=x.size), noise))
        data[key] = tuple(["", *r["block"].split()]), error, sweeps
    result = fit(data, self_broadened((225,)))
    return {"seed": seed, "planted": beta, "found": f"{result['beta']:.4f}", "error": f"{result.error('beta'):.4f}"}


def calculate_copies(count=40):
    jobs = [(100 * k + i, beta, 0.03) for k, beta in enumerate((2.0, 3.5, 6.0)) for i in range(count)]
    with ProcessPoolExecutor(5) as pool:
        write_rows(HERE / "results" / "copies.csv", list(pool.map(copy_of_the_data, jobs)))


def read(name):
    with open(HERE / "results" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def mean(values, errors):
    """Weighted mean and its error, which grows if the values scatter by more than their errors."""
    weight = 1.0 / np.array(errors) ** 2
    middle = weight @ values / weight.sum()
    scatter = np.sqrt(weight @ (np.array(values) - middle) ** 2 / (len(values) - 1))
    return middle, weight.sum() ** -0.5 * max(1.0, scatter)


def power_series(rows):
    """Mean width of the four components at 130 °C for each power, with its error from the scatter of the four."""
    out = {}
    for power in (25, 75, 125, 175, 225):
        here = [r for r in rows if int(r["temperature_C"]) == 130 and int(r["power_mW"]) == power]
        out[power] = mean([float(r["width_MHz"]) for r in here], [float(r["error_MHz"]) for r in here])
    return out


def better():
    """How much each explanation lowers chi squared against one width for all powers, and how many numbers it adds."""
    rows = read("explanations")
    chi2 = lambda name, *light: min(  # noqa: E731
        float(r["chi2"]) for r in rows if r["changes"] == name and (not light or float(r["light"]) in light)
    )
    least, each = chi2("nothing", 1.0), "laser noise of each line"
    return {
        "less light": (least - chi2("nothing"), 1),
        "detector": (least - chi2("detector"), 1),
        "width at each power": (least - chi2("width"), 4),
        "laser noise at each power": (least - chi2("laser noise"), 4),
        "focus at each power": (least - chi2("focus"), 5),
        "laser noise of each line": (least - chi2(each, 1.0), 19),
        "the same with less light": (least - chi2(each), 20),
    }


def most_light(above=4.0):
    """Intensity over the calculated one at which chi squared is `above` its minimum.

    The laser noise is free for every line at every power, since the four lines were recorded one after the other.
    """
    rows = [r for r in read("explanations") if r["changes"] == "laser noise of each line"]
    light, chi2 = (np.array([float(r[k]) for r in rows]) for k in ("light", "chi2"))
    return float(np.interp(chi2.min() + above, chi2, light))


def draw(rows, joint, copies, theory):
    fig, (p, q, s, r) = plt.subplots(1, 4, figsize=(WIDTH, 2.6), width_ratios=(1, 1, 0.8, 0.85), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    best = joint["complete model, 225 mW"]
    x = np.linspace(0, 38, 50)
    p.plot(x, 1e3 * float(best["gas_MHz"]) + float(best["beta"]) * x, color=INK, lw=1.0)
    p.fill_between(
        x,
        (theory["value"] - theory["error"]) * x,
        (theory["value"] + theory["error"]) * x,
        color=MUTED,
        alpha=0.25,
        lw=0,
    )
    for i, (peak, color) in enumerate(COLOR.items()):
        here = [r_ for r_ in rows if r_["component"] == peak and r_["power_mW"] == "225"]
        n = np.array([grown(int(r_["temperature_C"])) for r_ in here]) + 0.35 * (i - 1.5)
        w, e = (1e3 * np.array([float(r_[k]) for r_ in here]) for k in ("width_MHz", "error_MHz"))
        p.errorbar(n, w, e, fmt=MARKER[peak], color=color, mfc="white", ms=3.5, lw=1.0)
        here = [r_ for r_ in rows if r_["component"] == peak and r_["temperature_C"] == "130"]
        power = np.array([float(r_["power_mW"]) for r_ in here]) + 3.0 * (i - 1.5)
        w, e = (1e3 * np.array([float(r_[k]) for r_ in here]) for k in ("width_MHz", "error_MHz"))
        q.errorbar(power, w, e, fmt=MARKER[peak], color=color, mfc="white", ms=3.5, lw=1.0, label=NAMES[peak])
    means = power_series(rows)
    q.plot(list(means), [1e3 * v[0] for v in means.values()], color=INK, lw=1.0)
    q.axhline(1e3 * expected(), color=MUTED, lw=0.9, ls=(0, (4, 2)))
    q.legend(loc="upper right", handletextpad=0.1, borderpad=0, labelspacing=0.25, fontsize=7)
    found = better()
    for i, (name, (gain, count)) in enumerate(found.items()):
        s.barh(-i, gain, height=0.6, color=BLUE if "light" in name else MUTED, lw=0)
        s.text(8, -i, f"{count}", color="white", size=6.5, va="center")
    names = [n.replace(" at", "\nat").replace(" of", "\nof").replace(" with", "\nwith") for n in found]
    s.set_yticks([-i for i in range(len(names))], names, size=7)
    for beta in sorted({float(c["planted"]) for c in copies}):
        found = np.array([float(c["found"]) for c in copies if float(c["planted"]) == beta])
        r.plot(beta + np.linspace(-0.25, 0.25, found.size), found, "o", color=BLUE, mfc="white", ms=2.5, mew=0.7)
        r.errorbar(beta + 0.45, found.mean(), found.std(ddof=1), fmt="o", color=INK, ms=3, lw=1.0)
    r.plot((0, 8), (0, 8), color=MUTED, lw=0.7)
    p.set(xlim=(-0.8, 38), xlabel="density (10$^{12}$ cm$^{-3}$)", ylabel="collisional width (kHz)")
    q.set(xlim=(0, 250), xlabel="power (mW)", ylabel="Lorentzian width (kHz)", xticks=(25, 75, 125, 175, 225))
    r.set(xlim=(0, 8), ylim=(0, 8), xlabel="planted coefficient", ylabel="coefficient found")
    s.set(xlabel="$\\chi^2$ lower by")
    for ax, name in zip((p, q, s, r), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "data_2025.png")


def narrowest(rows, best):
    """The line farthest below the joint fit at 225 mW, in its own errors."""
    below = [
        (1e-3 * float(best["beta"]) * grown(int(r["temperature_C"])) + float(best["gas_MHz"]) - float(r["width_MHz"]))
        / float(r["error_MHz"])
        for r in rows
        if r["power_mW"] == "225"
    ]
    return max(below)


def expected():
    """Width in MHz that the theory gives for collisions at 130 °C. It does not depend on the power."""
    return 1e-3 * self_broadening(130.0)["value"] * grown(130)


def main():
    rows, joint, copies = read("widths"), {r["case"]: r for r in read("joint")}, read("copies")
    draw(rows, joint, copies, self_broadening(130.0))
    means, found = power_series(rows), better()
    noisy = found["laser noise of each line"][0]
    best, other = joint["complete model, 225 mW"], joint["complete model, all powers"]
    calm = joint["weak drive, all powers"]
    row = {r["changes"]: r for r in read("explanations") if r["light"] == "1.0"}
    focus, detector = row["focus"], row["detector"]
    drift = [100 * abs(float(row["laser noise of each line"][f"height {c} 25 mW"]) - 1) for c in COLOR]
    size = min((r for r in read("explanations") if r["waist"]), key=lambda r: float(r["chi2"]))
    inside = [abs(float(c["found"]) - float(c["planted"])) < float(c["error"]) for c in copies]
    of = lambda row, name="beta", digits=1: (  # noqa: E731
        f"{float(row[name]):.{digits}f} ± "
        f"{float(row[f'{name}_error' if name == 'beta' else 'gas_error_MHz']):.{digits}f}".replace("-", "−")
    )
    write_numbers(
        HERE,
        {
            "waist": f"{43 * float(size['waist']):.1f} ± {43 * float(size['waist_error']):.1f} µm",
            "less light, better by": f"{found['less light'][0]:.0f}",
            "laser noise of each line, better by": f"{noisy:.0f}",
            "less light, free laser noise": f"{found['the same with less light'][0] - noisy:.0f}",
            "most light": f"{100 * most_light():.0f}%",
            "detector, better by": f"{found['detector'][0]:.0f}",
            "detector, growth": f"{-100 * float(detector['loss']):.0f}%",
            "beta, detector": of(joint["free detector, all powers"]),
            "narrowest line": f"{narrowest(rows, best):.1f}",
            "signal at 75 mW": f"{100 * np.median([float(focus[f'height {c} 75 mW']) for c in COLOR]):.0f}%",
            "drift of the heights": f"{min(drift):.0f} to {max(drift):.0f}%",
            "beta": of(best),
            "beta, all powers": of(other),
            "beta, weak drive": of(calm),
            "width at no density": f"{of(best, 'gas_MHz', 2)} MHz",
            "chi2": f"{float(best['chi2']) / float(best['dof']):.3f}",
            "width at 75 mW": f"{means[75][0]:.2f} ± {means[75][1]:.2f} MHz",
            "width at 225 mW": f"{means[225][0]:.2f} ± {means[225][1]:.2f} MHz",
            "copies": f"{len(copies)}",
            "copies, inside": f"{100 * np.mean(inside):.0f}%",
        },
    )


if __name__ == "__main__":
    modes = {"beam": calculate_beam, "fit": calculate, "copies": calculate_copies}
    next((run for name, run in modes.items() if name in sys.argv), main)()
