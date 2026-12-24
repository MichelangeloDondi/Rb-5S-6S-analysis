"""Light shift over two-photon coupling for other lines, from published dipole elements.

At the center of two equal beams the ratio is |delta alpha| / (2 T), with the difference of the polarizabilities and the
two-photon matrix element T in atomic units. It does not depend on the light.
"""

from __future__ import annotations

import math

from .collisions import E_7S_CM, ELEMENTS_7S, LAST_LIKE_5P
from .constants import CM_PER_HARTREE
from .experiment import two_photon_element
from .polarizability import CORE, DELTA_ALPHA, ELEMENTS, P_LEVELS, alpha

#: 5S1/2 - 5D5/2: energy in cm^-1, dipole elements to 5P3/2, and the measured shift of the frequency by 1 mW/mm^2 over
#: the frequency (Martin et al., Phys. Rev. A 100, 023417 (2019), Table I and the measurement)
E_5D_CM, ELEMENTS_5D, SHIFT_5D = 25_703.498, (5.979, 1.999), 2.5e-13
#: 1S - 2S of hydrogen: difference of the polarizabilities at 243 nm and matrix element, as in hydrogen.py
HYDROGEN = -35.63, 7.830


def _sum_over_p(energy_cm, elements, photon):
    """Polarizability of an S level with the energy `energy_cm` for photons of the energy `photon` in atomic units."""
    total = 0.0
    for n, pair in elements.items():
        for level, d in zip(P_LEVELS[n], pair):
            e = (level - energy_cm) / CM_PER_HARTREE
            total += e * d**2 / (e**2 - photon**2) / 3.0
    return total


def rubidium_7s() -> tuple[float, float]:
    """Difference of the polarizabilities and matrix element of 5S - 7S at 760 nm. The sum ends with 8P.

    The products of the two dipole elements have one sign through 5P and 6P and the other through the higher levels.
    """
    photon = 0.5 * E_7S_CM / CM_PER_HARTREE
    upper = _sum_over_p(E_7S_CM, ELEMENTS_7S, photon) + CORE["6S"][0]
    lower = alpha("5S", 2e7 / E_7S_CM)
    element = 0.0
    for n, pair in ELEMENTS_7S.items():
        for k in (0, 1):
            energy = P_LEVELS[n][k] / CM_PER_HARTREE - photon
            element += (1.0 if n <= LAST_LIKE_5P["7S"] else -1.0) * ELEMENTS["5S"][n][k][0] * pair[k] / (6.0 * energy)
    return upper - lower, element


def rubidium_5d() -> tuple[float, float]:
    """The same for 5S1/2 - 5D5/2 at 778 nm, with the measured light shift and the level 5P3/2 alone in between."""
    photon = 0.5 * E_5D_CM / CM_PER_HARTREE
    angles = math.sqrt(1.0 / 6.0) * math.sqrt(1.0 / 10.0)  # 3j symbols of the two steps for m = 1/2
    element = angles * ELEMENTS_5D[0] * ELEMENTS_5D[1] / (P_LEVELS[5][1] / CM_PER_HARTREE - photon)
    square = 1.0e3 / (8.854_187_8e-12 * 2.997_924_58e8) / 5.142_206_7e11**2  # rms field for 1 mW/mm^2
    frequency = E_5D_CM * 2.997_924_58e10
    return SHIFT_5D * frequency / (0.5 * square * 6.579_683_920_5e15), element


def ratios() -> dict:
    """Light shift over coupling for two equal beams, by line."""
    lines = {
        "Rb 5S-6S, 993 nm": (DELTA_ALPHA, two_photon_element()),
        "Rb 5S-7S, 760 nm": rubidium_7s(),
        "Rb 5S-5D, 778 nm": rubidium_5d(),
        "H 1S-2S, 243 nm": HYDROGEN,
    }
    return {name: abs(difference / (2.0 * element)) for name, (difference, element) in lines.items()}
