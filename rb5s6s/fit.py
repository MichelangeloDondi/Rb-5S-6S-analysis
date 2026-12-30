"""Least-squares fit of many traces at once.

The traces of one condition (component, temperature, power) share a collisional width and a laser width. The height,
the center and a linear background are free in each trace. The frequency axis of a trace is known to a small relative
error, which enters as a parameter with a Gaussian prior: one part is common to all traces of a calibration block, the
other varies from sweep to sweep. In place of one collisional width per condition the fit can use

    collisional width = beta * density + offset,

which is the way to separate the collisions from every broadening that does not depend on the density.

The parameters of the single traces are eliminated from the normal equations (Schur complement), so the solver works
with the shared parameters alone and a fit of all 159 traces takes seconds.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .line import Line, interpolate
from .noise import running_mean


@dataclass
class Condition:
    """The repeats of one condition: frequency (MHz), signal (V) and noise (V) of each trace, and their shared
    quantities."""

    key: tuple
    traces: list
    line: Line
    density: float = 0.0  # 1e12 atoms per cm^3
    block: object = None  # calibration block of the frequency axis


@dataclass
class Fit:
    """Result of `joint_fit`. Shared parameters are read by name, for example fit["beta"] or fit["collisional", key]."""

    names: list
    values: np.ndarray
    covariance: np.ndarray
    chi2: float
    dof: int
    traces: dict = field(default_factory=dict)  # (key, repeat) -> parameters and normalized residuals

    def __getitem__(self, name):
        return float(self.values[self.names.index(name if isinstance(name, tuple) else (name,))])

    def error(self, name) -> float:
        """Standard error, scaled by the square root of the reduced chi-squared where that is above one."""
        i = self.names.index(name if isinstance(name, tuple) else (name,))
        return float(np.sqrt(self.covariance[i, i] * max(self.chi2 / self.dof, 1.0)))

    def correlation(self, a, b) -> float:
        i, j = (self.names.index(n if isinstance(n, tuple) else (n,)) for n in (a, b))
        return float(self.covariance[i, j] / np.sqrt(self.covariance[i, i] * self.covariance[j, j]))


def _first_center(x, v) -> float:
    return float(x[np.argmax(running_mean(v, 15))])


def joint_fit(
    conditions,
    density: bool = False,
    offset: bool = True,
    one_laser: bool = False,
    block_errors: dict | None = None,
    sweep_scatter: float = 0.0,
    max_iterations: int = 60,
) -> Fit:
    """Fit all traces of the given conditions.

    With `density` the collisional widths are beta * density, plus an `offset` that is common to all conditions. With
    `one_laser` all conditions share the laser linewidth. `block_errors` gives the relative error of the frequency axis
    of each block and `sweep_scatter` the part of it that varies from sweep to sweep.
    """
    names = []
    if density:
        names += [("beta",)] + ([("offset",)] if offset else [])
    else:
        names += [("collisional", c.key) for c in conditions]
    # The squared FWHM of the laser linewidth
    names += [("laser2",)] if one_laser else [("laser2", c.key) for c in conditions]
    names += [("axis", b) for b in (block_errors or {})]
    index = {name: i for i, name in enumerate(names)}
    start = {"beta": 0.005, "offset": 0.0, "collisional": 0.2, "laser2": 0.5, "axis": 0.0}
    p = np.array([start[name[0]] for name in names])
    squares = np.array([name[0] == "laser2" for name in names])  # these cannot be negative
    local = {
        (c.key, j): np.array([_first_center(x, v), 0.0]) for c in conditions for j, (x, v, _) in enumerate(c.traces)
    }

    def width(p, c):
        if not density:
            return p[index["collisional", c.key]]
        return p[index["beta",]] * c.density + (p[index["offset",]] if offset else 0.0)

    def laser(c):
        return index[("laser2",) if one_laser else ("laser2", c.key)]

    def columns(c):
        """Shared parameters that act on a condition, as (index, kind, factor)."""
        if density:
            yield index["beta",], "collisional", c.density
            if offset:
                yield index["offset",], "collisional", 1.0
        else:
            yield index["collisional", c.key], "collisional", 1.0
        yield laser(c), "laser2", 1.0
        if block_errors:
            yield index["axis", c.block], "axis", 1.0

    def model(p, local, keep=False):
        """Chi-squared, the normal equations of the shared parameters and the steps of the local ones."""
        chi2, normal, gradient, steps, details = 0.0, np.zeros((p.size, p.size)), np.zeros(p.size), {}, {}
        for c in conditions:
            profile, d_collisional, d_laser2, d_nu = c.line.derivatives(width(p, c), p[laser(c)])
            shared = list(columns(c))
            ids = np.array([i for i, _, _ in shared])
            block = p[index["axis", c.block]] if block_errors else 0.0
            for j, (x, v, sigma) in enumerate(c.traces):
                center, stretch = local[c.key, j]
                nu = x * (1.0 + block + stretch) - center
                weight = 1.0 / sigma
                linear = np.column_stack([interpolate(profile, nu), np.ones_like(x), x - x.mean()]) * weight[:, None]
                heights = np.linalg.lstsq(linear, v * weight, rcond=None)[0]
                residual = v * weight - linear @ heights
                slope = heights[0] * interpolate(d_nu, nu) * weight
                own = np.column_stack([linear, -slope, slope * x])
                curves = {"collisional": d_collisional, "laser2": d_laser2}
                common = np.column_stack(
                    [
                        slope * x if kind == "axis" else heights[0] * factor * interpolate(curves[kind], nu) * weight
                        for _, kind, factor in shared
                    ]
                )
                if sweep_scatter > 0.0:  # prior of the stretch of this sweep
                    own = np.vstack([own, [0, 0, 0, 0, 1.0 / sweep_scatter]])
                    common = np.vstack([common, np.zeros(len(shared))])
                    residual = np.append(residual, -stretch / sweep_scatter)
                else:
                    own = own[:, :4]
                chi2 += float(residual @ residual)
                q, r = np.linalg.qr(own)
                projected, rest = common - q @ (q.T @ common), residual - q @ (q.T @ residual)
                normal[np.ix_(ids, ids)] += projected.T @ projected
                gradient[ids] += projected.T @ rest
                steps[c.key, j] = (ids, r, q.T @ common, q.T @ residual)
                if keep:
                    n = x.size
                    details[c.key, j] = {
                        "detuning": nu,
                        "height": heights[0],
                        "background": heights[1:],
                        "center": center,
                        "stretch": stretch,
                        "residuals": residual[:n],
                        "signal": v,
                        "model": (linear @ heights) / weight,
                    }
        for b, error in (block_errors or {}).items():
            i = index["axis", b]
            chi2 += (p[i] / error) ** 2
            normal[i, i] += error**-2
            gradient[i] -= p[i] * error**-2
        return chi2, normal, gradient, steps, details

    damping = 0.0
    chi2, normal, gradient, steps, _ = model(p, local)
    for _ in range(max_iterations):
        free = ~(squares & (p <= 0.0) & (gradient < 0.0))
        step = np.zeros(p.size)
        matrix = normal[np.ix_(free, free)]
        step[free] = np.linalg.solve(matrix + damping * np.diag(np.diag(matrix)), gradient[free])
        trial = np.where(squares, np.maximum(p + step, 0.0), p + step)
        moved = {}
        for trace, (ids, r, qc, qr) in steps.items():
            change = np.linalg.solve(r, qr - qc @ (trial - p)[ids])
            moved[trace] = local[trace] + np.array([change[3], change[4] if sweep_scatter > 0.0 else 0.0])
        new = model(trial, moved)
        if new[0] < chi2 + 1e-3:
            finished = abs(chi2 - new[0]) < 1e-3
            p, local, (chi2, normal, gradient, steps, _) = trial, moved, new
            damping = 0.0 if damping < 1e-6 else 0.1 * damping
            if finished:
                break
        else:
            damping = max(10.0 * damping, 1e-4)
    else:
        raise RuntimeError("the fit did not converge")
    free = ~(squares & (p <= 0.0))
    covariance = np.zeros_like(normal)
    covariance[np.ix_(free, free)] = np.linalg.inv(normal[np.ix_(free, free)])
    samples = sum(x.size for c in conditions for x, _, _ in c.traces)
    dof = samples - int(free.sum()) + len(block_errors or {}) - 4 * len(local)
    return Fit(names, p, covariance, chi2, dof, model(p, local, keep=True)[4])
