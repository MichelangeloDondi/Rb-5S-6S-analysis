"""A laser whose frequency wanders while the sweep crosses the line, as in the sweeps of 2025 (chapter 8).

The error of the frequency grows like a random walk. Its value at the center moves the whole line. What it gains on
the way to the wings makes the line lean to one side, at random from sweep to sweep. The part that is equal on both
sides does this, and it has the same shape as the effect of a bend of the sweep.
"""

from __future__ import annotations

import numpy as np

SIZE = 2.6e-3  # MHz^2 Hz, mean of the sweeps of 2025. The spectrum of the frequency is SIZE / f^2
RATE = 85.0  # MHz/s, rate of these sweeps
REACH = 15.0  # MHz on each side of the line


def growth(size=SIZE, rate=RATE):
    """Variance of the frequency error in MHz^2 that a sweep gains for each MHz."""
    return 2.0 * np.pi**2 * size / rate


def drawn(x, rng, size=SIZE, rate=RATE, center=0.5):
    """A random walk along the detunings `x`, which is zero at the `center` of the line."""
    walk = np.cumsum(rng.normal(size=x.size) * np.sqrt(growth(size, rate) * np.gradient(x)))
    return walk - np.interp(center, x, walk)


def modes(count=1, size=SIZE, rate=RATE, number=8) -> dict:
    """The mean walk of `count` sweeps as deviations of the axis, {name: (function of the detuning, expected size)}.

    They are the independent components of a random walk that starts at the line, on each side of it.
    """
    out = {}
    for name, side in (("up", 1.0), ("down", -1.0)):
        for k in range(number):
            q = (k + 0.5) * np.pi
            shape = lambda x, q=q, side=side: np.sin(q * np.clip(side * np.asarray(x) / REACH, 0.0, 1.0))  # noqa: E731
            out[f"wander {name} {k}"] = shape, np.sqrt(2.0 * growth(size, rate) * REACH / count) / q
    return out


def add_wander(conditions, count, **options) -> dict:
    """Give every condition, the mean of `count` sweeps, its own walk. Returns {name in the fit: expected size}."""
    sizes = {}
    for i, condition in enumerate(conditions):
        condition.axis = dict(condition.axis)
        for name, (shape, size) in modes(count, **options).items():
            condition.axis[name] = shape
            condition.depends[name] = {f"{name} {i}": 1.0}
            sizes[f"{name} {i}"] = size
    return sizes


def leaning(detuning, slope, rate=RATE):
    """Covariance of the signal, for SIZE = 1, by the part of the walk that is equal on both sides of the line.

    `slope` is the derivative of the signal by the detuning, and `detuning` counts from the center.
    """
    far = np.abs(detuning)
    return 0.5 * growth(1.0, rate) * np.minimum(far[:, None], far[None, :]) * np.outer(slope, slope)
