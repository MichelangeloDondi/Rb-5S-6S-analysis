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
    _, no_force, _ = chapter.read("measured_tests")
    size = lambda row: (float(row["light_force"]), float(row["light_force_error"]))  # noqa: E731
    speeds = chapter.read("positronium_one_speed")
    ours, theirs = (
        np.array([float(r[k]) for r in chapter.read("positronium_line")]) for k in ("this_program", "published")
    )
    here, there = chapter.read("positronium_spectrum")
    keys = ("polarization", "axis_reversed", "errors", "dips", "highest_power", "light_shift")
    near = {tuple(r[k] for k in keys): float(r["Q"]) for r in chapter.read("nanofiber")}
    signs = [v / near[*key[:5], "-0.9656"] for key, v in near.items() if key[5] == "1" and key[1] == "False"]
    # a fit with a wider limit of the power or with one more dip cannot be worse
    nested = [v / near[*key[:4], "1.8", key[5]] - 1 for key, v in near.items() if key[4] == "6.0"]
    nested += [v / near[*key[:3], "1", *key[4:]] - 1 for key, v in near.items() if key[3] == "2"]
    ytterbium = {r["quantity"]: (float(r["value"]), float(r["error"])) for r in chapter.read("ytterbium")}
    with_power, without = (ytterbium[f"polarizability {k} the measured power"] for k in ("with", "without"))
    (value, error), (nothing, spread) = size(every), size(no_force)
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
            "nanofiber, Q of the calculated over the opposite sign": (max(signs), 0.5),
            "nanofiber, a wider fit is worse": (max(0.0, *nested), 1e-3),
            "positronium of one speed, ionized": (max(float(r["ionized_largest_difference"]) for r in speeds), 2e-4),
            "positronium of one speed, excited": (max(float(r["excited_largest_difference"]) for r in speeds), 4e-3),
            "positronium, line of the experiment": (np.abs(ours - theirs).max() / theirs.max(), 0.01),
            "positronium, chi squared against the published line": (float(here["chi2"]) - float(there["chi2"]), 1.0),
            "ytterbium against the published value, in errors": ((with_power[0] - 0.312) / 0.034, 1.0),
            "ytterbium without the power, in errors": ((without[0] - 0.312) / np.hypot(without[1], 0.034), 1.0),
            "random signs with a light force as large": (float(chapter.read("measured_signs")[0]["share"]), 1e-3),
        },
        {
            "published lines, usual analysis": (min(slopes.values()) - 1, 0.015),
            "nanofiber, Q per point with a reversed axis": (
                near["linear", "True", "assumed", "1", "6.0", "1"] / 144,
                5.0,
            ),
        },
    )


if __name__ == "__main__":
    sys.exit(not main())
