"""Checks of chapter 15. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.joint import JointFit  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)

#: Quantities that need a part of the day, and the part
NEEDED = {
    "beta": "temperatures",
    "gas": "temperatures",
    "pressure": "temperatures",
    "mismatch": "wide sweep",
    "alpha": "wide sweep",
    "speed": "wide sweep",
    "waist": "wide sweep",
    "length": "wide sweep",
}
HIDDEN = {"gain": 0.96, "waist": 1.02, "speed": 1.01, "alpha": 1.08, "loss": 0.002, "rate": 0.004, "mismatch": 0.03}
HIDDEN["trapped"] = 0.1


def hidden_day():
    """Largest deviation of the hidden values from what the fit of a whole day without noise finds."""
    start, planted = chapter.first(), chapter.first() | HIDDEN
    data = []
    for name in chapter.PLANS["whole day"]:
        for c in chapter.conditions(name):
            x, _, noise = c.sweeps[0]
            of_line, of_sweep = JointFit([c], planted).quantities(c, np.array(list(planted.values())))
            nu = x * (1 + of_sweep["stretch"]) - of_sweep["center"] + of_sweep["bend"] * c.axis["bend"](x)
            v = c.line.evaluate(nu, ["line"], **of_line)["line"]
            v = c.sweeps[0][1].max() / v.max() * v
            c.sweeps, c.scatter = [(x, v * (1 - of_sweep["compression"] / c.full_scale * v), noise)], 0.0
            data.append(c)
    fit = JointFit(data, start).run(iterations=80)
    return max((fit[k] - v for k, v in HIDDEN.items()), key=abs)


def main():
    names, parts = chapter.information()
    found = chapter.table(names, parts)
    whole = found["whole day"]
    known = sum(found[part][name] < 100 * whole[name] for name, part in NEEDED.items())
    kept = max(
        found[part][name] / whole[name]
        for part in found
        for name in ("gain", "waist", "speed", "zero")
        if NEEDED.get(name) != part and np.isfinite(found[part][name])
    )
    return write_checks(
        HERE,
        {
            "hidden values of a day without noise": (hidden_day(), 1e-3),
            "quantity lost without its series": (known, 0),
            "largest factor of the other quantities": (kept, 20.0),
            "quadratic Zeeman shift by hand": (chapter.zeeman() / (2.086 * (0.5556 + 0.7778)) - 1, 1e-3),
        },
        {"a day without the wide sweep, error of the polarizability": (found["wide sweep"]["alpha"], 0.1)},
    )


if __name__ == "__main__":
    sys.exit(not main())
