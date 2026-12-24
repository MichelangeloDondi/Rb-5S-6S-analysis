"""Checks of chapter 16. Needs no raw traces. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.report import write_checks  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)


def main():
    copies = chapter.read("copies")
    planted, found, error = (np.array([float(c[k]) for c in copies]) for k in ("planted", "found", "error"))
    off = found - planted
    each = [
        off[planted == b].mean() / (off[planted == b].std(ddof=1) / np.sum(planted == b) ** 0.5) for b in set(planted)
    ]
    joint = {r["case"]: r for r in chapter.read("joint")}
    best = joint["complete model, 225 mW"]
    rows = chapter.read("widths")
    means = chapter.power_series(rows)
    change = means[75][0] - means[225][0]
    return write_checks(
        HERE,
        {
            "planted values from the simulated copy": (max(each, key=abs), 2.0),
            "scatter of the copies over their error": (off.std(ddof=1) / error.mean() - 1, 0.2),
            "chi squared of the measured sweeps": (float(best["chi2"]) / float(best["dof"]) - 1, 0.02),
            "both models, change of the coefficient": (
                float(best["beta"]) - float(joint["weak drive, 225 mW"]["beta"]),
                float(best["beta_error"]),
            ),
        },
        {"width independent of the power, in errors": (change / np.hypot(means[75][1], means[225][1]), 3.0)},
    )


if __name__ == "__main__":
    sys.exit(not main())
