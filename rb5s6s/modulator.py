"""Two-photon excitation behind a phase modulator: replicas of the line and their mutual light shifts.

The modulator gives the light the phase beta sin(2 pi f t). Both beams carry it, so the product of the two fields has
the phase 2 beta sin(2 pi f t). The line then appears at all distances k f from its position, with the coupling
J_k(2 beta) times that of the light without modulation. The intensity does not change, so every replica has the light
shift of the full power.
"""

from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.special import jv

from .atom import MHZ, PATH, cross, excitations, rates


def index(beta: float, frequency: float = 0.0, delay: float = 0.0) -> float:
    """Two-photon modulation index. `frequency` in MHz, `delay` of the retroreflected beam in µs."""
    return 2.0 * beta * math.cos(math.pi * frequency * delay)


def push(order: int, coupling: float, both: float, frequency: float, reach: int = 12) -> float:
    """Shift in MHz of the replica at the distance order x frequency by all others, at the center of the focus.

    `coupling` is that without modulation and `both` the two-photon modulation index. When this replica is resonant,
    another one is at the distance d above the resonance. With the coupling W it moves the resonance by - W^2 / (2 d).
    The shift follows the square of the intensity. Neighbors come closer to each other.
    """
    others = [j for j in range(order - reach, order + reach + 1) if j != order]
    return sum((coupling * jv(j, both)) ** 2 / (2.0 * (j - order) * frequency) for j in others)


def meeting(order: int, both: float, frequency: float, sigma: float, reach: int = 12) -> np.ndarray:
    """Weights of the functions G and H of background.meetings for the replica `order`, for the coupling 1 of all
    replicas.

    The light of one beam alone drives an atom with 2 v_z / wavelength = m x frequency near this replica, with half of
    the couplings of the replicas `order` - m and `order` + m. `sigma` is the width of the Doppler background in MHz.
    """
    m = np.array([m for m in range(-reach, reach + 1) if m])
    atoms = np.exp(-0.5 * (m * frequency / sigma) ** 2)
    a, b = 0.5 * jv(order - m, both), 0.5 * jv(order + m, both)
    return np.array([atoms @ (a**2 + b**2), 2.0 * atoms @ (a * b)])


#: Nodes of the direct sums: speeds, distances from the axis, phases of the modulator when the atom arrives
NODES = (22, 12, 6)


def _one_rate(arguments):
    """Part of the line that belongs to one rate x = v / w: in the modulated light, and as a sum of replicas."""
    atom, shift, coupling, both, frequency, transit, nu, x, weight = arguments
    r, r_weights = np.polynomial.legendre.leggauss(NODES[1])
    r, r_weights = 1.1 * (r + 1.0), 1.1 * r_weights
    a = np.exp(-2.0 * r**2)[:, None, None]
    phase = 2.0 * math.pi * np.arange(NODES[2]) / NODES[2]

    def with_steps(n):
        t = np.linspace(-PATH, PATH, 2 * n + 1)[:, None, None, None] / x
        u = a * np.exp(-2.0 * (x * t) ** 2)
        turn = np.exp(-1j * both * np.sin(MHZ * frequency * t[::2] + phase[:, None]))
        return cross(atom, shift * u[1::2], coupling * u[::2] * turn, nu, 2.0 * PATH / x / n).mean(1)

    n = int(max(200, 2.0 * PATH / x * frequency * 1e6 * 50.0))
    modulated = (4.0 * with_steps(2 * n) - with_steps(n)) / 3.0
    copies = 0.0
    a = a[..., 0]
    for k in range(-5, 6):
        moved = push(k, coupling, both, frequency) * a**2
        share = abs(jv(k, both))
        copies = copies + excitations(atom, a * shift, a * share * coupling, x, nu - k * frequency, square=moved)
    y = x / (2.0e6 * math.pi * transit)
    return 4.0 * weight / x * y**3 * math.exp(-(y**2)) * (r_weights @ np.array([modulated, copies]))


def modulated_line(atom, shift, coupling, both, frequency, transit, nu, workers=5):
    """The line of the vapor in the modulated light, and the sum of its replicas on the same paths, at the detunings nu.

    The first solves the Bloch equations with the changing phase of the light. It takes half a minute.
    """
    most = 2.0e6 * math.pi * transit
    x, weights = rates(NODES[0], 0.8 * most, 4.0 * most)
    jobs = [(atom, shift, coupling, both, frequency, transit, np.asarray(nu, float), *v) for v in zip(x, weights)]
    with ProcessPoolExecutor(workers) as pool:
        return sum(pool.map(_one_rate, [job for job in jobs if job[-2] > 0.06 * most]))
