"""Checks of chapter 4. Writes results/checks.csv."""

import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import j1

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.beam import ClippedBeam  # noqa: E402
from rb5s6s.beams import Pair  # noqa: E402
from rb5s6s.constants import BORE_RADIUS, LENS_F, WAVELENGTH  # noqa: E402
from rb5s6s.model import Setting, curves  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402


def excess(**mismatch):
    """Shift over coupling above its smallest value, from a sum over the plane of the focus."""
    setting = Setting(retro=1.0)
    x = np.linspace(-3, 3, 601) * setting.waist
    shift, coupling = Pair(setting, **mismatch)(*np.meshgrid(x, x))
    return math.sqrt((shift**2).sum() / (coupling**2).sum()) / (setting.shift / setting.coupling) - 1


def main():
    angle = math.radians(5)
    # a wide beam lights the bore evenly, and its focus is the pattern of Airy
    edge = brentq(lambda v: (2 * j1(v) / v) ** 2 - math.exp(-2), 1, 3.5)
    airy = edge * WAVELENGTH * LENS_F / (2 * math.pi * BORE_RADIUS)
    # moments of the line over the detected length of a Gaussian beam, for a weak drive
    long = Setting(length=3.4e-3, strong=False)
    z = 3.4e-3 / (math.pi * long.waist**2 / WAVELENGTH)
    lower = 0.5 * (z / (1 + z**2) + math.atan(z)) / math.atan(z)
    short, thin = (curves(Setting(length=v))["line"] for v in (1e-6, 0.0))
    return write_checks(
        HERE,
        {
            "off: line of chapter 3 for a short length": (float(np.abs(short / thin - 1).max()), 1e-6),
            "offset of the return": (excess(offset=0.2) / 0.2**2 * 4 - 1, 0.05),
            "width of the return": (excess(width=1.1) / 0.1**2 * 4 / (1.05 / 1.1) ** 2 - 1, 0.05),
            "angle of the polarizations": (excess(angle=angle) / angle**2 * 2 - 1, 0.05),
            "clipped focus": (ClippedBeam(1.0).waist / airy - 1, 0.01),
            "mean shift over the length": (mean_shift(long) / (2 / 3 * long.shift * lower) - 1, 1e-4),
        },
        {"offset wrong by a factor of two": (excess(offset=0.4) / 0.2**2 * 4 - 1, 0.05)},
    )


def mean_shift(setting):
    """Mean of the line in MHz, from the phase of its Fourier transform at a short time."""
    from rb5s6s.spectrum import area, transform

    t = 1e-3
    line = curves(setting)["line"]
    return float(np.angle(transform(line, [t])[0] / area(line)) / (2 * math.pi * t))


if __name__ == "__main__":
    sys.exit(not main())
