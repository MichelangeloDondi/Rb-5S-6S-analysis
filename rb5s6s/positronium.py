"""The transition 1S-2S of positronium, on which the program is compared with a published simulation and spectrum.

An atom crosses two opposite beams of 486 nm and is excited by one photon of each. A third photon can ionize it. The
coefficients are those of hydrogen (Haas et al., Phys. Rev. A 73, 052501 (2006)) times 8, because the reduced mass of
positronium is half of that of hydrogen. All frequencies are those of the transition in MHz.
"""

from __future__ import annotations

from math import pi

import numpy as np

from .atom import MHZ, Atom, cross
from .constants import C, KB

MASS = 2.0 * 9.109_383_7e-31  # kg
LIFE = 142e-9  # s, the level 1S annihilates. The level 2S lives 8 times longer
FREQUENCY = 1.233_607_222e9  # MHz
#: Two-photon coupling, light shifts of 1S and 2S, and ionization of 2S, in Hz for 1 W/m^2 (hydrogen)
COUPLING, SHIFT_1S, SHIFT_2S, IONIZATION = 3.681_11e-5, -2.678_27e-5, 1.399_27e-4, 1.202_08e-4
ATOM = Atom(1e-6 / (16.0 * pi * LIFE), back=0.0, storage=1e-9, ionization=IONIZATION / (SHIFT_2S - SHIFT_1S))
PATH = 2.6  # a path begins and ends at this number of waists


def light(power: float, waist: float) -> tuple:
    """Light shift and coupling in MHz at the center of two equal beams with the power of one of them in W."""
    intensity = 4.0 * power / (pi * waist**2)
    return 8e-6 * (SHIFT_2S - SHIFT_1S) * intensity, 16e-6 * COUPLING * intensity


def speed(temperature: float) -> float:
    """Most probable speed in m/s."""
    return (2.0 * KB * temperature / MASS) ** 0.5


def doppler(v):
    """Relativistic Doppler shift in MHz of an atom with the speed v. It lowers the frequency of the transition."""
    return -0.5 * FREQUENCY * (v / C) ** 2


def crossing(nu, power, waist, across, share=1.0, with_shift=True, steps=240):
    """Probabilities that an atom leaves the light in 2S and that it is ionized on the way.

    `nu` [paths, detunings] is measured from the frequency of the moving atom. `across` is the speed across the beams
    and `share` the intensity at the closest point over that on the axis, for every path. An atom that would annihilate
    before the closest point is not counted here.
    """
    shift, coupling = light(power, waist)
    across, share = (np.broadcast_to(v, len(nu))[:, None] for v in (np.asarray(across, float), share))
    t = np.linspace(-PATH, PATH, 2 * steps + 1)[:, None, None]
    h = 2.0 * PATH * waist / across / steps
    u = share * np.exp(-2.0 * t**2)
    alive = np.exp(-0.5 * t[::2] * waist / across / LIFE)  # amplitude of 1S, which annihilates during the crossing
    atom = ATOM
    if not with_shift:  # a tiny shift with the full ionization
        atom, shift = Atom(ATOM.width, 0.0, ATOM.storage, ionization=ATOM.ionization * 1e9), 1e-9 * shift
    history = []
    cross(atom, u[1::2] * shift, u[::2] * coupling * alive, nu, h, history)
    up = np.array([np.zeros(nu.shape)] + [state[1] * np.ones(nu.shape) for state in history])
    simpson = np.ones(steps + 1)
    simpson[1:-1:2], simpson[2:-1:2] = 4.0, 2.0
    ionized = MHZ * atom.ionization * shift * h / 3.0 * np.tensordot(simpson, u[::2] * up, 1)
    return up[-1], ionized
