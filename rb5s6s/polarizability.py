"""Scalar polarizabilities of 5S and 6S at any wavelength, and the wavelengths at which they are equal.

The polarizability of a level is a sum over the transitions to the P levels,

    alpha(omega) = 1/3 sum_n  E_n d_n^2 / (E_n^2 - omega^2)  +  core,

in atomic units, where E_n is the transition energy and d_n the reduced dipole element. A level of positive
polarizability shifts to lower energy in the light.

Sources of the dipole elements. 5S: Volz and Schmoranzer (1996), Herold et al. (2012), Leonard et al. (2015). 6S up to
8P: Safronova and Safronova (2011). 6S from 9P upward: `matrix_elements.py`.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import brentq

from .constants import CM_PER_HARTREE, E_6S_CM, WAVELENGTH

WAVELENGTH_NM = WAVELENGTH * 1e9  # of the drive, 993.418 nm

#: Energy of nP1/2 and nP3/2 above the ground state in cm^-1 (NIST ASD), reduced dipole element and its error in a.u.
P_LEVELS = {
    5: (12578.950, 12816.545),
    6: (23715.081, 23792.591),
    7: (27835.02, 27870.11),
    8: (29834.94, 29853.79),
    9: (30958.91, 30970.19),
    10: (31653.85, 31661.16),
    11: (32113.55, 32118.52),
    12: (32433.50, 32437.04),
}
ELEMENTS = {
    "5S": {
        5: ((4.231, 0.003), (5.978, 0.005)),
        6: ((0.3236, 0.0009), (0.5230, 0.0008)),
        7: ((0.1154, 0.0081), (0.202, 0.011)),
        8: ((0.0598, 0.0057), (0.1110, 0.0074)),
        9: ((0.037, 0.003), (0.073, 0.005)),
        10: ((0.026, 0.002), (0.053, 0.004)),
        11: ((0.020, 0.001), (0.040, 0.003)),
        12: ((0.016, 0.001), (0.033, 0.002)),
    },
    "6S": {
        5: ((4.1462, 0.0082), (6.048, 0.013)),
        6: ((9.720, 0.025), (13.645, 0.036)),
        7: ((0.992, 0.018), (1.540, 0.025)),
        8: ((0.3936, 0.0054), (0.6285, 0.0096)),
        9: ((0.231, 0.010), (0.371, 0.016)),
        10: ((0.158, 0.007), (0.256, 0.011)),
        11: ((0.117, 0.005), (0.192, 0.008)),
        12: ((0.092, 0.004), (0.152, 0.007)),
    },
}
LEVEL_CM = {"5S": 0.0, "6S": E_6S_CM}
CORE = {"5S": (8.709, 0.093), "6S": (9.076, 0.5)}  # polarizability of the ionic core and its error
#: The P levels above 12P with the continuum, as one line: its static contribution, the error of it, and its energy.
REST = {"5S": (0.097, 0.097, 33690.81), "6S": (1.34, 0.32, 14196.0)}


def _transitions(state: str):
    """Transition energies in atomic units, dipole elements and their errors, with one row per fine-structure pair."""
    energies = np.array([P_LEVELS[n] for n in ELEMENTS[state]])
    values = np.array(list(ELEMENTS[state].values()))
    return (energies - LEVEL_CM[state]) / CM_PER_HARTREE, values[..., 0], values[..., 1]


def alpha(
    state: str,
    wavelength_nm: float = WAVELENGTH_NM,
    draw: np.random.Generator | None = None,
    pairs_together: bool = True,
) -> float:
    """Polarizability of "5S" or "6S" in atomic units. A wavelength of infinity gives the static value.

    With a random generator every input is drawn from its error. The two elements of a fine-structure pair come from the
    same measurement or calculation, and `pairs_together` lets their errors move together.
    """
    omega = 1e7 / wavelength_nm / CM_PER_HARTREE
    energy, element, error = _transitions(state)
    core, rest = CORE[state][0], REST[state][0]
    if draw is not None:
        element = element + error * draw.normal(size=(len(element), 1 if pairs_together else 2))
        core += CORE[state][1] * draw.normal()
        rest += REST[state][1] * draw.normal()
    total = np.sum(energy * element**2 / (energy**2 - omega**2)) / 3.0
    top = REST[state][2] / CM_PER_HARTREE
    return float(total + core + rest * top**2 / (top**2 - omega**2))


def contributions(state: str, wavelength_nm: float = WAVELENGTH_NM) -> dict[str, float]:
    """The parts of `alpha`: the transitions to each P level, the levels above 12P with the continuum, and the core."""
    omega = 1e7 / wavelength_nm / CM_PER_HARTREE
    energy, element, _ = _transitions(state)
    terms = np.sum(energy * element**2 / (energy**2 - omega**2), axis=1) / 3.0
    top = REST[state][2] / CM_PER_HARTREE
    return {
        **{f"{n}P": float(x) for n, x in zip(ELEMENTS[state], terms)},
        "above 12P": REST[state][0] * top**2 / (top**2 - omega**2),
        "core": CORE[state][0],
    }


def delta_alpha(wavelength_nm: float = WAVELENGTH_NM, seed: int | None = None, pairs_together: bool = True) -> float:
    """alpha(6S) - alpha(5S) in atomic units. With a seed the inputs are drawn, and equal seeds give equal inputs."""
    draws = (None, None) if seed is None else (np.random.default_rng((seed, 0)), np.random.default_rng((seed, 1)))
    return alpha("6S", wavelength_nm, draws[0], pairs_together) - alpha("5S", wavelength_nm, draws[1], pairs_together)


DELTA_ALPHA = delta_alpha()  # at the drive wavelength, -1132 atomic units


#: Search windows of the three magic wavelengths in nm. They lie between the resonances 6S-7P (1292.4 and 1298.3 nm)
#: and 6S-5P (1323.9 and 1366.9 nm).
MAGIC_WINDOWS = ((1150.0, 1275.0), (1280.0, 1292.0), (1326.0, 1364.0))


def magic_wavelengths(seed: int | None = None, pairs_together: bool = True) -> list[float]:
    """Wavelengths in nm at which the light shifts 5S and 6S equally, for linearly polarized light."""
    return [brentq(lambda x: delta_alpha(x, seed, pairs_together), a, b, xtol=1e-6) for a, b in MAGIC_WINDOWS]
