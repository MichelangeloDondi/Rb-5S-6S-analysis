"""Generalized moments of a sweep, read without a fit of a line shape.

A moment is the mean of a function of the distance u from the center of the line, inside a window. The function may be
any real power of |u|, an exponential, a logarithm, a cosine or a sine. `read` gives the moments of one sweep together
with their exact linear response to every sample, so that their covariance follows from the noise of the samples. A
model of the line gives the same moments for its own curve, and a few of them replace the thousand samples of a sweep.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.special import erf

SOFT = 0.2  # MHz, the distance from the center below which the functions of |u| are rounded
EDGE = 0.5  # MHz, the width of the edges of a window
REACH = 12.0  # MHz, half width of the window in which the first moment defines the center
WINGS = (17.0, 23.0)  # MHz, distances from the center between which the background is read
WINDOW = 12.0  # MHz, half width of the window of FOUR


@dataclass(frozen=True)
class Moment:
    """Mean of a function of the distance u from the center, inside a window of half width `window` in MHz.

    kind      function                          reads
    "even"    |u|^p, for any real p             the width, the wings (large p) or the top (negative p)
    "odd"     sign(u) |u|^p, for any real p     the asymmetry
    "log"     ln |u|                            the top and the wings together
    "decay"   exp(-|u| / p)                     the top
    "cos"     cos(2 pi p u), p in µs            mainly the modulus of the Fourier transform
    "sin"     sin(2 pi p u)                     mainly its phase, insensitive to symmetric broadening

    Close to the center |u| stands for sqrt(u^2 + SOFT^2). Without this rounding a fractional or negative power depends
    on where the samples lie, and this dependence would pass for information.
    """

    kind: str
    p: float
    window: float

    def __call__(self, u):
        size = np.sqrt(u**2 + SOFT**2)
        value = {
            "even": lambda: size**self.p,
            "odd": lambda: u * size ** (self.p - 1.0),
            "log": lambda: np.log(size),
            "decay": lambda: np.exp(-size / self.p),
            "cos": lambda: np.cos(2.0 * math.pi * self.p * u),
            "sin": lambda: np.sin(2.0 * math.pi * self.p * u),
        }[self.kind]()
        return value * inside(u, self.window)

    def __str__(self):
        return f"{self.kind} {self.p:g} in {self.window:g} MHz"


#: Four moments that contain nearly all information of the line shape (chapter 11). The cosines follow mainly the
#: modulus of the Fourier transform at three times, which every broadening changes, and the sine its phase, which
#: belongs to the light shift. The times are in microseconds.
FOUR = (*(Moment("cos", t, WINDOW) for t in (0.05, 0.1, 0.2)), Moment("sin", 0.1, WINDOW))


def inside(u, half: float):
    """One inside the half width and zero outside, with smooth edges."""
    return 0.5 * (erf((half - u) / EDGE) + erf((half + u) / EDGE))


@dataclass
class Reading:
    """Center and moments of one sweep, and their linear response to every sample."""

    center: float
    values: np.ndarray
    response: np.ndarray  # rows: center, then the moments. Columns: samples

    def covariance(self, sigma) -> np.ndarray:
        """Covariance of the center and the moments for independent noise of standard deviation `sigma`."""
        return (self.response * np.asarray(sigma) ** 2) @ self.response.T


def read(x, v, moments) -> Reading:
    """Center of one sweep and its generalized moments.

    A straight line through both wings is subtracted. The center is the point about which the first moment vanishes.
    Every moment is divided by the integral of the signal over its own window. The moments therefore depend neither on
    the height nor on the background, nor on the position of the line in the sweep, if the sweep contains both wings.
    """
    base = np.column_stack([np.ones_like(x), x])
    edge = np.r_[0 : x.size // 10, x.size - x.size // 10 : x.size]  # a first background, to find the top above it
    flat = v - base @ np.linalg.lstsq(base[edge], v[edge], rcond=None)[0]
    smooth = max(1, int(0.6 / abs(x[1] - x[0])))
    center = float(x[np.argmax(np.convolve(flat, np.ones(smooth) / smooth, mode="same"))])

    def background(c):
        """Matrix that gives the two coefficients of the straight line through the wings"""
        weight = inside(x - c, WINGS[1]) - inside(x - c, WINGS[0])
        return np.linalg.solve(base.T @ (base * weight[:, None]), (base * weight[:, None]).T)

    def first(c):
        signal = v - base @ (background(c) @ v)
        return float((inside(x - c, REACH) * signal) @ (x - c))

    for _ in range(40):
        slope = (first(center + 1e-3) - first(center - 1e-3)) / 2e-3
        change = -first(center) / slope
        center += change
        if abs(change) < 1e-10:
            break
    line = background(center)
    signal, u = v - base @ (line @ v), x - center

    def values_at(c):
        here = v - base @ (background(c) @ v)
        return np.array([(m(x - c) @ here) / (inside(x - c, m.window) @ here) for m in moments])

    values = values_at(center)
    drift = (values_at(center + 1e-3) - values_at(center - 1e-3)) / 2e-3 if len(moments) else np.zeros(0)
    of_center = inside(u, REACH) * u
    of_center = -(of_center - (of_center @ base) @ line) / slope
    rows = [of_center]
    for m, value, d in zip(moments, values, drift):
        weight = inside(u, m.window)
        row = (m(u) - value * weight) / (weight @ signal)
        rows.append(row - (row @ base) @ line + d * of_center)
    return Reading(center, values, np.array(rows))
