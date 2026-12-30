"""Checks of chapter 5. Writes results/checks.csv."""

import csv
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.atom import MHZ, PATH, cross, rates  # noqa: E402
from rb5s6s.closed import transit_line  # noqa: E402
from rb5s6s.experiment import component  # noqa: E402
from rb5s6s.model import WEAK, Setting, curves  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.spectrum import NU, area, at, jitter, moments, transform  # noqa: E402
from rb5s6s.trapped import RADII, RINGS, _infrared_rates, follow, infrared_light, trapped_light, waiting  # noqa: E402
from rb5s6s.vapor import table  # noqa: E402


PHOTONS = ("lost", "stored", "gained")


def second_program():
    """Atoms lost between 5 and 100 µm from the axis in the direction of the radius, over the second program."""
    with open(HERE / "second_program" / "results.csv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if (r["temperature_C"], r["waist_um"]) == ("130", "43")]
    r, theirs = (np.array([float(v[k]) for v in rows]) for k in ("radius_um", "net"))
    lost, _, gained = follow(85, 3, 130.0, 43e-6, 200_000, seed=2, moving=False)[0]
    ours = (lost - gained) * math.pi / 4
    edges = 1e6 * RINGS
    fine = np.linspace(5.0, 100.0, 951)
    here = ours[np.searchsorted(edges, fine, side="right") - 1]
    return float(here.sum() / np.exp(np.interp(fine, r[:-1], np.log(theirs[:-1]))).sum() - 1)


def direct_sum(power=0.225, size=0.1):
    """Loss of height by radiation trapping from the equations of chapter 3 on every trajectory, over that of the
    tables.

    The light has `size` times its calculated strength, so that the first order is enough.
    """
    s, own, waist = Setting(power=power, trapped=True), component(85, 3), 43e-6
    plain, dense = (curves(s.with_(trapped=v), trapped=size - 1.0)["line"] for v in (False, True))
    nu = np.array([0.5])
    top, change = at(plain, nu), at(dense - plain, nu)
    r, r_weights = np.polynomial.legendre.leggauss(16)
    r, r_weights = 1.15 * (r + 1.0), 1.15 * r_weights
    a, most = np.exp(-2.0 * r**2)[:, None], MHZ * s.transit
    rate = size * most * top  # 1/s, for an excitation and waist^2
    around = np.exp(-2.0 * (np.linspace(0.0, 30.0, 1200)[:, None] / RADII) ** 2)
    of_kind = np.linalg.lstsq(
        around,
        np.array(
            [trapped_light().profile((85, 3), 130.0, waist, np.linspace(0.0, 30.0, 1200) * waist, k) for k in PHOTONS]
        ).T,
        rcond=None,
    )[0].T
    infrared = infrared_light((85, 3), 130.0, waist, s.transit)[0]
    total = 0.0
    for x, weight in zip(*rates(30, 0.5 * most, 4.0 * most)):
        y, n = x / most, int(max(240, 2.0 * PATH / x * MHZ * 3.5 / 0.15))
        if y < 0.004:
            continue
        t, wait = np.linspace(-PATH, PATH, 2 * n + 1), own.storage * x
        u, middle, h = np.exp(-2.0 * t**2)[:, None, None], t[1::2], 2.0 * PATH / x / n
        across = np.exp(-2.0 * (r[:, None] / RADII) ** 2)  # by path and Gaussian
        along = np.exp(-2.0 * (middle[:, None] / RADII) ** 2)
        returned = np.array([waiting(middle, v, wait) for v in RADII]).T / wait
        before = np.array([v * math.sqrt(math.pi / 8.0) * math.erfc(math.sqrt(2.0) * PATH / v) / x for v in RADII])
        held = np.array([float(waiting(-PATH, v, wait)) / x for v in RADII])
        lost, stored, gained = (rate * (across * c) for c in of_kind)
        own_light = rate * (across * infrared)
        ratio = _infrared_rates((85, 3), 110.0)[1]
        vapor = [along @ v.T for v in (lost, stored)] + [returned @ gained.T, along @ own_light.T]
        vapor = [v[:, :, None] for v in (*vapor, ratio * vapor[-1])]
        start = 1.0 - lost @ before - stored @ held + gained @ (before - held)
        with_it, without = (
            cross(own, u[1::2] * a * s.shift, u[::2] * a * s.coupling, nu[None], h, vapor=light, start=first)
            for light, first in ((vapor, (start[:, None], (stored @ held)[:, None])), (None, (1.0, 0.0)))
        )
        total += 4.0 * weight / most * y**2 * math.exp(-(y**2)) * r_weights @ (with_it - without)
    return float((total / change)[0] - 1)


def main():
    setting = Setting(strong=False)
    atom, b = table(component(85, 3)), setting.transit
    width = atom.atom.width

    def sum_of_widths(extra):
        """The line with collisions against the closed line of an atom with a larger natural width."""
        line = atom.line(0.0, WEAK, b, extra)["line"]
        closed = transit_line(NU, b, width + extra)
        return float(np.abs(line / area(line) - closed).max() / closed.max())

    line = curves(setting)["line"]
    third = moments(line, width, b)[2]
    # the laser noise is a factor exp(-2 pi^2 sigma^2 t^2) of the transform. It adds no phase, while the third moment
    # is a curvature of the phase
    t = np.array([0.05, 0.1, 0.2])
    curvature = (2 * math.pi * 0.1) ** 3 * third / 6
    ratio = transform(jitter(line, 0.37), t) / transform(line, t)
    collided = atom.line(setting.shift, WEAK, b, 0.12)["line"]
    return write_checks(
        HERE,
        {
            "sum of Lorentzian widths": (max(sum_of_widths(e) for e in (0.12, 0.3, 1.0)), 1e-6),
            "third moment unchanged": (float(np.abs(np.angle(ratio)).max() / curvature), 1e-6),
            "transform with laser noise": (
                float(np.abs(ratio * np.exp(2 * (math.pi * 0.37 * t) ** 2) - 1).max()),
                1e-6,
            ),
            "third moment with collisions": (moments(collided, width + 0.12, b)[2] / third - 1, 1e-3),
            "trapped light, second program": (second_program(), 0.05),
            "light of the vapor against a direct sum": (direct_sum(), 0.02),
        },
        {"collisions wrong by 1%": (sum_of_widths(0.303) - sum_of_widths(0.3) + 0.01 * 0.3 / width, 1e-6)},
    )


if __name__ == "__main__":
    sys.exit(not main())
