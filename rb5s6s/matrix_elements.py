"""Dipole matrix elements between 6S and the high nP levels of rubidium, and the 6S continuum.

The elements up to 8P are known from the literature. Those from 9P upward come from the Coulomb approximation: outside
the ionic core the electron moves in a Coulomb field, so its radial function follows from the measured energy alone
(Bates and Damgaard 1949). One factor, the ratio of the literature value to the computed one for 6S-8P, corrects all of
them. The continuum above the ionization limit comes from a model potential of the core (Marinescu et al. 1994).
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from scipy.integrate import quad
from scipy.special import hyperu

from .constants import CM_PER_HARTREE, E_6S_CM

RYDBERG_CM = 109_736.605  # for the mass of rubidium
IONIZATION_CM = 33_690.81  # above the ground state (NIST ASD)
CORE_CUT = 0.02  # a0, inner limit of the radial integrals. Valid for S and P functions


def effective_n(energy_cm: float) -> float:
    """Effective quantum number of a level at `energy_cm` above the ground state."""
    return math.sqrt(RYDBERG_CM / (IONIZATION_CM - energy_cm))


def p_level(n: int, j: float) -> float:
    """Energy of nP_j above the ground state in cm^-1, from the quantum defects (Lorenzen and Niemax 1983)."""
    d0, d2 = (2.6548849, 0.2900) if j == 0.5 else (2.6416737, 0.2950)
    return IONIZATION_CM - RYDBERG_CM / (n - d0 - d2 / (n - d0) ** 2) ** 2


def _whittaker(k, m, z):
    with np.errstate(all="ignore"):
        value = math.exp(-0.5 * z) * z ** (m + 0.5) * float(hyperu(m - k + 0.5, 1.0 + 2.0 * m, z))
    if math.isfinite(value):
        return value
    import mpmath

    return float(mpmath.whitw(k, m, z))


@lru_cache(maxsize=None)
def _norm(nu: float, l: int) -> float:
    return (
        quad(lambda r: _whittaker(nu, l + 0.5, 2.0 * r / nu) ** 2, CORE_CUT, 8.0 * nu**2 + 60.0, limit=400)[0] ** -0.5
    )


def coulomb_element(s_level_cm: float, p_level_cm: float, j: float) -> float:
    """Reduced dipole element <nS||d||n'P_j> in atomic units, in the Coulomb approximation."""
    a, b = effective_n(s_level_cm), effective_n(p_level_cm)
    integral = quad(
        lambda r: _whittaker(a, 0.5, 2.0 * r / a) * r * _whittaker(b, 1.5, 2.0 * r / b),
        CORE_CUT,
        8.0 * max(a, b) ** 2 + 60.0,
        limit=600,
    )[0]
    return math.sqrt((2.0 * j + 1.0) / 3.0) * abs(_norm(a, 0) * _norm(b, 1) * integral)


# --- the continuum, from a model potential ---

_CORE_POLARIZABILITY = 9.0760
_POTENTIAL = {
    0: (3.69628474, 1.64915255, -9.86069196, 0.19579987, 1.66242117),
    1: (4.44088978, 1.92828831, -16.79597770, -0.8163314, 1.50195124),
}
_STEP = 0.005  # of x = sqrt(r), the variable of the integration
_R_MAX = 600.0
_P_DEFECT = 2.648  # quantum defect of the P series at the threshold


def _potential(r, l):
    a1, a2, a3, a4, rc = _POTENTIAL[l]
    charge = 1.0 + 36.0 * np.exp(-a1 * r) - r * (a3 + a4 * r) * np.exp(-a2 * r)
    return -charge / r - _CORE_POLARIZABILITY / (2.0 * r**4) * (1.0 - np.exp(-((r / rc) ** 6)))


def _numerov(energy, l, x, first, second):
    """Integrate the radial equation inward from the two outermost points and return P(r) on the grid x^2."""
    r = x**2
    g = 8.0 * r * (_potential(r, l) + l * (l + 1) / (2.0 * r**2) - energy) + 0.75 / r
    h = _STEP**2 / 12.0
    q = np.zeros_like(x)
    q[0], q[1] = first, second
    for i in range(1, x.size - 1):
        q[i + 1] = (2.0 * q[i] * (1.0 + 5.0 * h * g[i]) - q[i - 1] * (1.0 - h * g[i - 1])) / (1.0 - h * g[i + 1])
        if abs(q[i + 1]) > 1e250:
            q[: i + 2] /= 1e250
    return np.sqrt(x) * q


def _bound(level_cm, l):
    energy = -(IONIZATION_CM - level_cm) / CM_PER_HARTREE
    nu = 1.0 / math.sqrt(-2.0 * energy)
    x = np.arange(0.5, math.sqrt(2.0 * nu * (nu + 15.0)), _STEP)[::-1]
    p = _numerov(energy, l, x, 0.0, 1e-10)
    return x[::-1] ** 2, p[::-1] / math.sqrt(np.trapezoid(p[::-1] ** 2, x[::-1] ** 2))


def _free_p_wave(energy):
    """Energy-normalized P wave above the threshold. Its phase continues the quantum defect of the bound series."""
    x = np.arange(0.5, math.sqrt(_R_MAX), _STEP)[::-1]
    turning = (-1.0 + math.sqrt(1.0 + 4.5 * energy)) / (2.0 * energy)
    grid = np.linspace(turning, _R_MAX, 200_001)
    momentum = np.sqrt(np.maximum(2.0 * (energy + 1.0 / grid) - 2.25 / grid**2, 0.0))
    phase = np.concatenate([[0.0], np.cumsum(0.5 * (momentum[1:] + momentum[:-1]) * np.diff(grid))])
    start = [
        math.sqrt(2.0 / (math.pi * np.interp(r, grid, momentum)))
        * math.sin(np.interp(r, grid, phase) + math.pi / 4.0 + math.pi * _P_DEFECT)
        / math.sqrt(math.sqrt(r))
        for r in x[:2] ** 2
    ]
    return x[::-1] ** 2, _numerov(energy, 1, x, *start)[::-1]


def continuum(photon_cm: float) -> tuple[float, float]:
    """Contribution of the continuum to the polarizability of 6S in atomic units, static and at the photon energy."""
    level = -(IONIZATION_CM - E_6S_CM) / CM_PER_HARTREE
    photon = photon_cm / CM_PER_HARTREE
    r_s, p_s = _bound(E_6S_CM, 0)
    energies = np.concatenate([np.linspace(5e-4, 0.02, 40), np.geomspace(0.021, 6.0, 90)])
    static, dynamic = [], []
    for energy in energies:
        r, p = _free_p_wave(energy)
        radial = np.trapezoid(np.interp(r, r_s, p_s, right=0.0) * r * p, r)
        gap = energy - level
        static.append(2.0 / 3.0 * radial**2 / gap)
        dynamic.append(2.0 / 3.0 * radial**2 * gap / (gap**2 - photon**2))
    return float(np.trapezoid(static, energies)), float(np.trapezoid(dynamic, energies))
