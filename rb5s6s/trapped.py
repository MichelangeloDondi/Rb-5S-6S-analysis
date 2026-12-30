"""Radiation trapping: reabsorption of the fluorescence in a dense vapor, and its effect on the line.

An atom that decays from 6S through 5P emits an infrared photon at 1324 or 1367 nm and then one at 795 or 780 nm. Both
act on the other atoms around the beam.

The mean free path of the second photon is short. At 130 °C another atom absorbs it after some ten micrometers, and it
is emitted and absorbed again many times. Every absorption shelves an atom in 5P for 27 ns, from where it decays to one
of the two ground levels. The population of the driven level around the beam is therefore reduced.

The infrared photon interacts with the excited atoms of the beam. The population of 6S exceeds that of every level of
5P, so stimulated emission exceeds absorption, and 6S decays faster.

Both effects increase with the density and with the signal itself, so they resemble a stronger saturation.

`follow` is a Monte Carlo simulation of the photons and counts the atoms excited at every distance from the axis.
`infrared_light` gives the infrared radiation. `TrappedLight` combines both with the response of one atom and gives the
change of a line. `python -m rb5s6s.trapped` repeats its tables in an hour.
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
from scipy.special import erfcx, ive, wofz

from .atom import MHZ, PATH, chebyshev, cross, gauss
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
INFRARED = {0.5: 1323.9e-9, 1.5: 1366.9e-9}  # wavelengths in m of the decays from 6S to the two levels 5P
FAR = 1.5e-3  # m from the axis, where gains and losses are equal and a photon is given up
RINGS = np.concatenate([[0.0], np.geomspace(4e-6, FAR, 44)])  # m, edges of the rings in which atoms are counted
#: Effects of the trapped radiation. An atom of the driven level that it excites is "lost" or only "stored" in 5P
#: until it returns, an atom of the other ground level may be "gained", and "infrared" light shortens the life of 6S
KINDS = ("lost", "stored", "gained", "infrared")
#: Radii of the Gaussians exp(-2 r^2 / (s w)^2) that describe these profiles, over the radius w of the beam
RADII = np.array([0.9, 1.6, 3.0, 6.0, 14.0])
TEMPERATURES, WAISTS = (60.0, 75.0, 90.0, 105.0, 120.0, 135.0, 150.0), (20.0, 32.0, 50.0, 80.0)  # °C, µm


def share(j_low, f_low, j_up, f_up, spin) -> float:
    """Fraction of the decays of the level (j_up, f_up) that end in (j_low, f_low), of all that end in j_low."""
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
    """Atoms that the trapped radiation excites, in the rings RINGS, for each excitation of 6S and each area waist^2.

    The first row counts atoms of the driven level that will decay into the other one, the second row those that will
    return, and the third row atoms of the other ground level that will decay into the driven one. Every atom counts
    where it absorbs the photon. The standard errors follow. `moving` is False for photons whose atoms stay where they
    are while they decay.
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
    counts = np.zeros((3, 20, RINGS.size - 1))
    home = (t["isotope"] == isotope) & (t["f"] == F)  # transitions of the driven level
    back = np.zeros(peak.size)  # share of the decays that return to it, by the transition that excited the atom
    for k in np.flatnonzero(t["isotope"] == isotope):
        back[k] = t["share"][home & (t["j"] == t["j"][k]) & (t["f_up"] == t["f_up"][k])].sum()
    while x.size:
        lives = np.where(t["j"][excited] == 0.5, LIFETIME_5P[0], LIFETIME_5P[1]) * 1e-9
        time = time + rng.exponential(1.0, x.size) * lives
        if moving:
            x, y = x + v[:, 0] * time, y + v[:, 1] * time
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
        here, returns = home[excited], back[excited]
        for row, number in zip(counts, (here * (1.0 - returns), here * returns, ~here * returns)):
            np.add.at(row, (batch, _ring(x, y)), number)
        # the speed of the absorbing atom along the light follows from the detuning, that across it is thermal
        center = (nu - t["place"][excited]) * t["wavelength"][excited] * 1e6
        spread = 0.5 * t["width"][excited] * t["wavelength"][excited] * 1e6
        tries = center[:, None] + spread[:, None] * np.tan(math.pi * (rng.random((x.size, 24)) - 0.5))
        weight = np.cumsum(np.exp(-0.5 * (tries / sigma[excited][:, None]) ** 2) + 1e-300, 1)
        pick = (rng.random(x.size)[:, None] * weight[:, -1:] > weight).sum(1).clip(0, 23)
        v = rng.normal(size=(x.size, 3)) * sigma[excited][:, None]
        v += (tries[np.arange(x.size), pick] - (v * way).sum(1))[:, None] * way
        time = np.zeros(x.size)
    area = math.pi * np.diff(RINGS**2) / waist**2
    each = counts / (photons / 20) / area
    return each.mean(1), each.std(1, ddof=1) / math.sqrt(20)


def _down(isotope, F, j, f_up) -> float:
    """Share of the decays of 6S(F) to 5P(j) that end in the hyperfine level f_up."""
    if abs(f_up - F) > 1 or f_up == F == 0:
        return 0.0
    return 2 * (2 * f_up + 1) * six_j(Fraction(1, 2), Fraction(j), 1, f_up, F, NUCLEAR_SPIN[isotope]) ** 2


def _ring(x, y):
    return np.minimum(np.searchsorted(RINGS, np.hypot(x, y), side="right") - 1, RINGS.size - 2)


# --- the infrared light ---


@lru_cache(None)
def _infrared_rates(own, temperature_C):
    """Rate in 1/s of stimulated emission of an atom in 6S for one photon per m^2, and that of absorption in 5P over it.

    The photons come from other atoms of the same thermal gas, so their spectrum is that of the absorbing atoms.
    """
    isotope, F = own
    emitted = absorbed = 0.0
    for (j, wavelength), part in zip(INFRARED.items(), decay_to_5p()):
        doppler = speed(temperature_C, isotope) / wavelength  # Hz
        levels = [(f, 1e6 * place, _down(isotope, F, j, f)) for f, place in LEVELS[isotope][1][j].items()]
        for f, place, here in levels:
            overlap = sum(v * math.exp(-0.5 * ((place - other) / doppler) ** 2) for _, other, v in levels)
            rate = here * overlap / (math.sqrt(2.0 * math.pi) * doppler) * wavelength**2 / (8.0 * math.pi)
            emitted += (part / TAU_6S) ** 2 * rate
            absorbed += (part / TAU_6S) ** 2 * rate * part * here * (2 * F + 1) / (2 * f + 1)
    return emitted, absorbed / emitted


def pencil(distance, flight):
    """Sum of w^2 / (4 pi d^2) over a long pencil of atoms in 6S at the distances d, one atom on every waist of length.

    `distance` is that of the point from the axis over the waist w. The atoms are excited with the profile
    exp(-4 r^2 / w^2) and fly on while they live in 6S, on average by `flight` = u tau / w. The excitation also follows
    the light with a delay. A flight that is 1.4 times longer stands for this. It agrees with a sum over the paths of
    the atoms within 3% between 25 and 60 µm.
    """
    age, weights = np.polynomial.laguerre.laggauss(24)
    size = np.sqrt(0.125 + 0.5 * (1.4 * flight * age) ** 2)
    square = (np.asarray(distance)[..., None] / size) ** 2
    return 0.25 * math.sqrt(0.5 * math.pi) * (ive(0, 0.25 * square) / size) @ weights


@lru_cache(200)
def infrared_light(own, temperature_C, waist, transit):
    """Coefficients of the Gaussians for the rate of stimulated emission, in the unit of `profile`, and their slopes.

    The slopes are the derivatives by the logarithm of the transit rate. The rate grows in proportion to the waist.
    """
    r = np.linspace(0.0, 3.2, 65)
    basis = np.exp(-2.0 * (r[:, None] / RADII) ** 2)
    flight, step = MHZ * transit * TAU_6S, 1e-3
    here, up, down = (
        np.linalg.lstsq(basis, pencil(r, flight * f), rcond=None)[0] for f in (1.0, 1.0 + step, 1.0 - step)
    )
    size = density(temperature_C) * 1e18 * population(*own) * TAU_6S * waist * _infrared_rates(own, temperature_C)[0]
    return size * here, size * (up - down) / (2.0 * step)


# --- the answer of one atom to rates that have the profile of a Gaussian around the beam ---

SHIFTS, COUPLINGS, RATES = (10, 6.0), 7, (16, 6.0e5, 5.0e7)  # nodes in MHz, in q of background.py, and in 1/s
MOST = 49.0 / (49.0 + HALF**2)  # q of the largest coupling, 7 MHz


def _rates():
    n, low, top = RATES
    y, w = np.polynomial.legendre.leggauss(n)
    a, b = low / (low + 5.0e6), top / (top + 5.0e6)
    y, w = 0.5 * (b - a) * (y + 1.0) + a, 0.5 * (b - a) * w
    return 5.0e6 * y / (1.0 - y), w * 5.0e6 / (1.0 - y) ** 2


def waiting(place, radius, way):
    """Sum of exp(-2 s^2 / radius^2) exp(-(place - s) / way) over all s before `place`, for atoms that wait in 5P."""
    slope = radius / math.sqrt(8.0) * (1.0 / way - 4.0 * place / radius**2)
    return np.exp(-2.0 * (place / radius) ** 2) * radius * math.sqrt(math.pi / 8.0) * erfcx(slope)


def _one_answer(arguments):
    """Excitations that an atom on the axis loses for a rate of 1/s, by kind and radius, coupling and detuning."""
    atom, ratio, x, i = arguments
    shift, q = chebyshev(*SHIFTS)[i], chebyshev(COUPLINGS, MOST)[:, None]
    coupling, nu, small = HALF * np.sqrt(q / (1.0 - q)), nodes(64)[None], 5e-4 * x

    def with_steps(n, kind, radius):
        t = np.linspace(-PATH, PATH, 2 * n + 1)
        u, h, middle = np.exp(-2.0 * t**2), 2.0 * PATH / x / n, t[1::2]
        wait, changes = atom.storage * x, np.zeros((5, n))
        own = np.exp(-2.0 * (middle / radius) ** 2)
        before = radius * math.sqrt(math.pi / 8.0) * math.erfc(math.sqrt(2.0) * PATH / radius) / x
        held = float(waiting(-PATH, radius, wait)) / x  # atoms in 5P at the start of the path
        if kind == "lost":
            changes[0], start = own, (-before, 0.0)
        elif kind == "stored":
            changes[1], start = own, (-held, held)
        elif kind == "gained":  # the atoms wait in 5P before they enter the driven level
            changes[2], start = waiting(middle, radius, wait) / wait, (before - held, 0.0)
        else:
            changes[3:], start = (own, ratio * own), (0.0, 0.0)
        shifts, couplings = u[1::2, None, None] * shift, u[::2, None, None] * coupling
        more, less = (
            cross(atom, shifts, couplings, nu, h, vapor=e * changes, start=(1.0 + e * start[0], e * start[1]))
            for e in (small, -small)
        )
        return (less - more) / (2.0 * small)

    n = int(max(150, 2.0 * PATH / x * MHZ * 7.0 / 0.5))
    answer = [(4.0 * with_steps(2 * n, k, r) - with_steps(n, k, r)) / 3.0 for k in KINDS for r in RADII]
    return np.array(answer) * (x / coupling) ** 2


def answers(own, workers=4):
    """The table of `_one_answer` by rate, kind and radius of the Gaussian, light shift, coupling and detuning."""
    atom, ratio = component(*own), _infrared_rates(own, 110.0)[1]
    jobs = [(atom, ratio, x, i) for x in _rates()[0] for i in range(SHIFTS[0])]
    with ProcessPoolExecutor(workers) as pool:
        found = np.array(list(pool.map(_one_answer, jobs)))
    found = found.reshape(RATES[0], SHIFTS[0], len(KINDS) * RADII.size, COUPLINGS, -1)
    return np.moveaxis(found, 2, 1).astype(np.float32)


# --- the trapped radiation as a sum of Gaussians, smooth in the density and in the radius of the beam ---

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
    """Coefficients of the Gaussians for the counts {(temperature, waist): (means, errors)} of one component."""
    out = []
    for row in range(len(KINDS) - 1):
        rows, values = [], []
        for (temperature_C, waist), (mean, error) in found.items():
            size = np.hypot(error[row], 0.01 * np.abs(mean[row]) + 1e-5)
            both = np.einsum("rj,p->rjp", _in_rings(waist), _powers(temperature_C, waist)[0])
            rows.append(both.reshape(size.size, -1) / size[:, None])
            values.append(mean[row] / size)
        solution = np.linalg.lstsq(np.concatenate(rows), np.concatenate(values), rcond=1e-10)[0]
        out.append(solution.reshape(RADII.size, -1))
    return np.array(out)


class TrappedLight:
    """Change of a line by radiation trapping, from the table trapped_light.npz."""

    def __init__(self):
        with np.load(TABLE) as data:
            self.counts = {(int(i), int(f)): c for (i, f), c in zip(data["components"], data["counts"])}
            values = refine(data["answers"].astype(float))
        self.x, self.x_weights = _rates()
        for axis, n in ((2, SHIFTS[0]), (3, COUPLINGS)):
            inverse = np.linalg.inv(chebvander(-np.cos(math.pi * (np.arange(n) + 0.5) / n), n - 1))
            values = np.moveaxis(np.tensordot(inverse, values, (1, axis)), 0, axis)
        self.values = np.ascontiguousarray(values)  # in one piece, so that tensordot does not copy it

    def profile(self, own, temperature_C, waist, r, kind="lost"):
        """Atoms of a `kind` at the distance r from the axis, for an excitation and waist^2."""
        size = self.counts[own][KINDS.index(kind)] @ _powers(temperature_C, waist)[0]
        return np.exp(-2.0 * (np.asarray(r)[..., None] / waist / RADII) ** 2) @ size

    @lru_cache(32)  # the copies of a line behind a modulator share their slices
    def _over_the_speeds(self, transit):
        """The answers and their derivative by the logarithm of the transit rate, summed over the speeds of atoms."""
        most = MHZ * transit
        y2 = (self.x / most) ** 2
        speeds = 4.0 * self.x_weights * np.exp(-y2) / most**2  # contains the rate u / w of the excitations
        slowest = 2.0 * RATES[1] / most**2  # half of the still slower atoms, since these lose more than the first order
        by_transit = speeds * (2.0 * y2 - 2.0)
        speeds[0], by_transit[0] = speeds[0] + slowest, by_transit[0] - 2.0 * slowest
        found = np.tensordot(np.stack([speeds, by_transit]), self.values, 1)
        return found.reshape(2, -1, self.values.shape[-1])

    def weakening(self, own, temperature_C, waist, shift, coupling, transit) -> dict:
        """Relative loss of the line of a thin slice at the detunings spectrum.NU, for the light that this line emits.

        `shift`, `coupling` and `transit` in MHz belong to the slice, and `waist` is its radius in m. Beside the loss
        "line" the result holds its derivatives by the logarithms of light shift, coupling, transit rate and radius.
        """
        r, r_weights = gauss(16)
        r, r_weights = 1.15 * (r + 1.0), 1.15 * r_weights
        a = np.exp(-2.0 * r**2)
        q = (a * coupling) ** 2 / ((a * coupling) ** 2 + HALF**2)
        in_s, by_s = _chebyshev(a * shift / SHIFTS[1], SHIFTS[0])
        in_w, by_w = _chebyshev(q / MOST, COUPLINGS)
        by_w = 2.0 * in_w + 2.0 * (1.0 - q)[:, None] * by_w
        size = r_weights * (a * coupling) ** 2 * a ** (1.0 / RADII[:, None] ** 2)  # by Gaussian and place
        size = np.tile(size, (len(KINDS), 1))
        here, moved = self._over_the_speeds(transit)
        infrared, turned = infrared_light(own, temperature_C, waist, transit)
        light, slope = (np.append(self.counts[own] @ v, infrared) for v in _powers(temperature_C, waist))

        def total(left, right, table, c):
            return np.stack([(left.T * v) @ right for v in c[:, None] * size]).ravel() @ table

        return {
            "line": total(in_s, in_w, here, light),
            "shift": total(by_s, in_w, here, light),
            "coupling": total(in_s, by_w, here, light),
            "transit": total(in_s, in_w, moved, light)
            + total(in_s, in_w, here, np.append(0.0 * light[: -RADII.size], turned)),
            "radius": total(in_s, in_w, here, slope),
        }


@lru_cache(None)
def trapped_light() -> TrappedLight:
    return TrappedLight()


def _one_count(arguments):
    (isotope, F), temperature_C, waist = arguments
    seed = int(1000 * isotope + 100 * F + temperature_C + waist)
    return follow(isotope, F, temperature_C, 1e-6 * waist, 120_000, seed)


def main():
    grid = [(t, w) for t in TEMPERATURES for w in WAISTS]
    with ProcessPoolExecutor(5) as pool:
        found = list(pool.map(_one_count, [(c, *point) for c in COMPONENTS for point in grid]))
    counts = [
        describe({(t, 1e-6 * w): found[k * len(grid) + i] for i, (t, w) in enumerate(grid)})
        for k in range(len(COMPONENTS))
    ]
    np.savez_compressed(TABLE, components=np.array(COMPONENTS), counts=np.array(counts), answers=answers((85, 3)))


if __name__ == "__main__":
    sys.exit(main())
