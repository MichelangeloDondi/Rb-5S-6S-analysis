"""Frequency axis of the traces, from the comb of sidebands that the modulator adds to the line.

With the 12.5 MHz modulation on, one sweep shows replicas of the line that are 12.5 MHz apart on the transition axis.
The time between two replicas gives the sweep rate.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares

from .constants import MODULATION_MHZ
from .noise import noise, signal_level
from .tables import read_table

ORDERS = np.arange(-3, 4)  # sidebands in the model
SPACING_MS = (130.0, 165.0)  # search range of the time between neighboring replicas


def comb(t, center, spacing, width):
    """The seven Lorentzian lines of unit height (columns), with a common width, and a linear background.

    The column of a line whose center lies outside the trace is zero.
    """
    positions = center + spacing * ORDERS
    lines = 1.0 / (1.0 + (2.0 * (t[:, None] - positions) / width) ** 2)
    lines[:, (positions < t[0]) | (positions > t[-1])] = 0.0
    return np.column_stack([lines, np.ones_like(t), t - t.mean()])


def fit_comb(t, v, model) -> dict:
    """Fit one calibration trace. The heights and the background are linear, the other three parameters are not."""
    weight = 1.0 / noise(signal_level(v), model)

    def solve(p):
        lines = comb(t, *p)
        heights = np.linalg.lstsq(lines * weight[:, None], v * weight, rcond=None)[0]
        return heights, (lines @ heights - v) * weight

    middle = 0.5 * (t[0] + t[-1])
    start = min(
        ((c, d, 60.0) for d in (143.0, 147.0, 151.0) for c in np.arange(middle - 75.0, middle + 75.0, 15.0)),
        key=lambda p: np.sum(solve(p)[1] ** 2),
    )
    fit = least_squares(
        lambda p: solve(p)[1],
        start,
        x_scale=(10.0, 1.0, 10.0),
        bounds=([t[0], SPACING_MS[0], 20.0], [t[-1], SPACING_MS[1], 120.0]),
    )
    center, spacing, width = fit.x
    error = np.sqrt(np.linalg.inv(fit.jac.T @ fit.jac)[1, 1])
    return {
        "center_ms": center,
        "spacing_ms": spacing,
        "spacing_err_ms": error,
        "width_ms": width,
        "heights": solve(fit.x)[0],
        "chi2_red": 2.0 * fit.cost / (t.size - 12),
    }


def fit_centers(t, v, model, fit: dict, minimum=0.15):
    """Centers of the single lines of the comb and their errors, for the lines higher than `minimum` of the highest."""
    heights = fit["heights"][: ORDERS.size]
    positions = fit["center_ms"] + fit["spacing_ms"] * ORDERS
    use = (heights > minimum * heights.max()) & (positions > t[0] + 30.0) & (positions < t[-1] - 30.0)
    weight = 1.0 / noise(signal_level(v), model)
    background = np.column_stack([np.ones_like(t), t - t.mean()])

    def residual(p):
        lines = np.column_stack([1.0 / (1.0 + (2.0 * (t[:, None] - p[:-1]) / p[-1]) ** 2), background])
        heights = np.linalg.lstsq(lines * weight[:, None], v * weight, rcond=None)[0]
        return (lines @ heights - v) * weight

    start = np.append(positions[use], fit["width_ms"])
    free = least_squares(residual, start, x_scale=10.0, bounds=(start - 30.0, start + 30.0))
    errors = np.sqrt(np.diag(np.linalg.inv(free.jac.T @ free.jac)))
    return ORDERS[use], free.x[:-1], errors[:-1]


def to_rate(spacing_ms):
    """Sweep rate in MHz per ms on the transition axis."""
    return MODULATION_MHZ / spacing_ms


def sweep_rates() -> dict[tuple[str, str, int], tuple[float, float, float]]:
    """For each block (series, peak, temperature) the sweep rate, its relative error and its scatter between sweeps.

    Read from results/sweep_rates.csv, the result of analysis step 1.
    """
    return {
        (r["series"], str(int(r["peak"])), int(r["temperature_C"])): (
            r["rate_mhz_per_ms"],
            r["relative_error"],
            r["sweep_scatter"],
        )
        for r in read_table("sweep_rates")
    }
