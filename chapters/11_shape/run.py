"""Chapter 11. Generalized moments of the line shape.

python run.py families    results/families.csv and results/combinations.csv, with the package twinfit, five minutes
python run.py few         results/few_numbers.csv, elsewhere.csv, sign.csv and costs.csv, three minutes
python run.py             images/shape.png, the figures of the appendix and the numbers of the page
"""

import csv
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.design import QUANTITIES, Run, errors  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import COMPLETE, Line, Setting, curves  # noqa: E402
from rb5s6s.moments import FOUR, Moment, read as read_moments  # noqa: E402
from rb5s6s.reference import (  # noqa: E402
    COUNT,
    LENGTH,
    POWERS,
    SAMPLES,
    STABILITY,
    START,
    STEP,
    X,
    series,
    volts,
    widths,
)
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402
from rb5s6s.style import BLUE, FAINT, GREEN, INK, LIGHT, MUTED, ORANGE, VIOLET, WIDTH, letter, save, technical  # noqa: E402
from rb5s6s.sweeps import Noise, sweeps  # noqa: E402
from rb5s6s.three_ways import information_of_moments, slopes_of_moments  # noqa: E402
from rb5s6s.wander import add_wander, drawn  # noqa: E402

#: Short names of the families of twinfit, in the order of the figure
OF_TWINFIT = {
    "every sample: the fit": "every sample",
    "windows along the value: bands between levels of the height, each side": "windows of the signal",
    "windows along the abscissa: pairs of intervals, the two sides added and subtracted": "windows of the frequency",
    "Hermite functions about the centre: orders 3 to 8": "Hermite functions",
    "moments: cosines and sines": "cosine and sine",
    "the square of the value: power kernels 0 to 8": "moments of the square",
    "the abscissa against the value: the crossings of nine levels, each side": "crossings of nine levels",
    "the logarithm of the value: power kernels 0 to 8": "moments of the logarithm",
    "moments of the running integral: powers 0 to 8": "moments of the integral",
    "moments: powers 0 to 8": "moments of order 0 to 8",
    "moments of the derivative: powers 0 to 8": "moments of the derivative",
    "moments: exponential and Gaussian kernels": "exponential moments",
    "ratios of moments of the distance: orders 0.5 to 4 over order 0": "ratios of moments",
    "moments: fractional powers of the distance": "fractional orders",
}


class Changed(Line):
    """Line with one perturbation: sweep curvature, sweep ripple, or stronger radiation trapping. `wave` adds the atoms
    of low axial velocity."""

    def __init__(self, power, bend=0.0, ripple=0.0, trapped=0.0, wave=True):
        super().__init__(COMPLETE.with_(power=power, wave=wave))
        self.bend, self.ripple, self.trapped = bend, ripple, trapped

    def evaluate(self, nu, names, **quantities):
        moved = self.bend * (nu / X[-1]) ** 2 + self.ripple * np.sin(2 * np.pi * nu / 9.0 + 0.7)
        return super().evaluate(nu + moved, names, trapped=self.trapped, **quantities)


#: Instrumental perturbations with the magnitudes of chapter 8 and of the list of all terms
SMALL = {
    "detector loses 0.3%": {"loss": 0.003},
    "sweep bends by 20 kHz": {"bend": 0.02},
    "sweep ripples by 1 kHz": {"ripple": 0.001},
    "trapped light off by 20%": {"trapped": 0.2},
}
MISSING = {"slow atoms": {"wave": True}}  # a term that the model of the fit omits
HERE_ = widths(COMPLETE.temperature)  # collisional width and laser noise of the simulated experiment


def problem(setting, faults):
    """The five powers as a problem of twinfit with the model `setting`, and the change of every sweep by each
    perturbation."""
    from twinfit.problem import Problem, Record

    lines, here = {p: Line(setting.with_(power=p)) for p in POWERS}, widths(setting.temperature)
    top = {p: line.curves(**here)["line"].max() for p, line in lines.items()}

    def model(x, shared, own, design):
        alpha, lorentz, sigma2 = shared
        height, center, offset, slope = own
        line = lines[design["power"]].evaluate(
            x - center, ["line"], alpha=alpha, lorentz=lorentz, sigma2=max(sigma2, 0.0)
        )
        return height * line["line"] / top[design["power"]] + offset + slope * x

    records = [Record(*s.sweeps[0], {"power": s.power}, f"{1e3 * s.power:.0f} mW") for s in series(setting, setting)]
    start = lambda r: [r.y.max(), 0.0, 0.0, 0.0]  # noqa: E731
    own = ("height", "center", "offset", "slope")
    found = Problem(
        records, model, ("alpha", "lorentz", "sigma2"), own, [1.0, *here.values()], start, lambda s, o, d: o[1]
    )
    changes = {}
    for name, fault in faults.items():
        loss = fault.get("loss", 0.0)
        kind = {k: v for k, v in fault.items() if k != "loss"}
        with_fault = series(lambda power, kind=kind: Changed(power, **kind), setting, loss=loss)
        changes[name] = [s.sweeps[0][1] - r.y for s, r in zip(with_fault, records)]
    return found, changes


def calculate():
    from twinfit import families
    from twinfit.fit import fit
    from twinfit.linear import Linear

    plain, added = problem(COMPLETE.with_(wave=False), MISSING)
    missing = families.table(Linear(plain, fit(plain)), added, centre="center")
    problem_, changes = problem(COMPLETE, SMALL)
    lin = Linear(problem_, fit(problem_))
    found = families.table(lin, changes, centre="center")
    rows = []
    for name, short in OF_TWINFIT.items():
        r = found[name]
        spread = r["standard_deviation_over_the_fit"]
        row = {"family": short, "numbers_per_line": r["statistics"] // len(POWERS)}
        row["error_over_fit"] = f"{spread[0]:.4g}" if spread else ""
        for fault, v in (r["terms"] | missing[name]["terms"]).items():
            bias = v["bias_in_standard_deviations_of_the_fit"]
            row[f"{fault}, bias"] = f"{bias[0]:.4g}" if bias else ""
            row[f"{fault}, seen"] = f"{v['chance_that_the_reading_reports_it']:.3g}"
        rows.append(row)
    write_rows(HERE / "results" / "families.csv", rows)
    use = [n for n in OF_TWINFIT if found[n]["is_an_estimator"]]
    rows = []
    for faults in ([], *([f] for f in SMALL), list(SMALL)):
        best = families.free_of(lin, use, {f: changes[f] for f in faults}, centre="center")
        error = best["standard_deviation_over_the_fit"]
        name = "all four" if len(faults) == 4 else "".join(faults) or "nothing"
        rows.append({"free_of": name, "error_over_fit": f"{error:.4g}"})
    write_rows(HERE / "results" / "combinations.csv", rows)


# --- how few numbers are enough ---

WINDOWS = (3.0, 5.0, 8.0, 12.0)  # MHz
KINDS = {
    "whole orders": [("even", p) for p in (2, 4, 6, 8)] + [("odd", p) for p in (3, 5, 7)],
    "real orders": [("even", p) for p in (-1.5, -1, -0.5, 0.5, 1, 1.5, 2, 3, 4, 6)]
    + [("odd", p) for p in (-1.5, -0.5, 0, 0.5, 1.5, 2, 2.5, 3, 4, 6)],
    "exponentials, logarithm": [("decay", p) for p in (0.5, 1, 2, 4)] + [("log", 0), ("odd", 0)],
    "cosines and sines": [(k, p) for k in ("cos", "sin") for p in (0.05, 0.1, 0.15, 0.2, 0.3)],
}
SHARED = ("alpha", "gain", "waist", "length", "lorentz", "sigma2")  # and the frequency without light


class Few:
    """The five lines of the reference experiment, read with their center and a few moments, at first order.

    All shared quantities are free. Only the detected length is known beforehand, to 10%.
    """

    def __init__(self, moments):
        self.moments, self.data, n = moments, [], len(SHARED) + 1
        self.all, laser = np.zeros((n, n)), STABILITY / COUNT**0.5
        for s in series(COMPLETE, COMPLETE, x=np.arange(X[0], -X[0], 1 / SAMPLES)):
            x, v, sigma = s.sweeps[0]
            sigma = sigma * (SAMPLES * STEP) ** 0.5  # these samples are not taken together
            rows = s.line.evaluate(x, ["line", "detuning", *SHARED], **HERE_)
            scale = v.max() / rows["line"].max()
            slopes = np.array([scale * rows[name] for name in SHARED])
            found = read_moments(x, v, moments)
            covariance, by = found.covariance(sigma), np.zeros((n, 1 + len(moments)))
            covariance[0, 0] += laser**2
            by[:-1], by[-1, 0] = slopes @ found.response.T, 1.0
            self.data.append((by, covariance))
            own = np.array([scale * rows["detuning"], v, np.ones_like(x), x]) / sigma
            every = np.vstack([slopes, -scale * rows["detuning"]]) / sigma
            matrix = own @ own.T
            matrix[0, 0] += laser**-2
            self.all += every @ every.T - (every @ own.T) @ np.linalg.solve(matrix, own @ every.T)

    def errors(self, matrix):
        """Errors of polarizability and intensity from the information of the sweeps."""
        matrix = matrix.copy()
        matrix[3, 3] += LENGTH**-2
        size = np.sqrt(np.maximum(np.diag(matrix), 1e-30))
        scaled = matrix / np.outer(size, size)
        if np.linalg.cond(scaled) > 1e13:
            return np.inf, np.inf
        return tuple(np.sqrt(np.diag(np.linalg.inv(scaled)))[:2] / size[:2])

    def of(self, members):
        """The same from the center and the moments with these numbers alone."""
        i, total = np.array([0, *(k + 1 for k in members)]), 0.0
        for by, covariance in self.data:
            size = np.sqrt(np.diag(covariance)[i])
            block = covariance[np.ix_(i, i)] / np.outer(size, size)
            if np.linalg.cond(block) > 1e6:  # numbers that are nearly the same
                return np.inf, np.inf
            scaled = by[:, i] / size
            total = total + scaled @ np.linalg.solve(block, scaled.T)
        return self.errors(total)

    def search(self, pool, most=6):
        """Sets of two and more moments with the smallest error of the polarizability, by adding and exchanging."""
        chosen = list(min(((a, b) for i, a in enumerate(pool) for b in pool[i + 1 :]), key=lambda m: self.of(m)[0]))
        yield chosen
        while len(chosen) < most:
            chosen.append(min((k for k in pool if k not in chosen), key=lambda k: self.of([*chosen, k])[0]))
            for place in range(len(chosen)):
                change = lambda k, place=place: [*chosen[:place], k, *chosen[place + 1 :]]  # noqa: E731
                best = min((k for k in pool if k not in chosen), key=lambda k: self.of(change(k))[0])
                if self.of(change(best))[0] < self.of(chosen)[0] * (1.0 - 1e-4):
                    chosen = change(best)
            yield list(chosen)


def search_kind(arguments):
    kind, members = arguments
    few = Few([Moment(k, float(p), w) for k, p in members for w in WINDOWS])
    rows = []
    for chosen in few.search(range(len(few.moments))):
        alpha, gain = few.of(chosen)
        row = {"kind": kind, "moments": len(chosen), "polarizability": f"{alpha:.5f}", "intensity": f"{gain:.5f}"}
        rows.append(row | {"set": "; ".join(str(few.moments[k]) for k in chosen)})
    return rows


def few_numbers():
    few = Few(FOUR)
    rows = [{"kind": "every sample", "moments": "", **dict(zip(("polarizability", "intensity"), few.errors(few.all)))}]
    rows.append({"kind": "the four", "moments": 4, **dict(zip(("polarizability", "intensity"), few.of(range(4))))})
    rows = [r | {k: f"{r[k]:.5f}" for k in ("polarizability", "intensity")} | {"set": ""} for r in rows]
    rows[1]["set"] = "; ".join(str(m) for m in FOUR)
    with ProcessPoolExecutor(4) as pool:
        for found in pool.map(search_kind, KINDS.items()):
            rows += found
    write_rows(HERE / "results" / "few_numbers.csv", rows)


# --- the four moments in other experiments ---

#: The best four integer orders, and the orders 2 to 5 in the window that is best for the third
TWO_WINDOWS = tuple(Moment(k, p, w) for k, p, w in (("even", 2, 3), ("odd", 3, 3), ("even", 2, 12), ("even", 4, 12)))
ONE_WINDOW = tuple(Moment("odd" if p % 2 else "even", p, 7) for p in (2, 3, 4, 5))
SETS = {"four": FOUR, "two windows": TWO_WINDOWS, "one window": ONE_WINDOW}
#: Name of the case, change of the setting, quantities that differ, and factor of all powers
ELSEWHERE = (
    ("reference", {}, {}, 1),
    ("waist 25 µm", {"waist": 25e-6}, {}, 1),
    ("waist 60 µm", {"waist": 60e-6}, {}, 1),
    ("vapor at 90 °C", {"temperature": 90.0}, {}, 1),
    ("vapor at 130 °C", {"temperature": 130.0}, {}, 1),
    ("half the power", {}, {}, 0.5),
    ("twice the power", {}, {}, 2),
    ("light shift halved", {}, {"alpha": 0.5}, 1),
    ("light shift doubled", {}, {"alpha": 2.0}, 1),
    ("light shift reversed", {}, {"alpha": -1.0}, 1),
    ("laser noise 0.1 MHz", {}, {"sigma2": 0.01}, 1),
    ("laser noise 0.6 MHz", {}, {"sigma2": 0.36}, 1),
    ("foreign gas 0.3 MHz", {}, {"gas": 0.3}, 1),
    ("weak returning beam", {"retro": 0.1}, {}, 3),
    ("laser not stable", {}, {}, 1),
    ("laser wanders in a sweep", {}, {}, 1),
)


def elsewhere(case):
    """Errors from the center and four moments over those of a fit to every sample, for another experiment."""
    name, change, truth, factor = case
    runs = [Run(COMPLETE.with_(power=p * factor, **change), COUNT) for p in POWERS]
    conditions = [run.condition(name != "laser not stable", truth) for run in runs]
    sizes = {"length": LENGTH} | (add_wander(conditions, COUNT) if "wanders" in name else {})
    start = QUANTITIES | truth | dict.fromkeys((n for n in sizes if n != "length"), 0.0)
    fit = JointFit(conditions, start)
    known = np.diag([sizes[n] ** -2 if n in sizes else 0.0 for n in fit.names])
    every, out = errors(fit.information() + known, fit.names), {"case": name}
    wanted = (("alpha", "polarizability"), ("gain", "intensity"))
    out |= {f"every sample, {text}": f"{every[q]:.5f}" for q, text in wanted}
    for label, moments in SETS.items():
        found = errors(information_of_moments(conditions, start, moments) + known, fit.names)
        out |= {f"{label}, {text}": f"{found[q] / every[q]:.4f}" for q, text in wanted}
    return out


def other_experiments():
    with ProcessPoolExecutor(4) as pool:
        write_rows(HERE / "results" / "elsewhere.csv", list(pool.map(elsewhere, ELSEWHERE)))


# --- the sign of the light shift from one sweep ---

SINE = Moment("sin", 0.1, 12.0)


def one_sweep_and_the_sign(arguments):
    """How much better chi squared is for the right sign, and the sine moment, for one sweep. No seed means no noise."""
    power, seed, bent, wanders = arguments
    line = Line(COMPLETE.with_(power=power))
    rng = None if seed is None else np.random.default_rng(seed)
    x = np.arange(X[0], -X[0], 1 / SAMPLES)
    true = x + drawn(x, np.random.default_rng((seed, 1))) if wanders else x
    _, signal, noise = sweeps(line, 1, true, volts(COMPLETE), Noise(), rng, **HERE_)[0]
    sweep = x, signal, noise
    depends, start = {name: {name: 1.0} for name in START}, dict(START)
    if bent:
        depends["bend"], start["bend"] = {"bend": 1.0}, 0.0
    chi2 = []
    for sign in (1.0, -1.0):
        condition = Condition(
            line, [sweep], depends, {"alpha": sign}, axis={"bend": lambda x: (x / 25.0) ** 2} if bent else {}
        )
        chi2.append(JointFit([condition], start).run(iterations=80).chi2)
    return chi2[1] - chi2[0], float(read_moments(*sweep[:2], (SINE,)).values[0])


def signs(count=400):
    normal = lambda x: 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))  # noqa: E731
    rows = []
    with ProcessPoolExecutor(4) as pool:
        for power in (0.225, 0.175, 0.125, 0.075):
            for bent, wanders in ((False, False), (True, False), (False, True)):
                gap, sine = one_sweep_and_the_sign((power, None, bent, False))
                row = {"power_mW": f"{1e3 * power:.0f}", "bend_free": bent, "laser_wanders": wanders}
                row |= {"counted_right": "", "sine_right": ""}
                if not wanders:
                    row |= {"chi2_between_the_signs": f"{gap:.3g}"}
                    row["expected_right"] = f"{normal(math.sqrt(gap) / 2.0):.4f}"
                if not bent:
                    jobs = [(power, k, bent, wanders) for k in range(count)]
                    found = np.array(list(pool.map(one_sweep_and_the_sign, jobs, chunksize=10)))
                    row["counted_right"] = f"{np.mean(found[:, 0] > 0):.4f}"
                    row["sine_right"] = f"{np.mean(found[:, 1] * sine > 0):.4f}"
                rows.append({"chi2_between_the_signs": "", "expected_right": ""} | row)
    write_rows(HERE / "results" / "sign.csv", rows)


# --- costs of a residual other than its square ---

COSTS = {"square": "square", "power 1.5": 1.5, "Huber": "huber", "Student": "student", "logarithm": "logarithm"}


def first_order(model):
    """The five lines of the reference experiment at first order around `model`, over the noise.

    Returns an orthogonal basis of all changes of the lines, and the polarizability over its error in this basis.
    """
    names, blocks = ("alpha", "lorentz", "sigma2"), []
    lines = series(model, model)
    for k, s in enumerate(lines):
        x, v, e = s.sweeps[0]
        rows = s.line.evaluate(x, ["line", "detuning", *names], **HERE_)
        scale = v.max() / rows["line"].max()
        own = np.zeros((x.size, 4 * len(lines)))
        own[:, 4 * k : 4 * k + 4] = np.array([v, scale * rows["detuning"], np.ones_like(x), x]).T
        blocks.append(np.column_stack([*(scale * rows[name] for name in names), own]) / e[:, None])
    q, r = np.linalg.qr(np.concatenate(blocks))
    first = np.linalg.inv(r)[0]
    return q, first / np.linalg.norm(first)


def costs(draws=1000, seed=1):
    """Scatter of the polarizability from the shape for five loss functions, and its shift by the missing atoms of low
    axial velocity.

    The scatter is that of the complete model. In the second case one sample of a hundred carries a glitch. The shift
    is that of a fit without the atoms of low axial velocity, over its own error.
    """
    from twinfit.losses import cost_parts

    without = COMPLETE.with_(wave=False)
    pairs = zip(series(COMPLETE, COMPLETE), series(without, without))
    missing = np.concatenate([(s.sweeps[0][1] - o.sweeps[0][1]) / s.sweeps[0][2] for s, o in pairs])

    def estimate(y, cost, basis):
        """The least sum of the costs, by weighted fits, for all rows of y."""
        q, first = basis
        found = y @ q
        for _ in range(0 if cost == "square" else 40):
            rest = y - found @ q.T
            size = 1.4826 * np.median(np.abs(rest - np.median(rest, 1)[:, None]), 1)[:, None]
            u = np.where(np.abs(rest) > 1e-9, rest / size, 1e-9)
            pull = (6.0 * u / (5.0 + u**2)) if cost == "student" else cost_parts(cost, u)[1]
            step = (pull / u * rest) @ q  # at first order the weights of the normal equations are their mean
            step = step / np.mean(pull / u, 1)[:, None]
            found = found + step
            if np.abs(step).max() < 1e-5:
                break
        return found @ first

    rng, complete, lacking = np.random.default_rng(seed), first_order(COMPLETE), first_order(without)
    clean = rng.normal(size=(draws, missing.size))
    glitches = 10.0 * np.abs(rng.normal(size=clean.shape)) * (rng.random(clean.shape) < 0.01)
    rows = []
    for name, cost in COSTS.items():
        right, wrong = estimate(clean, cost, complete), estimate(clean + glitches, cost, complete)
        shift = (estimate(clean[:200] + missing, cost, lacking) - estimate(clean[:200], cost, lacking)).mean()
        rows.append(
            {
                "cost": name,
                "scatter": f"{right.std():.4f}",
                "scatter_with_glitches": f"{wrong.std():.4f}",
                "shift_by_slow_atoms": f"{shift:.3f}",
            }
        )
    write_rows(HERE / "results" / "costs.csv", rows)


def window_moment(order, half, parameters=None):
    """Moment of |nu - center|^order over a window, standardized by the second one, and the second moment itself."""
    line = curves(COMPLETE.with_(wave=False), **HERE_)["line"]
    fine = np.linspace(-2, 3, 5001)
    top = fine[at(line, fine).argmax()]
    x, w = np.polynomial.legendre.leggauss(400)
    u = 0.5 * (x + 1.0)
    signal = at(line, top + half * u) + at(line, top - half * u)
    mean = lambda k: (w * signal * u**k).sum() / (w * signal).sum()  # noqa: E731
    return mean(order) / mean(2.0) ** (order / 2), half**2 * mean(2.0)


def one_sweep(power, half, center):
    """Distances from `center` in a window with this half width, and signal and noise of one sweep there."""
    n = round(half * SAMPLES)
    x = np.linspace(-half, half, 2 * n + 1)
    line = Line(COMPLETE.with_(power=power))
    return x, *sweeps(line, 1, x + center, volts(COMPLETE), Noise(), None, **HERE_)[0][1:]


def third_moment(power, half):
    """Third central moment of one sweep in a window around its mean, and its error by the noise, in MHz^3."""
    center = 0.0
    for _ in range(30):  # the window follows the mean
        x, signal, noise = one_sweep(power, half, center)
        center += (x @ signal) / signal.sum()
    value, variance = (x**3 @ signal) / signal.sum(), (x**2 @ signal) / signal.sum()
    by_sample = (x**3 - 3 * variance * x - value) / signal.sum()
    return value, np.sqrt(by_sample**2 @ noise**2)


def even_moment(power, half, order):
    """Standardized moment of one sweep: value, mean change by the noise, and error."""
    x, signal, noise = one_sweep(power, half, 0.52 * power / 0.225)
    weights = np.array([np.ones(x.size), x**2, x**order])
    m, covariance = weights @ signal, (weights * noise**2) @ weights.T
    a = np.array([order / 2 - 1, -order / 2, 1.0])
    value = m[2] / m[0] / (m[1] / m[0]) ** (order / 2)
    first, second = value * a / m, value * (np.outer(a / m, a / m) - np.diag(a / m**2))
    return value, 0.5 * (second * covariance).sum(), np.sqrt(first @ covariance @ first)


def central_moments(shift, half=7.0):
    """Mean and central moments of the line in the weak-field limit in a window around its mean, by their order."""
    setting = Setting(strong=False)
    line = curves(setting, alpha=shift / setting.shift)["line"]
    x, w = np.polynomial.legendre.leggauss(300)
    x, center = half * x, 0.0
    for _ in range(60):  # the window follows the mean
        signal = at(line, center + x)
        center += (w * x) @ signal / (w @ signal)
    return {1: center} | {k: (w * x**k) @ signal / (w @ signal) for k in range(2, 8)}


#: Ratios of moments, as products of powers {order: power}
RATIOS = {
    "$\\mu_1$": {1: 1},
    "$\\mu_3$": {3: 1},
    "$\\mu_1^2 / \\mu_3$": {1: 2, 3: -1},
    "$\\mu_1^3 / \\mu_3$": {1: 3, 3: -1},
    "$\\mu_3^2 / \\mu_2^3$": {3: 2, 2: -3},
    "$\\mu_1 / \\mu_3$": {1: 1, 3: -1},
    "$\\mu_4 / \\mu_2^2$": {4: 1, 2: -2},
    "$\\mu_5 / \\mu_3$": {5: 1, 3: -1},
    "$\\mu_7 / \\mu_5$": {7: 1, 5: -1},
}


def exponents(shift=0.8):
    """Relative change of every ratio over the relative change of the light shift."""
    up, down = central_moments(1.01 * shift), central_moments(0.99 * shift)
    each = {k: math.log(up[k] / down[k]) / math.log(1.01 / 0.99) for k in up}
    return {name: sum(power * each[k] for k, power in terms.items()) for name, terms in RATIOS.items()}


def draw_appendix():
    fig, (p, q, r) = plt.subplots(1, 3, figsize=(WIDTH, 2.4), layout="constrained")
    halves = np.geomspace(2.0, 24.0, 30)
    for power, color in ((0.225, BLUE), (0.125, GREEN), (0.075, ORANGE)):
        q.loglog(halves, [100 * e / v for v, e in (third_moment(power, h) for h in halves)], color=color)
        q.lines[-1].set_label(f"{1e3 * power:.0f} mW")
    for order, color in ((4, BLUE), (6, GREEN), (8, ORANGE)):
        for power, style in ((0.025, "-"), (0.225, (0, (4, 2)))):
            found = [even_moment(power, h, order) for h in halves]
            shown = f"order {order}" if power == 0.025 else None
            r.loglog(halves, [100 * abs(b) / e for _, b, e in found], color=color, ls=style, label=shown)
    wide = np.geomspace(0.3, 60, 40)
    p.loglog(wide, [window_moment(2, h)[1] for h in wide], color=BLUE)
    p.loglog(wide, wide**2 / 3, color=MUTED, lw=0.9, ls=(0, (4, 2)))
    p.loglog(wide[24:], 2.0 * wide[24:], color=MUTED, lw=1.2, ls=(0, (1, 1.5)))
    for ax in (q, r):
        ax.legend(loc="upper left" if ax is r else "upper center", handlelength=1.4, borderpad=0, labelspacing=0.25)
        ax.xaxis.set_major_locator(FixedLocator((2, 5, 10, 20)))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.xaxis.set_major_formatter("{x:g}")
    for ax, name in zip((p, q, r), "abc"):
        ax.set_xlabel("half width of the window (MHz)")
        letter(ax, name)
    p.set(ylabel="second moment (MHz²)")
    q.set(ylabel="uncertainty of the third moment (%)")
    r.set(ylabel="noise bias / uncertainty (%)")
    save(fig, HERE / "images" / "noise_and_window.png")


def draw_uses():
    """Third figure of the appendix: ratios, sign of the light shift, and loss functions."""
    fig, (p, q, r) = plt.subplots(1, 3, figsize=(WIDTH, 2.5), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, wspace=0.05)
    found = exponents()
    for i, value in enumerate(found.values()):
        p.barh(-i, value, height=0.6, color=BLUE if value > 0.5 else MUTED, lw=0)
        p.plot(value, -i, "o", color=BLUE if value > 0.5 else MUTED, ms=3)
    p.set_yticks([-i for i in range(len(found))], list(found))
    calm, wandering = ([v for v in read("sign") if v["laser_wanders"] == w] for w in ("False", "True"))
    power = [float(v["power_mW"]) for v in wandering]
    straight, bent = (
        [100 * float(v["expected_right"]) for v in calm if v["bend_free"] == b] for b in ("False", "True")
    )
    q.plot(power, straight, color=BLUE)
    q.plot(power, bent, color=MUTED, ls=(0, (4, 2)))
    q.plot(power, [100 * float(v["counted_right"]) for v in wandering], "v:", color=VIOLET, mfc="white", ms=4, lw=1.0)
    for key, color, face in (("counted_right", BLUE, BLUE), ("sine_right", ORANGE, "white")):
        q.plot(power, [100 * float(v[key]) for v in calm if v[key]], "o", color=color, mfc=face, ms=4)
    q.axhline(50, color=MUTED, lw=0.6)
    rows = read("costs")
    for i, row in enumerate(rows):
        normal, glitches = (float(row[k]) / float(rows[0]["scatter"]) for k in ("scatter", "scatter_with_glitches"))
        r.plot([normal, glitches], [-i, -i], color=FAINT, lw=1.0, zorder=0)
        r.plot(normal, -i, "o", color=BLUE, ms=4, label="normal noise" if i == 0 else None)
        r.plot(glitches, -i, "o", color=ORANGE, mfc="white", ms=4, label="1% outliers" if i == 0 else None)
    r.legend(loc="lower right", handletextpad=0.1, borderpad=0)
    r.set_yticks([-i for i in range(len(rows))], [row["cost"] for row in rows])
    p.set(xlabel="exponent in the light shift", xlim=(-0.1, 2.2))
    q.set(xlabel="power (mW)", ylabel="correct sign from one sweep (%)", ylim=(45, 102), xlim=(60, 240))
    r.set(xlabel="uncertainty / least squares", xlim=(0.95, 1.45), ylim=(-len(rows) - 0.3, 0.5))
    for ax, name in zip((p, q, r), "abc"):
        letter(ax, name)
    save(fig, HERE / "images" / "uses.png")


def draw_elsewhere():
    """Second figure of the appendix: the four moments in experiments for which they were not selected."""
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.9), sharey=True, layout="constrained")
    fig.get_layout_engine().set(w_pad=0.05, wspace=0.05)
    rows = read("elsewhere")
    for ax, wanted in zip(axes, ("polarizability", "intensity")):
        for i, row in enumerate(rows):
            found = [float(row[f"{name}, {wanted}"]) for name in SETS]
            ax.plot([1.0, min(max(found), 4.8)], [-i, -i], color=FAINT, lw=1.0, zorder=0)
            if max(found) > 4.8:  # outside the axis
                ax.plot(4.7, -i, ">", color=ORANGE, mfc="white", ms=4)
                ax.text(4.35, -i, f"{max(found):.0f}", color=ORANGE, size=7, ha="right", va="center")
                found = [v for v in found if v < 4.8]
            for value, color, face, size, label in zip(
                found,
                (BLUE, GREEN, ORANGE),
                (BLUE, "white", "white"),
                (4, 5.5, 4),
                ("four moments", "orders 2, 3, 4 in two windows", "orders 2 to 5 in one window"),
            ):
                ax.plot(value, -i, "o", color=color, mfc=face, ms=size, label=label if i == 0 else None, zorder=2)
        ax.axvline(1.0, color=INK, lw=0.7, ls=(0, (4, 2)))
        ax.set(xlabel=f"uncertainty of the {wanted} / fit", xscale="log", xlim=(0.93, 5))
        ax.set_xticks((1, 2, 3, 4), ("1", "2", "3", "4"))
        ax.minorticks_off()
    axes[0].set_yticks([-i for i in range(len(rows))], [technical(row["case"]) for row in rows])
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower right", ncols=3, handletextpad=0.1)
    for ax, name in zip(axes, "ab"):
        letter(ax, name)
    save(fig, HERE / "images" / "elsewhere.png")
    most = lambda label: max(float(row[f"{label}, polarizability"]) for row in rows)  # noqa: E731
    return {"four, elsewhere": f"{100 * (most('four') - 1):.0f}%"}


#: Center and four moments, and the parameters that change them, as the figure names them
FIVE = ("center", "cos, 0.05 µs", "cos, 0.1 µs", "cos, 0.2 µs", "sin, 0.1 µs")
ANSWERS = {"alpha": "polariz-\nability", "gain": "inten-\nsity", "waist": "waist", "length": "length"}
ANSWERS |= {"lorentz": "colli-\nsions", "sigma2": "laser\nnoise"}


def draw_five():
    """Second figure of the page: the four weight functions, the center and the moments against the power, and their
    sensitivities."""
    fig, (p, q, r) = plt.subplots(1, 3, figsize=(WIDTH, 2.6), width_ratios=(0.9, 0.9, 1.5), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, wspace=0.05)
    u, colors = np.linspace(-14, 14, 1401), (INK, BLUE, GREEN, VIOLET, ORANGE)
    line = Line(COMPLETE).evaluate(u + 0.5, ["line"], **HERE_)["line"]
    p.fill_between(u, line / line.max(), color=FAINT, lw=0)
    for moment, color in zip(FOUR, colors[1:]):
        p.plot(u, moment(u), color=color, lw=1.1)
    powers = np.linspace(0.005, 0.24, 48)
    names, found = ["alpha", "gain", "waist", "length", "lorentz", "sigma2", "zero"], []
    for power in powers:
        c = Run(COMPLETE.with_(power=power), COUNT).condition(True)
        reading = read_moments(*c.sweeps[0][:2], FOUR)
        found.append(np.append(reading.center, reading.values))
    found = np.array(found)
    c = Run(COMPLETE, COUNT).condition(True)
    c.depends["lorentz"] = {"lorentz": 1.0}
    of_line = {k: v for k, v in c.quantities(QUANTITIES | {"lorentz": HERE_["lorentz"]}).items() if k != "center"}
    slopes, covariance = slopes_of_moments(c, names, of_line)
    error = np.sqrt(np.diag(covariance))
    for change, one, color in zip((found - found[0]).T, error, colors):
        q.plot(1e3 * powers, change / one, color=color)
    size = np.array([1.0, 1.0, 1.0, 1.0, of_line["lorentz"], of_line["sigma2"]])
    table = (0.1 * size[:, None] * slopes[: len(ANSWERS)] / error).T
    r.imshow(np.sign(table) * np.sqrt(np.abs(table) / np.abs(table).max()), cmap="RdBu", vmin=-1.8, vmax=1.8)
    for (i, j), value in np.ndenumerate(table):
        text = "0" if abs(value) < 0.05 else f"{value:+.1f}".replace("-", "−")
        r.text(j, i, text, ha="center", va="center", size=7.5)
    r.set_xticks(range(len(ANSWERS)), list(ANSWERS.values()), size=7)
    r.set_yticks(range(len(FIVE)), FIVE, size=7)
    for label, color in zip(r.get_yticklabels(), colors):
        label.set_color(color)
    r.tick_params(length=0, top=False, labeltop=True, labelbottom=False)
    r.spines[:].set_visible(False)
    r.set_aspect("auto")
    p.set(xlabel="distance from the center (MHz)", ylabel="weight", xlim=(-14, 14), ylim=(-1.15, 1.15))
    q.set(xlabel="power (mW)", ylabel="change / uncertainty, 100 sweeps", xlim=(0, 240))
    letter(p, "a")
    letter(q, "b")
    letter(r, "c", x=-0.27)
    save(fig, HERE / "images" / "five_numbers.png")
    return table


def read(name):
    with open(HERE / "results" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def draw():
    fig, (p, q, r, s) = plt.subplots(
        1, 4, figsize=(WIDTH, 2.8), width_ratios=(0.85, 0.9, 1.0, 1.0), layout="constrained"
    )
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    order = np.linspace(-0.5, 6, 131)
    p.plot(order, 3 ** (order / 2) / (order + 1), color=INK, lw=1.0)
    for half, color in ((0.3, BLUE), (5.0, ORANGE), (20.0, LIGHT)):
        here, shown = order[::10], f"{half:g} MHz"
        found = [window_moment(k, half)[0] for k in here]
        p.plot(here, found, "o", color=color, mfc="white", ms=3.5, label=shown)
    p.legend(loc="upper left", handlelength=0.8, borderpad=0, labelspacing=0.25)

    rows = read("few_numbers")
    every, four = (
        float(next(v for v in rows if v["kind"] == k)["polarizability"]) for k in ("every sample", "the four")
    )
    for kind, color in zip(KINDS, (ORANGE, GREEN, VIOLET, BLUE)):
        here = [(int(v["moments"]), 100 * float(v["polarizability"])) for v in rows if v["kind"] == kind]
        q.plot(*zip(*here), "o-", color=color, mfc="white", ms=3.5, lw=1.0, label=technical(kind.split(",")[0]))
    q.axhline(100 * every, color=INK, lw=0.8, ls=(0, (4, 2)))
    q.plot(4, 100 * four, "+", color=INK, ms=7)
    q.legend(loc="upper right", handlelength=0.8, handletextpad=0.4, borderpad=0, labelspacing=0.25, fontsize=7)

    rows = [row for row in read("families") if row["error_over_fit"]]
    rows.sort(key=lambda row: float(row["error_over_fit"]))
    for i, row in enumerate(rows):
        r.barh(-i, float(row["error_over_fit"]), height=0.62, color=BLUE, lw=0)
        r.text(float(row["error_over_fit"]) + 0.15, -i, f"{float(row['error_over_fit']):.1f}", va="center", size=7)
        for fault, color in zip(SMALL, (LIGHT, ORANGE, VIOLET, MUTED)):
            bias = abs(float(row[f"{fault}, bias"])) / float(row["error_over_fit"])
            s.plot(bias, -i, "o", color=color, ms=3.5, mfc="none", label=technical(fault) if i == 0 else None)
    r.set_yticks([-i for i in range(len(rows))], [row["family"] for row in rows], size=7)
    s.set_yticks([-i for i in range(len(rows))], [""] * len(rows))
    fig.legend(*s.get_legend_handles_labels(), loc="outside lower right", ncols=4, handletextpad=0.1, fontsize=7)
    p.set(xlabel="order of the moment", ylabel="standardized moment", ylim=(0, 8), xlim=(-0.6, 6.2))
    q.set(xlabel="number of moments", ylabel="polarizability uncertainty (%)", xlim=(1.7, 6.3), ylim=(3, 8.4))
    r.set(xlabel="uncertainty / fit", xlim=(0, 8.5))
    s.set(xlabel="bias / uncertainty", xlim=(0, None), ylim=r.get_ylim())
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "shape.png")
    return rows


def main():
    draw_appendix()
    draw_uses()
    rows = draw()
    by_name = {row["family"]: row for row in rows}
    texts = draw_elsewhere()
    draw_five()
    texts["numbers, windows of the signal"] = by_name["windows of the signal"]["numbers_per_line"]
    chance = lambda row, fault: float(row[f"{fault}, seen"])  # noqa: E731
    texts["largest chance, small faults"] = f"{100 * max(chance(r, f) for r in rows for f in SMALL):.0f}%"
    texts["chance of the fit, slow atoms"] = f"{100 * chance(by_name['every sample'], 'slow atoms'):.0f}%"
    others = [chance(r, "slow atoms") for r in rows if r["family"] != "every sample"]
    good = [c for c in others if c > 0.8]
    texts |= {"families": str(len(others)), "families that report": str(len(good))}
    texts["chance of the families, slow atoms"] = f"{100 * min(good):.0f}%"
    texts["shift by the slow atoms"] = f"{abs(float(by_name['every sample']['slow atoms, bias'])):.0f}"
    few = {(v["kind"], v["moments"]): v for v in read("few_numbers")}
    percent = lambda v: f"{100 * float(v):.1f}%"  # noqa: E731
    for name, key in (
        ("every sample", ("every sample", "")),
        ("four", ("the four", "4")),
        ("two", ("real orders", "2")),
    ):
        texts[f"polarizability, {name}"] = percent(few[key]["polarizability"])
        texts[f"intensity, {name}"] = percent(few[key]["intensity"])
    strongest, wandering = (next(v for v in read("sign") if v["laser_wanders"] == w) for w in ("False", "True"))
    texts["right sign, laser wanders"] = f"{100 * float(wandering['counted_right']):.0f}%"
    other = next(v for v in read("elsewhere") if "wanders" in v["case"])
    every = float(other["every sample, polarizability"])
    texts["laser wanders, every sample"] = percent(every)
    texts["laser wanders, four"] = percent(every * float(other["four, polarizability"]))
    texts["right sign, one sweep"] = f"{100 * float(strongest['counted_right']):.0f}%"
    texts["right sign, sine"] = f"{100 * float(strongest['sine_right']):.0f}%"
    for row in read("combinations")[1:]:
        if row["free_of"] in ("detector loses 0.3%", "all four"):
            texts[f"free of {row['free_of']}"] = f"{float(row['error_over_fit']):.2g}"
    write_numbers(HERE, texts)


if __name__ == "__main__":
    if "few" in sys.argv:
        few_numbers()
        other_experiments()
        signs()
        costs()
    else:
        calculate() if "families" in sys.argv else main()
