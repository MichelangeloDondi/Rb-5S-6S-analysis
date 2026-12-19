"""Windowed, self-centered moments of a line, converged to a tolerance and computed on the
pedestal-subtracted trace.
"""
from __future__ import annotations

from typing import Dict, Optional, Tuple, Union

import numpy as np

from ._compat import trapezoid

__all__ = ["wing_baseline", "linear_baseline", "windowed_moments"]


def linear_baseline(grid: np.ndarray, y: np.ndarray, strip_a, strip_b) -> np.ndarray:
    """Straight line through the medians of two strips of the trace, each given as (lo, hi) in the
    grid's units, evaluated on the whole grid.
    """
    grid = np.asarray(grid, dtype=float); y = np.asarray(y, dtype=float)
    xs, ys = [], []
    for lo, hi in (strip_a, strip_b):
        m = (grid >= lo) & (grid <= hi)
        if not m.any():
            raise ValueError(f"linear_baseline: the strip ({lo}, {hi}) holds no grid point")
        xs.append(float(np.median(grid[m]))); ys.append(float(np.median(y[m])))
    slope = (ys[1] - ys[0]) / (xs[1] - xs[0])
    return ys[0] + slope * (grid - xs[0])


def wing_baseline(grid: np.ndarray, y: np.ndarray, fraction: float = 0.1) -> float:
    """Median of the trace over the outer `fraction` of the grid on each side.

    This pedestal estimate is not moved by a line, a noise realization or a modulation tooth
    inside the body of the scan.
    """
    grid = np.asarray(grid, dtype=float)
    span = grid.max() - grid.min()
    wings = (grid <= grid.min() + fraction * span) | (grid >= grid.max() - fraction * span)
    return float(np.median(np.asarray(y, dtype=float)[wings]))


def _centered_window_moments(grid: np.ndarray, y: np.ndarray, half_width: float, top: int, *,
                            baseline: Union[str, float, None] = "wings", n_points: int = 4001,
                            tol: float = 1e-7, max_passes: int = 400,
                            center0: Optional[float] = None) -> Tuple[Optional[np.ndarray], Dict[str, float]]:
    """Quadrature behind `windowed_moments`.

    Recenters the window on its own first moment by fixed-point iteration, then returns the
    central moments mu_1..mu_top (mu_1 ~ 0 by construction) of the normalized trace inside it.
    """
    grid = np.asarray(grid, dtype=float)
    y = np.asarray(y, dtype=float)
    if isinstance(baseline, str) and baseline == "wings":
        b = wing_baseline(grid, y)
    elif baseline is None:
        b = 0.0
    elif isinstance(baseline, (tuple, list)) and len(baseline) == 3 and baseline[0] == "linear":
        line = linear_baseline(grid, y, baseline[1], baseline[2])
        y = y - line
        b = float(np.median(line))
        line = None
        baseline = "applied"
    else:
        b = float(baseline)
    if baseline != "applied":
        y = y - b
    w = float(half_width)
    c = float(center0) if center0 is not None else float(grid[np.argmax(y)])
    converged = False
    passes = 0

    def _outside(center: float) -> bool:
        """True when the window would reach past the trace."""
        return (center - w) < grid[0] or (center + w) > grid[-1]

    if _outside(c):
        return None, {"center": c, "passes": 0.0, "converged": 0.0,
                      "baseline": b, "in_span": 0.0}
    for passes in range(1, max_passes + 1):
        g = np.linspace(c - w, c + w, n_points)
        yy = np.interp(g, grid, y)
        s = trapezoid(yy, g)
        if s <= 0:
            return None, {"center": c, "passes": float(passes), "converged": 0.0, "baseline": b}
        c_new = trapezoid(g * yy, g) / s
        moved = abs(c_new - c)
        c = c_new
        if _outside(c):
            # the centering drifted until the window left the trace
            return None, {"center": c, "passes": float(passes),
                          "converged": 0.0, "baseline": b, "in_span": 0.0}
        if moved < tol:
            converged = True
            break
    g = np.linspace(c - w, c + w, n_points)
    yy = np.interp(g, grid, y)
    s = trapezoid(yy, g)
    if s <= 0:
        return None, {"center": c, "passes": float(passes), "converged": 0.0, "baseline": b}
    yy = yy / s
    m1 = trapezoid(g * yy, g)
    mu = np.array([trapezoid((g - m1) ** k * yy, g) for k in range(1, top + 1)])
    return mu, {"center": c, "passes": float(passes),
                "converged": 1.0 if converged else 0.0, "baseline": b,
                "in_span": 1.0}


def windowed_moments(grid: np.ndarray, y: np.ndarray, half_width: float, orders=(3, 5, 7), *,
                     baseline: Union[str, float, None] = "wings", n_points: int = 4001,
                     tol: float = 1e-7, max_passes: int = 400,
                     center0: Optional[float] = None) -> Tuple[Dict[int, float], Dict[str, float]]:
    """Central moments mu_n of the windowed trace for the requested integer orders.

    See `_centered_window_moments` for the window, the baseline conventions and the convergence
    report. A window whose integral is not positive returns NaN for every order.
    """
    for o in orders:
        if float(o) != int(o):
            raise ValueError(
                f"windowed_moments: order {o!r} is not an integer. This function selects mu_n, a "
                "central moment, from an array built at integer orders only. A fractional "
                "order needs E|nu|^x (even x) or E[sign(nu) |nu|^x] (odd x), built and "
                "validated separately; rounding to the nearest integer is not valid.")
    orders = tuple(int(o) for o in orders)
    nan = {o: float("nan") for o in orders}
    top = max(orders)
    mu, info = _centered_window_moments(grid, y, half_width, top, baseline=baseline,
                                       n_points=n_points, tol=tol, max_passes=max_passes,
                                       center0=center0)
    if mu is None:
        return nan, info
    values = {o: float(mu[o - 1]) for o in orders}
    return values, info
