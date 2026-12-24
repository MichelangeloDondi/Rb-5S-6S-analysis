"""Checks of chapter 9. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.design import Run, errors, information  # noqa: E402
from rb5s6s.model import COMPLETE  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)


def smallest(matrix, names, pair):
    """Smallest eigenvalue over the largest for two quantities, each in units of its own error."""
    i = [names.index(name) for name in pair]
    part = matrix[np.ix_(i, i)]
    scale = np.sqrt(np.diag(part))
    values = np.linalg.eigvalsh(part / np.outer(scale, scale))
    return abs(values[0] / values[-1])


def main():
    by_hand, found = np.array(list(chapter.BY_HAND.values())), np.array(list(chapter.exponents().values()))
    here = COMPLETE
    one, two = [Run(here, 100)], [Run(here, 100), Run(here.with_(temperature=70.0), 100)]
    names, alone = information(one)
    _, both = information(two)
    # twice the sweeps have half the variance, except for the scatter of the laser that belongs to every sweep
    _, double = information([Run(here, 200)])
    keep = ("gas", "beta", "length")
    ratio = errors(double, names, keep)["alpha"] / errors(alone, names, keep)["alpha"]
    return write_checks(
        HERE,
        {
            "exponents": (float(np.abs(found - by_hand).max()), 0.02),
            "sum of two widths": (smallest(alone, names, ("beta", "gas")), 1e-10),
            "error against the number of sweeps": (ratio * 2**0.5 - 1, 1e-6),
        },
        {"sum of two widths at two temperatures": (smallest(both, names, ("beta", "gas")), 1e-10)},
    )


if __name__ == "__main__":
    sys.exit(not main())
