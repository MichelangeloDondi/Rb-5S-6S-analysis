"""AC Stark shift of the 5S -> 6S transition by the drive beam."""

from __future__ import annotations

from .constants import ALPHA_AU, C, EPS0, H, RETRO
from .polarizability import DELTA_ALPHA


def shift(intensity: float, delta_alpha: float = DELTA_ALPHA) -> float:
    """Shift of the transition in MHz at the intensity in W/m^2.

    A level of polarizability alpha shifts by -alpha E^2 / 2, where E is the rms field and E^2 = I / (eps0 c). The
    transition shifts by the difference of its two levels, with delta_alpha = alpha(6S) - alpha(5S) in atomic units.
    """
    return -0.5 * delta_alpha * ALPHA_AU * intensity / (EPS0 * C) / H * 1e-6


def peak_shift(power_W: float, beam, retro: float = RETRO, delta_alpha: float = DELTA_ALPHA) -> float:
    """Shift in MHz at the center of the focus, averaged over the standing wave of the forward and retroreflected
    beams."""
    return shift(power_W * beam.peak_per_watt * (1.0 + retro), delta_alpha)
