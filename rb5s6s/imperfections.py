"""The imperfections of the apparatus as quantities of the fit, each with the size that a careful laboratory reaches.

An analysis can ignore an imperfection, which moves its result, or fit it together with everything else. In the second
case its expected size enters as if it had been measured to be zero with this error.
"""

from __future__ import annotations

import numpy as np

from .joint import Condition
from .model import Line

RIPPLES = (5.0, 9.0, 16.0)  # MHz, periods of a ripple of the sweep, close to the width of the line


def _wave(function, period):
    return lambda x: function(2.0 * np.pi * x / period)


#: Deviations of the frequency axis for the value 1: a bend of 1 MHz at 25 MHz from the middle, and ripples of 1 MHz
AXIS = {"bend": lambda x: (x / 25.0) ** 2}
AXIS |= {f"ripple {k} {p:g}": _wave(f, p) for p in RIPPLES for k, f in (("sine", np.sin), ("cosine", np.cos))}

#: Sizes: loss of the detector at the highest signal, relative error of the calculated effect of the trapped light, bend
#: of the sweep and its ripples in MHz, error of the ratio of two powers, drift of the laser between two powers in MHz
SIZES = {"compression": 0.003, "trapped": 0.2, "bend": 0.02, "meter": 0.003, "laser": 0.003}
SIZES |= {name: 0.001 for name in AXIS if name != "bend"}
#: Beams that are not those of the model: share of the power in a halo, square of the distance between the two beams in
#: waists, relative difference of their widths, and square of the relative difference between the two axes of the focus
BEAMS = {"halo": 0.01, "apart": 0.1**2, "wider": 0.03, "oval": 0.1**2}
SIZES |= BEAMS

GROUPS = {
    "detector": ("compression",),
    "bend of the sweep": ("bend",),
    "ripple of the sweep": tuple(n for n in AXIS if n != "bend"),
    "trapped light": ("trapped",),
    "halo of the beam": ("halo",),
    "distance of the two beams": ("apart",),
    "widths of the two beams": ("wider",),
    "oval focus": ("oval",),
    "ratios of the powers": ("meter",),
    "drift of the laser": ("laser",),
}


class OtherBeams(Line):
    """A line and its changes by other beams, `changes` as {name: change for the value 1 of its size in BEAMS}."""

    def __init__(self, setting, changes):
        super().__init__(setting)
        self.changes = changes

    def curves(self, **quantities):
        sizes = {name: quantities.pop(name, 0.0) for name in self.changes}
        found = dict(super().curves(**quantities))
        found["line"] = found["line"] + sum(sizes[name] * change for name, change in self.changes.items())
        return found | self.changes


def add_imperfections(condition: Condition, full_scale: float, own: str, names=tuple(SIZES)) -> Condition:
    """The condition with the imperfections as further quantities, and `full_scale` as the highest signal in V.

    The error of the power meter and the drift of the laser belong to the settings with the same name `own`.
    """
    condition.full_scale = full_scale
    condition.axis = {name: AXIS[name] for name in names if name in AXIS}
    for name in names:
        if name == "meter":
            condition.depends["gain"] = condition.depends["gain"] | {f"meter {own}": 1.0}
        elif name == "laser":
            condition.depends["center"] = condition.depends["center"] | {f"laser {own}": 1.0}
        else:
            condition.depends[name] = {name: 1.0}
    return condition


def size_of(name: str) -> float:
    """Expected size of an imperfection from its name in a fit."""
    return SIZES.get(name) or SIZES.get(name.split()[0], 0.0)


def group_of(name: str) -> str | None:
    return next((g for g, members in GROUPS.items() if name in members or name.split()[0] in members), None)


def budget(names, matrix, wanted="alpha", known=(), sizes=None) -> dict:
    """Error of one quantity from the Fisher matrix of a fit with the imperfections among its parameters.

    "noise" is the error of the noise alone. For each group of imperfections there are two numbers: the shift of the
    result if the fit does not know them, and what they add to the error (in quadrature) if it fits them. "ignored" and
    "fitted" are the total errors of these two ways. `known` names the quantities that are not fitted at all, and
    `sizes` replaces some of the expected sizes.
    """

    def expected(name):
        return (sizes or {}).get(name, size_of(name))

    plain = [i for i, n in enumerate(names) if not expected(n) and n not in known and matrix[i, i] > 0.0]
    faults = [i for i, n in enumerate(names) if expected(n)]
    k = [names[i] for i in plain].index(wanted)
    covariance = np.linalg.inv(matrix[np.ix_(plain, plain)])
    moved = covariance[k] @ matrix[np.ix_(plain, faults)] * [expected(names[i]) for i in faults]

    def fitted(some):
        some = plain + some
        part = matrix[np.ix_(some, some)].copy()
        part[range(len(plain), len(some)), range(len(plain), len(some))] += [
            expected(names[i]) ** -2 for i in some[len(plain) :]
        ]
        return np.linalg.inv(part)[k, k]

    total, out = fitted(faults), {}
    for group in dict.fromkeys(group_of(names[i]) for i in faults):
        inside = [j for j, i in enumerate(faults) if group_of(names[i]) == group]
        rest = [i for j, i in enumerate(faults) if j not in inside]
        out[group] = float(np.sqrt((moved[inside] ** 2).sum())), float(np.sqrt(max(total - fitted(rest), 0.0)))
    noise = float(covariance[k, k])
    return {"noise": noise**0.5, "ignored": float((noise + (moved**2).sum()) ** 0.5), "fitted": float(total**0.5)} | out
