"""Runs flight.c for the focus of the campaign and writes ../results/flight.csv.

python flight.py    needs a C compiler and takes twenty minutes on five processors

The program shares with the library only the constants, the light shift and the coupling at the center of the focus. The
shares of the decays come from sums of Clebsch-Gordan coefficients over all magnetic levels (`cascade`).
"""

import math
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parent)]
from rb5s6s.constants import GAMMA_NAT, WAVELENGTH  # noqa: E402
from rb5s6s.experiment import LIFETIME_5P, decay_to_5p, speed  # noqa: E402
from rb5s6s.model import COMPLETE  # noqa: E402
from rb5s6s.report import write_rows  # noqa: E402

SETTING = COMPLETE.with_(waist=25e-6, temperature=95.0)
AROUND = (-20, -14, -10, -8, -6, -4.5, -3.5, -2.5, -1.5, -0.5, 0.5, 1.5, 2.5, 3.5, 4.5, 6, 8, 10, 14, 20)
#: Power in W, two-photon modulation index behind a modulator of 40 MHz, places of the replicas, and atoms for each seed
CASES = ((0.225, 0.0, (0,), 12_000), (0.450, 0.0, (0,), 12_000), (0.225, 1.43, (0, 1), 6_000))
FREQUENCY, SEEDS = 40.0, 8


@lru_cache(None)
def clebsch(j1, m1, j2, m2, j, m):
    """Clebsch-Gordan coefficient by the formula of Racah."""
    if m1 + m2 != m or not abs(j1 - j2) <= j <= j1 + j2 or abs(m1) > j1 or abs(m2) > j2 or abs(m) > j:
        return 0.0
    f = lambda x: math.factorial(int(x))  # noqa: E731
    size = (2 * j + 1) * f(j + j1 - j2) * f(j - j1 + j2) * f(j1 + j2 - j) / f(j1 + j2 + j + 1)
    size = size * f(j + m) * f(j - m) * f(j1 - m1) * f(j1 + m1) * f(j2 - m2) * f(j2 + m2)
    total = 0.0
    for k in range(40):
        parts = (k, j1 + j2 - j - k, j1 - m1 - k, j2 + m2 - k, j - j2 + m1 + k, j - j1 - m2 + k)
        if min(parts) >= 0:
            total += (-1) ** k / math.prod(f(p) for p in parts)
    return math.sqrt(size) * total


def projections(j):
    return [-j + k for k in range(int(2 * j) + 1)]


def strength(spin, upper, lower):
    """Sum of the squares of the dipole elements from one state (J, F, m) to all states of the level (J, F)."""
    (ju, fu, mu), (jl, fl) = upper, lower
    total = 0.0
    for ml in projections(fl):
        q, element = ml - mu, 0.0
        if abs(q) <= 1:
            for mi in projections(spin):
                one = clebsch(ju, mu - mi, spin, mi, fu, mu) * clebsch(jl, ml - mi, spin, mi, fl, ml)
                element += one * clebsch(ju, mu - mi, Fraction(1), q, jl, ml - mi)
        total += element**2
    return total


def levels(spin, j):
    return [abs(spin - j) + k for k in range(int(2 * min(spin, j)) + 1)]


def cascade(spin=Fraction(5, 2), F=Fraction(3)):
    """Share of the decays of 6S to every level (J, F) of 5P, share of the decays of this level that returns to F."""
    half, out = Fraction(1, 2), []
    for j, part, lifetime in zip((half, 3 * half), decay_to_5p(), LIFETIME_5P):
        whole = sum(strength(spin, (half, F, F), (j, f)) for f in levels(spin, j))
        for f in levels(spin, j):
            share = strength(spin, (half, F, F), (j, f)) / whole
            if share > 0.0:
                each = [strength(spin, (j, f, f), (half, g)) for g in levels(spin, half)]
                out.append((part * share, each[levels(spin, half).index(F)] / sum(each), 1e-9 * lifetime))
    return out


def line(program, setting, nu, atoms, index=0.0, simple=0, workers=5):
    """The line for every seed. Atoms that are slow along the beam count little but matter, so they are drawn apart."""
    head = [setting.waist, WAVELENGTH, setting.retro, speed(setting.temperature), setting.length, setting.shift]
    head += [setting.coupling, GAMMA_NAT, index, FREQUENCY]
    of_atom = cascade()
    tail = f"{len(of_atom)}\n" + "\n".join(" ".join(map(repr, map(float, v))) for v in of_atom)
    tail += f"\n{len(nu)}\n" + " ".join(repr(float(x)) for x in nu)
    parts = ((0.0, 60.0 + index * FREQUENCY), (60.0 + index * FREQUENCY, 1e5))

    def run(job):
        seed, (low, high) = job
        text = " ".join(repr(float(v)) for v in (*head, low, high)) + f" {atoms} {seed} {simple}\n{tail}\n"
        out = subprocess.run([str(program)], input=text, capture_output=True, text=True, check=True).stdout
        return np.array([float(v.split()[1]) for v in out.splitlines()])

    jobs = [(seed, part) for seed in range(1, SEEDS + 1) for part in parts]
    with ThreadPoolExecutor(workers) as pool:
        found = np.array(list(pool.map(run, jobs)))
    return found.reshape(SEEDS, 2, -1).sum(1)


def main():
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        program = Path(folder) / "flight"
        subprocess.run(["cc", "-O3", "-ffast-math", str(HERE / "flight.c"), "-o", str(program), "-lm"], check=True)
        for power, index, copies, atoms in CASES:
            nu = np.concatenate([k * FREQUENCY + np.array(AROUND, float) for k in copies])
            whole, simple = (line(program, SETTING.with_(power=power), nu, atoms, index, v) for v in (0, 1))
            more = 16 * atoms  # the mean field needs few time steps, so its line gets more atoms
            mean = line(program, SETTING.with_(power=power), nu, more, index, 1)
            signal = mean.mean(0) + (whole - simple).mean(0)
            error = np.sqrt((mean.var(0, ddof=1) + (whole - simple).var(0, ddof=1)) / SEEDS)
            head = {"power_W": power, "index": index}
            rows += [
                head | {"detuning_MHz": f"{x:g}", "signal": f"{v:.6e}", "error": f"{e:.1e}"}
                for x, v, e in zip(nu, signal, error)
            ]
            print(power, index, f"error at most {error.max() / signal.max():.1e} of the height", flush=True)
    write_rows(HERE.parent / "results" / "flight.csv", rows)


if __name__ == "__main__":
    main()
