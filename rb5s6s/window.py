"""Detection efficiency along the beam with scattering of the fluorescence in the vapor.

The detector counts photons at 795 nm. In a dense vapor such a photon is absorbed and emitted many times before it
leaves the cell. The lens images the position of the last emission, which differs from the position of the excited atom
in the beam, so the detection efficiency decreases gradually at the ends of the detected length.

`leave` simulates the photons from the beam to the wall of the cell. The file window.npz holds the distribution of the
displacement along the beam. `python -m rb5s6s.window` repeats it in a minute.
"""

from __future__ import annotations

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import wofz

from .constants import CATHODE_WIDTH, CELL_RADIUS, DEPTH, KB, MASS
from .density import density
from .trapped import _down, _transitions

TABLE = Path(__file__).resolve().parent / "window.npz"
TEMPERATURES = (60.0, 70.0, 80.0, 90.0, 105.0, 120.0, 135.0)  # °C
SHARES = (np.arange(200) + 0.5) / 200  # of the photons, for the distances of the table


def leave(temperature_C: float, photons: int, seed: int = 0) -> np.ndarray:
    """Distances in m along the beam between the first and the last emission of detected photons at 795 nm, sorted.

    The beam runs parallel to the axis of the cell at the distance DEPTH from the wall. A photon counts if it leaves
    through this side within 37° of the direction of the lens, and if its last emission lies in the strip that the
    lens images on the photocathode.
    """
    rng, every = np.random.default_rng(seed), _transitions()
    t = {k: v[every["j"] == 0.5] for k, v in every.items()}
    thermal = {i: math.sqrt(KB * (temperature_C + 273.15) / MASS[i]) for i in (85, 87)}  # m/s in one direction
    sigma, wavelength = np.where(t["isotope"] == 85, thermal[85], thermal[87]), t["wavelength"][0]
    doppler = math.sqrt(2.0) * sigma / wavelength * 1e-6  # MHz
    peak = density(temperature_C) * 1e18 * t["strength"] / (math.sqrt(math.pi) * doppler * 1e6)
    step, first = 2.0, -16000.0  # MHz
    grid = first + step * np.arange(16001)
    each = [p * wofz((grid - x + 0.5j * w) / d).real for p, x, w, d in zip(peak, t["place"], t["width"], doppler)]
    each = np.cumsum(each, 0)  # absorption in 1/m, summed over the transitions one after the other
    ways = [np.flatnonzero((t["isotope"] == i) & (t["f_up"] == f)) for i, f in zip(t["isotope"], t["f_up"])]
    up = {f: int(np.flatnonzero((t["isotope"] == 85) & (t["f_up"] == f))[0]) for f in (2, 3)}
    part = np.array([_down(85, 3, 0.5, f) for f in up])
    excited = rng.choice(list(up.values()), size=photons, p=part / part.sum())
    place = np.zeros((photons, 3))
    place[:, 0] = CELL_RADIUS - DEPTH
    v, found = rng.normal(size=(photons, 3)) * thermal[85], []
    while len(place):
        k = np.empty(len(place), int)
        for e in np.unique(excited):
            m = excited == e
            k[m] = rng.choice(ways[e], size=int(m.sum()), p=t["share"][ways[e]] / t["share"][ways[e]].sum())
        cos, phi = rng.uniform(-1.0, 1.0, len(place)), rng.uniform(0.0, 2.0 * math.pi, len(place))
        sin = np.sqrt(1.0 - cos**2)
        way = np.stack([sin * np.cos(phi), sin * np.sin(phi), cos], 1)
        nu = t["place"][k] + (v * way).sum(1) / wavelength * 1e-6
        nu += 0.5 * t["width"][k] * np.tan(math.pi * (rng.random(len(place)) - 0.5))
        at = np.clip(((nu - first) / step).astype(int), 0, grid.size - 1)
        length = rng.exponential(1.0, len(place)) / each[-1, at]
        a, b = (way[:, :2] ** 2).sum(1), (place[:, :2] * way[:, :2]).sum(1)
        wall = np.sqrt(b**2 + a * (CELL_RADIUS**2 - (place[:, :2] ** 2).sum(1))) - b
        out = length * a > wall
        seen = out & (way[:, 0] > 0.8) & (np.abs(place[:, 1]) < 0.5 * CATHODE_WIDTH)
        found.append(np.abs(place[seen, 2]))
        stays = ~out
        place, way, nu, at = place[stays] + length[stays, None] * way[stays], way[stays], nu[stays], at[stays]
        excited = (rng.random(len(place)) * each[-1, at] > each[:, at]).sum(0).clip(0, peak.size - 1)
        # the speed of the absorbing atom along the light follows from the detuning, that across it is thermal
        center = (nu - t["place"][excited]) * wavelength * 1e6
        spread = 0.5 * t["width"][excited] * wavelength * 1e6
        tries = center[:, None] + spread[:, None] * np.tan(math.pi * (rng.random((len(place), 16)) - 0.5))
        weight = np.cumsum(np.exp(-0.5 * (tries / sigma[excited][:, None]) ** 2) + 1e-300, 1)
        pick = (rng.random(len(place))[:, None] * weight[:, -1:] > weight).sum(1).clip(0, 15)
        v = rng.normal(size=(len(place), 3)) * sigma[excited][:, None]
        v += (tries[np.arange(len(place)), pick] - (v * way).sum(1))[:, None] * way
    return np.sort(np.concatenate(found))


@lru_cache(None)
def _distances(temperature_C):
    """Distances of the table at a temperature, for the SHARES of the photons that come from closer."""
    with np.load(TABLE) as data:
        return np.array([np.interp(temperature_C, TEMPERATURES, row) for row in data["distances"].T])


def seen(z, length, temperature_C):
    """Fraction of the photons from the position z of the beam that appear to originate between -length and +length, in
    m."""
    closer = lambda x: np.interp(x, _distances(temperature_C), SHARES, left=0.0)  # noqa: E731
    z = np.abs(z)
    return 0.5 * (closer(length + z) + np.where(z < length, closer(length - z), -closer(z - length)))


@lru_cache(200)
def slices(length, rayleigh, temperature_C, n=6):
    """Distances from the focus in Rayleigh lengths and weights of n slices of the beam that stand for all of it.

    The light of a slice is u = 1 / (1 + z^2) of that in the focus. The rule is that of Gauss for sums over u.
    """
    x, w = np.polynomial.legendre.leggauss(12)
    edges = np.array([0.0, 0.5, 0.85, 1.0, 1.2, 2.0, 5.0, 20.0]) * length
    half = 0.5 * np.diff(edges)[:, None]
    z = (edges[:-1, None] + half * (x + 1.0)).ravel()
    weight = (half * w).ravel() * seen(z, length, temperature_C) / length
    u = 1.0 / (1.0 + (z / rayleigh) ** 2)
    total, basis = weight.sum(), [np.sqrt(weight / weight.sum())]
    diagonal, beside = [], []
    for k in range(n):  # the recursion of Lanczos
        v = u * basis[-1]
        diagonal.append(basis[-1] @ v)
        for _ in range(2):
            v = v - np.array(basis).T @ (np.array(basis) @ v)
        beside.append(math.sqrt(v @ v))
        basis.append(v / beside[-1])
    values, vectors = np.linalg.eigh(np.diag(diagonal) + np.diag(beside[:-1], 1) + np.diag(beside[:-1], -1))
    return tuple(zip(np.sqrt(1.0 / values - 1.0), total * vectors[0] ** 2))


def main():
    with ProcessPoolExecutor(4) as pool:
        found = pool.map(leave, TEMPERATURES, [600_000] * len(TEMPERATURES), range(len(TEMPERATURES)))
        distances = [np.interp(SHARES * f.size, np.arange(f.size) + 0.5, f) for f in found]
    np.savez_compressed(TABLE, distances=np.array(distances))


if __name__ == "__main__":
    sys.exit(main())
