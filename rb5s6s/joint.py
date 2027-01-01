"""Joint fit of many sweeps with one model of the line.

Some parameters are shared by all sweeps, some by a group of them, and some belong to a single sweep. The shared ones
are named by the user, and each condition says how its line depends on them. The parameters of single sweeps are the
height, the background, the center and, if the frequency axis is uncertain, its stretch. They are eliminated from the
normal equations sweep by sweep (Schur complement), so the cost grows only linearly with the number of sweeps.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

#: Quantities of a sweep that do not belong to the line of the atoms: the center in MHz, the relative stretch of the
#: frequency axis, and the compression of the detector, which reads V (1 - compression V / full scale)
OF_THE_SWEEP = ("center", "stretch", "compression")
RATIOS = ("gain", "waist", "length", "speed", "copy")  # quantities over their nominal values, which change by factors


@dataclass
class Condition:
    """Sweeps taken under the same settings.

    `line` is a line of model.py. `sweeps` holds the frequency in MHz, the signal and its noise for each sweep.
    `depends` says how the quantities of the line depend on the shared parameters, as {quantity: {parameter: factor}},
    and `fixed` gives constants to add. The center of a sweep is the shared center plus an offset of its own, with the
    standard deviation `reference` of the laser frequency. An infinite value leaves the center free. `scatter` is the
    same for the stretch of the axis. `axis` holds deviations of the frequency axis from a straight line, as {quantity:
    function of the frequency that gives MHz for the value 1}. `flicker` is the standard deviation in MHz^2 of the
    variance of the laser frequency from sweep to sweep, and `blur` a known change of this variance. `slow` is a noise
    of the laser that neighboring samples share: a function of the distance of two samples in MHz that gives the
    covariance of the laser frequency there in MHz^2. It does not change the fit but enters its errors.
    """

    line: object
    sweeps: list
    depends: dict
    fixed: dict = field(default_factory=dict)
    reference: float = np.inf
    scatter: float = 0.0
    background: int = 2  # number of terms, 1 for a constant and 2 for a straight line
    full_scale: float = 1.0  # signal in V at which the compression is given
    axis: dict = field(default_factory=dict)
    flicker: float = 0.0
    blur: float = 0.0
    slow: object = None

    def quantities(self, parameters: dict) -> dict:
        """Values of all quantities that depend on a parameter or have a constant."""
        out = dict(self.fixed)
        for quantity, terms in self.depends.items():
            out[quantity] = out.get(quantity, 0.0) + sum(f * parameters[name] for name, f in terms.items())
        return out

    def links(self, parameters: dict) -> list:
        """How the quantities change with the shared parameters, as (parameter, quantity, derivative)."""
        return [(name, quantity, f) for quantity, terms in self.depends.items() for name, f in terms.items()]


@dataclass
class Result:
    names: list
    values: np.ndarray
    covariance: np.ndarray
    chi2: float
    dof: int
    centers: np.ndarray = None  # center of every sweep, MHz
    center_errors: np.ndarray = None  # for fixed shared parameters
    residuals: list = field(default_factory=list)

    def __getitem__(self, name) -> float:
        return float(self.values[self.names.index(name)])

    def error(self, name) -> float:
        i = self.names.index(name)
        return float(np.sqrt(self.covariance[i, i]))

    def correlation(self, a, b) -> float:
        i, j = self.names.index(a), self.names.index(b)
        return float(self.covariance[i, j] / np.sqrt(self.covariance[i, i] * self.covariance[j, j]))


class JointFit:
    """`start` gives the shared parameters with their first values, `priors` the calibrations {name: (value, error)}.

    The parameters in `positive` cannot become negative. Those that begin with a word of `ratios` change by a fifth at
    most in one step and keep their sign.
    """

    def __init__(self, conditions, start: dict, priors=None, positive=("sigma2",), ratios=RATIOS):
        self.conditions, self.names = list(conditions), list(start)
        self.start = np.array([float(start[n]) for n in self.names])
        self.priors = priors or {}
        self.bounded = np.array([n in positive for n in self.names])
        self.ratio = np.array([n.split()[0] in ratios for n in self.names]) & (self.start != 0.0)

    def quantities(self, condition, p):
        """Quantities of the line, and those of the sweep."""
        every = condition.quantities(dict(zip(self.names, p)))
        of_sweep = {name: every.pop(name, 0.0) for name in (*OF_THE_SWEEP, *condition.axis)}
        return every, of_sweep

    def first_offsets(self, p):
        """Center of every sweep from its highest smoothed point, relative to the shared center.

        Further columns hold the stretch of its axis and the change of the variance of the laser frequency.
        """
        out = []
        for c in self.conditions:
            line, sweep = self.quantities(c, p)
            nu = np.linspace(-5.0, 10.0, 301)
            top = nu[np.argmax(c.line.evaluate(nu, ["line"], **line)["line"])]
            for x, v, _ in c.sweeps:
                n = max(1, int(0.6 / abs(x[1] - x[0])))
                smooth = np.convolve(v, np.ones(n) / n, mode="same")
                offset = x[np.argmax(smooth)] - top - sweep["center"] if not np.isfinite(c.reference) else 0.0
                out.append([offset, 0.0, 0.0])
        return np.array(out)

    def _normal(self, p, local, keep=False):
        n, here = len(self.names), dict(zip(self.names, p))
        number = {name: i for i, name in enumerate(self.names)}
        chi2, matrix, gradient, steps, kept = 0.0, np.zeros((n, n)), np.zeros(n), [], []
        s = 0
        for c in self.conditions:
            of_line, of_sweep = self.quantities(c, p)
            links = [(number[q], k, f) for q, k, f in c.links(here)]
            ids = np.array([i for i, _, _ in links], int)
            blurred = c.flicker > 0.0 or c.blur != 0.0
            compressed = "compression" in c.fixed or any(q == "compression" for _, q, _ in links)
            needed = {q for _, q, _ in links} - set(of_sweep) | ({"sigma2"} if blurred else set())
            needed = ["line", "detuning", *sorted(needed)]
            for x, v, noise in c.sweeps:
                offset, stretch, wander = local[s]
                nu = x * (1.0 + of_sweep["stretch"] + stretch) - of_sweep["center"] - offset
                shapes = {name: shape(x) for name, shape in c.axis.items()}
                nu = nu + sum(of_sweep[name] * shape for name, shape in shapes.items())
                weight = 1.0 / noise
                rows = c.line.evaluate(nu, needed, **of_line)
                if blurred:
                    rows = _blurred(rows, nu, c.blur + wander)
                rows = {k: r * weight for k, r in rows.items()}
                linear = [rows["line"]] + [weight * (x - x.mean()) ** k for k in range(c.background)]
                linear = np.column_stack(linear)
                target, square = v * weight, 0.0
                height = np.linalg.lstsq(linear, target, rcond=None)[0]
                if compressed:  # the compression is calculated from the noiseless signal of the model
                    for _ in range(3):
                        square = (linear @ height) ** 2 / (weight * c.full_scale)
                        height = np.linalg.lstsq(linear, target + of_sweep["compression"] * square, rcond=None)[0]
                    target = target + of_sweep["compression"] * square
                rest = target - linear @ height
                by = {k: height[0] * r for k, r in rows.items()}
                by["center"], by["stretch"], by["compression"] = -by["detuning"], by["detuning"] * x, -square
                by |= {name: by["detuning"] * shape for name, shape in shapes.items()}
                common = np.column_stack([f * by[k] for _, k, f in links]) if links else np.zeros((x.size, 0))
                mine = [("center", offset, c.reference)]
                mine += [("stretch", stretch, c.scatter)] if c.scatter > 0.0 else []
                mine += [("sigma2", wander, c.flicker)] if c.flicker > 0.0 else []
                own = np.column_stack([linear] + [by[quantity] for quantity, _, _ in mine])
                known = [(linear.shape[1] + k, v, e) for k, (_, v, e) in enumerate(mine) if np.isfinite(e)]
                if known:  # one more row for every quantity of the sweep that is known beforehand
                    extra = np.zeros((len(known), own.shape[1]))
                    extra[range(len(known)), [k for k, _, _ in known]] = [1.0 / e for _, _, e in known]
                    own = np.vstack([own, extra])
                    common = np.vstack([common, np.zeros((len(known), common.shape[1]))])
                    rest = np.append(rest, [-v / e for _, v, e in known])
                chi2 += float(rest @ rest)
                q, r = np.linalg.qr(own)
                qc, qr = q.T @ common, q.T @ rest
                projected = common - q @ qc
                np.add.at(matrix, (ids[:, None], ids[None, :]), projected.T @ projected)
                np.add.at(gradient, ids, projected.T @ (rest - q @ qr))
                columns = [("center", "stretch", "sigma2").index(quantity) for quantity, _, _ in mine]
                steps.append((ids, r, qc, qr, linear.shape[1], columns))
                if keep:
                    seen = by["detuning"][:, None] * projected[: x.size]
                    shared = seen.T @ c.slow(np.abs(x[:, None] - x)) @ seen if c.slow else 0.0
                    kept.append((nu, rest[: x.size], linear @ height * noise, height, ids, shared))
                s += 1
        for name, (value, error) in self.priors.items():
            i = number[name]
            chi2 += ((p[i] - value) / error) ** 2
            matrix[i, i] += error**-2
            gradient[i] -= (p[i] - value) / error**2
        return chi2, matrix, gradient, steps, kept

    def by_slow_noise(self, kept) -> np.ndarray:
        """Covariance of the gradient that comes from the noise `slow` of all conditions."""
        out = np.zeros((len(self.names), len(self.names)))
        for *_, ids, shared in kept:
            np.add.at(out, (ids[:, None], ids[None, :]), shared)
        return out

    def information(self) -> np.ndarray:
        """Fisher information of the sweeps on the shared parameters at their first values, for a design.

        The heights, backgrounds and centers of the sweeps are fitted along. The inverse is the covariance. A parameter
        that only moves sweeps whose center is free has exactly no information, without a rest of rounding.
        """
        matrix = self._normal(self.start, np.zeros((sum(len(c.sweeps) for c in self.conditions), 3)))[1]
        here = dict(zip(self.names, self.start))
        seen = {
            name
            for c in self.conditions
            for name, quantity, _ in c.links(here)
            if quantity != "center" or np.isfinite(c.reference)
        }
        for i, name in enumerate(self.names):
            if name not in seen and name not in self.priors:
                matrix[i], matrix[:, i] = 0.0, 0.0
        return matrix

    def _step(self, p, local, state, damping):
        """Parameters and offsets after one damped step from the state that `_normal` returned for them.

        A ratio such as that of the waist changes by a fifth at most. A longer step can end in a false minimum, in which
        the detected length is twice as large.
        """
        _, matrix, gradient, steps, _ = state
        free = ~(self.bounded & (p <= 0.0) & (gradient < 0.0))
        m = matrix[np.ix_(free, free)]
        step = np.zeros(p.size)
        step[free] = np.linalg.solve(m + damping * np.diag(np.diag(m)), gradient[free])
        trial = np.where(self.bounded, np.maximum(p + step, 0.0), p + step)
        trial[self.ratio] = p[self.ratio] * np.exp(np.clip(step[self.ratio] / p[self.ratio], -0.2, 0.2))
        moved = local.copy()
        for k, (ids, r, qc, qr, first, columns) in enumerate(steps):
            moved[k, columns] += np.linalg.solve(r, qr - qc @ (trial - p)[ids])[first:]
        return trial, moved

    def run(self, iterations: int = 40, keep: bool = False, tolerance: float = 1e-3) -> Result:
        """The best parameters, from damped steps with the exact derivatives of the model.

        If a step raises chi squared, a second step is tried from its end. The first one follows the direction of a
        valley and the second one returns to its ground, which saves many short steps in a narrow and curved valley.
        From very far away it would not return. Only a model that misses the sweeps needs the damping. The fit ends when
        a step changes chi squared by less than `tolerance`, or five steps in a row if they are damped and thus short.
        At the minimum such a step can also raise it a little, by rounding. Then the lower point counts.
        """
        p, local = self.start.copy(), self.first_offsets(self.start)
        state, damping, calm = self._normal(p, local), 0.0, 0
        if not np.isfinite(state[0]):  # there is no step that could be taken back
            raise RuntimeError("the lines cannot be calculated for the first values of the fit")
        for _ in range(iterations):
            trial, moved, new = p, local, state
            for _ in range(2):
                trial, moved = self._step(trial, moved, new, damping)
                new = self._normal(trial, moved)
                better = new[0] < state[0] + 1e-3
                if better or not new[0] < 10.0 * state[0]:
                    break
            calm = calm + 1 if abs(state[0] - new[0]) < tolerance else 0
            if better:
                p, local, state = trial, moved, new
            if calm == 5 or (calm and not damping):
                break
            damping = max(10.0 * damping, 1e-3) if not better else 0.0 if damping < 1e-5 else 0.3 * damping
        else:
            raise RuntimeError("the fit did not converge")
        chi2, matrix, _, steps, _ = state
        free = ~(self.bounded & (p <= 0.0))
        covariance = np.zeros_like(matrix)
        covariance[np.ix_(free, free)] = np.linalg.inv(matrix[np.ix_(free, free)])
        samples = sum(x.size for c in self.conditions for x, _, _ in c.sweeps)
        own = sum(len(c.sweeps) * (1 + c.background + (not np.isfinite(c.reference))) for c in self.conditions)
        dof = samples - own - int(free.sum()) + len(self.priors)
        shared = np.concatenate([[self.quantities(c, p)[1]["center"]] * len(c.sweeps) for c in self.conditions])
        errors = []
        for _, r, _, _, first, _ in steps:
            inverse = np.linalg.inv(r)
            errors.append(np.sqrt(inverse[first] @ inverse[first]))
        slow = any(c.slow for c in self.conditions)
        kept = self._normal(p, local, keep=True)[4] if keep or slow else []
        if slow:
            covariance = covariance + covariance @ self.by_slow_noise(kept) @ covariance
        residuals = [row[:4] for row in kept] if keep else []
        return Result(self.names, p, covariance, chi2, dof, shared + local[:, 0], np.array(errors), residuals)


def _blurred(rows, nu, variance) -> dict:
    """The line and its derivatives if the variance of the laser frequency grows by a small `variance` in MHz^2.

    An average over the frequency adds half of the variance times the second derivative by the frequency, to the line
    and to all its derivatives. If two quantities nearly compensate each other, a fit in which this part of the
    derivatives is missing stops beside its minimum.
    """
    names = [k for k in rows if k != "line"]
    curved = np.gradient(np.gradient([rows[k] for k in names], nu, axis=1), nu, axis=1)
    out = {k: rows[k] + 0.5 * variance * row for k, row in zip(names, curved)}
    return out | {"line": rows["line"] + 0.5 * variance * (rows["sigma2"] + out["sigma2"])}


def lowest(conditions, starts, priors=None, positive=("sigma2",), **options) -> Result:
    """Fit with the lowest chi squared from several first values, for a model that omits an effect.

    Such a fit has more than one minimum, and it can stop in a narrow valley before the lowest point. It therefore
    starts again from its end until chi squared changes by less than 0.5, or by 0.2% of a large misfit. First values
    from which it does not come to rest are left out, also if a new start ends higher, since the centers of the sweeps
    are then not at rest.
    """
    ends = []
    for start in starts:
        fit, calm = None, False
        try:
            for _ in range(8):
                further = JointFit(conditions, start, priors, positive).run(**options)
                calm = fit is not None and abs(fit.chi2 - further.chi2) < max(0.5, 2e-3 * fit.chi2)
                fit = further if fit is None or further.chi2 < fit.chi2 else fit
                start = dict(zip(fit.names, fit.values))
                if calm:
                    break
        except RuntimeError:  # no end within the iterations
            calm = False
        ends += [fit] if calm else []
    if not ends:
        raise RuntimeError("no fit came to rest")
    return min(ends, key=lambda f: f.chi2)
