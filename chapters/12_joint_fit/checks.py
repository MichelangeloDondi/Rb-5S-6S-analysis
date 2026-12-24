"""Checks of chapter 12. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.design import errors, information  # noqa: E402
from rb5s6s.joint import JointFit  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)

HIDDEN = {"alpha": 1.12, "gain": 0.93, "waist": 1.03, "length": 0.9, "lorentz": 0.21, "sigma2": 0.11, "zero": 0.06}


def without_noise():
    """Largest relative error of the values that the joint fit finds in sweeps without noise, far from its start."""
    conditions = []
    for run in chapter.RUNS:
        c = run.condition(stable=True)
        x, believed, noise = c.sweeps[0]
        c.depends["lorentz"] = {"lorentz": 1.0}
        here = {k: v for k, v in HIDDEN.items() if k != "zero"}
        line = c.line.evaluate(x - HIDDEN["zero"], ["line"], **here)["line"]
        c.sweeps = [(x, believed.max() / line.max() * line, noise)]
        conditions.append(c)
    fit = JointFit(conditions, chapter.FIRST).run(iterations=80)
    return max(abs(fit[k] - v) / (abs(v) if k != "zero" else 1.0) for k, v in HIDDEN.items())


def main():
    found = chapter.read()
    inside = {k: np.mean(np.abs(found[k] - 1) < found[f"{k}_error"]) for k in ("joint", "five", "intensity", "shape")}
    names, matrix = information(chapter.RUNS)
    matrix[names.index("length"), names.index("length")] += chapter.LENGTH**-2
    expected = errors(matrix, names)["alpha"]
    return write_checks(
        HERE,
        {
            "hidden values without noise": (without_noise(), 1e-3),
            "error bars": (max((inside[k] - 0.6827 for k in ("joint", "five", "intensity")), key=abs), 0.05),
            "error bars, shape alone": (inside["shape"] - 0.6827, 0.1),
            "scatter against the forecast": (found["joint"].std(ddof=1) / expected - 1, 0.1),
        },
        {"error bars half as large": (np.mean(np.abs(found["joint"] - 1) < 0.5 * found["joint_error"]) - 0.6827, 0.05)},
    )


if __name__ == "__main__":
    sys.exit(not main())
