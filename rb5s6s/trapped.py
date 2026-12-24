"""The light of the decay that stays in the vapor, and what it does to the line.

An atom that decays from 6S through 5P emits a photon at 795 or 780 nm. At 130 °C another atom absorbs it after some
ten micrometers, and it is emitted and absorbed again many times. Every absorption can move an atom from the driven
ground level to the other one, or back. Around the beam the first case is more frequent, so the driven level loses
atoms in proportion to the signal itself. This looks like a stronger saturation.

`follow` sends photons through the vapor and counts the atoms that the driven level loses at every distance from the
axis. `TrappedLight` holds the result as a sum of Gaussians, together with the answer of one atom to such a loss, and
gives the change of a line. `python -m rb5s6s.trapped` repeats both tables in half an hour.
"""

from __future__ import annotations

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np
from numpy.polynomial.chebyshev import chebvander
from scipy.special import wofz

from .atom import MHZ, PATH, chebyshev, cross
from .background import COMPONENTS, HALF, _chebyshev, population
from .constants import KB, MASS, TAU_6S
from .density import density
from .experiment import LIFETIME_5P, NUCLEAR_SPIN, component, decay_to_5p, six_j, speed
from .spectrum import nodes, refine

TABLE = Path(__file__).resolve().parent / "trapped_light.npz"
#: The two lines 5S-5P by the angular momentum J of 5P: wavelength in m, natural width in MHz, and shift of 87Rb in MHz
D_LINES = {0.5: (794.979e-9, 5.7500, 77.583), 1.5: (780.241e-9, 6.0666, 78.095)}
#: Hyperfine levels in MHz from their center of gravity (Steck), by F: the ground level, and 5P by its J
LEVELS = {
    85: (
        {2: -1770.844, 3: 1264.889},
        {0.5: {2: -210.923, 3: 150.659}, 1.5: {1: -113.208, 2: -83.835, 3: -20.435, 4: 100.205}},
    ),
    87: (
        {1: -4271.677, 2: 2563.006},
        {0.5: {1: -510.410, 2: 306.246}, 1.5: {0: -302.074, 1: -229.852, 2: -72.911, 3: 193.741}},
    ),
}
FAR = 1.5e-3  # m from the axis, where gains and losses are equal and a photon is given up
RINGS = np.concatenate([[0.0], np.geomspace(4e-6, FAR, 44)])  # m, edges of the rings in which atoms are counted
#: Radii of the Gaussians exp(-2 r^2 / (s w)^2) that describe the loss, over the radius w of the beam
RADII = np.array([0.9, 1.6, 3.0, 6.0, 14.0])
TEMPERATURES, WAISTS = (60.0, 75.0, 90.0, 105.0, 120.0, 135.0, 150.0), (20.0, 32.0, 50.0, 80.0)  # °C, µm


def share(j_low, f_low, j_up, f_up, spin) -> float:
    """Share of the decays of the level (j_up, f_up) that end in (j_low, f_low), of all that end in j_low."""
    if abs(f_up - f_low) > 1 or f_up == f_low == 0:
        return 0.0
    return (2 * f_low + 1) * (2 * float(j_up) + 1) * six_j(j_low, j_up, 1, f_up, f_low, spin) ** 2


@lru_cache(None)
def _transitions():
    """All transitions 5S(F) - 5P(J, F') of both isotopes, as a dictionary of arrays."""
    rows = []
    for isotope, (ground, excited) in LEVELS.items():
        for j, (wavelength, width, shift) in D_LINES.items():
            for f, low in ground.items():
                for f_up, up in excited[j].items():
                    s = share(Fraction(1, 2), f, Fraction(j), f_up, NUCLEAR_SPIN[isotope])
                    if s:
                        strength = wavelength**2 / (8 * math.pi) * (2 * f_up + 1) / (2 * f + 1) * MHZ * width * s
                        strength *= population(isotope, f)
                        place = up - low + (shift if isotope == 87 else 0.0)
                        rows.append((isotope, j, f, f_up, s, place, wavelength, width, strength))
    names = ("isotope", "j", "f", "f_up", "share", "place", "wavelength", "width", "strength")
    return dict(zip(names, np.array(rows).T))


def absorption_length(temperature_C: float) -> float:
    """Shortest mean path in m of a photon at 780 nm, at the frequency at which the vapor absorbs most."""
    t, nu = _transitions(), np.linspace(-3000.0, 3000.0, 2001)
    total = 0.0
    for i in np.flatnonzero(t["j"] == 1.5):
        doppler = speed(temperature_C, int(t["isotope"][i])) / t["wavelength"][i] * 1e-6
        profile = wofz((nu - t["place"][i] + 0.5j * t["width"][i]) / doppler).real
        total = total + density(temperature_C) * 1e12 * t["strength"][i] * profile / (math.sqrt(math.pi) * doppler)
    return float(1.0 / total.max())


def follow(isotope: int, F: int, temperature_C: float, waist: float, photons: int, seed: int = 0, moving=True):
    """Atoms that leave the driven level by trapped light, in the rings RINGS.

    The result is their number for each excitation of 6S and each area waist^2, and its standard error. Atoms that come
    back into the driven level count as negative. `moving` is False for atoms that stay where they are while they decay.
    """
    rng, t = np.random.default_rng(seed), _transitions()
    n = density(temperature_C) * 1e18
    thermal = {i: math.sqrt(KB * (temperature_C + 273.15) / MASS[i]) for i in (85, 87)}  # m/s in one direction
    sigma = np.where(t["isotope"] == 85, thermal[85], thermal[87])
    doppler = math.sqrt(2.0) * sigma / t["wavelength"] * 1e-6  # MHz
    peak = n * t["strength"] / (math.sqrt(math.pi) * doppler * 1e6)

    def absorption(nu, j):
        """1/m, for every photon and every transition of its line"""
        k = np.zeros((nu.size, peak.size))
        for i in range(peak.size):
            m = j == t["j"][i]
            k[m, i] = peak[i] * wofz((nu[m] - t["place"][i] + 0.5j * t["width"][i]) / doppler[i]).real
        return k

    def emission(key):
        """Transition on which each atom emits, for the index `key` of the transition that excited it."""
        out = np.empty(key.size, int)
        for k in np.unique(key):
            same = (t["isotope"] == t["isotope"][k]) & (t["j"] == t["j"][k]) & (t["f_up"] == t["f_up"][k])
            ways = np.flatnonzero(same)
            m = key == k
            out[m] = rng.choice(ways, size=int(m.sum()), p=t["share"][ways] / t["share"][ways].sum())
        return out

    # the excitations of the beam, and the decay from 6S to the levels of 5P
    r = waist * np.sqrt(-np.log(rng.random(photons)) / 4.0)
    x, y = r, np.zeros(photons)
    ways, weights = [], []
    for j, part in zip(D_LINES, decay_to_5p()):
        for f_up in LEVELS[isotope][1][j]:
            w = part * _down(isotope, F, j, f_up)
            if w:
                ways.append(int(np.flatnonzero((t["isotope"] == isotope) & (t["j"] == j) & (t["f_up"] == f_up))[0]))
                weights.append(w)
    excited = rng.choice(ways, size=photons, p=np.array(weights) / sum(weights))
    v = rng.normal(size=(photons, 3)) * thermal[isotope]
    time = rng.exponential(TAU_6S, photons)
    batch = np.arange(photons) % 20  # for the errors
    counts = np.zeros((20, RINGS.size - 1))
    home = (t["isotope"] == isotope) & (t["f"] == F)  # transitions of the driven level
    back = np.zeros(peak.size)  # share of the decays that return to it, by the transition that excited the atom
    for k in np.flatnonzero(t["isotope"] == isotope):
        back[k] = t["share"][home & (t["j"] == t["j"][k]) & (t["f_up"] == t["f_up"][k])].sum()
    absorbed = np.zeros(photons, bool)  # the first decay belongs to the atom of the beam, which the line contains
    while x.size:
        lives = np.where(t["j"][excited] == 0.5, LIFETIME_5P[0], LIFETIME_5P[1]) * 1e-9
        time = time + rng.exponential(1.0, x.size) * lives
        if moving:
            x, y = x + v[:, 0] * time, y + v[:, 1] * time
        gained = np.where(absorbed, back[excited], 0.0)  # atoms that return into the driven level here
        np.add.at(counts, (batch, _ring(x, y)), -gained)
        k = emission(excited)
        cos, phi = rng.uniform(-1.0, 1.0, x.size), rng.uniform(0.0, 2.0 * math.pi, x.size)
        sin = np.sqrt(1.0 - cos**2)
        way = np.stack([sin * np.cos(phi), sin * np.sin(phi), cos], 1)
        nu = t["place"][k] + (v * way).sum(1) / t["wavelength"][k] * 1e-6
        nu += 0.5 * t["width"][k] * np.tan(math.pi * (rng.random(x.size) - 0.5))
        all_k = absorption(nu, t["j"][k])
        total = all_k.sum(1)
        length = rng.exponential(1.0, x.size) / np.maximum(total, 1e-6)
        x, y = x + length * way[:, 0], y + length * way[:, 1]
        near = np.hypot(x, y) < FAR
        x, y, way, nu, batch, all_k, total = (a[near] for a in (x, y, way, nu, batch, all_k, total))
        excited = (rng.random(x.size)[:, None] * total[:, None] > np.cumsum(all_k, 1)).sum(1).clip(0, peak.size - 1)
        lost = (t["isotope"][excited] == isotope) & (t["f"][excited] == F)
        np.add.at(counts, (batch, _ring(x, y)), lost.astype(float))
        # the speed of the absorbing atom along the light follows from the detuning, that across it is thermal
        center = (nu - t["place"][excited]) * t["wavelength"][excited] * 1e6
        spread = 0.5 * t["width"][excited] * t["wavelength"][excited] * 1e6
        tries = center[:, None] + spread[:, None] * np.tan(math.pi * (rng.random((x.size, 24)) - 0.5))
        weight = np.cumsum(np.exp(-0.5 * (tries / sigma[excited][:, None]) ** 2) + 1e-300, 1)
        pick = (rng.random(x.size)[:, None] * weight[:, -1:] > weight).sum(1).clip(0, 23)
        v = rng.normal(size=(x.size, 3)) * sigma[excited][:, None]
        v += (tries[np.arange(x.size), pick] - (v * way).sum(1))[:, None] * way
        time, absorbed = np.zeros(x.size), np.ones(x.size, bool)
    area = math.pi * np.diff(RINGS**2) / waist**2
    each = counts / (photons / 20) / area
    return each.mean(0), each.std(0, ddof=1) / math.sqrt(20)


def _down(isotope, F, j, f_up) -> float:
    """Share of the decays of 6S(F) to 5P(j) that end in the hyperfine level f_up."""
    if abs(f_up - F) > 1 or f_up == F == 0:
        return 0.0
    return 2 * (2 * f_up + 1) * six_j(Fraction(1, 2), Fraction(j), 1, f_up, F, NUCLEAR_SPIN[isotope]) ** 2


def _ring(x, y):
    return np.minimum(np.searchsorted(RINGS, np.hypot(x, y), side="right") - 1, RINGS.size - 2)


# --- the answer of one atom to a loss that has the profile of a Gaussian around the beam ---

SHIFTS, COUPLINGS, RATES = (10, 6.0), 7, (16, 6.0e5, 5.0e7)  # nodes in MHz, in q of background.py, and in 1/s
MOST = 49.0 / (49.0 + HALF**2)  # q of the largest coupling, 7 MHz


def _rates():
    n, low, top = RATES
    y, w = np.polynomial.legendre.leggauss(n)
    a, b = low / (low + 5.0e6), top / (top + 5.0e6)
    y, w = 0.5 * (b - a) * (y + 1.0) + a, 0.5 * (b - a) * w
    return 5.0e6 * y / (1.0 - y), w * 5.0e6 / (1.0 - y) ** 2


def _one_answer(arguments):
    """Excitations that an atom on the axis loses for a loss rate of 1/s, for all radii, couplings and detunings."""
    atom, x, i = arguments
    shift, q = chebyshev(*SHIFTS)[i], chebyshev(COUPLINGS, MOST)[:, None]
    coupling, nu, small = HALF * np.sqrt(q / (1.0 - q)), nodes(64)[None], 5e-4 * x

    def with_steps(n, radius):
        t = np.linspace(-PATH, PATH, 2 * n + 1)
        u, h = np.exp(-2.0 * t**2), 2.0 * PATH / x / n
        loss = np.exp(-2.0 * (t[1::2] / radius) ** 2)
        before = radius * math.sqrt(math.pi / 8.0) * math.erfc(math.sqrt(2.0) * PATH / radius) / x
        shifts, couplings = u[1::2] * shift, u[::2, None, None] * coupling
        less, more = (
            cross(atom, shifts, couplings, nu, h, loss=e * loss, start=math.exp(-e * before)) for e in (small, -small)
        )
        return (more - less) / (2.0 * small)

    n = int(max(150, 2.0 * PATH / x * MHZ * 7.0 / 0.5))
    answer = [(4.0 * with_steps(2 * n, r) - with_steps(n, r)) / 3.0 for r in RADII]
    return np.array(answer) * (x / coupling) ** 2


def answers(atom, workers=4):
    """The table of `_one_answer` by rate, radius of the Gaussian, light shift, coupling and detuning."""
    jobs = [(atom, x, i) for x in _rates()[0] for i in range(SHIFTS[0])]
    with ProcessPoolExecutor(workers) as pool:
        found = np.array(list(pool.map(_one_answer, jobs)))
    found = found.reshape(RATES[0], SHIFTS[0], RADII.size, COUPLINGS, -1)
    return refine(np.moveaxis(found, 2, 1)).astype(np.float32)


# --- the loss as a sum of Gaussians, smooth in the density and in the radius of the beam ---

DEGREES = (4, 3)  # powers of the logarithms of density and radius


def _powers(temperature_C, waist):
    """Powers of the logarithms of density and radius, times density and radius, and their derivatives by ln(radius)."""
    n, w = density(temperature_C) / 10.0, 1e6 * waist / 40.0
    a, b = math.log(n) ** np.arange(DEGREES[0]), math.log(w) ** np.arange(DEGREES[1])
    slope = np.append(0.0, np.arange(1, DEGREES[1]) * b[:-1])
    return n * w * np.outer(a, b).ravel(), n * w * np.outer(a, b + slope).ravel()


def _in_rings(waist):
    """Mean of each Gaussian in each ring."""
    square = (RINGS / waist) ** 2
    edges = np.exp(-2.0 * square[:, None] / RADII**2)
    return RADII**2 * (edges[:-1] - edges[1:]) / (2.0 * np.diff(square))[:, None]


def describe(found: dict) -> np.ndarray:
    """Coefficients of the Gaussians for the losses {(temperature, waist): (mean, error)} of one component."""
    rows, values = [], []
    for (temperature_C, waist), (mean, error) in found.items():
        error = np.hypot(error, 0.01 * np.abs(mean) + 1e-5)
        both = np.einsum("rj,p->rjp", _in_rings(waist), _powers(temperature_C, waist)[0])
        rows.append(both.reshape(error.size, -1) / error[:, None])
        values.append(mean / error)
    solution = np.linalg.lstsq(np.concatenate(rows), np.concatenate(values), rcond=1e-10)[0]
    return solution.reshape(RADII.size, -1)


class TrappedLight:
    """What the trapped light changes in a line, from the table trapped_light.npz."""

    def __init__(self):
        with np.load(TABLE) as data:
            self.loss = {(int(i), int(f)): c for (i, f), c in zip(data["components"], data["loss"])}
            values = data["answers"].astype(float)
        self.x, self.x_weights = _rates()
        for axis, n in ((2, SHIFTS[0]), (3, COUPLINGS)):
            inverse = np.linalg.inv(chebvander(-np.cos(math.pi * (np.arange(n) + 0.5) / n), n - 1))
            values = np.moveaxis(np.tensordot(inverse, values, (1, axis)), 0, axis)
        self.values = values

    def profile(self, own, temperature_C, waist, r):
        """Atoms that the driven level of the component `own` loses at the distance r, for an excitation and waist^2."""
        size = self.loss[own] @ _powers(temperature_C, waist)[0]
        return np.exp(-2.0 * (np.asarray(r)[..., None] / waist / RADII) ** 2) @ size

    def weakening(self, own, temperature_C, waist, shift, coupling, transit) -> dict:
        """Relative loss of the line of a thin slice at the detunings spectrum.NU.

        `shift`, `coupling` and `transit` in MHz belong to the slice, and `waist` is its radius in m. Beside the loss
        "line" the result holds its derivatives by the logarithms of light shift, coupling, transit rate and radius.
        """
        most = MHZ * transit
        r, r_weights = np.polynomial.legendre.leggauss(16)
        r, r_weights = 1.15 * (r + 1.0), 1.15 * r_weights
        a = np.exp(-2.0 * r**2)
        y2 = (self.x / most) ** 2
        speeds = 4.0 * self.x_weights * np.exp(-y2) / most**2  # contains the rate u / w of the excitations
        slowest = 2.0 * RATES[1] / most**2  # half of the still slower atoms, since these lose more than the first order
        by_transit = speeds * (2.0 * y2 - 2.0)
        speeds[0], by_transit[0] = speeds[0] + slowest, by_transit[0] - 2.0 * slowest
        q = (a * coupling) ** 2 / ((a * coupling) ** 2 + HALF**2)
        in_s, by_s = _chebyshev(a * shift / SHIFTS[1], SHIFTS[0])
        in_w, by_w = _chebyshev(q / MOST, COUPLINGS)
        by_w = 2.0 * in_w + 2.0 * (1.0 - q)[:, None] * by_w
        size = r_weights * (a * coupling) ** 2 * a ** (1.0 / RADII[:, None] ** 2)  # by Gaussian and place
        here, moved = np.tensordot(np.stack([speeds, by_transit]), self.values, 1).reshape(2, -1, self.values.shape[-1])
        powers, by_radius = _powers(temperature_C, waist)
        loss, slope = self.loss[own] @ powers, self.loss[own] @ by_radius

        def total(left, right, table, c):
            return np.stack([(left.T * v) @ right for v in c[:, None] * size]).ravel() @ table

        return {
            "line": total(in_s, in_w, here, loss),
            "shift": total(by_s, in_w, here, loss),
            "coupling": total(in_s, by_w, here, loss),
            "transit": total(in_s, in_w, moved, loss),
            "radius": total(in_s, in_w, here, slope),
        }


@lru_cache(None)
def trapped_light() -> TrappedLight:
    return TrappedLight()


def _one_loss(arguments):
    (isotope, F), temperature_C, waist = arguments
    seed = int(1000 * isotope + 100 * F + temperature_C + waist)
    return follow(isotope, F, temperature_C, 1e-6 * waist, 120_000, seed)


def main():
    grid = [(t, w) for t in TEMPERATURES for w in WAISTS]
    with ProcessPoolExecutor(4) as pool:
        found = list(pool.map(_one_loss, [(c, *point) for c in COMPONENTS for point in grid]))
    loss = [
        describe({(t, 1e-6 * w): found[k * len(grid) + i] for i, (t, w) in enumerate(grid)})
        for k in range(len(COMPONENTS))
    ]
    np.savez_compressed(TABLE, components=np.array(COMPONENTS), loss=np.array(loss), answers=answers(component(85, 3)))


if __name__ == "__main__":
    sys.exit(main())
