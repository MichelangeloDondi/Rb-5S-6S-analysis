"""The line of the vapor for beams that are not one ideal Gaussian beam, path by path.

The table of vapor.py holds as long as light shift and coupling follow the same Gaussian profile. Here both are given at
every point across the beam. The program solves the Bloch equations on many paths. It takes a minute for a line.
"""

from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np

from .atom import MHZ, Atom, cross, rates
from .vapor import WORKERS


def _one_rate(atom: Atom, light, waist, most, nu, directions, n_r, reach, edge, arguments):
    """Part of the sum that belongs to one rate x = v / w."""
    x, weight = arguments
    y = x / most
    if y < 0.02:  # six atoms in a million are so slow, and they need very many steps
        return np.zeros(nu.size)
    r, r_weights = np.polynomial.legendre.leggauss(n_r)
    if directions == 1:  # round beams, one side is enough
        r, r_weights = 0.5 * reach * (r + 1.0), 0.5 * reach * r_weights
    else:
        r, r_weights = reach * r, 0.5 * reach * r_weights
    angle = math.pi * (np.arange(directions) + 0.5) / directions
    r, angle = (v.ravel() for v in np.meshgrid(r, angle))
    r_weights = np.tile(r_weights, directions) / directions

    def with_steps(n):
        s = np.linspace(-edge, edge, 2 * n + 1)[:, None]
        shift, coupling = light(
            waist * (s * np.cos(angle) - r * np.sin(angle)), waist * (s * np.sin(angle) + r * np.cos(angle))
        )
        return cross(atom, shift[1::2, :, None], coupling[::2, :, None], nu[None], 2.0 * edge / x / n)

    shift, coupling = light(np.zeros(1), np.zeros(1))
    top = MHZ * max(float(np.abs(shift[0])), float(np.abs(coupling[0])), atom.width)
    n = int(max(150, 2.0 * edge / x * top / min(0.5, 0.1 * max(1.0, 0.6 / y) ** 0.7)))
    signal = (4.0 * with_steps(2 * n) - with_steps(n)) / 3.0
    return 4.0 * weight / most * y**2 * math.exp(-(y**2)) * (r_weights @ signal)


def path_line(atom, light, waist, speed, nu, directions=1, n_x=44, n_r=22, reach=2.3, edge=2.9, workers=WORKERS):
    """The line in the unit of Table.line.

    `light(x, y)` returns light shift and coupling in MHz at the points x, y in m. A complex coupling stands for a phase
    that changes across the beam. `speed` is the most probable speed in m/s. Beams that are not round need several
    `directions` of the paths. Paths reach out to `reach` waists from the axis, and begin and end at `edge` waists.
    """
    most = speed / waist
    one = partial(_one_rate, atom, light, waist, most, np.asarray(nu, float), directions, n_r, reach, edge)
    jobs = list(zip(*(v[::-1] for v in rates(n_x, 0.8 * most, 4.5 * most))))
    if workers == 1:
        return sum(map(one, jobs))
    with ProcessPoolExecutor(workers) as pool:
        return sum(pool.map(one, jobs))
