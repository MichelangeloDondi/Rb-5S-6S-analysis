"""The polarizability from a series of powers, in three ways.

(a) `by_center` is the usual analysis, the center of a symmetric profile against the power. (b) `by_fit` without a
stable laser reads the shape of the lines alone. (c) `by_fit` with a stable laser is the joint fit of centers and
shapes. `by_moments` replaces the samples of every line by its center and a few generalized moments. The result is
always the polarizability over its calculated value.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .joint import Condition, JointFit, Result
from .moments import FOUR, read


@dataclass
class Series:
    """Sweeps at one power, with the model of the line at that power."""

    line: object
    sweeps: list

    @property
    def power(self) -> float:
        return self.line.power


@dataclass
class Estimate:
    alpha: float
    error: float
    waist: float = float("nan")  # over its nominal value
    waist_error: float = float("nan")
    zero: float = float("nan")  # frequency of the line without light, MHz
    zero_error: float = float("nan")
    chi2: float = float("nan")
    dof: int = 0


def by_center(series, known=None, reference=0.0, factor=2.0 / 3.0, start=None, fixed=None) -> Estimate:
    """The slope of the center against the power, over `factor` times the slope of the shift at the center of the beam.

    `known` holds the measured intensity at the center of the focus over its nominal value, as {"gain": (value, error)}.
    """
    known = known or {}
    gain = known.get("gain", (1.0, 0.0))
    start = start or {"lorentz": 0.2, "sigma2": 0.2}
    centers, errors, powers = [], [], []
    for s in series:
        condition = Condition(
            s.line, s.sweeps, {name: {name: 1.0} for name in start}, fixed={"alpha": 0.0, **(fixed or {})}
        )
        fit = JointFit([condition], start).run()
        weight = 1.0 / (fit.center_errors**2 + reference**2)
        centers.append(weight @ fit.centers / weight.sum())
        errors.append(weight.sum() ** -0.5)
        powers.append(s.power)
    first = series[0].line.setting
    per_watt = factor * first.shift / first.power * gain[0]
    design = np.column_stack([np.ones(len(powers)), per_watt * np.array(powers)]) / np.array(errors)[:, None]
    covariance = np.linalg.inv(design.T @ design)
    value = covariance @ design.T @ (np.array(centers) / np.array(errors))
    rest = np.array(centers) / np.array(errors) - design @ value
    error = np.sqrt(covariance[1, 1] + (gain[1] * value[1]) ** 2)
    return Estimate(value[1], error, 1.0, 0.0, value[0], covariance[0, 0] ** 0.5, rest @ rest, len(powers) - 2)


def by_fit(series, reference=np.inf, known=None, start=None, fixed=None) -> Estimate:
    """Joint fit of all sweeps. With a finite `reference` the centers take part, otherwise only the shape.

    `known` holds what the laboratory measured beforehand, as {name: (value, error)} for the waist and the gain, both
    over their nominal values, and for the compression of the detector at the largest signal of the series. `start`
    holds the first values of the fitted quantities, and `fixed` those that are taken as known.
    """
    start = dict(start or {"alpha": 1.0, "waist": 1.0, "gain": 1.0, "lorentz": 0.1, "sigma2": 0.2, "compression": 0.0})
    depends = {n: {n: 1.0} for n in start}
    largest = max(float(np.max(v)) for s in series for _, v, _ in s.sweeps)
    if np.isfinite(reference):
        start["zero"] = 0.0
        depends["center"] = {"zero": 1.0}
    options = {"fixed": fixed or {}, "reference": reference, "full_scale": largest}
    conditions = [Condition(s.line, s.sweeps, depends, **options) for s in series]
    fit = JointFit(conditions, start, known).run()

    def result(name):
        return (fit[name], fit.error(name)) if name in fit.names else (float("nan"), float("nan"))

    return Estimate(*result("alpha"), *result("waist"), *result("zero"), fit.chi2, fit.dof)


def fit_moments(series, moments=FOUR, reference=np.inf, known=None, start=None, iterations=60) -> Result:
    """Least squares of the center and the moments of each line against those of the model.

    Every line stands for the mean of its sweeps, and `reference` is the scatter of the laser frequency of this mean.
    If it is infinite the centers are not used. `known` and `start` are those of `by_fit`. The fit is at rest when a
    full step no longer changes chi squared, or five steps in a row if they are damped and thus short. It raises an
    error if this does not happen.
    """
    stable = np.isfinite(reference)
    start = dict(start or {"alpha": 1.0, "lorentz": 0.1, "sigma2": 0.14}) | ({"zero": 0.0} if stable else {})
    names, known = list(start), known or {}
    of_line, positive = [n for n in names if n != "zero"], np.array([n == "sigma2" for n in names])
    data = [(s.line, *s.sweeps[0], read(*s.sweeps[0][:2], moments)) for s in series]

    def state(p):
        chi2, matrix, gradient = 0.0, np.zeros((p.size, p.size)), np.zeros(p.size)
        for line, x, v, sigma, found in data:
            rows = line.evaluate(x, ["line", *of_line], **{n: p[names.index(n)] for n in of_line})
            scale = np.max(v) / rows["line"].max()
            model = read(x, scale * rows["line"], moments)
            slopes = np.zeros((p.size, 1 + len(moments)))
            slopes[: len(of_line)] = [scale * model.response @ rows[n] for n in of_line]
            rest = np.append(found.center - model.center, found.values - model.values)
            covariance = model.covariance(sigma)
            if stable:
                slopes[-1, 0], rest[0] = 1.0, rest[0] - p[-1]
                covariance[0, 0] += reference**2
            else:
                slopes, rest, covariance = slopes[:, 1:], rest[1:], covariance[1:, 1:]
            weighted = slopes @ np.linalg.inv(covariance)
            matrix += weighted @ slopes.T
            gradient += weighted @ rest
            chi2 += rest @ np.linalg.solve(covariance, rest)
        for name, (value, error) in known.items():
            i = names.index(name)
            matrix[i, i] += error**-2
            gradient[i] += (value - p[i]) / error**2
            chi2 += ((value - p[i]) / error) ** 2
        return float(chi2), matrix, gradient

    p, damping, calm = np.array(list(start.values()), float), 0.0, 0
    now = state(p)
    for _ in range(iterations):
        size = np.sqrt(np.diag(now[1]))
        step = np.linalg.solve(now[1] / np.outer(size, size) + damping * np.eye(p.size), now[2] / size) / size
        trial = p + step * min(1.0, 0.3 / max(abs(step[: len(of_line)]).max(), 1e-9))
        trial = np.where(positive, np.maximum(trial, 0.0), trial)
        new = state(trial)
        change = now[0] - new[0]
        calm = calm + 1 if abs(change) < 1e-6 else 0
        if change >= 0.0:
            p, now = trial, new
        if calm == 5 or (calm and damping < 1e-5):
            break
        damping = max(10.0 * damping, 1e-3) if change < 0.0 else (0.0 if damping < 1e-4 else 0.2 * damping)
    else:
        raise RuntimeError("the fit of the moments did not come to rest")
    size = np.sqrt(np.diag(now[1]))
    covariance = np.linalg.inv(now[1] / np.outer(size, size)) / np.outer(size, size)
    return Result(names, p, covariance, now[0], len(data) * (len(moments) + stable) + len(known) - p.size)


def by_moments(series, moments=FOUR, reference=np.inf, known=None, start=None, iterations=60) -> dict:
    """The values and errors of `fit_moments`, as {name: (value, error)}."""
    fit = fit_moments(series, moments, reference, known, start, iterations)
    return {name: (fit[name], fit.error(name)) for name in fit.names}


def slopes_of_moments(condition, names, of_line, moments=FOUR):
    """Changes of the center and the moments of a line with the parameters `names`, and the covariance of the numbers.

    `of_line` holds the quantities of the line. The rows of the first array belong to the parameters, and its first
    column to the center. The covariance contains the noise of the samples and the scatter of the laser frequency.
    Without a stable laser the center is left out.
    """
    c, stable = condition, np.isfinite(condition.reference)
    depends = {q: d for q, d in c.depends.items() if stable or q != "center"}
    links = [(names.index(p), quantity, f) for quantity, d in depends.items() for p, f in d.items()]
    x, v, noise = c.sweeps[0]
    needed = {quantity for _, quantity, _ in links} - {"center", "stretch", "compression", *c.axis}
    rows = c.line.evaluate(x, ["line", "detuning", *sorted(needed)], **of_line)
    by = {name: v.max() / rows["line"].max() * row for name, row in rows.items()}
    by |= {"center": -by["detuning"], "stretch": by["detuning"] * x, "compression": -(v**2) / c.full_scale}
    by |= {name: by["detuning"] * shape(x) for name, shape in c.axis.items()}
    slopes = np.zeros((len(names), x.size))
    for i, quantity, factor in links:
        slopes[i] += factor * by[quantity]
    found = read(x, v, moments)
    covariance, slopes = found.covariance(noise), slopes @ found.response.T
    if not stable:
        return slopes[:, 1:], covariance[1:, 1:]
    covariance[0, 0] += c.reference**2
    return slopes, covariance


def information_of_moments(conditions, start, moments=FOUR) -> np.ndarray:
    """What the center and the moments of each line know of the shared parameters, as JointFit.information for samples.

    The faults of the apparatus may be among the parameters. Each condition holds the mean of its sweeps.
    """
    fit = JointFit(conditions, start)
    matrix = np.zeros((len(fit.names), len(fit.names)))
    for c in fit.conditions:
        slopes, covariance = slopes_of_moments(c, fit.names, fit.quantities(c, fit.start)[0], moments)
        matrix += slopes @ np.linalg.solve(covariance, slopes.T)
    return matrix
