"""Chapter 18. The line 1S-2S of positronium against the published simulation and the measured line of ETH Zurich.

The data are from doi 10.5281/zenodo.18035337 (P. Crivelli and E. Thorpe-Woods, CC BY 4.0) and belong to L. de Sousa
Borges et al., Phys. Rev. A 113, 032804 (2026). The conditions below are those of the paper. Nothing is adjusted.

python positronium.py     results/positronium_*.csv, one minute
"""

import csv
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import minimize_scalar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s import positronium as ps  # noqa: E402
from rb5s6s.report import write_rows  # noqa: E402

DATA = HERE.parents[1] / "data" / "published" / "positronium_1s2s"
POWER, WAIST, TEMPERATURE = 460.0, 310e-6, 600.0  # W in one direction, m, K
DISTANCE, SPOT = 3.5e-3, 2.0e-3  # m, from the target to the axis of the light, and width of the source on the target
NEAR = 2.0e-3  # m, distance in the simulations of atoms with one speed
#: The files of the authors that contain the light shift. The mean of the excited atoms shows that the others do not.
WITH_SHIFT = {(100, 150), (460, 46)}
BIN = 40.0  # MHz, width of the bins of the measured line


def read(name):
    with open(DATA / f"{name}.csv", encoding="utf-8") as f:
        return np.array([[float(v) for v in row.values()] for row in csv.DictReader(f)])


def one_speed():
    """Calculated over published probabilities for atoms that all cross the axis with the most probable speed."""
    table, rows = read("one_speed"), []
    for temperature, power in dict.fromkeys(map(tuple, table[:, :2])):
        detuning, *theirs = table[(table[:, 0] == temperature) & (table[:, 1] == power), 2:].T
        v = ps.speed(temperature)
        alive = np.exp(-NEAR / (v * ps.LIFE))
        shift = (temperature, power) in WITH_SHIFT
        ours = ps.crossing((2.0 * detuning - ps.doppler(v))[None], power, WAIST, v, with_shift=shift)
        row = {"temperature_K": f"{temperature:g}", "power_W": f"{power:g}", "light_shift": "yes" if shift else "no"}
        for name, a, b in zip(("excited", "ionized"), ours, theirs):
            row[f"{name}_ratio"] = f"{alive * a.max() / b.max():.5f}"
            row[f"{name}_largest_difference"] = f"{np.abs(alive * a[0] - b).max() / b.max():.6f}"
        rows.append(row)
    return rows


class Atom:
    """Ionization of one atom, as a smooth function of its speed across the light, its detuning and its distance."""

    def __init__(self, n_speeds=44, n_shares=6, n_detunings=181):
        k = np.arange(n_shares)
        self.shares = 0.5 * (1.0 - np.cos(np.pi * (k + 0.5) / n_shares))
        self.speeds = np.linspace(np.log(2.5e3), np.log(6e5), n_speeds)
        self.nodes = np.linspace(-6.0, 6.0, n_detunings)
        cycles = 0.35 * np.sinh(self.nodes) / np.sinh(1.0)  # detuning times the crossing time, dense at the center
        self.values = []
        for v in np.exp(self.speeds):
            nu = np.tile(cycles * v / WAIST * 1e-6, (n_shares, 1))
            _, ionized = ps.crossing(nu, POWER, WAIST, v, self.shares, steps=260)
            self.values.append(ionized / self.shares[:, None] ** 3 * v**3 * (1.0 + cycles**2))
        self.values = np.array(self.values)
        self.weights = [1.0 / np.prod(s - np.delete(self.shares, i)) for i, s in enumerate(self.shares)]

    def __call__(self, nu, v, share):
        away = share[:, None] - self.shares
        lagrange = self.weights / np.where(np.abs(away) < 1e-12, 1e-12, away)
        lagrange /= lagrange.sum(1, keepdims=True)
        cycles = nu * 1e6 * WAIST / v[:, None]
        x = (np.arcsinh(cycles * np.sinh(1.0) / 0.35) - self.nodes[0]) / (self.nodes[1] - self.nodes[0])
        y = (np.log(v) - self.speeds[0]) / (self.speeds[1] - self.speeds[0])
        at = [np.broadcast_to(y[:, None], x.shape), x]
        total = sum(
            lagrange[:, i, None] * map_coordinates(self.values[:, i], at, order=3, mode="nearest")
            for i in range(len(self.shares))
        )
        return total * share[:, None] ** 3 / v[:, None] ** 3 / (1.0 + cycles**2)


def experiment(nu, nodes=(36, 20, 18, 90), reach=2.3):
    """Probability per atom that it is ionized. The atoms leave a spot on the target in all directions (cosine law)."""
    atom, most = Atom(), ps.speed(TEMPERATURE)
    (a, wa), (b, wb), (c, wc), (d, wd) = (np.polynomial.legendre.leggauss(n) for n in nodes)
    polar, w_polar = 0.25 * np.pi * (a + 1.0), 0.25 * np.pi * wa
    around, w_around = 0.5 * np.pi * (b + 1.0), 0.5 * wb
    r, w_r = reach * WAIST * c, reach * WAIST * wc  # distance of the path from the axis
    s, w_s = 2.25 * (d + 1.0), 2.25 * wd  # speed over the most probable one
    w_s = w_s * 4.0 / np.sqrt(np.pi) * s**2 * np.exp(-(s**2))
    r_of, s_of = (v.ravel() for v in np.meshgrid(r, s, indexing="ij"))
    share, line = np.exp(-2.0 * (r_of / WAIST) ** 2), np.zeros(nu.size)
    for t, w_t in zip(polar, w_polar * np.sin(2.0 * polar)):
        for p, w_p in zip(around, w_around):
            slope = np.tan(t) * np.cos(p)
            start = r * np.hypot(1.0, slope) - DISTANCE * slope  # place on the target from which this path begins
            here = np.exp(-0.5 * (start / SPOT) ** 2) / np.sqrt(2.0 * np.pi) / SPOT * np.hypot(1.0, slope) * w_r
            speed = most * s_of
            across = speed * np.hypot(np.cos(t), np.sin(t) * np.cos(p))
            way = np.sqrt(np.maximum(np.repeat(start, s.size) ** 2 + DISTANCE**2 - r_of**2, 0.0))
            weight = w_t * w_p * np.outer(here, w_s).ravel() * np.exp(-way / (ps.LIFE * across))
            k = (weight > 1e-14) & (across > 2.6e3)
            if k.any():
                line += weight[k] @ atom(nu[None] - ps.doppler(speed[k])[:, None], across[k], share[k])
    return line


def compared(nu, line):
    """Best height, background and position of a line for the measured spectrum, and its chi squared."""
    frequency, counts, error = read("spectrum").T
    x = frequency - ps.FREQUENCY
    part = np.linspace(-0.5, 0.5, 9) * BIN
    mean = np.r_[0.5, np.ones(7), 0.5] / 8.0

    def at(place):
        m = np.interp((x[:, None] - place + part).ravel(), nu, line).reshape(x.size, -1) @ mean
        a = np.column_stack([m, np.ones(x.size)]) / error[:, None]
        p = np.linalg.lstsq(a, counts / error, rcond=None)[0]
        return np.sum((counts / error - a @ p) ** 2), p

    places = np.arange(-90.0, -20.0, 1.0)
    first = places[np.argmin([at(p)[0] for p in places])]
    place = minimize_scalar(lambda p: at(p)[0], bounds=(first - 2.0, first + 2.0), method="bounded").x
    low, p = at(place)
    inside = [q for q in np.arange(place - 8.0, place + 8.0, 0.05) if at(q)[0] < low + 1.0]
    return {
        "chi2": low,
        "position_MHz": place,
        "error_MHz": 0.5 * (inside[-1] - inside[0]),
        "height": p[0],
        "ground": p[1],
    }


def main():
    write_rows(HERE / "results" / "positronium_one_speed.csv", one_speed())
    detuning, _, theirs = read("simulation").T
    nu = 2.0 * detuning
    ours = experiment(nu)
    lines = zip(nu, ours, theirs)
    write_rows(
        HERE / "results" / "positronium_line.csv",
        [{"detuning_MHz": f"{x:.4g}", "this_program": f"{a:.5g}", "published": f"{b:.5g}"} for x, a, b in lines],
    )
    rows = [{"line": n, **compared(nu, y)} for n, y in (("this program", ours), ("published", theirs))]
    rows = [{k: v if isinstance(v, str) else f"{v:.5g}" for k, v in row.items()} for row in rows]
    write_rows(HERE / "results" / "positronium_spectrum.csv", rows)
    print(f"largest difference of the lines: {np.abs(ours - theirs).max() / theirs.max():.2%} of the height")
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
