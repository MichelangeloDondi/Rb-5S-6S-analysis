"""Representation of a line by 128 values.

With nu = SCALE tan(theta / 2) the axis of all detunings becomes a circle. On the circle a line times
1 + (nu / SCALE)^2 is smooth and periodic, so its values at 128 evenly spaced angles give the line at every detuning,
its slope, its area and its Fourier transform. No detuning is cut off, and the wings are exact.

Every function takes the values of one line, or of many lines in rows, at the detunings NU.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

SCALE = 4.0  # MHz, half of the nodes lie below this detuning
N = 128


def nodes(n):
    """Detunings in MHz of n evenly spaced angles."""
    return SCALE * np.tan(0.5 * math.pi * (2.0 * (np.arange(n) + 0.5) / n - 1.0))


NU = nodes(N)
FACTOR = 1.0 + (NU / SCALE) ** 2
_M = np.arange(N // 2)
_TO_COEFFICIENTS = np.exp(-2j * np.outer(_M, np.arctan(NU / SCALE))) * (np.where(_M == 0, 1.0, 2.0) / N)[:, None]


def coefficients(values):
    """Coefficients c of the line times FACTOR, which is the real part of the sum of c_m exp(i m theta)."""
    return (np.asarray(values) * FACTOR) @ _TO_COEFFICIENTS.T


def refine(values):
    """Values at NU of a line that is known at the detunings nodes(n) with a smaller n."""
    return np.asarray(values) @ _finer(np.shape(values)[-1])


@lru_cache(None)
def _finer(n):
    """Matrix that turns the values at nodes(n) into those at NU."""
    known, m = nodes(n), np.arange(n // 2)
    basis = np.exp(-2j * np.outer(m, np.arctan(known / SCALE))) * (np.where(m == 0, 1.0, 2.0) / n)[:, None]
    c = np.diag(1.0 + (known / SCALE) ** 2) @ basis.T
    return (c @ np.exp(2j * np.outer(m, np.arctan(NU / SCALE)))).real / FACTOR


def at(values, nu):
    """The line at any detuning in MHz."""
    nu = np.asarray(nu, float)
    z = (1.0 + 1j * nu.ravel() / SCALE) / (1.0 - 1j * nu.ravel() / SCALE)  # exp(i theta)
    powers = np.ones((N // 2, z.size), complex)
    for m in range(1, N // 2):
        powers[m] = powers[m - 1] * z
    c = coefficients(values)
    real = c.real @ powers.real - c.imag @ powers.imag
    return real.reshape(c.shape[:-1] + nu.shape) / (1.0 + (nu / SCALE) ** 2)


def _slope_matrix():
    """Matrix that turns the values at NU into the slopes at NU, in 1/MHz."""
    k = np.arange(N)[:, None] - np.arange(N)[None, :]
    with np.errstate(divide="ignore", invalid="ignore"):
        d = np.where(k == 0, 0.0, 0.5 * (-1.0) ** k / np.tan(math.pi * k / N))  # derivative by the angle
    d = d * (2.0 / SCALE / FACTOR)[:, None]  # derivative by the detuning
    return (d - np.diag(2.0 * NU / SCALE**2 / FACTOR)) * FACTOR[None, :] / FACTOR[:, None]


SLOPE = _slope_matrix()


def slope(values):
    """Derivative of the line by the detuning."""
    return np.asarray(values) @ SLOPE.T


def area(values):
    """Integral of the line over all detunings, in MHz."""
    return math.pi * SCALE * np.mean(np.asarray(values) * FACTOR, axis=-1)


def jitter(values, sigma):
    """The line averaged over a laser frequency that wanders with the standard deviation sigma (MHz, transition axis).

    The laser moves slowly compared with the flight of an atom, so at every moment all atoms see the same detuning.
    """
    return np.asarray(values) if sigma == 0.0 else np.asarray(values) @ _wander(float(sigma))


@lru_cache(20)
def _wander(sigma):
    """Matrix of this average for the values at NU."""
    step = min(0.5 * sigma, 0.4)
    offset = step * np.arange(-math.ceil(8.0 * sigma / step), math.ceil(8.0 * sigma / step) + 1)
    weight = np.exp(-0.5 * (offset / sigma) ** 2)
    return sum(w * at(np.eye(N), NU - x) for x, w in zip(offset, weight / weight.sum()))


def transform(values, t):
    """Fourier transform, the integral of the line times exp(2 pi i nu t), at the times t > 0 in microseconds."""
    x = 4.0 * math.pi * SCALE * np.asarray(t, float)
    c = np.conj(coefficients(values))
    before, now = np.exp(-0.5 * x), np.exp(-0.5 * x) * (1.0 - x)  # Laguerre polynomials of order 0 and 1
    total = c[..., 0, None] * before
    for m in range(1, N // 2):
        total = total + 0.5 * (-1.0) ** m * c[..., m, None] * (now - before)
        before, now = now, ((2 * m + 1 - x) * now - m * before) / (m + 1)
    return math.pi * SCALE * total


def moments(values, width, transit):
    """Mean, variance and third central moment that a line would have without the decay.

    The decay with its `width` gives the line wings that have no finite variance. In the Fourier transform it is the
    factor exp(-pi width t). Without it the logarithm of the transform is a power series in t. The first terms of its
    phase are the mean and the third moment, the first term of its modulus is the variance. `transit` in MHz sets the
    range of times.
    """
    t = 0.45 / (2.0 * math.pi * transit) * 0.5 * (1.0 - np.cos(math.pi * (np.arange(30) + 0.5) / 30))
    f = transform(values, t) / area(values) * np.exp(math.pi * width * t)
    x = 2.0 * math.pi * t
    scale = x.max()
    odd = np.linalg.lstsq((x[:, None] / scale) ** np.arange(1, 14, 2), np.unwrap(np.angle(f)), rcond=None)[0]
    even = np.linalg.lstsq((x[:, None] / scale) ** np.arange(2, 15, 2), np.log(np.abs(f)), rcond=None)[0]
    return float(odd[0] / scale), float(-2.0 * even[0] / scale**2), float(-6.0 * odd[1] / scale**3)
