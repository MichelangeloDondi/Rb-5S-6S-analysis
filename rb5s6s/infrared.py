"""Gain of the vapor on the infrared lines 6S-5P along the focus.

6S lives longer than 5P, so an atom of the beam stands on average more often in 6S than in 5P. Such an inversion
amplifies the light at 1324 and 1367 nm, and the excited atoms form a thin pencil along the beam. A strong amplification
would empty 6S faster than the decay and look like a stronger saturation. The program of the line does not contain this.
Here are the exponent of the gain for a plane wave on the axis, the amplification with the diffraction that drives the
light out of the pencil, and the stimulated decays that follow. An experiment should stay below LIMIT.
"""

from __future__ import annotations

import math
from fractions import Fraction

import numpy as np
from scipy.linalg import solve_banded
from scipy.special import j0, jn_zeros

from .atom import MHZ, PATH, cross
from .background import population
from .constants import TAU_6S, WAVELENGTH
from .density import density
from .experiment import NUCLEAR_SPIN, component, decay_to_5p, six_j, speed
from .model import Setting
from .trapped import LEVELS

LINES = {0.5: 1323.9e-9, 1.5: 1366.9e-9}  # wavelengths in m of the decay to 5P1/2 and 5P3/2
LIMIT = 8.0  # exponent up to which stimulated emission changes the decay of 6S by a thousandth or two at most
NU = np.linspace(-500.0, 500.0, 401)  # MHz, frequency of the infrared light


def populations(setting: Setting, z=0.0):
    """Shares of the atoms of the driven level that stand in 6S and in 5P, on the axis and at the top of the line.

    `z` is the distance from the focus in Rayleigh lengths. The mean is over the speeds of the thermal gas.
    """
    atom, wide = component(setting.isotope, setting.F), 1.0 + z**2
    rate = speed(setting.temperature, setting.isotope) / (setting.waist * math.sqrt(wide))
    shift, coupling = setting.shift / wide, setting.coupling / wide
    y, weights = np.polynomial.legendre.leggauss(16)
    y, weights = 1.6 * (y + 1.0), 1.6 * weights
    out = np.zeros(2)
    for speed_, weight in zip(y, weights):
        x = speed_ * rate
        n = int(max(100, PATH / x * MHZ * max(coupling, 3.5) / 0.3)) * 2
        u, history = np.exp(-2.0 * np.linspace(-PATH, PATH, 2 * n + 1) ** 2), []
        cross(atom, u[1::2] * shift, u[::2] * coupling, np.array([0.6 * shift]), 2.0 * PATH / x / n, history)
        _, up, between = history[n // 2 - 1]
        out += 2.0 * speed_ * math.exp(-(speed_**2)) * weight * np.array([up[0], between[0]])
    return out


def gain(setting: Setting, places, j=1.5):
    """Gain on the axis in 1/m on the line to 5P with the angular momentum j, and the density of 6S in 1/m^3.

    Rows belong to the `places`, distances from the focus in Rayleigh lengths, and columns to the frequencies NU.
    """
    wavelength, spin, F = LINES[j], NUCLEAR_SPIN[setting.isotope], setting.F
    part = decay_to_5p()[0 if j == 0.5 else 1]
    doppler = speed(setting.temperature, setting.isotope) / wavelength * 1e-6  # MHz
    atoms = density(setting.temperature) * 1e18 * population(setting.isotope, F)
    rows, excited = np.zeros((len(places), NU.size)), np.zeros(len(places))
    for i, place in enumerate(places):
        up, between = populations(setting, place)
        excited[i] = atoms * up
        for f, level in LEVELS[setting.isotope][1][j].items():
            if abs(f - F) > 1:
                continue
            share = 2 * (2 * f + 1) * six_j(Fraction(1, 2), Fraction(j), 1, f, F, spin) ** 2
            inversion = up - (2 * F + 1) / (2 * f + 1) * between * part * share
            profile = np.exp(-(((NU - level) / doppler) ** 2)) / (math.sqrt(math.pi) * doppler * 1e6)
            rows[i] += wavelength**2 / (8.0 * math.pi) / TAU_6S * part * share * atoms * inversion * profile
    return rows, excited


def rayleigh_length(setting: Setting) -> float:
    return math.pi * setting.waist**2 / WAVELENGTH


def gain_exponent(setting: Setting, j=1.5) -> float:
    """Exponent of the small-signal gain for a plane wave along the axis of the beam."""
    z, weights = np.polynomial.legendre.leggauss(12)
    rows, _ = gain(setting, 4.0 * z[z > 0], j)
    return float((8.0 * weights[z > 0] @ rows).max() * rayleigh_length(setting))  # both sides of the focus


def amplification(step, on_axis, spread, wavelength=LINES[1.5], rings=400, radius=8e-4, beams=40) -> float:
    """Largest factor by which a pencil of excited atoms amplifies the power of light that runs along it.

    `on_axis` holds the gain on the axis in 1/m at places with the distance `step` in m, and `spread` the standard
    deviation of its Gaussian profile across the beam. The paraxial wave equation is solved for enough round beams to
    build every other one. The largest singular value belongs to the best of them. Light beyond `radius` is lost.
    """
    k, d = 2.0 * math.pi / wavelength, radius / rings
    r = (np.arange(rings) + 0.5) * d
    inner, outer = (r - 0.5 * d) / (r * d**2), (r + 0.5 * d) / (r * d**2)
    edge = 2.0e4 * np.clip((r / radius - 0.6) / 0.4, 0.0, 1.0) ** 2  # 1/m
    unit = np.sqrt(2.0 * math.pi * r * d)  # the field times this has the power as its square
    start = j0(np.outer(r, jn_zeros(0, beams)) / (0.6 * radius)) * (r < 0.6 * radius)[:, None] * unit[:, None]
    field = np.linalg.qr(start)[0].astype(complex) / unit[:, None]
    hop = 0.25j * step / k
    for g, s in zip(on_axis, spread):  # Crank-Nicolson
        half = 0.5 * step * (0.5 * g * np.exp(-(r**2) / (2.0 * s**2)) - edge)
        bands = np.zeros((3, rings), complex)
        bands[0, 1:], bands[1], bands[2, :-1] = -hop * outer[:-1], 1.0 + 2.0 * hop / d**2 - half, -hop * inner[1:]
        right = field * (1.0 - 2.0 * hop / d**2 + half)[:, None]
        right[:-1] += hop * outer[:-1, None] * field[1:]
        right[1:] += hop * inner[1:, None] * field[:-1]
        field = solve_banded((1, 1), bands, right)
    return float(np.linalg.svd(field * unit[:, None], compute_uv=False)[0] ** 2)


def stimulated(setting: Setting, j=1.5, reach=3.0, steps=300) -> float:
    """Stimulated over spontaneous decays of 6S along the whole focus, an upper estimate for weak infrared light.

    The spontaneous light that enters the best amplified beam counts for both polarizations and both directions, with
    twice the strength of a complete inversion. A result near one means that the light would empty 6S.
    """
    length = rayleigh_length(setting)
    edges = np.linspace(-reach, reach, steps + 1)
    middle, places = 0.5 * (edges[1:] + edges[:-1]), np.linspace(0.0, reach, 16)
    rows, excited = gain(setting, places, j)
    best = rows.sum(0).argmax()
    # atoms fly on during the life of 6S, which widens the pencil
    flight = speed(setting.temperature, setting.isotope) * TAU_6S
    spread = np.sqrt(setting.waist**2 * (1.0 + middle**2) / 8.0 + flight**2)
    along = lambda values: np.interp(np.abs(middle), places, values)  # noqa: E731
    step = 2.0 * reach * length / steps
    factor = amplification(step, along(rows[:, best]), spread, LINES[j])
    wide = np.count_nonzero(rows.sum(0) > 0.5 * rows.sum(0).max()) * (NU[1] - NU[0]) * 1e6  # Hz
    decays = (along(excited) * 2.0 * math.pi * spread**2).sum() * step / TAU_6S
    return 2.0 * 2.0 * 2.0 * max(factor - 1.0, 0.0) * wide / decays
