"""What an experiment can tell: the errors of all quantities for a set of settings, before any data exist."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .collisions import self_broadening
from .density import density
from .joint import Condition, JointFit
from .model import Copies, Line, Setting
from .reference import SAMPLES, STABILITY, STEP, volts
from .sweeps import Noise, sweeps

#: The quantities of the experiment and their values: polarizability, intensity, waist and detected length over the
#: values of the setting, self-broadening coefficient in kHz per 1e12 cm^-3 at 130 °C, width of foreign gas and of fast
#: laser noise in MHz, variance of the slow laser noise in MHz^2, and frequency of the line without light in MHz
QUANTITIES = {
    "alpha": 1.0,
    "gain": 1.0,
    "waist": 1.0,
    "length": 1.0,
    "beta": self_broadening(130.0)["value"],
    "gas": 0.05,
    "sigma2": 0.37**2,
    "zero": 0.0,
}
COPIES = 3  # copies on each side of the line that a fit distinguishes


def copies(index: float) -> dict:
    """The coupling of every copy behind a modulator as a parameter of its own, for Condition.depends.

    A real modulator does not follow the Bessel functions exactly (chapter 6). The value 1 stands for these functions.
    """
    return {f"share:{k}": {f"copy {k:+d} at {index:.3g}": 1.0} for k in range(-COPIES, COPIES + 1) if k}


def first_values(conditions) -> dict:
    """First values of all parameters of the conditions: those of QUANTITIES, and 1 for every other one."""
    names = dict.fromkeys(name for c in conditions for d in c.depends.values() for name in d)
    return {name: QUANTITIES.get(name, 1.0) for name in names}


@dataclass(frozen=True)
class Run:
    """Sweeps of one setting: how many, and the modulation index of the pair of photons if there is a modulator.

    The power meter gives the ratios of the powers. With `metered` set to False the intensity of the run is a quantity
    of its own. `passed` is the share of the light that a gray filter lets through to the detector.
    """

    setting: Setting
    count: float
    index: float = 0.0
    frequency: float = 40.0
    metered: bool = True
    passed: float = 1.0

    @property
    def gain(self) -> str:
        return "gain" if self.metered else f"gain at {1e3 * self.setting.power:.0f} mW"

    def condition(self, stable: bool, quantities: dict | None = None) -> Condition:
        """The mean of all sweeps without noise, made with `quantities` in place of the values of QUANTITIES."""
        s, true = self.setting, QUANTITIES | (quantities or {})
        n, reach = density(s.temperature), 3 if self.index else 0
        line = Copies(s, self.frequency, 4) if self.index else Line(s)
        x = np.arange(-reach * self.frequency - 25.0, reach * self.frequency + 25.0, STEP)
        grown = 1e-3 * n * ((s.temperature + 273.15) / 403.15) ** 0.3
        depends = {name: {name: 1.0} for name in ("alpha", "waist", "length", "sigma2")} | {"gain": {self.gain: 1.0}}
        depends |= {"lorentz": {"beta": grown, "gas": 1.0}, "center": {"zero": 1.0}}
        depends |= copies(self.index) if self.index else {}
        fixed = {"index": self.index} if self.index else {}
        here = {q: sum(f * true.get(p, 1.0) for p, f in d.items()) for q, d in depends.items() if q != "center"} | fixed
        nu, signal, noise = sweeps(line, 1, x, self.passed * volts(s), Noise(), None, **here)[0]
        each = noise / (self.count * SAMPLES * STEP) ** 0.5
        laser = STABILITY / self.count**0.5 if stable else np.inf
        return Condition(line, [(nu, signal, each)], depends, fixed, reference=laser)

    def time(self) -> float:
        """Range of all sweeps together in MHz, which is proportional to the time."""
        return self.count * (50.0 + (6.0 * self.frequency if self.index else 0.0))


def information(runs, stable=True) -> tuple[list, np.ndarray]:
    """Names of the quantities and their Fisher matrix, with heights, backgrounds and centers fitted along."""
    conditions = [run.condition(stable) for run in runs]
    fit = JointFit(conditions, first_values(conditions))
    return fit.names, fit.information()


def errors(matrix, names, known=(), shared=None) -> dict:
    """Standard error of every quantity when all others are fitted too, except those that are `known`.

    It is infinite for a quantity that the sweeps cannot tell from others. `shared` is the covariance of the gradient
    by a noise that the fit does not know, as JointFit.by_slow_noise returns it.
    """
    free = [i for i, name in enumerate(names) if name not in known and matrix[i, i] > 0.0]
    part = matrix[np.ix_(free, free)]
    scale = np.sqrt(np.diag(part))
    values, vectors = np.linalg.eigh(part / np.outer(scale, scale))
    lost = values < 1e-9 * values[-1]
    variance = (vectors[:, ~lost] ** 2 / values[~lost]).sum(1) / scale**2
    if shared is not None:
        inverse = (vectors[:, ~lost] / values[~lost]) @ vectors[:, ~lost].T / np.outer(scale, scale)
        variance = variance + np.diag(inverse @ shared[np.ix_(free, free)] @ inverse)
    variance[(vectors[:, lost] ** 2).sum(1) > 1e-6] = np.inf
    out = {name: np.inf for name in names if name not in known}
    return out | {names[i]: float(np.sqrt(variance[k])) for k, i in enumerate(free)}
