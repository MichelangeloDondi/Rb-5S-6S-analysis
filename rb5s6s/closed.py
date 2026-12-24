"""Closed formulas for a weak drive in a thin slice of a Gaussian beam. The chapters check the calculation with them."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy.optimize import brentq


@lru_cache(None)
def _quadrature(panels=120, n=32):
    """Nodes and weights between 0 and 1, for functions with up to two thousand oscillations."""
    x, w = np.polynomial.legendre.leggauss(n)
    start = np.arange(panels)[:, None]
    return ((start + 0.5 * (x + 1.0)) / panels).ravel(), np.tile(0.5 * w / panels, panels)


def transit_line(nu, transit, width):
    """Line exp(-|nu| / b) / (2 b) of the crossing atoms, seen through the natural width. All in MHz, unit area.

    Its Fourier transform is the product exp(-pi width |t|) / (1 + (2 pi b t)^2).
    """
    top = 36.0 / (math.pi * width)
    t, w = (top * v for v in _quadrature())
    transform = np.exp(-math.pi * width * t) / (1.0 + (2.0 * math.pi * transit * t) ** 2)
    return 2.0 * np.cos(2.0 * math.pi * np.multiply.outer(nu, t)) @ (w * transform)


def transit_width(transit, width):
    """Full width at half maximum of the same line in MHz."""
    half = 0.5 * transit_line(0.0, transit, width)
    return 2.0 * brentq(lambda nu: transit_line(nu, transit, width) - half, 0.0, width + 3.0 * transit)


def moments(shift, transit):
    """Mean, variance and third central moment of the line of the crossing atoms, before the natural width."""
    third = 4.0 / 9.0 * shift * transit**2 - shift**3 / 135.0
    return 2.0 / 3.0 * shift, 2.0 * transit**2 + shift**2 / 18.0, third
