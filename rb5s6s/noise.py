"""Noise of a trace as a function of the signal, sigma^2 = a^2 + b V.

The first term is the noise at the baseline and the second the shot noise of the detected light.
"""

from __future__ import annotations

import numpy as np

SMOOTHING = 21  # samples of the running mean that gives the signal level


def running_mean(v, n=SMOOTHING):
    """Mean of the `n` samples centered on each sample, for an odd `n`. The ends of `v` are continued as constants."""
    total = np.cumsum(np.concatenate([[0.0], np.pad(v, n // 2, mode="edge")]))
    return np.round((total[n:] - total[:-n]) / n, 10)  # without the rounding error of the sums


def signal_level(v):
    """Smoothed signal above the baseline, where the baseline is the median of the lowest fifth of the samples."""
    smooth = running_mean(v)
    return smooth - np.median(np.sort(smooth)[: len(smooth) // 5])


def around_line(x, v, half_window) -> np.ndarray:
    """Which samples lie within `half_window` of the highest point of the line, for a rising `x`.

    The highest point must have the whole window on both sides, because a sweep can end on the flank of another line.
    """
    whole = (x - x[0] >= half_window) & (x[-1] - x >= half_window)
    if not whole.any():
        raise ValueError(f"a sweep over {x[-1] - x[0]:.1f} MHz has no window of {half_window:.1f} MHz on both sides")
    return np.abs(x - x[np.argmax(np.where(whole, signal_level(v), -np.inf))]) < half_window


def _level_and_square(traces):
    """Signal level and squared noise of every sample of the repeats of a condition.

    The noise is taken from the second differences (v[i+1] - 2 v[i] + v[i-1]) / sqrt(6), where the line drops out.
    """
    level = np.concatenate([signal_level(v)[1:-1] for v in traces])
    square = np.concatenate([(v[2:] - 2.0 * v[1:-1] + v[:-2]) ** 2 / 6.0 for v in traces])
    return level, square


def noise_model(traces) -> np.ndarray:
    """Coefficients (a^2, b) of the noise of a condition.

    The squared noise is fitted against the signal level with weights that follow from the fit itself. Samples beyond
    five standard deviations are left out.
    """
    level, square = _level_and_square(traces)
    design = np.column_stack([np.ones_like(level), np.maximum(level, 0.0)])
    variance = np.full(level.size, 2.2 * np.median(square))  # the median of a squared Gaussian variable is 0.455
    for _ in range(12):
        keep = square < 25.0 * variance
        weighted = design[keep] / variance[keep, None]
        coefficients = np.linalg.lstsq(weighted, square[keep] / variance[keep], rcond=None)[0]
        coefficients = np.maximum(coefficients, [0.1 * np.median(square), 0.0])
        variance = design @ coefficients
    return coefficients


def noise_against_signal(traces, bins=10) -> tuple[np.ndarray, np.ndarray]:
    """Mean signal level and variance of the noise in bins with equal numbers of samples."""
    level, square = _level_and_square(traces)
    order = np.array_split(np.argsort(level, kind="stable"), bins)
    return np.array([level[i].mean() for i in order]), np.array([square[i].mean() for i in order])


def noise(level, model):
    """Standard deviation of a sample at the given signal level."""
    return np.sqrt(model[0] + model[1] * np.maximum(level, 0.0))


def correlation_time(residuals, max_lag=50) -> float:
    """Integrated correlation time of a residual series in samples. It is one for independent samples."""
    r = residuals - residuals.mean()
    tau = 1.0
    for lag in range(1, max_lag):
        rho = float(r[:-lag] @ r[lag:] / (r @ r))
        if rho < 0.05:
            break
        tau += 2.0 * rho
    return tau
