"""Digital twin of the experiment: simulated campaigns that go through the same analysis as the data.

A simulated trace has the format of a measured one. Its line comes from `rb5s6s.line`, its height and noise are those of
the 2025 conditions (results/line_fits.csv), and its frequency axis carries the errors of the 2025 calibration
(results/sweep_rates.csv). The twin tests that the analysis recovers the injected values, and it predicts the
uncertainty of a campaign before the measurement.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .calibration import sweep_rates
from .campaign import Record, record
from .constants import PEAKS
from .density import density
from .line import Lines, interpolate
from .noise import noise
from .tables import read_table
from .traces import SAMPLES

SAMPLE_MHZ = 0.0425  # spacing of the samples on the transition axis in 2025


@dataclass(frozen=True)
class Setting:
    """One condition of a campaign: its settings, and the height and noise of the line."""

    key: tuple  # (peak, temperature in C, power in mW)
    block: tuple
    height: float  # V
    noise: tuple  # a^2 and b of the noise model
    sweeps: int = 5
    axis_error: float = 0.005
    sweep_scatter: float = 0.0035


@dataclass(frozen=True)
class Truth:
    """True parameters of the simulated atoms and of the simulated laser. The defaults are close to the fit of the 2025
    data."""

    beta: float = 0.0058  # self-broadening coefficient, MHz per 1e12 atoms per cm^3
    offset: float = 0.0  # Lorentzian width at zero density, MHz
    laser: float = 0.6  # FWHM of the laser linewidth on the transition axis, MHz
    light_shift: float = 0.0  # at the center of the focus, MHz per W
    lines: Lines = field(default_factory=Lines)  # the beam


def settings_2025() -> list[Setting]:
    """The 32 conditions of the 2025 campaign."""
    rates = sweep_rates()
    out = []
    for r in read_table("line_fits"):
        peak, temperature, power = str(int(r["peak"])), int(r["temperature_C"]), int(r["power_mW"])
        block = (r["series"], peak, temperature)
        out.append(
            Setting(
                (peak, temperature, power),
                block,
                r["height_V"],
                (r["noise_a2"], r["noise_b"]),
                int(r["traces"]),
                rates[block][1],
                rates[block][2],
            )
        )
    return out


def simulate(settings: list[Setting], truth: Truth, rng: np.random.Generator | None) -> list[Record]:
    """One simulated campaign.

    Without a random generator the traces have no noise and exact axes. The covariance of their fit is the uncertainty
    that the campaign would reach on average.
    """
    x = (np.arange(SAMPLES) - 0.5 * SAMPLES) * SAMPLE_MHZ
    errors = {s.block: 0.0 if rng is None else s.axis_error * rng.normal() for s in settings}
    out = []
    for s in settings:
        peak, temperature, power = s.key
        line = truth.lines(temperature, PEAKS[peak]["isotope"], truth.light_shift * 1e-3 * power)
        profile = line.profile(truth.offset + truth.beta * density(temperature), truth.laser)
        profile = s.height * profile / profile.max()
        if rng is None:
            signal = interpolate(profile, x)
            out.append(
                Record(
                    s.key,
                    s.block,
                    [(x, signal, noise(signal, s.noise))] * s.sweeps,
                    np.array(s.noise),
                    s.axis_error,
                    s.sweep_scatter,
                )
            )
            continue
        sweeps = []
        for _ in range(s.sweeps):
            true_x = x * (1.0 + errors[s.block] + s.sweep_scatter * rng.normal())
            signal = interpolate(profile, true_x)
            sweeps.append((x, signal + noise(signal, s.noise) * rng.normal(size=x.size)))
        out.append(record(s.key, s.block, sweeps, s.axis_error, s.sweep_scatter))
    return out
