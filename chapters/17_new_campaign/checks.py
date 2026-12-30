"""Checks of chapter 17. Writes results/checks.csv."""

import csv
import sys
from pathlib import Path

import numpy as np
from scipy.special import jv

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
import averages  # noqa: E402
import plan  # noqa: E402
import run  # noqa: E402
from calibration import Axes, windows  # noqa: E402
from fit import SharedFit, slow_noise  # noqa: E402
from recordings import KINDS, Experiment  # noqa: E402

from rb5s6s.infrared import LIMIT, gain_exponent  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402

# ---- the campaign of the chapter


def infrared_gain(modulated=True):
    """Largest exponent of the infrared gain of the hot settings over its limit, for the strongest component.

    The model of the line does not contain this gain (appendix of chapter 5). The gain follows from the drive, so a
    setting that is always modulated counts with the power that has the drive of its strongest replica.
    """
    out = []
    for s in (s for s in plan.SETTINGS if s.temperature > 100.0):
        copy = max(abs(jv(k, s.index)) for k in range(3)) if s.always_on and modulated else 1.0
        out.append(gain_exponent(plan.setting(s, plan.STRONGEST).with_(power=copy * s.power)))
    return max(out) / LIMIT


def derivatives():
    """Largest error of the derivatives of plan.law, from differences at hidden values."""
    p, worst, h = plan.hidden(3), 0.0, 1e-5
    for own in ((0, (85, 3), 1, True, True, False), (7, (87, 2), -1, True), (9, (85, 3), 1, False, False, True)):
        links = plan.law(p, *own)[1]
        for name, quantity, found in links:
            up, down = (plan.law(p | {name: p[name] + d}, *own)[0][quantity] for d in (h, -h))
            total = sum(f for other, q, f in links if (other, q) == (name, quantity))
            worst = max(worst, abs((up - down) / (2 * h) - total))
    return worst


def axis_of_a_recording():
    """Median error in MHz of the axis of one recording at its lines, after the calibration and for a straight axis.

    The recording has the noise of the detector and of the laser, and an axis that is hidden from the analysis.
    """
    experiment, kind, number = Experiment(5), KINDS["wide"], 6
    axes, true = Axes(experiment), experiment.axis_of(kind, number)[0]
    moves = axes.compare(experiment.record(0, kind, number)[0], 0, kind, number)[0]
    calibrated, straight = [], []
    for k, (q, down, j, on) in enumerate(windows(kind, number)):
        place = plan.PLACE[plan.COMPONENTS[j]]
        sample = int(np.argmin(np.abs(axes.nu["wide", down] - place)))
        calibrated.append(axes.nu["wide", down][sample] - moves[k, 0] - true[q, sample])
        linear = kind.start + kind.span * (0.5 + 0.5 * kind.ways[q] * kind.times[sample])
        straight.append(linear - true[q, sample])
    return float(np.median(np.abs(calibrated))), float(np.median(np.abs(straight)))


def distance_of_the_copies():
    """Scatter of the distance between the outer replicas of a line, which the noise of the laser changes from sweep to
    sweep: that of simulated sweeps over the calculated one, minus 1."""
    experiment, kind = Experiment(4), KINDS["narrow"]
    x, weight = 0.5 * kind.span * kind.times, 0.0
    for place in (-80.0, 80.0):  # a sample counts with the square of the slope of the line
        slope = ((x - place) * np.exp(-0.1 * (x - place) ** 2)) ** 2
        weight = weight + np.sign(place) * slope / slope.sum()
    used = np.abs(weight) > 1e-9
    x, weight = x[used], weight[used]
    covariance = slow_noise(experiment.values["sigma2"], 1)(np.abs(x[:, None] - x))
    calculated = weight @ covariance @ weight + Noise().d * plan.FASTER * weight @ weight
    rng = np.random.default_rng(1)
    distances = [experiment.laser(rng).reshape(kind.sweeps, -1)[:, used] @ weight for _ in range(40)]
    return (np.var(distances) / calculated) ** 0.5 - 1


def slope_of_chi2():
    """Difference between the change of chi squared and the prediction of its derivatives, for the parameters in
    proportions in which they nearly compensate each other, in units of one error.

    The spectra are the narrow ones of three settings, with noise, a blur of the laser and a small saturation. A fit
    stops beside its minimum if the two do not agree.
    """
    rng, names = np.random.default_rng(3), list(plan.first())
    p = plan.first() | {"alpha": 1.02, "power": 0.90, "size": 0.2, "ratio": 0.98, "loss": 0.004}
    conditions = [c for n in (0, 3, 9) for c in run.expected(n, "narrow", 0.3, p=p)]
    for c in conditions:
        x, v, noise = c.sweeps[0]
        c.sweeps, c.blur = [(x, v + noise * rng.normal(size=x.size), noise)], 0.02
    fit = SharedFit(conditions, p, run.known({(n, "narrow"): 0.3 for n in (0, 3, 9)}))
    matrix = fit._normal(fit.start, fit.first_offsets(fit.start))[1]
    free = np.diag(matrix) > 0
    covariance = np.linalg.inv(matrix[np.ix_(free, free)])
    power = [n for n, used in zip(names, free) if used].index("power")
    step = np.zeros(len(names))
    step[free] = 0.01 * covariance[power] / covariance[power, power] ** 0.5
    ends = []
    for q in (fit.start - step, fit.start + step):
        local = fit.first_offsets(q)
        for _ in range(3):  # the height, the background, the center and the blur of every spectrum follow
            for i, (_, r, _, rest, first, columns) in enumerate(fit._normal(q, local)[3]):
                local[i, columns] += np.linalg.solve(r, rest)[first:]
        ends.append(fit._normal(q, local))
    told = -(ends[0][2] + ends[1][2]) @ (2.0 * step)
    return (ends[1][0] - ends[0][0] - told) / 0.02


def hidden_values():
    """Largest deviation from the hidden values in the joint fit of the narrow recordings of three settings, without
    noise."""
    names = ("alpha", "power", "size", "trapped", "loss")
    truth = plan.first() | {n: v for n, v in plan.hidden(3).items() if n in names}
    conditions = [c for n in (0, 3, 9) for c in run.expected(n, "narrow", 0.3, p=truth)]
    start = truth | {n: plan.first()[n] for n in names}
    exact = {n: (v, 1e-6) for n, v in start.items() if n not in names}
    found = SharedFit(conditions, start, exact).run(iterations=60, tolerance=1e-3)
    return max((found[n] - truth[n] for n in names), key=abs)


# ---- the campaign of averaged sweeps (AVERAGES.md)


def time_at_the_lines() -> float:
    """Largest relative difference between the time that the averages spend at a line, by their noise, and the hours."""
    settings, count = averages.every_setting(), len(averages.COMPONENTS)
    ratios = []
    for number, c in enumerate(averages.campaign()):
        x, v, noise = c.sweeps[0]
        near = np.abs(x) < 10.0
        setting = settings[number // (2 * count)]
        one = averages.noise_of(v[near], np.gradient(v[near], x[near]), averages.height_of(setting))
        seconds = (one / noise[near]) ** 2 * averages.SECONDS / averages.POINTS / averages.STEP  # for each MHz
        hours = averages.SETTINGS_HOURS * (2 if number < 2 * count else 1)
        ratios.append(np.median(seconds) / (1800.0 * hours / (averages.TO - averages.FROM)))  # half of them each way
    return max(ratios, key=lambda r: abs(r - 1)) - 1


def of_averages():
    """The checks of the second appendix, as in the versions in which it was the chapter."""
    blind = averages.read_blind()
    own = {n: (b["found"] - b["hidden"]) / b["error"] for n, b in blind.items() if n in averages.NAMES}
    with open(HERE / "results" / "forecast.csv", encoding="utf-8") as f:
        rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    day = averages.day()
    near = min(rows, key=lambda r: abs(np.log(r["hours"] / day)))
    t, nu, _ = averages.record((averages.POWER, 130.0, 1.43), np.random.default_rng(1))
    turns = np.count_nonzero(np.diff(np.sign(np.diff(nu[::100]))))
    further = averages.deviations()[:, 0]  # polarizability, limits of three standard errors
    with open(HERE / "results" / "blind_deviations.csv", encoding="utf-8") as f:
        squares = [float(r["mean_square"]) for r in csv.DictReader(f)]
    start = {n: abs(averages.first()[n] - b["hidden"]) / b["error"] for n, b in blind.items() if n in averages.NAMES}
    return {
        "averages: planted values, blind": (max(own.values(), key=abs), 3.3),  # exceeded by chance in one of 100
        "averages: mean square of the deviations of all quantities but the copies": (np.mean(squares) - 1, 0.1),
        "averages: bias of the polarizability": (further.mean(), 0.2),
        "averages: error of the polarizability": (further.std(ddof=1) - 1, 0.15),
        "averages: error of the fit against the forecast": (blind["alpha"]["error"] / near["total"] - 1, 0.35),
        "averages: time at the lines, by the noise over the hours": (time_at_the_lines(), 0.02),
        "averages: samples and passes of a record": (abs(t.size - 500_000) + abs(turns - 5), 0.0),
    }, {"averages: values before the fit, largest deviation in errors": (max(start.values()), 3.0)}


def main():
    pulls = run.deviations()
    alpha = pulls[:, 0]
    calibrated, straight = axis_of_a_recording()
    checks, breaks = of_averages()
    return write_checks(
        HERE,
        {
            "test, mean deviation of the polarizability in standard errors": (
                alpha.mean() / (alpha.std(ddof=1) / alpha.size**0.5),
                2.5,
            ),
            "test, root mean square of its deviations over the error, minus 1": (np.mean(alpha**2) ** 0.5 - 1, 0.3),
            "test, measurements beyond two errors": (np.count_nonzero(np.abs(alpha) > 2), 10),  # 4.6 are expected
            "exponent of the infrared gain over its limit": (infrared_gain(), 1.0),
            "derivatives of the laws between parameters and lines": (derivatives(), 1e-6),
            "axis of one recording at the lines, median error in MHz": (calibrated, 0.4),
            "distance of the outer copies, scatter by the noise of the laser": (distance_of_the_copies(), 0.05),
            "change of chi squared against its derivatives, for one error": (slope_of_chi2(), 1.0),
            "hidden values of three settings without noise": (hidden_values(), 1e-4),
        }
        | checks,
        {
            "a straight axis at the lines, median error in MHz": (straight, 0.4),
            "exponent of the infrared gain over its limit, all settings unmodulated": (infrared_gain(False), 1.0),
        }
        | breaks,
    )


if __name__ == "__main__":
    sys.exit(not main())
