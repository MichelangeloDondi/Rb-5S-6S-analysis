"""The transition 1S-2S of hydrogen, on which the program is compared with a published calculation.

The constants are those of Gustafson and Robicheaux, J. Phys. B 54, 185001 (2021). Both beams have the same power.
"""

from __future__ import annotations

from math import pi, sqrt

from .atom import Atom
from .constants import KB
from .experiment import coupling, light_shift

MASS = 1.673_53e-27  # kg
#: The light shifts the line by 1.67 Hz and ionizes the level 2S at 7.57 1/s, for each W/cm^2. No atom returns.
ATOM = Atom(width=8.2 / (2.0 * pi) * 1e-6, back=0.0, storage=1e-9, ionization=7.57 / (2.0 * pi * 1.67))


def setting(power: float, waist: float, temperature: float) -> dict:
    """Light shift, coupling and transit rate in MHz, and the most probable speed in m/s. Temperature in K."""
    speed = sqrt(2.0 * KB * temperature / MASS)
    return {
        "shift": light_shift(power, waist, 1.0, -35.63),
        "coupling": coupling(power, waist, 1.0, 7.830),
        "transit": speed / (2.0 * pi * waist) * 1e-6,
        "speed": speed,
    }
