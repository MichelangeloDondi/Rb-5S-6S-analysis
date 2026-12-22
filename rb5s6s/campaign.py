"""A campaign: the traces of all conditions on their frequency axis, and their joint fit.

The measured traces and the traces of the digital twin take the same form here, so both go through the same analysis.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .calibration import sweep_rates
from .constants import PEAKS
from .density import density
from .fit import Condition, Fit, joint_fit
from .line import Lines
from .noise import noise, noise_model, signal_level
from .traces import groups, load_trace

HALF_WINDOW = 18.0  # MHz, the part of a trace that is fitted: 3.4 linewidths on each side of the center


@dataclass
class Record:
    """The sweeps of one condition."""

    key: tuple  # (peak, temperature in C, power in mW)
    block: tuple  # calibration block of the frequency axis
    traces: list  # (frequency in MHz, signal in V, noise in V) of each sweep
    noise: np.ndarray  # coefficients a^2 and b of the noise model
    axis_error: float  # relative error of the frequency axis that is common to the block
    sweep_scatter: float  # relative scatter of the frequency axis from sweep to sweep


def record(key, block, sweeps, axis_error, sweep_scatter) -> Record:
    """Complete the (frequency, signal) arrays of one condition with the noise, which is estimated from them."""
    model = noise_model([v for _, v in sweeps])
    return Record(
        key, block, [(x, v, noise(signal_level(v), model)) for x, v in sweeps], model, axis_error, sweep_scatter
    )


def load_campaign(select=lambda peak, temperature_C, power_mW: True) -> list[Record]:
    """The measured traces of 2025, with the sweep rates of analysis step 1. Needs the raw traces."""
    rates = sweep_rates()
    out = []
    for (series, peak, temperature, power, _), rows in groups("line").items():
        if select(peak, temperature, power):
            block = (series, peak, temperature)
            rate, error, scatter = rates[block]
            sweeps = [(t * rate, v) for t, v in map(load_trace, rows)]
            out.append(record((peak, temperature, power), block, sweeps, error, scatter))
    return out


def fit_campaign(
    records: list[Record],
    lines: Lines,
    density_law: bool = False,
    offset: bool = True,
    one_laser: bool = False,
    half_window: float = HALF_WINDOW,
    light_shift: float = 0.0,
    vapor: str = "alcock",
    warmer: float = 0.0,
    exact_axis: bool = False,
) -> Fit:
    """Fit all sweeps of a campaign with the lines of an assumed beam.

    With `density_law` all conditions share one self-broadening coefficient and, with `offset`, one width at zero
    density. Without it every condition has its own collisional width. With `one_laser` they share the laser linewidth.
    `light_shift` is the shift at the center of the focus in MHz per W, `vapor` the vapor-pressure law and `warmer` an
    offset of the vapor temperature in C.
    """
    prepared = []
    for r in records:
        peak, temperature, power = r.key
        window = []
        for x, v, sigma in r.traces:
            keep = np.abs(x - x[np.argmax(signal_level(v))]) <= half_window
            window.append((x[keep], v[keep], sigma[keep]))
        line = lines(temperature, PEAKS[peak]["isotope"], light_shift * 1e-3 * power)
        prepared.append(Condition(r.key, window, line, density(temperature + warmer, vapor), r.block))
    axis = (
        {}
        if exact_axis
        else {"block_errors": {r.block: r.axis_error for r in records}, "sweep_scatter": records[0].sweep_scatter}
    )
    return joint_fit(prepared, density=density_law, offset=offset, one_laser=one_laser, **axis)


def best_waist(waists_um, chi2) -> tuple[float, float]:
    """The waist of the smallest chi-squared and its standard error, from a cubic through a scan of the waist."""
    curve = np.polynomial.Polynomial.fit(waists_um, chi2, 3)
    slope, curvature = curve.deriv(), curve.deriv(2)
    best = next(x.real for x in slope.roots() if abs(x.imag) < 1e-9 and curvature(x.real) > 0.0)
    return float(best), float(np.sqrt(2.0 / curvature(best)))
