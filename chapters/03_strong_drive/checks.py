"""Checks of chapter 3, among them eight published lines of hydrogen. Writes results/checks.csv. Takes a minute."""

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from rb5s6s import hydrogen  # noqa: E402
from rb5s6s.atom import MHZ, PATH, excitations, rates  # noqa: E402
from rb5s6s.experiment import component, two_photon_element  # noqa: E402
from rb5s6s.model import Setting, curves  # noqa: E402
from rb5s6s.polarizability import DELTA_ALPHA  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402
from rb5s6s.vapor import direct_line, table  # noqa: E402

PUBLISHED = ROOT / "data/published/hydrogen_1s2s/gustafson_robicheaux_2021_fig2.csv"
ATOM = component(85, 3)


def solver(shift, coupling, x, nu):
    """Excitations of one atom from a general solver of differential equations."""
    gamma, leave = MHZ * ATOM.width, 1 / ATOM.storage

    def change(t, y):
        u = math.exp(-2 * (x * t) ** 2)
        c, low, up, between = y[0] + 1j * y[1], y[2], y[3], y[4]
        w = MHZ * coupling * u
        dc = (1j * MHZ * (nu - shift * u) - 0.5 * gamma) * c + 0.5j * w * (low - up)
        rate = w * c.imag
        back = ATOM.back * leave * between
        return [dc.real, dc.imag, back - rate, rate - gamma * up, gamma * up - leave * between, rate]

    span = (-PATH / x, PATH / x)
    return solve_ivp(change, span, [0, 0, 1, 0, 0, 0], method="DOP853", rtol=1e-9, atol=1e-12).y[5, -1]


def hydrogen_ratio(condition):
    """Calculated over published rates of one line."""
    temperature, power = condition
    rows = np.genfromtxt(PUBLISHED, delimiter=",", names=True)
    rows = rows[(rows["temperature_mK"] == temperature) & (rows["power_W"] == power)]
    rows = rows[np.abs(rows["laser_detuning_kHz"]) <= 40][::4]
    s = hydrogen.setting(power, 200e-6, 1e-3 * temperature)
    nu = 2e-3 * rows["laser_detuning_kHz"]
    line = direct_line(hydrogen.ATOM, s["shift"], s["coupling"], s["transit"], nu, 40, 20)
    return line * s["speed"] * 200e-6 * 1e4 / rows["rate_cm2_per_s"]


def random_points(n=20):
    """Light shift, coupling, transit rate and eight detunings, all in MHz, at random places of the table."""
    rng = np.random.default_rng(1)
    shift, coupling, transit = rng.uniform(0, 5, n), rng.uniform(0.1, 6.5, n), rng.uniform(0.8, 2.1, n)
    return shift, coupling, transit, np.column_stack([2 / 3 * shift, rng.uniform(-10, 15, (n, 7))])


def one_rate(arguments):
    """Part of the direct sum that belongs to one rate x = v / w, at all random points."""
    x, weight = arguments
    shift, coupling, transit, nu = random_points()
    r, w = np.polynomial.legendre.leggauss(30)
    a = np.exp(-2 * (1.2 * (r + 1)) ** 2)[:, None, None]
    signal = np.tensordot(1.2 * w, excitations(ATOM, a * shift[:, None], a * coupling[:, None], x, nu[None]), 1)
    y = x / (2e6 * math.pi * transit)
    return (4 * weight / x * y**3 * np.exp(-(y**2)))[:, None] * signal


def main():
    setting = Setting()
    ratio = abs(DELTA_ALPHA) / (2 * two_photon_element()) * 1.94 / (2 * 0.94**0.5)
    atoms = ((1.0, 1.0, 6.5e6, 0.5), (2.4, 3.0, 1.1e7, 1.0), (4.5, 5.5, 1.2e7, 3.0), (0.5, 2.0, 1.0e6, 0.3))
    single = [excitations(ATOM, np.array([s]), np.array([w]), x, np.array([nu]))[0] for s, w, x, nu in atoms]
    exact = [solver(*a) for a in atoms]
    with ProcessPoolExecutor(5) as pool:
        lines = pool.map(hydrogen_ratio, [(t, p) for p in (1.0, 0.5, 0.2, 0.1) for t in (10, 50)])
        direct = pool.map(one_rate, zip(*(v[::-1] for v in rates(72, 6e6, 7e7))))
        lines, direct = np.concatenate(list(lines)), sum(direct)
    found = [table(ATOM).line(*point)["line"] for point in zip(*random_points()[:3])]
    points = [np.abs(at(f, nu) - d).max() / f.max() for f, nu, d in zip(found, random_points()[3], direct)]
    low, weak = (curves(Setting(power=1e-3, strong=strong))["line"] for strong in (True, False))
    return write_checks(
        HERE,
        {
            "off: line of chapter 2 at 1 mW": (float(np.abs(low / weak - 1).max()), 1e-4),
            "light shift over coupling": (setting.shift / setting.coupling / ratio - 1, 1e-3),
            "hydrogen lines": (float(np.abs(lines - 1).max()), 6e-3),
            "table of the core": (max(points), 2e-6),
            "one atom, direct integration": (float(np.abs(np.array(single) / exact - 1).max()), 2e-3),
        },
        {"coupling wrong by a factor of two": (excitations(ATOM, 1.0, 2.0, 6.5e6, 0.5) / exact[0] - 1, 2e-3)},
    )


if __name__ == "__main__":
    sys.exit(not main())
