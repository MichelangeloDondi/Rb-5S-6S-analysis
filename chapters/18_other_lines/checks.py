"""Checks of chapter 18. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s import other_lines  # noqa: E402
from rb5s6s.model import Setting  # noqa: E402
from rb5s6s.polarizability import alpha  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)


def asymmetry(column, temperature):
    """Signal on one side of the symmetric center minus the other side, over the sum, from 5 to 40 kHz and at 1 W."""
    rows = [
        r
        for r in chapter.read("hydrogen_lines")
        if float(r["power_W"]) == 1 and float(r["temperature_mK"]) == temperature
    ]
    x, v = (np.array([float(r[k]) for r in rows]) for k in ("laser_detuning_kHz", column))
    keep = np.abs(x) > chapter.CUSP
    center = chapter.symmetric_center(2 * x[keep], v[keep])
    line, far = CubicSpline(2 * x, v), np.linspace(5, 40, 141)
    return (line(center + far) - line(center - far)).sum() / (line(center + far) + line(center - far)).sum()


def main():
    found = chapter.read("hydrogen")[-1]
    equal = Setting(retro=1.0)
    measured, _ = other_lines.rubidium_5d()
    slopes = chapter.usual(chapter.published())
    every = chapter.read("measured_families")[0]
    _, without, _ = chapter.read("measured_tests")
    size = lambda row: (float(row["light_force"]), float(row["light_force_error"]))  # noqa: E731
    (value, error), (nothing, spread) = size(every), size(without)
    return write_checks(
        HERE,
        {
            "hydrogen 1S-2S asymmetry": (
                max((asymmetry("fit", t) / asymmetry("published", t) - 1 for t in (10, 50)), key=abs),
                0.05,
            ),
            "published lines, largest deviation": (max((float(found[n]) - 1 for n in chapter.START), key=abs), 0.015),
            "ratio of 5S-6S from the setting": (
                equal.shift / equal.coupling / other_lines.ratios()["Rb 5S-6S, 993 nm"] - 1,
                1e-6,
            ),
            "778 nm, measured shift against the ground state alone": (
                measured / -alpha("5S", 2e7 / other_lines.E_5D_CM) - 1,
                0.1,
            ),
            "measured lines, light force against the calculation, in errors": ((value - 1) / error, 2.0),
            "simulated scans without light force, in errors": (nothing / spread, 2.0),
            "random signs with a light force as large": (float(chapter.read("measured_signs")[0]["share"]), 1e-3),
        },
        {
            "published lines, usual analysis": (min(slopes.values()) - 1, 0.015),
            "measured lines without light force, in errors": (value / error, 3.0),
        },
    )


if __name__ == "__main__":
    sys.exit(not main())
