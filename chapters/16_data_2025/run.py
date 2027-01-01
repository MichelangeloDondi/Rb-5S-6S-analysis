"""Chapter 16. Analysis of the spectra of 2025 with the complete model.

python run.py beam      results/beam.csv, change of the line by the clipping at the aperture, a quarter of an hour
python run.py optics    results/optics.csv, the same for a misaligned retroreflected beam, ten minutes
python run.py fit       results/widths.csv, explanations.csv and joint.csv from the raw traces, three minutes
python run.py joint     results/joint.csv alone, the joint fits of all sweeps, from the raw traces, half a minute
python run.py copies    results/copies.csv, the same analysis of simulated copies of the data, five minutes
python run.py effects   results/effects.csv, the coefficient without one effect, from the raw traces, five minutes
python run.py sizes     results/sizes.csv, free scale factors of saturation and radiation trapping, from the raw traces,
                        two minutes
python run.py coefficient   results/coefficient.csv, the coefficient for fixed scale factors, from the raw traces, two
                        minutes
python run.py beams     results/beams.csv, fits with other beams than the assumed ones, from the raw traces, five
                        minutes
python run.py           images/data_2025.png, images/sizes.png, images/effects.png and the numbers of the page
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline, RectBivariateSpline

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.beam import ClippedBeam  # noqa: E402
from rb5s6s.beams import Clipped  # noqa: E402
from rb5s6s.collisions import self_broadening  # noqa: E402
from rb5s6s.constants import COLLECTION_HALF_LENGTH, PEAKS, WAVELENGTH  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.experiment import back_to_same, component, speed  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import Line, Setting, curves, evaluate  # noqa: E402
from rb5s6s.noise import around_line, signal_level  # noqa: E402
from rb5s6s.paths import path_line  # noqa: E402
from rb5s6s.reference import WIDTHS  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import at, jitter, nodes, refine, slope  # noqa: E402
from rb5s6s.style import BLUE, COLOR, INK, MARKER, MUTED, ORANGE, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402
from rb5s6s.wander import add_wander  # noqa: E402
from rb5s6s.window import slices  # noqa: E402

WINDOW = 18.0  # MHz on each side of the line
SIGMA2 = 0.37**2  # MHz^2, slow laser noise
RATE = 0.0075  # relative change of the rate from sweep to sweep (chapter 8)
TOP = 4.4  # V, height of the strongest line, at which the loss of the detector is given
NAMES = {"4192": "$^{85}$Rb F = 3", "4154": "$^{85}$Rb F = 2", "4207": "$^{87}$Rb F = 2", "4121": "$^{87}$Rb F = 1"}


POWERS = (0.025, 0.075, 0.125, 0.175, 0.225)  # W


def places():
    """Distances from the focus in m, and weights, of the slices that the detector sees through the vapor at 130 °C."""
    rayleigh = np.pi * Setting().waist ** 2 / WAVELENGTH
    return [(z * rayleigh, w) for z, w in slices(COLLECTION_HALF_LENGTH, rayleigh, 130.0, 4)]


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
    options = {"n_x": 28, "n_r": 16, "reach": 2.6, "edge": 4.4}
    rows = []
    for power in POWERS:
        setting, change = Setting(power=power), np.zeros(half.size)
        line = lambda z, cut, s=setting: path_line(atom, Symmetric(s, z, cut), s.waist, speed(130.0), half, **options)
        for z, w in places():
            change += w * (0.5 * (line(z, True) + line(-z, True)) - line(z, False))  # the focus is not quite symmetric
        rows += [{"power_W": power, "detuning_MHz": f"{d:.5f}", "change": f"{c:.6e}"} for d, c in zip(half, change)]
        print(power, flush=True)
    write_rows(HERE / "results" / "beam.csv", rows)


class Optics(NamedTuple):
    """Quantities that were not measured in 2025. The radius of the beam before the bore is zero for the one that gives
    43 µm."""

    before_mm: float = 0.0
    lens_mm: float = 0.0  # displacement of the lens behind the cell along the beam
    apart_waists: float = 0.0  # distance between the two beams


BEFORE = (0.0, 1.2, 1.5, 1.75, 3.0)
LENS = [Optics(lens_mm=moved) for moved in (3.0, 6.0, 9.0, 12.0, 15.0)]
APART = [Optics(apart_waists=apart) for apart in (0.3, 0.6, 0.9, 1.2)]
OTHER = [o._replace(before_mm=before) for before in BEFORE[1:] for o in (Optics(), *LENS[:3], *APART[1:])]
#: Small input beams, whose focus is wider, with the retroreflected beam up to 77 µm away
SMALL = [Optics(before, apart_waists=apart) for before in (0.8, 0.9, 1.0) for apart in (0.0, 0.9, 1.2, 1.5, 1.8)]


@lru_cache(None)
def beam_before(radius_mm):
    return ClippedBeam(1e-3 * radius_mm) if radius_mm else ClippedBeam.with_waist(Setting().waist)


class Returning:
    """Coupling of a clipped beam and a misaligned retroreflected beam, without a light shift.

    The lens behind the cell and the mirror image the plane in front of the lens onto itself. With the lens out of place
    by d the returning field at z is therefore the forward one at 2 d - z. The place z is counted from the middle
    between the two foci.
    """

    def __init__(self, setting, z, optics=Optics()):
        beam, self.r = beam_before(optics.before_mm), np.linspace(0.0, 5e-4, 1500)
        self.there, self.back = (beam.field(self.r, 1e-3 * optics.lens_mm + v) for v in (z, -z))
        self.half = 0.5 * optics.apart_waists * setting.waist
        # the intensity over that of a Gaussian beam of 43 µm
        self.strength = setting.coupling * beam.peak_per_watt * 0.5 * np.pi * setting.waist**2

    def __call__(self, x, y):
        one = np.interp(np.hypot(x - self.half, y), self.r, self.there, right=0.0)
        two = np.interp(np.hypot(x + self.half, y), self.r, self.back, right=0.0)
        return 0.0 * x, self.strength * one * two

    def width(self):
        """Radius at which the coupling has fallen to exp(-2) of that in the middle."""
        size = np.abs(self(0.0 * self.r, self.r)[1])
        return float(self.r[np.argmax(size < np.exp(-2.0) * size[0])])


def line_with(arguments):
    """The line at one power and one place along the beam, for one set of optics."""
    power, optics, z = arguments
    setting, half = Setting(power=power), nodes(64)[nodes(64) > 0.0]
    atom, light = replace(component(85, 3), extra=WIDTHS["lorentz"]), Returning(setting, z, optics)
    options = {"n_x": 24, "n_r": 16, "reach": 2.6, "edge": 4.4, "workers": 1}
    if optics.apart_waists:  # not round, so paths in several directions
        options |= {"directions": 4, "n_r": 20}
    radius = light.width()
    return radius / setting.waist * path_line(atom, light, radius, speed(130.0), half, **options)


def calculate_optics(workers=5):
    """The line for other optics over that for a beam of 43 µm and equal beams, at 130 °C.

    The lines are summed over the detected length. Without a light shift they are symmetric.
    """
    every = (*LENS, *APART, *OTHER, *SMALL)
    jobs = [(power, optics, z) for power in POWERS for optics in (Optics(), *every) for z, _ in places()]
    with ProcessPoolExecutor(workers) as pool:
        lines = dict(zip(jobs, pool.map(line_with, jobs)))
    whole = lambda power, optics: sum(w * lines[power, optics, z] for z, w in places())  # noqa: E731
    half, rows = nodes(64)[nodes(64) > 0.0], []
    for power in POWERS:
        for optics in every:
            head, ratio = optics._asdict() | {"power_W": power}, whole(power, optics) / whole(power, Optics())
            rows += [head | {"detuning_MHz": f"{d:.5f}", "ratio": f"{c:.6f}"} for d, c in zip(half, ratio)]
    write_rows(HERE / "results" / "optics.csv", rows)


def optics_of(row):
    return Optics(*(float(row[name]) for name in Optics._fields))


@lru_cache(None)
def light_left(optics):
    """Coupling in the middle between the two foci and the two axes, over that of equal beams."""
    there, here = (abs(Returning(Setting(), 0.0, o)(0.0, 0.0)[1]) for o in (optics, Optics()))
    return float(there / here)


def of_equal_beams(optics):
    """The two quantities of a line of equal beams that has the light and the focus of these optics."""
    return {"gain": light_left(optics), "waist": beam_before(optics.before_mm).waist / Setting().waist}


@lru_cache(None)
def by_the_optics(optics, power_mW):
    """The line for these optics, over that of equal beams with the same light and the same focus."""
    rows = [r for r in read("optics") if optics_of(r) == optics and round(1e3 * float(r["power_W"])) == power_mW]
    half = np.array([float(r["ratio"]) for r in rows])
    line = Cut(Setting(power=1e-3 * power_mW, length=COLLECTION_HALF_LENGTH, soft=True))
    there, other = (
        line.curves(alpha=0.0, lorentz=WIDTHS["lorentz"], **more)["line"] for more in ({}, of_equal_beams(optics))
    )
    return refine(np.concatenate([half[::-1], half]) * at(there, nodes(64))) / other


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


class OtherOptics(Cut):
    """The same for other optics.

    A line of equal beams has the same light in the middle between the foci and the same focus. A factor close to one
    contains the other changes of the line.
    """

    def __init__(self, setting, optics):
        super().__init__(setting)
        self.optics = optics

    def curves(self, gain=1.0, waist=1.0, **quantities):
        equal = of_equal_beams(self.optics)
        found = dict(super().curves(gain=gain * equal["gain"], waist=waist * equal["waist"], **quantities))
        factor = by_the_optics(self.optics, round(1e3 * self.setting.power))
        for name in ("line", "lorentz", "waist"):
            found[name] = factor * found[name]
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
            keep = around_line(x, v, WINDOW)
            sweeps.append((x[keep] - x[keep].mean(), v[keep], noise[keep]))
        out[r.key] = r.block, r.axis_error, sweeps
    return out


def line_of(key, strong=True) -> Line:
    peak = PEAKS[key[0]]
    here = {"isotope": peak["isotope"], "F": peak["F"], "length": COLLECTION_HALF_LENGTH, "soft": True}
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


def widths_of(key, each=True) -> dict:
    """Width that follows the density, and a constant one for each power, or the same for all powers."""
    return {"beta": 1e-3 * grown(key[1]), f"gas {key[2]}" if each else "gas": 1.0}


def self_broadened(powers, each=False):
    """The widths of the conditions with these powers."""
    return lambda key: widths_of(key, each) if key[2] in powers else None


def at_fixed_power(kind):
    """The line `kind` for a focus of another size at the same power, so that the intensity falls with the area.

    `apart` is half of the squared distance between two Gaussian beams, in waists. The product of their fields is weaker
    by exp(-apart) and keeps its shape.
    """

    class FixedPower(kind):
        def curves(self, waist=1.0, apart=0.0, **quantities):
            gain = np.exp(-apart) * waist**-2
            found = dict(super().curves(waist=waist, gain=gain, **quantities))
            found["waist"] = found["waist"] - 2.0 * gain / waist * found["gain"]
            tilts = dict(found["tilts"])
            if tilts:  # only with the atoms of low axial velocity
                tilts["waist"] = tilts["waist"] - 2.0 * gain / waist * tilts["gain"]
            return found | {"tilts": tilts}

    return FixedPower


#: Quantities that may change with the power at 130 °C, as {name: (quantity of the line, first value)}
CHANGING = {"nothing": None, "width": ("lorentz", 0.2), "laser noise": ("sigma2", 0.14), "focus": ("waist", 1.0)}
#: Further cases: a laser noise for each line at each power, since each line has its own series, the same with one waist
#: for all powers, and a loss of the detector that all sweeps share
CHANGING["laser noise of each line"] = CHANGING["laser noise of each line, free waist"] = CHANGING["laser noise"]
CHANGING["detector"] = None
LIGHT = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0)  # intensity at the atoms over the calculated one


def explanation(arguments):
    """Joint fit of the lines at 130 °C with one free quantity for each power, at a given intensity at the atoms.

    A fourth argument stands for other optics.

    The last columns give the measured height over that of the model at 25 and 75 mW, relative to 225 mW. It should be
    one.
    """
    here, name, light, optics = (*arguments, Optics())[:4]
    conditions, start = [], {}
    for key, (_, _, sweeps) in here.items():
        depends, fixed = {"lorentz": {"width": 1.0}, "sigma2": {"noise": 1.0}}, {"alpha": 0.0, "gain": light}
        line = line_of(key) if optics == Optics() else OtherOptics(line_of(key).setting, optics)
        if CHANGING[name]:
            depends[CHANGING[name][0]] = {f"{key[2]} mW" + (f" {key[0]}" if "each line" in name else ""): 1.0}
        if name == "focus":  # the same power in another focus, so that the intensity follows from its size
            line, fixed = at_fixed_power(Cut)(line.setting), {"alpha": 0.0}
        if "waist" in name:
            depends["waist"] = {"waist": 1.0}
        if "detector" in name:
            depends["compression"] = {"loss": 1.0}
        value = CHANGING[name][1] if CHANGING[name] else 0.0
        first = {"width": 0.15, "noise": SIGMA2, "waist": 1.0, "loss": 0.0}
        start |= {n: first.get(n, value) for d in depends.values() for n in d}
        conditions.append(Condition(line, sweeps, depends, fixed, scatter=RATE, full_scale=TOP))
    positive = tuple(n for n in start if n == "noise" or ("laser" in name and "mW" in n))
    # chi squared jitters by 0.005 at the minimum for optics far from the real ones, and one decimal of it is written
    found = JointFit(conditions, start, positive=positive).run(iterations=120, keep=True, tolerance=0.02)
    sizes = iter(found.residuals)
    height = {key: np.mean([next(sizes)[3][0] for _ in v[2]]) for key, v in here.items()}
    row = {"changes": name, "light": light} | optics._asdict()
    row |= {"chi2": f"{found.chi2:.1f}", "dof": found.dof}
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
    jobs += [(here, name, 1.0, o) for name in ("nothing", each) for o in (*LENS, *APART)]
    jobs += [(here, f"{each}, free waist", 1.0, o) for o in (*LENS[:3], *APART)]
    jobs += [(here, each, 1.0, optics) for optics in OTHER]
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
    calculate_joint(data)


EVERY = (25, 75, 125, 175, 225)  # mW
#: The joint fits, as {name: (powers, strong excitation, free detector, a constant width for each power)}
JOINT = {
    "complete model, a width for each power": (EVERY, True, False, True),
    "complete model, one width": (EVERY, True, False, False),
    "complete model, 225 mW": ((225,), True, False, False),
    "weak drive, one width": (EVERY, False, False, False),
    "free detector, one width": (EVERY, True, True, False),
}


def joint_fit(arguments):
    """One row of joint.csv."""
    data, name = arguments
    powers, strong, detector, each = JOINT[name]
    found = fit(data, self_broadened(powers, each), strong, detector=detector)
    row = {"case": name, "beta": f"{found['beta']:.3f}", "beta_error": f"{found.error('beta'):.3f}"}
    for power in EVERY:
        here = f"gas {power}" if each else "gas" if power in powers else ""
        row |= {f"gas {power} mW": f"{found[here]:.4f}" if here else ""}
        row |= {f"error {power} mW": f"{found.error(here):.4f}" if here else ""}
    return row | {"chi2": f"{found.chi2:.1f}", "dof": found.dof}


def calculate_joint(data=None):
    """The joint fits of all sweeps, and the conditions of the sweeps."""
    data = data or measured()
    with ProcessPoolExecutor(5) as pool:
        write_rows(HERE / "results" / "joint.csv", list(pool.map(joint_fit, [(data, name) for name in JOINT])))
    rows = []
    for key, (block, error, sweeps) in data.items():
        heights = [np.quantile(signal_level(v), 0.999) for _, v, _ in sweeps]
        rows.append(
            {"component": key[0], "temperature_C": key[1], "power_mW": key[2], "block": f"{block[1]} {block[2]}"}
            | {"height_V": f"{np.mean(heights):.4f}", "axis_error": f"{error:.5f}", "sweeps": len(sweeps)}
            | {"step_MHz": f"{np.mean([x[1] - x[0] for x, _, _ in sweeps]):.5f}"}
        )
    write_rows(HERE / "results" / "conditions.csv", rows)


# --- which effects matter ---


class Weak(Cut):
    """The line without saturation and without the loss into the other level.

    The trapped radiation changes it as much as the complete line.
    """

    beam = Cut

    def curves(self, **quantities):
        found = dict(self.beam(self.setting.with_(strong=False)).curves(**quantities))
        still = {name: value for name, value in quantities.items() if name != "sigma2"}
        trapped, clear = (curves(s, **still)["line"] for s in (self.setting, self.setting.with_(trapped=False)))
        for name in ("line", "lorentz"):
            found[name] = found[name] * trapped / clear
        found["detuning"] = slope(found["line"])
        return found | {"sigma2": 0.5 * slope(found["detuning"])}


class Gaussian(Line):
    """The line of a beam that no aperture cuts."""


class Simple(Weak):
    """Weak light in a Gaussian beam."""

    beam = Line


def without_limit(kind):
    """The same line, for which the variance of the laser noise may be negative.

    This is no physical line. It shows the effect of the constraint at zero on the other parameters.
    """

    class Free(kind):
        def curves(self, sigma2=0.0, **quantities):
            found = dict(super().curves(sigma2=max(sigma2, 0.0), **quantities))
            if sigma2 < 0.0:
                found["line"] = found["line"] + sigma2 * found["sigma2"]
                found["detuning"] = slope(found["line"])
            return found

    return Free


#: Omitted effects, as (kind of line, changes of the setting, constants, quantity that is not fitted)
EFFECTS = {
    "nothing": (Cut, {}, {}, ""),
    "laser noise": (Cut, {}, {"sigma2": 0.0}, "sigma2"),
    "width at zero density": (Cut, {}, {}, "gas"),
    "trapped light": (Cut, {"trapped": False}, {}, ""),
    "light shift, sweeps up": (Cut, {}, {"alpha": 1.0}, ""),  # these two are added, since the fits leave it out
    "light shift, sweeps down": (Cut, {}, {"alpha": -1.0}, ""),
    "aperture": (Gaussian, {}, {}, ""),
    "saturation and loss": (Weak, {}, {}, ""),
    "loss into the other F": (Cut, {}, {"back": 1.0}, ""),
    "beam grows along z": (Cut, {"length": 0.0, "soft": False}, {}, ""),
    "slow atoms": (Cut, {"wave": False}, {}, ""),
    "soft ends": (Cut, {"soft": False}, {}, ""),
    "all from the aperture on": (Simple, {"wave": False, "soft": False, "length": 0.0}, {}, ""),
}


#: Quantities that cannot become negative in the fit
LIMITS = {"none": (), "noise": ("sigma2",), "noise and width": ("sigma2", "gas")}


def without_effect(arguments):
    """Self-broadening from all sweeps with a model that omits an effect."""
    data, name, limit = arguments
    kind, changes, constants, dropped = EFFECTS[name]
    conditions, start, priors = [], {}, {}
    for key, (block, error, sweeps) in data.items():
        setting = line_of(key).setting
        fixed = {"alpha": 0.0} | constants
        if "back" in fixed:  # every decay returns
            fixed["back"] = 1.0 - back_to_same(setting.isotope, setting.F)
        rate, laser = f"rate {block[1]} {block[2]}", f"sigma2 {key}"
        widths = {n: v for n, v in widths_of(key).items() if n == "beta" or dropped != "gas"}
        depends = {"lorentz": widths, "stretch": {rate: 1.0}} | (
            {} if dropped == "sigma2" else {"sigma2": {laser: 1.0}}
        )
        start |= dict.fromkeys(widths, 0.1) | {rate: 0.0} | ({} if dropped == "sigma2" else {laser: SIGMA2})
        priors[rate] = 0.0, error
        line = (without_limit(kind) if limit == "none" else kind)(setting.with_(**changes))
        conditions.append(Condition(line, sweeps, depends, fixed, scatter=RATE, full_scale=TOP))
    positive = tuple(n for n in start if n.split()[0] in LIMITS[limit])
    found = JointFit(conditions, start, priors, positive).run(iterations=200)
    row = {"left out": name, "limit": limit, "beta": f"{found['beta']:.4f}", "beta_error": f"{found.error('beta'):.4f}"}
    return row | {"chi2": f"{found.chi2:.2f}", "dof": found.dof}


def without_noise(beta=3.5, gas=0.03):
    """The sweeps as the complete model calculates them, without noise but with its size."""
    data = {}
    for r in read("conditions"):
        key = r["component"], int(r["temperature_C"]), int(r["power_mW"])
        height, line = float(r["height_V"]), line_of(key)
        found = line.curves(alpha=0.0, lorentz=1e-3 * grown(key[1]) * beta + gas, sigma2=SIGMA2)
        x = np.arange(-WINDOW, WINDOW, float(r["step_MHz"]))
        rows = evaluate(found, x, ["line", "detuning"])
        v = height / found["line"].max() * rows["line"]
        noise = Noise().sigma(v, height / found["line"].max() * rows["detuning"], height)
        data[key] = tuple(["", *r["block"].split()]), float(r["axis_error"]), [(x, v, noise)] * int(r["sweeps"])
    return data


def calculate_effects():
    """The coefficient without each effect, from the sweeps of 2025 and from simulated ones."""
    made, real = without_noise(), measured()
    jobs = [("2025", real, name, limit) for limit in LIMITS for name in EFFECTS]
    jobs += [("simulated", made, name, "noise") for name in EFFECTS]
    with ProcessPoolExecutor(4) as pool:
        found = list(pool.map(without_effect, [job[1:] for job in jobs]))
    write_rows(HERE / "results" / "effects.csv", [{"sweeps": job[0]} | row for job, row in zip(jobs, found)])


# --- scale factors of saturation and radiation trapping ---


class TwoSizes:
    """Line of 2025 with a scale factor for the saturation and one for the radiation trapping.

    With 1 an effect is as large as calculated, and with 0 it is absent. The saturation includes the optical pumping and
    the atoms of low axial velocity. The trapped radiation is taken at the calculated saturation.
    """

    def __init__(self, key):
        self.setting = line_of(key).setting
        self.power = self.setting.power
        weak = self.setting.with_(strong=False, wave=False, trapped=False)
        self.lines = [Cut(s) for s in (weak, self.setting.with_(trapped=False), self.setting)]

    def evaluate(self, nu, names, saturation=1.0, trapped=1.0, **quantities) -> dict:
        own = [n for n in dict.fromkeys(("line", *names)) if n not in ("saturation", "trapped")]
        weak, clear, full = (line.evaluate(nu, own, **quantities) for line in self.lines)
        out = {n: weak[n] + saturation * (clear[n] - weak[n]) + trapped * (full[n] - clear[n]) for n in own}
        return out | {"saturation": clear["line"] - weak["line"], "trapped": full["line"] - clear["line"]}


TWO = ("saturation", "trapped")
#: The fits with free sizes, as {name: (parameter of each size, own laser noise of each condition)}
FREE_SIZES = {
    "one common size": (dict.fromkeys(TWO, "size"), True),
    "one common size, one laser noise": (dict.fromkeys(TWO, "size"), False),
    "two sizes": ({name: name for name in TWO}, True),
}
#: The sizes that are held in the other fits, one curve of the figure for each name
HELD_SIZES = {"both": (1, 1), "saturation alone": (1, 0), "trapped light alone": (0, 1)}
STEPS = (-0.5, -0.25, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0)


def with_sizes(arguments):
    """Joint fit of all sweeps with one constant width, for free sizes or for held ones."""
    data, name, size = arguments
    free, own_laser = FREE_SIZES.get(name, ({}, True))
    held = {} if free else {n: size * share for n, share in zip(TWO, HELD_SIZES[name])}
    conditions, start, priors = [], {n: 0.5 for n in free.values()}, {}
    for key, (block, error, sweeps) in data.items():
        rate, laser = f"rate {block[1]} {block[2]}", "sigma2" + (f" {key}" if own_laser else "")
        widths = widths_of(key, each=False)
        depends = {"lorentz": widths, "stretch": {rate: 1.0}, "sigma2": {laser: 1.0}}
        depends |= {name: {parameter: 1.0} for name, parameter in free.items()}
        start |= dict.fromkeys(widths, 0.1) | {rate: 0.0, laser: SIGMA2}
        priors[rate] = 0.0, error
        fixed = {"alpha": 0.0} | held
        conditions.append(Condition(TwoSizes(key), sweeps, depends, fixed, scatter=RATE, full_scale=TOP))
    positive = tuple(n for n in start if n.startswith("sigma2"))
    found = JointFit(conditions, start, priors, positive).run(iterations=100)
    row = {"sizes": name, "held at": "" if free else size}
    for n in ("size", *TWO):
        there = n in found.names
        row |= {n: f"{found[n]:.4f}" if there else "", f"{n}_error": f"{found.error(n):.4f}" if there else ""}
    row |= {"beta": f"{found['beta']:.3f}", "beta_error": f"{found.error('beta'):.3f}"}
    for power in (25, 225):  # laser noise from the weighted mean variance of the four lines at 130 °C
        here = [f"sigma2 {k}" for k in data if k[1:] == (130, power)] if own_laser else ["sigma2"]
        weight = np.array([max(found.error(n), 1e-3) ** -2 for n in here])
        row |= {f"laser noise at {power} mW": f"{(weight @ [found[n] for n in here] / weight.sum()) ** 0.5:.3f}"}
    return row | {"chi2": f"{found.chi2:.1f}", "dof": found.dof}


def calculate_sizes():
    """Fits of all sweeps with free and with fixed scale factors of saturation and radiation trapping."""
    data = measured()
    jobs = [(data, name, None) for name in FREE_SIZES] + [(data, name, s) for name in HELD_SIZES for s in STEPS]
    with ProcessPoolExecutor(5) as pool:
        write_rows(HERE / "results" / "sizes.csv", list(pool.map(with_sizes, jobs)))


def joint_with(data, line, fixed, free=None, each=False, walk=False, tolerance=1e-3):
    """Joint fit of all sweeps with `line(key)` for every condition, which has its own laser noise.

    `fixed` holds quantities of the line, and `free` gives the first values of others that all sweeps share. With `each`
    every power has its own width at zero density. With `walk` the laser frequency may wander in every sweep.
    """
    conditions, start, priors, shared = [], dict(free or {}), {}, {name: {name: 1.0} for name in free or {}}
    for key, (block, error, sweeps) in data.items():
        rate, laser, widths = f"rate {block[1]} {block[2]}", f"sigma2 {key}", widths_of(key, each)
        depends = {"lorentz": widths, "stretch": {rate: 1.0}, "sigma2": {laser: 1.0}} | shared
        start |= dict.fromkeys(widths, 0.1) | {rate: 0.0, laser: SIGMA2}
        priors[rate] = 0.0, error
        here = {"alpha": 0.0} | fixed
        for some in [[s] for s in sweeps] if walk else [sweeps]:
            conditions.append(Condition(line(key), some, dict(depends), here, scatter=RATE, full_scale=TOP))
    if walk:
        sizes = add_wander(conditions, 1)
        start |= dict.fromkeys(sizes, 0.0)
        priors |= {name: (0.0, size) for name, size in sizes.items()}
    positive = tuple(n for n in start if n.startswith("sigma2"))
    return JointFit(conditions, start, priors, positive).run(iterations=300, tolerance=tolerance)


#: Scale factors of the saturation and of the radiation trapping that are held in the fits for one coefficient
HELD = (-0.5, 0.0, 0.5, 1.0, 1.5)
SCATTER = 2.0  # the four components scatter by twice their errors
OF_DENSITY = 0.13  # relative error of the vapor density


def at_sizes(arguments):
    """The coefficient for held scale factors of the saturation and of the radiation trapping."""
    data, saturation, trapped, each = arguments
    found = joint_with(data, TwoSizes, {"saturation": saturation, "trapped": trapped}, each=each)
    row = {"saturation": saturation, "trapped": trapped, "width at zero density": "each power" if each else "one"}
    return row | {
        "beta": f"{found['beta']:.3f}",
        "beta_error": f"{found.error('beta'):.3f}",
        "chi2": f"{found.chi2:.1f}",
    }


def calculate_coefficient():
    data = measured()
    jobs = [(data, s, t, each) for each in (False, True) for s in HELD for t in HELD]
    with ProcessPoolExecutor(5) as pool:
        write_rows(HERE / "results" / "coefficient.csv", list(pool.map(at_sizes, jobs)))


def one_coefficient(width="one"):
    """The coefficient if each of the two effects is between absent and as large as calculated, and its error.

    Every pair of scale factors in this range counts with the chi squared of its fit. The errors of the fits are doubled
    because of the scatter of the four components, and the error of the density is added.
    """
    rows = [r for r in read("coefficient") if r["width at zero density"] == width]
    size = np.linspace(0.0, 1.0, 101)
    chi2, beta, error = (
        RectBivariateSpline(HELD, HELD, np.array([float(r[name]) for r in rows]).reshape(len(HELD), -1))(size, size)
        for name in ("chi2", "beta", "beta_error")
    )
    weight = np.exp(-0.5 * (chi2 - chi2.min()) / SCATTER**2)
    weight /= weight.sum()
    middle = (weight * beta).sum()
    spread = (weight * ((beta - middle) ** 2 + (SCATTER * error) ** 2)).sum() ** 0.5
    return middle, float(np.hypot(spread, OF_DENSITY * middle))


# --- other beams than the assumed ones ---

#: The beams of the fits with the calculated effects, at the measured power, as (name, value). The value is the relative
#: coupling, the waist in µm, the optics, or half of the squared distance between two Gaussian beams in waists
BEAMS = [("none of the two effects", ""), *(("weaker coupling", g) for g in (1.0, 0.78, 0.61, 0.5, 0.37))]
BEAMS += [("wider focus", w) for w in (46, 48, 50, 55, 60)] + [("free focus", "")]
BEAMS += [("clipped beams", o) for o in (*APART[:3], *(o for o in OTHER if not o.lens_mm), *SMALL)]
BEAMS += [("Gaussian beams", u) for u in (0.0, 0.25, 0.5, 0.7, 1.0, 1.5, 2.5)]


def with_beams(arguments):
    """Joint fit with the calculated effects for other beams. The laser frequency may wander in every sweep."""
    data, name, value = arguments
    fixed, free, line = {}, {}, line_of
    if name == "none of the two effects":
        line = lambda key: line_of(key, strong=False)  # noqa: E731
    elif name == "weaker coupling":
        fixed = {"gain": value}
    elif name == "clipped beams":
        line = lambda key: OtherOptics(line_of(key).setting, value)  # noqa: E731
    else:
        kind = at_fixed_power(Line if name == "Gaussian beams" else Cut)
        line = lambda key: kind(line_of(key).setting)  # noqa: E731
        fixed = {"apart": value} if name == "Gaussian beams" else {}
        free = {"waist": 1.03}
        if name == "wider focus":
            fixed, free = {"waist": 1e-6 * value / Setting().waist}, {}
    found = joint_with(data, line, fixed, free, walk=True, tolerance=0.3)
    optics = value if name == "clipped beams" else Optics()
    waist = found["waist"] if free else fixed.get("waist", beam_before(optics.before_mm).waist / Setting().waist)
    coupling = {"weaker coupling": value, "clipped beams": light_left(optics)}.get(name, waist**-2.0)
    apart = optics.apart_waists
    if name == "Gaussian beams":
        coupling, apart = coupling * np.exp(-value), waist * (2.0 * value) ** 0.5
    row = {"beams": name, "input_mm": optics.before_mm or "", "waist_um": f"{43 * waist:.1f}"}
    row |= {"apart_um": f"{43 * apart:.0f}", "coupling": f"{coupling:.2f}"}
    row |= {"beta": f"{found['beta']:.2f}", "beta_error": f"{found.error('beta'):.2f}"}
    return row | {"width at zero density": f"{found['gas']:.3f}", "chi2": f"{found.chi2:.0f}", "dof": found.dof}


def calculate_beams():
    data = measured()
    with ProcessPoolExecutor(5) as pool:
        write_rows(HERE / "results" / "beams.csv", list(pool.map(with_beams, [(data, *beam) for beam in BEAMS])))


def copy_of_the_data(arguments):
    """Joint fit of all sweeps, simulated with a known self-broadening."""
    seed, beta, gas = arguments
    rng, data, rates = np.random.default_rng(seed), {}, {}
    for r in read("conditions"):
        key = r["component"], int(r["temperature_C"]), int(r["power_mW"])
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
    result = fit(data, widths_of)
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


def chi2_of(changes, light=None, optics=lambda o: o == Optics()):
    """The least chi squared of the fits with these changes, for one intensity or for any, and for some optics."""
    rows = [r for r in read("explanations") if r["changes"] == changes and optics(optics_of(r))]
    return min(float(r["chi2"]) for r in rows if light in (None, float(r["light"])))


def better():
    """How much each explanation lowers chi squared against one width for all powers, and how many numbers it adds."""
    least, each = chi2_of("nothing", 1.0), "laser noise of each line"
    return {
        "less light": (least - chi2_of("nothing"), 1),
        "returning beam out of place": (least - chi2_of("nothing", 1.0, lambda o: o != Optics()), 1),
        "detector": (least - chi2_of("detector"), 1),
        "width at each power": (least - chi2_of("width"), 4),
        "laser noise at each power": (least - chi2_of("laser noise"), 4),
        "focus at each power": (least - chi2_of("focus"), 5),
        "laser noise of each line": (least - chi2_of(each, 1.0), 19),
        "the same with less light": (least - chi2_of(each), 20),
    }


def farthest(missed, above=4.0):
    """Largest misalignment of the retroreflected beam, for `missed` as lens or distance in ascending order.

    There chi squared is `above` its minimum, with free laser noise and the calculated waist. The line changes with the
    square u of the displacement, so chi squared is a parabola in u for small ones.
    """
    here = "laser noise of each line"
    u = np.array([0.0, *(max(optics) for optics in missed[:2])]) ** 2
    chi2 = [chi2_of(here, 1.0), *(chi2_of(here, 1.0, lambda o, this=this: o == this) for this in missed[:2])]
    c, b, start = np.polyfit(u, chi2, 2)
    least = start - max(-b, 0.0) ** 2 / (4.0 * c)
    found = float(np.sqrt((-b + np.sqrt(b**2 + 4.0 * c * (least + above - start))) / (2.0 * c)))
    return Optics(*(found * (value > 0.0) for value in missed[0]))


def most_light(above=4.0):
    """Intensity over the calculated one at which chi squared is `above` its minimum.

    The laser noise is free for every line at every power, since the four lines were recorded one after the other.
    """
    chi2 = np.array([chi2_of("laser noise of each line", light) for light in LIGHT])
    return float(np.interp(chi2.min() + above, chi2, LIGHT))


def draw(rows, joint, copies, theory):
    fig, (p, q, s, r) = plt.subplots(1, 4, figsize=(WIDTH, 2.6), width_ratios=(1, 1, 0.8, 0.85), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    best = joint["complete model, a width for each power"]
    x = np.linspace(0, 38, 50)
    p.plot(x, 1e3 * float(best["gas 225 mW"]) + float(best["beta"]) * x, color=INK, lw=1.0)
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
        s.barh(-i, gain, height=0.6, color=BLUE if "light" in name or "beam" in name else MUTED, lw=0)
        s.text(8, -i, f"{count}", color="white", size=6.5, va="center")
    names = [
        {
            "less light": "lower intensity",
            "returning beam out of place": "misaligned\nretroreflection",
            "laser noise of each line": "laser noise in\neach condition",
            "the same with less light": "the same with\nlower intensity",
        }.get(n, n.replace(" at", "\nat").replace(" of", "\nof"))
        for n in found
    ]
    s.set_yticks([-i for i in range(len(names))], names, size=7)
    for beta in sorted({float(c["planted"]) for c in copies}):
        found = np.array([float(c["found"]) for c in copies if float(c["planted"]) == beta])
        r.plot(beta + np.linspace(-0.25, 0.25, found.size), found, "o", color=BLUE, mfc="white", ms=2.5, mew=0.7)
        r.errorbar(beta + 0.45, found.mean(), found.std(ddof=1), fmt="o", color=INK, ms=3, lw=1.0)
    r.plot((0, 8), (0, 8), color=MUTED, lw=0.7)
    beyond, unit = "width beyond the natural width (kHz)", "\n(kHz per 10$^{12}$ cm$^{-3}$)"
    p.set(xlim=(-0.8, 38), xlabel="density (10$^{12}$ cm$^{-3}$)", ylabel=beyond)
    q.set(xlim=(0, 250), xlabel="power (mW)", ylabel=beyond, xticks=(25, 75, 125, 175, 225))
    r.set(xlim=(0, 8), ylim=(0, 8), xticks=(0, 2, 4, 6, 8), xlabel="simulated coefficient" + unit)
    r.set_ylabel("fitted coefficient" + unit)
    s.set(xlabel="decrease of $\\chi^2$")
    for ax, name in zip((p, q, s, r), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "data_2025.png")


SMALL, LEAST = 1 / 3, 0.004  # changes over the uncertainty: negligible, and the smallest one in the figure
VAPOR = 0.13  # relative error of the vapor density
LABELS = {
    "laser noise": "laser noise",
    "width at zero density": "width at zero density",
    "trapped light": "radiation trapping",
    "light shift": "light shift",
    "aperture": "aperture",
    "saturation and loss": "saturation and pumping",
    "loss into the other F": "optical pumping alone",
    "slow atoms": "low axial velocity",
    "beam grows along z": "beam divergence",
    "soft ends": "fluorescence scattering",
}


def of_effects(sweeps, limit):
    return {r["left out"]: r for r in read("effects") if (r["sweeps"], r["limit"]) == (sweeps, limit)}


def change_without(sweeps, limit):
    """Change of the coefficient without each effect, over its uncertainty with the error of the density."""
    rows = of_effects(sweeps, limit)
    beta, error = (float(rows["nothing"][name]) for name in ("beta", "beta_error"))
    total = np.hypot(error, VAPOR * beta)
    out = {name: abs(float(r["beta"]) - beta) / total for name, r in rows.items()}
    return out | {"light shift": max(out.pop("light shift, sweeps up"), out.pop("light shift, sweeps down"))}


def draw_effects(theory):
    fig, (p, q) = plt.subplots(1, 2, figsize=(WIDTH, 2.5), width_ratios=(1.5, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.05, wspace=0.06)
    p.axvspan(LEAST, SMALL, color=MUTED, alpha=0.18, lw=0)
    real, made = change_without("2025", "none"), change_without("simulated", "noise")
    names = sorted(LABELS, key=lambda name: -real[name])
    for i, name in enumerate(names):
        color = BLUE if real[name] > SMALL else MUTED
        p.plot((LEAST, max(real[name], LEAST)), (-i, -i), color=color, lw=1.0, alpha=0.5)
        for value, face in ((made[name], "white"), (real[name], color)):
            mark = {"marker": "o", "ms": 4.5} if value > LEAST else {"marker": "<", "ms": 4.0, "clip_on": False}
            p.plot(max(value, LEAST), -i, color=color, mfc=face, mew=0.9, ls="", **mark)
    p.set_yticks([-i for i in range(len(names))], [LABELS[name] for name in names])
    p.set(xscale="log", xlim=(LEAST, 6), ylim=(-9.6, 1.0), xlabel="change of the coefficient / its uncertainty")
    p.set_xticks((0.01, 0.1, 1), ("0.01", "0.1", "1"))
    p.text(0.036, 0.55, "negligible", color=MUTED, size=7, ha="center", va="center")
    q.axvspan(theory["value"] - theory["error"], theory["value"] + theory["error"], color=MUTED, alpha=0.25, lw=0)
    shown = {
        "nothing": "complete",
        "trapped light": "without\nradiation trapping",
        "all from the aperture on": "simplified model",
    }
    marks = {"none": (0.22, "o", "white"), "noise": (0.0, "o", BLUE), "noise and width": (-0.22, "s", BLUE)}
    for i, name in enumerate(shown):
        for limit, (up, mark, face) in marks.items():
            r = of_effects("2025", limit)[name]
            value = float(r["beta"]), up - i
            q.errorbar(*value, xerr=float(r["beta_error"]), fmt=mark, color=BLUE, mfc=face, ms=4.2, lw=1.0, mew=0.9)
    q.text(theory["value"], 0.62, "theory", color=MUTED, size=7, ha="center", va="center")
    q.set_yticks([-i for i in range(len(shown))], list(shown.values()))
    q.set(xlim=(0, 7), ylim=(-2.5, 0.8), xlabel="coefficient (kHz per 10$^{12}$ cm$^{-3}$)")
    letter(p, "a")
    letter(q, "b")
    save(fig, HERE / "images" / "effects.png")


def draw_models(theory):
    """The coefficient of the joint fit for different models, and the width at zero density of the complete one."""
    joint = {r["case"]: r for r in read("joint")}
    fig, (p, q) = plt.subplots(1, 2, figsize=(0.95 * WIDTH, 2.8), width_ratios=(1.7, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.05, wspace=0.05)
    p.axvspan(theory["value"] - theory["error"], theory["value"] + theory["error"], color=MUTED, alpha=0.25, lw=0)
    p.text(theory["value"], 1.72, "theory", color=MUTED, size=7, ha="center", va="center")
    value, error = one_coefficient()
    p.errorbar(value, 1.0, xerr=error, fmt="D", color=INK, ms=4.0, lw=1.0, mew=0)
    fitted = {
        "complete": {k: of_effects("2025", k)["nothing"] for k in LIMITS},
        "without\nradiation trapping": {k: of_effects("2025", k)["trapped light"] for k in LIMITS},
        "simplified": {k: of_effects("2025", k)["all from the aperture on"] for k in LIMITS},
        "without saturation and\nradiation trapping": {"noise": joint["weak drive, one width"]},
        "complete, one width\nfor all powers": {"noise": joint["complete model, one width"]},
        "nonlinear detector": {"noise": joint["free detector, one width"]},
    }
    marks = {"none": (0.24, "o", "white"), "noise": (0.0, "o", BLUE), "noise and width": (-0.24, "s", BLUE)}
    for i, found in enumerate(fitted.values()):
        for limit, r in found.items():
            up, mark, face = marks[limit]
            value = float(r["beta"]), up - i
            p.errorbar(*value, xerr=float(r["beta_error"]), fmt=mark, color=BLUE, mfc=face, ms=4.0, lw=1.0, mew=0.9)
    names = ["both effects from zero\nto the calculated magnitude", *fitted]
    p.set_yticks([1 - i for i in range(len(names))], names)
    p.set(xlim=(0, 9.5), ylim=(-5.5, 2.0), xlabel="coefficient (kHz per 10$^{12}$ cm$^{-3}$)")
    best, powers = joint["complete model, a width for each power"], (25, 75, 125, 175, 225)
    width, error = ([1e3 * float(best[f"{name} {power} mW"]) for power in powers] for name in ("gas", "error"))
    q.axhline(0, color=MUTED, lw=0.6)
    q.errorbar(powers, width, error, fmt="o", color=BLUE, ms=4.0, lw=1.0)
    q.set(xlim=(0, 250), ylim=(-130, 330), xticks=powers, xlabel="power (mW)", ylabel="width at zero density (kHz)")
    letter(p, "a")
    letter(q, "b")
    save(fig, HERE / "images" / "models.png")


def draw_sizes():
    """Square root of the increase of chi squared against the scale factor of the two effects."""
    rows = read("sizes")
    least = min(float(r["chi2"]) for r in rows if "one laser noise" not in r["sizes"])
    fig, ax = plt.subplots(figsize=(0.55 * WIDTH, 2.3), layout="constrained")
    ax.axvspan(-0.55, 0.0, color=MUTED, alpha=0.15, lw=0)
    ax.axhline(2.0, color=MUTED, lw=0.8, ls=(0, (4, 2)))
    colors = {"both": INK, "saturation alone": BLUE, "trapped light alone": ORANGE}
    places = {"both": (0.62, 9.6), "saturation alone": (1.02, 4.0), "trapped light alone": (1.02, 7.8)}
    shown = {"both": "both", "saturation alone": "saturation\nalone", "trapped light alone": "trapping\nalone"}
    for name, color in colors.items():
        size, chi2 = np.array([(float(r["held at"]), float(r["chi2"])) for r in rows if r["sizes"] == name]).T
        fine = np.linspace(size.min(), size.max(), 200)
        ax.plot(fine, np.sqrt(np.maximum(CubicSpline(size, chi2)(fine) - least, 0.0)), color=color)
        ax.text(*places[name], shown[name], color=color, size=7.5, va="center")
    ax.text(1.02, 2.25, "95%", color=MUTED, size=7.5)
    ax.set(xlim=(-0.55, 1.4), ylim=(0, 13), xticks=(-0.5, 0, 0.5, 1))
    ax.set(xlabel="scale factor", ylabel="$\\sqrt{\\Delta\\chi^2}$")
    save(fig, HERE / "images" / "sizes.png")


def narrowest(rows, best):
    """Largest deviation of a line at 225 mW below the joint fit, in units of its uncertainty."""
    below = [
        (
            1e-3 * float(best["beta"]) * grown(int(r["temperature_C"]))
            + float(best["gas 225 mW"])
            - float(r["width_MHz"])
        )
        / float(r["error_MHz"])
        for r in rows
        if r["power_mW"] == "225"
    ]
    return max(below)


def expected():
    """Width in MHz that the theory gives for collisions at 130 °C. It does not depend on the power."""
    return 1e-3 * self_broadening(130.0)["value"] * grown(130)


def of_the_sizes():
    """Numbers of the page from the fits with free sizes."""
    rows = read("sizes")
    free = {r["sizes"]: r for r in rows if r["sizes"] in FREE_SIZES}
    held = {(r["sizes"], float(r["held at"])): r for r in rows if r["sizes"] in HELD_SIZES}
    common, same, two = (free[name] for name in ("one common size", "one common size, one laser noise", "two sizes"))
    value = lambda r, n, digits: (  # noqa: E731
        f"{float(r[n]):.{digits}f} ± {float(r[f'{n}_error']):.{digits}f}".replace("-0.0 ", "0.0 ").replace("-", "−")
    )
    rise = lambda r, start=common: f"{float(r['chi2']) - float(start['chi2']):.0f}"  # noqa: E731
    return {
        "size": value(common, "size", 2),
        "half the size, worse by": rise(held["both", 0.5]),
        "full size, worse by": rise(held["both", 1.0]),
        "size of the saturation": value(two, "saturation", 1),
        "size of the trapped light": value(two, "trapped", 1),
        "laser noise, 25 mW": f"{float(common['laser noise at 25 mW']):.2f} MHz",
        "laser noise, 225 mW": f"{float(common['laser noise at 225 mW']):.2f} MHz",
        "size, one laser noise": value(same, "size", 1),
        "one laser noise, worse by": rise(same),
    }


def of_the_beams():
    """Numbers of the page from the fits with other beams, as increases of chi squared."""
    rows = read("beams")
    least = next(float(r["chi2"]) for r in rows if r["beams"] == "none of the two effects")
    worse = lambda name, **where: min(  # noqa: E731
        float(r["chi2"]) - least for r in rows if r["beams"] == name and all(r[k] == v for k, v in where.items())
    )
    return {
        "focus of 60 µm, worse by": f"{worse('wider focus', waist_um='60.0'):.0f}",
        "clipped beams, worse by at least": f"{worse('clipped beams'):.0f}",
        "Gaussian beams 56 µm apart, worse by": f"{worse('Gaussian beams', apart_um='56'):.0f}",
        "half the coupling, worse by": f"{worse('weaker coupling', coupling='0.50'):.0f}",
    }


def main():
    rows, joint, copies = read("widths"), {r["case"]: r for r in read("joint")}, read("copies")
    draw(rows, joint, copies, self_broadening(130.0))
    draw_sizes()
    draw_models(self_broadening(130.0))
    draw_effects(self_broadening(130.0))
    without = {limit: of_effects("2025", limit) for limit in LIMITS}
    lower = float(without["noise"]["nothing"]["chi2"]) - float(without["none"]["nothing"]["chi2"])
    both = without["noise and width"]
    simpler = float(both["nothing"]["chi2"]) - float(both["all from the aperture on"]["chi2"])
    moved = lambda rows: f"{float(rows['trapped light']['beta']) - float(rows['nothing']['beta']):.1f}"  # noqa: E731
    means, found = power_series(rows), better()
    noisy = found["laser noise of each line"][0]
    lens, apart = farthest(LENS), farthest(APART)
    best, other = joint["complete model, a width for each power"], joint["complete model, one width"]
    calm = joint["weak drive, one width"]
    row = {r["changes"]: r for r in read("explanations") if r["light"] == "1.0" and optics_of(r) == Optics()}
    focus, detector = row["focus"], row["detector"]
    drift = [100 * abs(float(row["laser noise of each line"][f"height {c} 25 mW"]) - 1) for c in COLOR]
    size = min((r for r in read("explanations") if r["waist"]), key=lambda r: float(r["chi2"]))
    free = [r for r in read("explanations") if r["waist"] and optics_of(r) != Optics()]
    full = row["laser noise of each line, free waist"]  # at the calculated intensity
    missed = min(free, key=lambda r: float(r["chi2"]))
    inside = [abs(float(c["found"]) - float(c["planted"])) < float(c["error"]) for c in copies]
    of = lambda row, name="beta", digits=1: (  # noqa: E731
        f"{float(row[name]):.{digits}f} ± "
        f"{float(row['beta_error' if name == 'beta' else name.replace('gas', 'error')]):.{digits}f}".replace("-", "−")
    )
    write_numbers(
        HERE,
        {
            "narrowest line": f"{narrowest(rows, best):.1f}",
            "beta, no limit": of(without["none"]["nothing"]),
            "no limit, better by": f"{lower:.0f}",
            "beta, simple model": of(without["none"]["all from the aperture on"]),
            "beta, both limits": of(both["nothing"]),
            "beta, simple model, both limits": of(both["all from the aperture on"]),
            "simple model, better by": f"{simpler:.0f}",
            "trapped light, limit": moved(without["noise"]),
            "trapped light, no limit": moved(without["none"]),
            "trapped light, simulated": moved(of_effects("simulated", "noise")),
            "light shift": f"{change_without('2025', 'none')['light shift']:.1f}",
        },
        "APPENDIX.md",
    )
    write_numbers(
        HERE,
        {
            "beta, both limits": of(both["nothing"]),
            "one coefficient": "{:.0f} ± {:.0f}".format(*one_coefficient()),
            "one coefficient, two digits": "{:.1f} ± {:.1f}".format(*one_coefficient()),
            "one coefficient, each width": "{:.1f} ± {:.1f}".format(*one_coefficient("each power")),
            "waist": f"{43 * float(size['waist']):.1f} ± {43 * float(size['waist_error']):.1f} µm",
            "waist, calculated light": f"{43 * float(full['waist']):.1f} ± {43 * float(full['waist_error']):.1f} µm",
            "less light, better by": f"{found['less light'][0]:.0f}",
            "laser noise of each line, better by": f"{noisy:.0f}",
            "less light, free laser noise": f"{found['the same with less light'][0] - noisy:.0f}",
            "most light": f"{100 * most_light():.0f}%",
            "returning beam, better by": f"{chi2_of('laser noise of each line', 1.0) - float(missed['chi2']):.0f}",
            "returning beam, waist": f"{43 * float(missed['waist']):.0f} µm",
            "lens, at most": f"{lens.lens_mm:.1f} mm",
            "beams apart, at most": f"{43 * apart.apart_waists:.0f} µm",
            "light left, at least": f"{100 * min(light_left(lens), light_left(apart)):.0f}%",
            "detector, better by": f"{found['detector'][0]:.0f}",
            "detector, growth": f"{-100 * float(detector['loss']):.0f}%",
            "beta, detector": of(joint["free detector, one width"]),
            "signal at 75 mW": f"{100 * np.median([float(focus[f'height {c} 75 mW']) for c in COLOR]):.0f}%",
            "drift of the heights": f"{min(drift):.0f} to {max(drift):.0f}%",
            "beta": of(best),
            "beta, one width": of(other),
            "beta, 225 mW": of(joint["complete model, 225 mW"]),
            "each power, better by": f"{float(other['chi2']) - float(best['chi2']):.0f}",
            "weak drive, better by": f"{float(best['chi2']) - float(calm['chi2']):.0f}",
            "beta, weak drive": of(calm),
            "width at no density": f"{of(best, 'gas 225 mW', 2)} MHz",
            "width at no density, 75 mW": f"{of(best, 'gas 75 mW', 2)} MHz",
            "chi2": f"{float(best['chi2']) / float(best['dof']):.3f}",
            "width at 75 mW": f"{means[75][0]:.2f} ± {means[75][1]:.2f} MHz",
            "width at 225 mW": f"{means[225][0]:.2f} ± {means[225][1]:.2f} MHz",
            "copies": f"{len(copies)}",
            "copies, inside": f"{100 * np.mean(inside):.0f}%",
        }
        | of_the_sizes()
        | of_the_beams(),
    )


if __name__ == "__main__":
    modes = {"beam": calculate_beam, "optics": calculate_optics, "fit": calculate, "joint": calculate_joint}
    modes |= {"effects": calculate_effects, "copies": calculate_copies, "sizes": calculate_sizes}
    modes |= {"coefficient": calculate_coefficient, "beams": calculate_beams}
    next((run for name, run in modes.items() if name in sys.argv), main)()
