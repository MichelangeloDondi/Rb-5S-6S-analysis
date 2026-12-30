"""Doppler background by two photons from one beam, and atoms with low axial velocity in the standing wave.

An atom with the speed v_z along the beam sees the square of the field of both beams turn with the frequency
f = 2 v_z / wavelength. For equal beams light shift and coupling follow 1 + cos(2 pi f t + phase). The constant part
gives the narrow line. The turning part gives two weak lines at the distances +f and -f, with half the coupling. Over
all speeds these add up to a background with the area of half of the line. For the few atoms with f below the width of
the line the three lines are one, and the shift depends on the position in the standing wave.
"""

from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from numpy.polynomial.chebyshev import chebder, chebvander

from .atom import MHZ, PATH, chebyshev, cross, excitations, gauss, rates
from .constants import WAVELENGTH
from .experiment import speed
from .spectrum import nodes, refine

SHARE = {85: 0.7217, 87: 0.2783}  # natural abundance of the isotopes
#: Magnetic constants of 5S and 6S in MHz, nuclear spin, and shift of the isotope in MHz
HYPERFINE = {85: (1011.911, 239.065, 2.5, 0.0), 87: (3417.341, 807.355, 1.5, 99.189)}
COMPONENTS = ((85, 3), (85, 2), (87, 2), (87, 1))


def place(isotope: int, F: int) -> float:
    """Position of a component in MHz on the transition axis, from the center of gravity of the line of 85Rb."""
    ground, excited, spin, shift = HYPERFINE[isotope]
    return shift + 0.5 * (excited - ground) * (F * (F + 1) - spin * (spin + 1) - 0.75)


def population(isotope: int, F: int) -> float:
    """Fraction of all atoms in the lower level of a component."""
    return SHARE[isotope] * (2 * F + 1) / (2 * (2 * HYPERFINE[isotope][2] + 1))


def doppler_sigma(temperature_C: float, isotope: int = 85) -> float:
    """Standard deviation in MHz of the frequency f, which is the width of the background."""
    return math.sqrt(2.0) * speed(temperature_C, isotope) / WAVELENGTH * 1e-6


def area_ratio(power=1.0, width=1.0, offset=0.0, angle=0.0) -> float:
    """Area of the background over that of the line, for a retroreflected beam as in beams.shift_over_coupling.

    It is one half for equal beams, and larger for every mismatch.
    """
    both = 1.0 + width**2
    unequal = (1.0 + (power / width) ** 2) * both / (4.0 * power) * np.exp(2.0 * offset**2 / both)
    return 0.5 * unequal / np.cos(angle) ** 2


def background(nu, area, temperature_C: float, component=(85, 3), ratio=0.5):
    """Background at the detuning nu of one component, for the given `area` of its line, from all four components."""
    total = 0.0
    for isotope, F in COMPONENTS:
        share = population(isotope, F) / population(*component)
        sigma = doppler_sigma(temperature_C, isotope)
        x = np.asarray(nu, float) + place(*component) - place(isotope, F)
        total = total + share * np.exp(-0.5 * (x / sigma) ** 2) / (math.sqrt(2.0 * math.pi) * sigma)
    return ratio * area * total


#: Nodes of the sum over the atoms of low axial velocity: frequencies f and phases of the standing wave
WAVE = (20, 6)
REACH = 45.0  # MHz, beyond it the standing wave is averaged


def slow_atoms(atom, shift, coupling, x, nu):
    """Excitations of one atom in the standing wave, minus those of narrow line and side lines taken apart.

    The result is summed over the frequencies f of both signs, in MHz. Its arrays are broadcast like those of
    atom.excitations.
    """
    f, weights = np.polynomial.legendre.leggauss(WAVE[0])
    f, weights = 0.5 * REACH * (f + 1.0), REACH * weights
    phase = 2.0 * math.pi * np.arange(WAVE[1]) / WAVE[1]
    arrays = [np.asarray(v, float) for v in (shift, coupling, nu)]
    most = max(v.ndim for v in arrays)
    s, w, nu = (v.reshape((1,) * (most - v.ndim) + v.shape + (1, 1)) for v in arrays)

    def with_steps(n):
        t = np.linspace(-PATH, PATH, 2 * n + 1).reshape((-1,) + (1,) * s.ndim) / x
        u = np.exp(-2.0 * (x * t) ** 2) * (1.0 + np.cos(MHZ * f[:, None] * t + phase))
        return cross(atom, s * u[1::2], w * u[::2], nu, 2.0 * PATH / x / n).mean(-1)

    n = int(max(160, 2.0 * PATH / x * REACH * 1e6 * 14.0))
    whole = (4.0 * with_steps(2 * n) - with_steps(n)) / 3.0
    s, w, nu = s[..., 0], w[..., 0], nu[..., 0]
    apart = excitations(atom, s, w, x, nu)
    for sign in (1.0, -1.0):
        apart = apart + excitations(atom, s, 0.5 * w, x, nu - sign * f)
    return (whole - apart) @ weights


def meetings(atom, shift, coupling, x, nu):
    """Excitations of one atom that is resonant with two replicas of the line, behind a modulator (chapter 6).

    The light of one beam drives an atom near a replica if f is near a multiple of the modulator frequency, at a
    distance d. With psi = 2 pi d t + phase the coupling is then W + a exp(i psi) + b exp(-i psi), where W belongs to
    the replica and a, b to two others. Beyond the lines taken apart the excitations change by (a^2 + b^2) G + 2 a b H.
    The first axis of the result holds G and H, summed over d in MHz and over W^2."""
    d, weights = np.polynomial.legendre.leggauss(2 * WAVE[0])
    d, weights = REACH * d, REACH * weights
    phase = 0.5 * math.pi * np.arange(4)  # leaves no first order in a, and none of the terms with 2 psi
    arrays = [np.asarray(v, float) for v in (shift, coupling, nu)]
    most = max(v.ndim for v in arrays)
    s, w, nu = (v.reshape((1,) * (most - v.ndim) + v.shape + (1, 1)) for v in arrays)
    small = 0.25 * np.minimum(w, 1.0)

    def with_steps(n):
        t = np.linspace(-PATH, PATH, 2 * n + 1).reshape((-1,) + (1,) * s.ndim) / x
        u, h = np.exp(-2.0 * (x * t) ** 2), 2.0 * PATH / x / n
        turn = np.exp(1j * (MHZ * d[:, None] * t[::2] + phase))
        added = (small * turn, 2.0 * small * turn.real)
        return np.array([cross(atom, s * u[1::2], u[::2] * (w + v), nu, h).mean(-1) for v in added])

    n = int(max(80, PATH / x * REACH * 1e6 * 14.0))
    one, both = (4.0 * with_steps(2 * n) - with_steps(n)) / 3.0
    s, w, nu, small = (v[..., 0] for v in (s, w, nu, small))
    plain, alone = excitations(atom, s, w, x, nu), excitations(atom, s, small, x, nu - d)
    one = (one - plain - alone) @ weights  # the nodes are symmetric, so the sum holds for both signs of d
    both = (both - plain - alone - alone[..., ::-1]) @ weights
    return np.array([one, 0.5 * both - one]) / ((small * w) ** 2)[..., 0]


def _one_rate(arguments):
    atom, shift, coupling, transit, nu, x, weight = arguments
    r, r_weights = np.polynomial.legendre.leggauss(8)
    r, r_weights = 1.1 * (r + 1.0), 1.1 * r_weights
    a = np.exp(-2.0 * r**2)[:, None]
    y = x / (2.0e6 * math.pi * transit)
    rest = r_weights @ slow_atoms(atom, a * shift, a * coupling, x, nu[None])
    return 4.0 * weight / x * y**3 * math.exp(-(y**2)) * rest


def standing_wave(atom, shift, coupling, transit, temperature_C, nu, workers=5):
    """Change of the line by the atoms with low axial velocity, in the unit of Table.line, for equal beams."""
    most = 2.0e6 * math.pi * transit
    x, weights = rates(12, 0.8 * most, 4.0 * most)
    jobs = [(atom, shift, coupling, transit, np.asarray(nu, float), *v) for v in zip(x, weights) if v[0] > 0.1 * most]
    with ProcessPoolExecutor(workers) as pool:
        total = sum(pool.map(_one_rate, jobs))
    return total / (math.sqrt(2.0 * math.pi) * doppler_sigma(temperature_C))


#: Nodes of the table: numbers of light shifts and couplings with their largest values in MHz, rates x in 1/s. In the
#: coupling the table is a polynomial of q = coupling^2 / (coupling^2 + HALF^2).
SHIFTS, COUPLINGS, RATES, HALF = (10, 6.0), (7, 7.0), (12, 6.0e5, 5.0e7), 4.0
MOST = COUPLINGS[1] ** 2 / (COUPLINGS[1] ** 2 + HALF**2)
TABLE = Path(__file__).resolve().parent / "standing_wave.npz"
WIDE = 4.0  # MHz, of the function nu / (nu^2 + WIDE^2) that describes the tilt of the background far from the line


def _nodes():
    """Rates x and their weights, between the slowest atoms that count and the fastest."""
    n, low, top = RATES
    y, w = np.polynomial.legendre.leggauss(n)
    a, b = low / (low + 5.0e6), top / (top + 5.0e6)
    y, w = 0.5 * (b - a) * (y + 1.0) + a, 0.5 * (b - a) * w
    return 5.0e6 * y / (1.0 - y), w * 5.0e6 / (1.0 - y) ** 2


INSIDE = np.abs(nodes(64)) < 42.0  # further out the tilt is all that is left


def _one_node(arguments):
    atom, x, i = arguments
    shift, q = chebyshev(*SHIFTS)[i], chebyshev(COUPLINGS[0], MOST)[:, None]
    coupling, nu = HALF * np.sqrt(q / (1.0 - q)), nodes(64)[INSIDE][None]
    still = slow_atoms(atom, shift, coupling, x, nu) * x / coupling**2
    return np.array([still, *(meetings(atom, shift, coupling, x, nu) * x)])


def calculate(atom, workers=5):
    """Tables of the atoms of low axial velocity and of those resonant with two replicas, for every rate, light shift
    and coupling.

    The change by the atoms of low axial velocity has a tilt far from the line, which stands apart from the rest.
    """
    x = _nodes()[0]
    jobs = [(atom, xi, i) for xi in x for i in range(SHIFTS[0])]
    with ProcessPoolExecutor(workers) as pool:
        found = np.array(list(pool.map(_one_node, jobs)))
    found, *met = np.moveaxis(found, 1, 0).reshape(3, x.size, SHIFTS[0], COUPLINGS[0], -1)
    nu, wide = nodes(64)[INSIDE], np.zeros((2, *found.shape[:-1], 64))
    wide[..., INSIDE] = met
    tilt = nu / (nu**2 + WIDE**2)
    far = np.abs(nu) > 20.0  # there the odd part is the tilt
    odd = 0.5 * (found - found[..., ::-1])
    size = (odd[..., far] @ tilt[far]) / (tilt[far] @ tilt[far])
    rest = np.zeros((*found.shape[:-1], 64))
    rest[..., INSIDE] = found - size[..., None] * tilt
    return {"tilt": size.astype(np.float32), "rest": refine(rest).astype(np.float32), "met": wide.astype(np.float32)}


class SlowAtoms:
    """Change of a line by the atoms with low axial velocity, from the table in standing_wave.npz.

    Behind a modulator the same table holds the atoms that are resonant with two replicas.
    """

    def __init__(self):
        with np.load(TABLE) as data:
            still = np.concatenate([data["rest"], data["tilt"][..., None]], -1).astype(float)
            met = refine(data["met"].astype(float))
        self.x, self.x_weights = _nodes()
        self.values = np.concatenate([still[None], np.append(met, 0.0 * met[..., :1], -1)])
        for axis, (n, _) in ((2, SHIFTS), (3, COUPLINGS)):
            inverse = np.linalg.inv(chebvander(-np.cos(math.pi * (np.arange(n) + 0.5) / n), n - 1))
            self.values = np.moveaxis(np.tensordot(inverse, self.values, (1, axis)), 0, axis)

    def change(self, shift, coupling, transit, sigma, slices=((0.0, 1.0),), light=None, met=(0.0, 0.0)) -> dict:
        """Change of the line at the detunings spectrum.NU in the unit of Table.line, each with the size of its tilt.

        "line" is the change itself. The others are its derivatives by the logarithms of light shift, coupling, transit
        rate and detected length. `sigma` is the width of the background in MHz. Behind a modulator `coupling` belongs
        to one replica, `light` is that of all replicas together, and `met` holds the weights of G and H of `meetings`,
        from modulator.meeting. The derivatives by these weights are "one" and "both", that by ln(light) is "light"."""
        r, r_weights = gauss(16)
        r, r_weights = 1.15 * (r + 1.0), 1.15 * r_weights
        names = ("line", "shift", "coupling", "transit", "length", "light", "one", "both")
        out, kinds = dict.fromkeys(names, 0.0), 1 if light is None else 3
        for z, weight in slices:
            widening = 1.0 + z**2
            most = 2.0e6 * math.pi * transit / math.sqrt(widening)
            a = np.exp(-2.0 * r**2) / widening
            y2 = (self.x / most) ** 2
            speeds = 4.0 * self.x_weights / most * y2 * np.exp(-y2) / self.x
            slowest = 2.0 * (RATES[1] / most) ** 2 / most  # still slower atoms count like the slowest of the table
            by_transit = speeds * (2.0 * y2 - 3.0)
            speeds[0], by_transit[0] = speeds[0] + slowest, by_transit[0] - 3.0 * slowest
            q = (a * coupling) ** 2 / ((a * coupling) ** 2 + HALF**2)
            in_s, by_s = _chebyshev(a * shift / SHIFTS[1], SHIFTS[0])
            in_w, by_w = _chebyshev(q / MOST, COUPLINGS[0])
            by_w = 2.0 * in_w + 2.0 * (1.0 - q)[:, None] * by_w
            size = weight * math.sqrt(widening) * r_weights * (a * coupling) ** 2
            here, moved = (np.tensordot(self.values[:kinds], v, (1, 0)) for v in (speeds, by_transit))
            for kind in range(kinds):
                its = (size * (a * light) ** 2 if kind else size)[:, None]
                parts = {
                    "line": np.tensordot((in_s * its).T @ in_w, here[kind], 2),
                    "shift": np.tensordot((by_s * its).T @ in_w, here[kind], 2),
                    "coupling": np.tensordot((in_s * its).T @ by_w, here[kind], 2),
                    "transit": np.tensordot((in_s * its).T @ in_w, moved[kind], 2),
                }
                own = ("", "one", "both")[kind]
                if kind:
                    out[own] = out[own] + parts["line"]
                    parts = {name: met[kind - 1] * part for name, part in parts.items()}
                parts["light"] = (2.0 if kind else 0.0) * parts["line"]
                weaker = 0.5 * (parts["line"] - parts["transit"])
                weaker = weaker - parts["shift"] - parts["coupling"] - parts["light"]
                parts["length"] = 2.0 * z**2 / widening * weaker
                out |= {name: out[name] + part for name, part in parts.items()}
        norm = math.sqrt(2.0 * math.pi) * sigma
        return {name: (v[:-1] / norm, float(v[-1]) / norm) for name, v in out.items() if np.ndim(v)}


def _chebyshev(u, n):
    """The Chebyshev polynomials of 2 u - 1 up to the degree n - 1, and their derivatives by the logarithm of u."""
    values = chebvander(2.0 * u - 1.0, n - 1)
    return values, 2.0 * u[:, None] * (values[:, :-1] @ _derivative(n))


@lru_cache(None)
def _derivative(n):
    return chebder(np.eye(n))


@lru_cache(None)
def slow_atom_table() -> SlowAtoms:
    return SlowAtoms()


if __name__ == "__main__":
    from .experiment import component

    np.savez_compressed(TABLE, **calculate(component(85, 3)))
