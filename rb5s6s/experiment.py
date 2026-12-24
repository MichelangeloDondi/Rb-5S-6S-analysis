"""The numbers of the experiment: decay of the four components, speed of the atoms, light shift and coupling."""

from __future__ import annotations

from fractions import Fraction
from functools import lru_cache
from math import factorial, pi, sqrt

from .atom import Atom
from .constants import CM_PER_HARTREE, E_6S_CM, EPS0, GAMMA_NAT, HARTREE, KB, MASS, C, H
from .polarizability import DELTA_ALPHA, ELEMENTS, P_LEVELS

FIELD = 5.142_206_747_63e11  # atomic unit of the electric field, V/m
NUCLEAR_SPIN = {85: Fraction(5, 2), 87: Fraction(3, 2)}
#: Lifetimes of 5P1/2 and 5P3/2 in ns (Volz and Schmoranzer 1996).
LIFETIME_5P = (27.70, 26.24)


def six_j(a, b, c, d, e, f) -> float:
    """Wigner 6j symbol, by the formula of Racah."""

    def triangle(x, y, z):
        if z < abs(x - y) or z > x + y or (x + y + z).denominator != 1:
            return 0.0
        return (
            factorial(int(x + y - z))
            * factorial(int(x - y + z))
            * factorial(int(-x + y + z))
            / factorial(int(x + y + z + 1))
        )

    a, b, c, d, e, f = (Fraction(v) for v in (a, b, c, d, e, f))
    weight = triangle(a, b, c) * triangle(a, e, f) * triangle(d, b, f) * triangle(d, e, c)
    if weight == 0.0:
        return 0.0
    low = int(max(a + b + c, a + e + f, d + b + f, d + e + c))
    high = int(min(a + b + d + e, b + c + e + f, c + a + f + d))
    total = 0.0
    for t in range(low, high + 1):
        parts = [t - a - b - c, t - a - e - f, t - d - b - f, t - d - e - c]
        parts += [a + b + d + e - t, b + c + e + f - t, c + a + f + d - t]
        term = 1.0
        for p in parts:
            term *= factorial(int(p))
        total += (-1) ** t * factorial(t + 1) / term
    return sqrt(weight) * total


def decay_to_5p() -> tuple[float, float]:
    """Shares of the decay of 6S that go through 5P1/2 and 5P3/2."""
    rates = [ELEMENTS["6S"][5][k][0] ** 2 * ((E_6S_CM - P_LEVELS[5][k]) / 1e4) ** 3 for k in (0, 1)]
    return rates[0] / sum(rates), rates[1] / sum(rates)


@lru_cache(None)
def back_to_same(isotope: int, F: int) -> float:
    """Share of the decays of 6S(F) through 5P that end in 5S with the same F. The others leave the line."""
    spin, half = NUCLEAR_SPIN[isotope], Fraction(1, 2)
    total = 0.0
    for J, share in zip((half, 3 * half), decay_to_5p()):
        for middle in (spin - J + k for k in range(int(2 * J) + 1)):
            if middle < 0:
                continue
            down = 2 * (2 * middle + 1) * six_j(half, J, 1, middle, F, spin) ** 2
            home = (2 * J + 1) * (2 * F + 1) * six_j(J, half, 1, F, middle, spin) ** 2
            total += share * float(down) * float(home)
    return total


def two_photon_element() -> float:
    """Matrix element of the two-photon transition at the drive wavelength in atomic units.

    The products of the two dipole elements are positive through 5P and negative through the higher P levels.
    """
    photon = 0.5 * E_6S_CM
    total = 0.0
    for n, pair in ELEMENTS["5S"].items():
        for k in (0, 1):
            sign = 1.0 if n == 5 else -1.0
            energy = (P_LEVELS[n][k] - photon) / CM_PER_HARTREE
            total += sign * pair[k][0] * ELEMENTS["6S"][n][k][0] / (6.0 * energy)
    return total


@lru_cache(None)
def component(isotope: int, F: int) -> Atom:
    """The decay of the component F -> F of an isotope."""
    p, q = decay_to_5p()
    return Atom(GAMMA_NAT, back_to_same(isotope, F), (p * LIFETIME_5P[0] + q * LIFETIME_5P[1]) * 1e-9)


def speed(temperature_C: float, isotope: int = 85) -> float:
    """Most probable speed sqrt(2 k T / m) of the vapor in m/s."""
    return sqrt(2.0 * KB * (temperature_C + 273.15) / MASS[isotope])


def transit_rate(waist: float, temperature_C: float, isotope: int = 85) -> float:
    """b = u / (2 pi w) in MHz with the most probable speed u."""
    return speed(temperature_C, isotope) / (2.0 * pi * waist) * 1e-6


def light_shift(power: float, waist: float, retro: float = 0.94, delta_alpha: float = DELTA_ALPHA) -> float:
    """Light shift in MHz at the center of the focus, from both beams, for the power of the forward beam in W.

    A level of polarizability alpha moves by -alpha E^2 / 2 in light of rms field E, with E^2 = I / (eps0 c).
    """
    intensity = 2.0 * power / (pi * waist**2) * (1.0 + retro)
    return -0.5 * delta_alpha * intensity / (EPS0 * C) / FIELD**2 * HARTREE / H * 1e-6


def coupling(power: float, waist: float, retro: float = 0.94, element: float | None = None) -> float:
    """Two-photon Rabi frequency in MHz at the center of the focus, for one photon from each beam."""
    element = two_photon_element() if element is None else element
    intensity = 2.0 * power / (pi * waist**2) * sqrt(retro)
    return 2.0 * intensity / (EPS0 * C) / FIELD**2 * abs(element) * HARTREE / H * 1e-6
