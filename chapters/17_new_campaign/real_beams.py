"""The lines of the campaign for two real beams, path by path from their fields, as a test of rb5s6s/two_beams.py.

python real_beams.py    results/real_lines.csv, half an hour on five processors

Both beams come from a step-index fiber with V = 2.2, whose end is imaged to the focus. In the second case the
retroreflected beam also differs in position, direction, waist and axial focus position, and the focus is displaced from
the center of the detected length. No expansion in small parameters is used. The strongest component represents all
four.
"""

import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.special import eval_laguerre, jv

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
from rb5s6s.atom import MHZ, cross, rates  # noqa: E402
from rb5s6s.experiment import component  # noqa: E402
from rb5s6s.report import write_rows  # noqa: E402
from rb5s6s.spectrum import nodes  # noqa: E402
from rb5s6s.two_beams import modes_of_fiber  # noqa: E402

V = 2.2  # of the fiber
#: Distance, angle, width and focus as in two_beams.py: 3.3% of the light is not coupled back. The place of the detected
#: length in Rayleigh lengths of 2.0 mm
DIFFERENCES = {"distance": 0.10, "angle": -0.08, "width": 0.05, "focus": 0.12}
MOVED = 0.2
SPEEDS, PATHS, DIRECTIONS = 20, 16, 4
COPIES = 3  # replicas of the line on each side that contribute


def field(x, y, z, half, modes, differences):
    """Field of a beam along +z with `half` of the differences, in waists across and Rayleigh lengths along the beam."""
    a, b, e, c = (half * v for v in differences)
    waist, x, z = 1.0 + e, x - a - b * z, z + 2.0 * c
    x_, y_, z_ = x / waist, y / waist, z / waist**2
    q, r2 = 1.0 + 1j * z_, x_**2 + y_**2
    t, turn = r2 / (1.0 + z_**2), np.exp(-2j * np.arctan(z_))
    rings = sum(m * eval_laguerre(p, 2.0 * t) * turn**p for p, m in enumerate(modes))
    return np.exp(-r2 / q) / q * rings / waist * np.exp(2j * b * x)


def part(arguments):
    """Contribution of one speed to the line at the axial position z."""
    shift, coupling, transit, retro, z, i, modes, differences = arguments
    atom, nu, radius = component(85, 3), nodes(64), math.sqrt(1.0 + z**2)
    most = 2.0e6 * math.pi * transit / radius
    x, weight = (v[i] for v in rates(SPEEDS, 0.8 * most, 4.5 * most))
    y = x / most
    if y < 0.02:  # negligible number of atoms
        return np.zeros(nu.size)
    r, w = np.polynomial.legendre.leggauss(PATHS)
    angle = math.pi * (np.arange(DIRECTIONS) + 0.5) / DIRECTIONS
    r, angle = (v.ravel() for v in np.meshgrid(2.7 * r, angle))
    w = np.tile(1.35 * w, DIRECTIONS) / DIRECTIONS

    def with_steps(n):
        s = np.linspace(-3.3, 3.3, 2 * n + 1)[:, None]
        px, py = radius * (s * np.cos(angle) - r * np.sin(angle)), radius * (s * np.sin(angle) + r * np.cos(angle))
        forward, back = (field(px, py, z, half, modes, differences) for half in (0.5, -0.5))
        shifts = shift * (np.abs(forward) ** 2 + retro * np.abs(back) ** 2) / (1.0 + retro)
        couplings = coupling * forward * np.conj(back)
        return cross(atom, shifts[1::2, :, None], couplings[::2, :, None], nu[None], 6.6 / x / n)

    top = MHZ * max(shift, coupling, atom.width) * 1.15
    n = int(max(120, 6.6 / x * top / min(0.5, 0.12 * max(1.0, 0.6 / y) ** 0.7)))
    signal = (4.0 * with_steps(2 * n) - with_steps(n)) / 3.0
    return radius * 4.0 * weight / most * y**2 * math.exp(-(y**2)) * (w @ signal)


def lines_of_the_campaign():
    """All lines of the settings and their replicas, as {(power, temperature, coupling over the full one): setting}."""
    from averages import COMPLETE, WAIST, every_setting

    out = {}
    for power, temperature, both in every_setting():
        for k in range(COPIES + 1 if both else 1):
            share = round(abs(float(jv(k, both))), 6) if both else 1.0
            if share > 0.02:
                out[power, temperature, share] = COMPLETE.with_(power=power, waist=WAIST, temperature=temperature)
    return out


def main(workers=5):
    fiber, equal = tuple(modes_of_fiber(V)), (0.0, 0.0, 0.0, 0.0)
    #: modes and differences of the beams, place of the detected length, sides of the focus that are calculated
    beams = {
        "gaussian": ((1.0,), equal, 0.0, (1.0,)),
        "fiber": (fiber, equal, 0.0, (1.0,)),
        "different": (fiber, tuple(DIFFERENCES.values()), MOVED, (1.0, -1.0)),
    }
    begin, lines, jobs = time.time(), lines_of_the_campaign(), []
    for key, s in lines.items():
        for name, (modes, differences, moved, sides) in beams.items():
            for z, weight in s.slices():
                for side in sides:
                    values = (s.shift, s.coupling * key[2], s.transit, s.retro, side * z + moved)
                    jobs += [
                        ((key, name), weight / len(sides), (*values, i, modes, differences)) for i in range(SPEEDS)
                    ]
    out = {}
    with ProcessPoolExecutor(workers) as pool:
        for n, ((key, weight, _), found) in enumerate(zip(jobs, pool.map(part, [j[2] for j in jobs], chunksize=4))):
            out[key] = out.get(key, 0.0) + weight * found
            if n % 2000 == 0:
                print(f"{n} of {len(jobs)}, {time.time() - begin:.0f} s", flush=True)
    rows = []
    for power, temperature, share in lines:
        for name in ("fiber", "different"):
            change = out[(power, temperature, share), name] - out[(power, temperature, share), "gaussian"]
            head = {
                "beams": name,
                "power_W": f"{power:g}",
                "temperature_C": f"{temperature:g}",
                "coupling": f"{share:g}",
            }
            rows += [head | {"detuning_MHz": f"{x:.5f}", "change": f"{y:.5e}"} for x, y in zip(nodes(64), change)]
    write_rows(HERE / "results" / "real_lines.csv", rows)


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
