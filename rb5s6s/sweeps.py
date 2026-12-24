"""Simulated sweeps with the noise of a detector and the errors of a laser frequency."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Noise:
    """Variance a^2 + b V + d (dV/dnu)^2 of a sample at the signal V, in volts and MHz.

    The terms are the noise at the background, the shot noise and the fast noise of the laser frequency. The noise at
    the background depends on the height h of the line, a^2 = f0 + f1 h + f2 h^2, because the range of the oscilloscope
    follows the signal. The numbers describe the 32 conditions of 2025 (chapter 8).
    """

    floor: tuple = (1.59e-6, 1.05e-5, 1.47e-5)
    b: float = 8.45e-4
    d: float = 1.07e-3

    def sigma(self, signal, slope=0.0, height=None):
        v = np.maximum(signal, 0.0)
        h = float(np.max(v)) if height is None else height
        a2 = self.floor[0] + self.floor[1] * h + self.floor[2] * h**2
        return np.sqrt(a2 + self.b * v + self.d * slope**2)


def sweeps(
    line,
    count,
    x,
    volts,
    noise: Noise,
    rng,
    reference=0.0,
    background=(0.0, 0.0),
    center=0.0,
    compression=0.0,
    **quantities,
):
    """`count` sweeps of a line of model.py over the detunings x.

    `volts` is the signal for one unit of the line, and `compression` the relative loss of the detector per volt.
    `reference` is the standard deviation of the laser frequency from sweep to sweep. Without a random generator the
    sweeps have no noise and the laser is stable. The noise that belongs to each sample is returned with it.
    """
    out = []
    for k in range(count):
        if k == 0 or rng is not None:
            offset = center + (reference * rng.normal() if rng is not None else 0.0)
            rows = line.evaluate(x - offset, ["line", "detuning"], **quantities)
            signal = volts * rows["line"]
            sigma = noise.sigma(signal, volts * rows["detuning"])
            measured = signal + background[0] + background[1] * x
            measured = measured * (1.0 - compression * measured)
        out.append((x, measured + (sigma * rng.normal(size=x.size) if rng is not None else 0.0), sigma))
    return out
