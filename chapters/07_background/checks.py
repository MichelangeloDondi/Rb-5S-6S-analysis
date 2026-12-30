"""Checks of chapter 7. Writes results/checks.csv. Takes half a minute."""

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s import background  # noqa: E402
from rb5s6s.atom import MHZ, PATH, cross, excitations  # noqa: E402
from rb5s6s.beams import Pair, shift_over_coupling  # noqa: E402
from rb5s6s.constants import KB, MASS, WAVELENGTH  # noqa: E402
from rb5s6s.experiment import component  # noqa: E402
from rb5s6s.model import WEAK, Setting, curves  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402

ATOM = component(85, 3)


def area_from_one_atom(f=60.0):
    """Area of the two side lines over that of the narrow line, for a fast atom in both beams and a weak excitation."""
    nu, x, n = np.arange(-400.0, 400.0, 0.5), 6.5e6, 6000
    t = np.linspace(-PATH, PATH, 2 * n + 1)[:, None, None] / x
    u = np.exp(-2 * (x * t) ** 2) * (1 + np.cos(MHZ * f * t + np.array([[0.3], [2.4], [4.5]])))
    whole = cross(ATOM, 0.8 * u[1::2], WEAK * u[::2], nu, 2 * PATH / x / n).mean(0).sum()
    return whole / excitations(ATOM, 0.8, WEAK, x, nu).sum() - 1


def plane(**mismatch):
    """Excess of the background and shift over coupling, from sums over the plane of the focus."""
    setting = Setting(retro=mismatch.pop("power", 1.0))
    x = np.linspace(-3, 3, 401) * setting.waist
    shift, coupling = Pair(setting, **mismatch)(*np.meshgrid(x, x))
    # the squares of the intensities follow from their sum and their product
    total = shift / setting.shift * (1 + setting.retro)
    product = (coupling / setting.coupling) ** 2 * setting.retro
    parallel = product / math.cos(mismatch.get("angle", 0.0)) ** 2
    squares = (total**2 - 2 * parallel).sum()
    smallest = Setting(retro=1.0)
    ratio = math.sqrt((shift**2).sum() / (coupling**2).sum()) / (smallest.shift / smallest.coupling)
    return squares / (2 * product.sum()) - 1, ratio - 1


def main():
    cases = {"power": 1.35, "width": 1.2, "offset": 0.2}
    quarter = [plane(**{name: value}) for name, value in cases.items()]
    turned = plane(angle=math.radians(10))
    s = Setting()
    nu = np.linspace(-8, 9, 12)
    still = background.standing_wave(ATOM, 0.0, WEAK, s.transit, 130, nu) / WEAK**2
    moved = background.standing_wave(ATOM, s.shift, WEAK, s.transit, 130, nu) / WEAK**2
    weak = curves(s.with_(strong=False))["line"].max() / s.coupling**2
    strong = background.standing_wave(ATOM, s.shift, s.coupling, s.transit, 130, nu)
    slow = background.slow_atom_table().change(s.shift, s.coupling, s.transit, background.doppler_sigma(130))
    change, tilt = slow["line"]
    table = at(change, nu) + tilt * nu / (nu**2 + background.WIDE**2)
    by_hand = 2 / WAVELENGTH * math.sqrt(8 * math.log(2) * KB * 403.15 / MASS[85]) * 1e-6
    return write_checks(
        HERE,
        {
            "off: slow atoms without light shift": (float(np.abs(still).max() / weak), 2e-5),
            "slow atoms, table against direct sum": (
                float(np.abs(table / strong - 1)[np.abs(strong) > 1e-4 * weak].max()),
                0.1,
            ),
            "area of the background": (area_from_one_atom() / 0.5 - 1, 0.01),
            "width of the background": (2.35482 * background.doppler_sigma(130) / by_hand - 1, 1e-4),
            "rule of a quarter": (max((ratio / (excess / 4) - 1 for excess, ratio in quarter), key=abs), 0.05),
            "rule of a half": (turned[1] / (turned[0] / 2) - 1, 0.05),
            "both from the closed formulas": (shift_over_coupling(offset=0.2) - 1 - quarter[2][1], 1e-6),
        },
        {"slow atoms with light shift": (float(np.abs(moved).max() / weak), 2e-5)},
    )


if __name__ == "__main__":
    sys.exit(not main())
