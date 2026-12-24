"""Checks of chapter 10. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.model import Setting, curves  # noqa: E402
from rb5s6s.reference import three_ways  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)


def main():
    nu = 0.37 + np.linspace(-18, 18, 401)
    line = at(curves(Setting(strong=False), alpha=0.0)["line"], nu - 0.37)
    # the same factor with the profile of the library, which knows the time that the atoms spend in the light
    thin = chapter.THIN
    library = three_ways(thin)["factor"]
    return write_checks(
        HERE,
        {
            "off: center of a line without light shift": ((chapter.center(nu, line)[0] - 0.37) / 0.53, 1e-6),
            "correction at low power": (chapter.weak_factor(0.05, 43e-6) - 0.975, 2e-3),
            "factor with another symmetric profile": (chapter.factor(thin, 0.225)[0] / library - 1, 0.01),
        },
        {"length ignored": (chapter.factor(chapter.COMPLETE, 0.225)[0] / library - 1, 0.01)},
    )


if __name__ == "__main__":
    sys.exit(not main())
