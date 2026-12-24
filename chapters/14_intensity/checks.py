"""Checks of chapter 14. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np
from scipy.special import jv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.experiment import two_photon_element  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)


def error_of_the_coupling():
    """Relative error of the calculated two-photon matrix element, from the errors of the published dipole elements."""
    from rb5s6s import experiment

    value, total = two_photon_element(), 0.0
    for level in experiment.ELEMENTS.values():
        for n, pair in level.items():
            for k in (0, 1):
                level[n] = tuple((v[0] + v[1], v[1]) if j == k else v for j, v in enumerate(pair))
                total += (two_photon_element() - value) ** 2
                level[n] = pair
    return total**0.5 / value


def main():
    found = chapter.read()
    carrier = [p * jv(0, both) for p, both in chapter.SERIES["constant carrier"]]
    one, alone = chapter.forecast("depth", 25e-6), chapter.forecast("depth", 25e-6, metered=False)
    return write_checks(
        HERE,
        {
            "light 10% weaker": ((1 - found["gain"].mean()) / (1 - chapter.WEAKER) - 1, 0.2),
            "polarizability is found at the same time": (found["alpha"].mean() - 1, 0.005),
            "error bars of the intensity": (
                np.mean(np.abs(found["gain"] - chapter.WEAKER) < found["gain_error"]) - 0.6827,
                0.15,
            ),
            "drive of the central copy stays": (np.ptp(carrier) / np.mean(carrier), 1e-6),
            "depth series needs no power meter": (alone[1] / one[1] - 1, 1e-3),
            "error of the calculated coupling": (error_of_the_coupling(), 0.003),
        },
        {"intensity taken as believed": (found["gain"].mean() - 1, 0.02)},
    )


if __name__ == "__main__":
    sys.exit(not main())
