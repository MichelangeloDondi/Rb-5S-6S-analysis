"""The line of a thermal vapor as a weighted sum over a table of one atom (atom.py).

An atom at the distance r from the axis is an atom on the axis with a = exp(-2 r^2 / w^2) times the light shift and the
coupling. The speeds across the beam have the weight v^2 exp(-v^2 / u^2), the flux of a thermal gas with the most
probable speed u. Along the beam the radius grows as w sqrt(1 + (z / z_R)^2), and light shift and coupling fall by the
square of the same root.

The file rubidium.npz holds the table of the four components of rubidium, which differ in the share of the decays that
return. `python -m rb5s6s.vapor` repeats it in an hour. For another atom the program calculates a table when it is first
needed, in about ten minutes on five processors, and keeps it.
"""

from __future__ import annotations

import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from numpy.polynomial.chebyshev import chebder, chebvander

from .atom import MHZ, SLOW, Atom, chebyshev, excitations, gauss, rates
from .spectrum import FACTOR, NU

SHIFTS, COUPLINGS = (26, 8.0), (16, 9.0)  # number of nodes and the largest value in MHz
EXTRAS = 0.75 * (1.0 - np.cos(math.pi * np.arange(6) / 5))  # MHz, widths that collisions add, from 0 to 1.5
SQUARE = 0.05  # MHz, a shift that follows the square of the intensity, and the unit of its table
WORKERS = 5
RUBIDIUM = Path(__file__).resolve().parent / "rubidium.npz"
KEPT = Path(os.environ.get("RB5S6S_TABLES", Path.home() / ".cache" / "rb5s6s"))


def _one_rate(arguments):
    atom, x, square = arguments
    shift, coupling = chebyshev(*SHIFTS)[:, None, None], chebyshev(*COUPLINGS)[None, :, None]
    if not square:
        return excitations(atom, shift, coupling, x, NU[None, None, :]) * x / coupling**2
    up, down = (excitations(atom, shift, coupling, x, NU[None, None, :], 0.2, square=q) for q in (SQUARE, -SQUARE))
    return (up - down) / (2.0 * SQUARE) * x / coupling**2


def calculate(atom: Atom, square=False):
    """P x / W^2 times spectrum.FACTOR for every rate x, light shift S, coupling W, detuning and extra width.

    P is the mean number of excitations while the atom crosses. S and W stand as coefficients of Chebyshev polynomials.
    With `square` the result is the derivative by a further shift that follows the square of the intensity.
    """
    print(f"calculating the table of {atom}, about ten minutes, once", file=sys.stderr)
    extras = [0.0] if square else EXTRAS
    jobs = [(replace(atom, extra=float(e)), x, square) for e in extras for x in rates()[0]]
    order = np.argsort([x for _, x, _ in jobs])  # the slow atoms take longest and come first
    with ProcessPoolExecutor(WORKERS) as pool:
        done = dict(zip(order, pool.map(_one_rate, [jobs[i] for i in order])))
    out = np.array([done[i] for i in range(len(jobs))]).reshape(len(extras), -1, SHIFTS[0], COUPLINGS[0], NU.size)
    out = np.moveaxis(out * FACTOR, 0, -1)
    for axis, (n, _) in ((1, SHIFTS), (2, COUPLINGS)):
        inverse = np.linalg.inv(chebvander(-np.cos(math.pi * (np.arange(n) + 0.5) / n), n - 1))
        out = np.moveaxis(np.tensordot(inverse, out, (1, axis)), 0, axis)
    return out


def compress(tables, square, precision=5e-8) -> dict:
    """The tables of one or more atoms as small cores and one matrix for each axis (a Tucker decomposition).

    The last axis of the core stands for the atoms. `square` is the derivative by the shift that follows the square of
    the intensity. It has a core of its own. The speeds are weighted as in a vapor, so that the precision holds for the
    line. The numbers of the cores are integers times a quantum.
    """
    tables = [*tables, SQUARE * np.repeat(square, len(EXTRAS), axis=-1)]
    x, weights = rates()
    typical = 2.0e6 * math.pi * 1.4  # 1/s, in the middle of the rates u / w of the chapters
    scale = weights * x * np.exp(-0.5 * (x / typical) ** 2)
    scale = np.maximum(scale / scale.max(), 1e-9)
    size, products = 0.0, [0.0] * 5
    for values in tables:
        weighted = values * scale[:, None, None, None, None]
        size += (weighted**2).sum()
        for axis in range(5):
            others = tuple(k for k in range(5) if k != axis)
            products[axis] = products[axis] + np.tensordot(weighted, weighted, (others, others))
    size, matrices = math.sqrt(size), []
    for product in products:
        strength, vectors = np.linalg.eigh(product)
        left_out = np.sqrt(np.cumsum(np.maximum(strength, 0.0)))  # from the weakest on
        matrices.append(vectors[:, left_out > precision * size][:, ::-1])
    cores = []
    for values in tables:
        core = values * scale[:, None, None, None, None]
        for axis, matrix in enumerate(matrices):
            core = np.moveaxis(np.tensordot(matrix.T, np.moveaxis(core, axis, 0), 1), 0, axis)
        cores.append(core)
    matrices[0] = matrices[0] / scale[:, None]
    core = np.stack(cores, -1)
    quantum = 4.0 * precision * size / math.sqrt(core.size)
    whole = np.round(core[..., :-1] / quantum).astype(np.int64)
    data = {"core": np.diff(whole, axis=-1, prepend=0), "quantum": quantum}  # neighbors are alike
    square = core[..., -1] @ matrices[4][0]  # a small effect, which needs fewer digits
    data["square"] = np.round(square / (8.0 * quantum)).astype(np.int64)
    return data | {f"matrix{k}": m for k, m in enumerate(matrices)}


def _polynomials(value, top, n):
    """Chebyshev polynomials at the values between 0 and top, and their slopes."""
    basis = chebvander(2.0 * value / top - 1.0, n - 1)
    return basis, basis @ _slopes(n) * 2.0 / top


@lru_cache(None)
def _slopes(n):
    """Matrix that turns the coefficients of n Chebyshev polynomials into those of the derivative."""
    slopes = np.zeros((n, n))
    for k in range(1, n):
        slopes[:k, k] = chebder(np.eye(n)[k])[:k]
    return slopes


def _between(nodes, value):
    """Weights of the nodes in the polynomial through all of them, and in its slope."""
    weights, slopes = np.ones(nodes.size), np.zeros(nodes.size)
    for i in range(nodes.size):
        others = np.delete(nodes, i)
        factors = (value - others) / (nodes[i] - others)
        weights[i] = factors.prod()
        slopes[i] = sum(np.delete(factors, j).prod() / (nodes[i] - others[j]) for j in range(others.size))
    return weights, slopes


class Table:
    """The table of one atom, from rubidium.npz, from an earlier calculation, or calculated now."""

    def __init__(self, atom: Atom):
        self.atom, self.sums = atom, {}
        self.x, self.x_weights = rates()
        key = np.array([atom.width, atom.storage, atom.ionization])
        for path in (RUBIDIUM, *sorted(KEPT.glob("table_*.npz"))):
            if path.exists():
                with np.load(path) as data:
                    backs = data["backs"]
                    known = np.allclose(data["key"], key, rtol=1e-9, atol=0.0)
                    if known and backs[0] - 1e-9 <= atom.back <= backs[-1] + 1e-9:
                        self._keep(data, atom.back)
                        return
        data = compress([calculate(atom)], calculate(atom, square=True)) | {"key": key, "backs": np.array([atom.back])}
        KEPT.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(KEPT / f"table_{len(list(KEPT.glob('table_*.npz')))}.npz", **data)
        self._keep(data, atom.back)

    def _keep(self, data, back):
        self.of_x, self.of_s, self.of_w, self.of_nu, self.of_extra = (data[f"matrix{k}"] for k in range(5))
        self.of_nu = self.of_nu / FACTOR[:, None]
        cores = np.cumsum(data["core"], axis=-1) * float(data["quantum"])
        core = np.moveaxis(cores @ np.array(_between(data["backs"], back)).T, (4, -1), (0, 1))  # and its slope
        self.shape = core.shape
        self.core_square = data["square"].reshape(self.shape[2], -1) * float(data["quantum"]) * 8.0 / SQUARE
        self.core, self.core_back = (
            np.moveaxis(core, 1, 0)[k].reshape(self.shape[0] * self.shape[2], -1) for k in (0, 1)
        )

    def _summed(self, extra, most):
        """The table summed over the speeds, and its changes with transit rate, extra width, back and square."""
        if (extra, most) not in self.sums:
            if len(self.sums) > 60:  # half a megabyte each, and a fit needs about 24 for each atom at a time
                self.sums.clear()
            y2 = (self.x / most) ** 2
            speeds = 4.0 * self.x_weights / most * y2 * np.exp(-y2) / self.x
            in_x = np.stack([speeds, speeds * (2.0 * y2 - 3.0)]) @ self.of_x
            in_extra = np.array(_between(EXTRAS, extra)) @ self.of_extra
            both = np.stack([np.outer(in_extra[i], in_x[j]).ravel() for i, j in ((0, 0), (0, 1), (1, 0))])
            rows = np.vstack([both @ self.core, both[:1] @ self.core_back, in_x @ self.core_square])
            self.sums[extra, most] = rows.reshape(6, self.shape[3], self.shape[4], -1)
        return self.sums[extra, most]

    def line(self, shift, coupling, transit, extra=0.0, slices=((0.0, 1.0),), n=24, square=False) -> dict:
        """The line at the detunings spectrum.NU, and its derivatives, by name.

        `shift` and `coupling` are the values at the center of the focus and `transit` is b = u / (2 pi w), all in MHz.
        `extra` is the width that collisions add. `slices` holds distances from the focus in Rayleigh lengths and their
        weights. The derivatives are those by `shift` and `extra` in MHz, by the logarithms of `coupling`, `transit` and
        `length` (the scale of the distances from the focus), by the share `back` of the decays that return, and by a
        shift in MHz that follows the `square` of the intensity. If `square` is asked for, this last row has derivatives
        of its own, such as "square by shift".

        The unit of the line is n L u w: a vapor of n atoms per volume makes n L u w times the line excitations per
        second along the length L of the beam.
        """
        if not (0.0 <= shift <= 1.01 * SHIFTS[1] and 0.0 <= coupling <= 1.01 * COUPLINGS[1]):
            raise ValueError(f"light shift {shift:.3g} MHz or coupling {coupling:.3g} MHz outside the table")
        r, r_weights = gauss(n)
        r, r_weights = 1.15 * (r + 1.0), 1.15 * r_weights  # in units of the radius
        names = ("line", "shift", "coupling", "transit", "extra", "back", "square")
        names += tuple(f"square by {name}" for name in ("shift", "coupling", "transit")) if square else ()
        total, by_length = np.zeros((len(names), self.of_nu.shape[1])), np.zeros((2, self.of_nu.shape[1]))
        for z, weight in slices:
            widening = 1.0 + z**2
            most = 2.0e6 * math.pi * transit / math.sqrt(widening)  # u / w at this place, in 1/s
            a = np.exp(-2.0 * r**2) / widening
            in_s, slope_s = (v @ self.of_s for v in _polynomials(a * shift, SHIFTS[1], SHIFTS[0]))
            in_w, slope_w = (v @ self.of_w for v in _polynomials(a * coupling, COUPLINGS[1], COUPLINGS[0]))
            slope_w = 2.0 * in_w + slope_w * (a * coupling)[:, None]
            size = (weight * math.sqrt(widening) * r_weights * (a * coupling) ** 2)[:, None]
            far = a[:, None]
            by_place = ((in_s, in_w), (slope_s * far, in_w), (in_s, slope_w), (in_s * far**2, in_w))
            by_place += ((slope_s * far**3, in_w), (in_s * far**2, slope_w)) if square else ()
            place = [(s * size).T @ w for s, w in by_place]
            still, faster, wider, returned, squared, squared_faster = self._summed(extra, most)
            pairs = ((0, still), (1, still), (2, still), (0, faster), (0, wider), (0, returned), (3, squared))
            pairs += ((4, squared), (5, squared), (3, squared_faster)) if square else ()
            here = np.array([np.tensordot(place[k], table, ((0, 1), (0, 1))) for k, table in pairs])
            total += here
            far = z**2 / widening
            by_length[0] += far * (here[0] - 2.0 * shift * here[1] - 2.0 * here[2] - here[3])
            if square:
                by_length[1] -= far * (3.0 * here[6] + 2.0 * shift * here[7] + 2.0 * here[8] + here[9])
        out = dict(zip(names, total @ self.of_nu.T)) | {"length": self.of_nu @ by_length[0]}
        return out | ({"square by length": self.of_nu @ by_length[1]} if square else {})


def direct_line(atom: Atom, shift, coupling, transit, nu, n_x=72, n_r=32, step=None):
    """The same line without the table, for any atom, any detuning and any power. It takes seconds to minutes."""
    r, r_weights = np.polynomial.legendre.leggauss(n_r)
    r, r_weights = 1.15 * (r + 1.0), 1.15 * r_weights
    a = np.exp(-2.0 * r**2)[:, None]
    most = 2.0e6 * math.pi * transit
    x, x_weights = rates(n_x, 0.8 * most, 4.5 * most)
    total = np.zeros(np.size(nu))
    for xi, weight in zip(x, x_weights):
        y = xi / most
        if y < 0.01 and xi > SLOW * MHZ * atom.width:  # rare atoms that would need very many steps
            continue
        size = step or min(0.5, 0.1 * max(1.0, 0.6 / y) ** 0.7)
        signal = r_weights @ excitations(atom, a * shift, a * coupling, xi, np.asarray(nu, float)[None, :], size)
        total += 4.0 * weight / most * y**2 * math.exp(-(y**2)) * signal
    return total


_tables: dict = {}


def table(atom: Atom) -> Table:
    """The table of an atom, read once."""
    if atom not in _tables:
        _tables[atom] = Table(atom)
    return _tables[atom]


def main():
    from .experiment import component

    atoms = sorted((component(*key) for key in ((85, 3), (85, 2), (87, 2), (87, 1))), key=lambda atom: atom.back)
    data = compress([calculate(atom) for atom in atoms], calculate(component(85, 3), square=True))
    data |= {"key": np.array([atoms[0].width, atoms[0].storage, 0.0]), "backs": np.array([a.back for a in atoms])}
    np.savez_compressed(RUBIDIUM, **data)


if __name__ == "__main__":
    main()
