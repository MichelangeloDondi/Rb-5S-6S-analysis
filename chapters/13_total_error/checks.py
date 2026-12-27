"""Checks of chapter 13. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.imperfections import size_of  # noqa: E402
from rb5s6s.joint import JointFit  # noqa: E402
from rb5s6s.model import Line  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)

#: Of the beams those that move the result by more than 0.3%. The effect of the ring mode is not linear
PLANTED = ("compression", "trapped", "bend", "ripple sine 9", "halo", "angle", "focus")


def difference_of_the_programs():
    """Largest difference of the lines of both programs over the height, with one common factor for all powers."""
    truth = chapter.hidden_values()
    out = {}
    for (name, wave), lines in chapter.hidden_lines().items():
        h = truth[name]
        values = {
            "alpha": h["a"],
            "gain": h["g"] / h["q"] ** 2,
            "waist": h["q"],
            "length": h["h"],
            "lorentz": h["y"],
            "sigma2": h["s2"],
        }
        ours, theirs, own = [], [], []
        for k, (power, (x, v)) in enumerate(lines.items()):
            line = Line(chapter.OLD.with_(power=power, wave=wave)).evaluate(x - h["nu0"], ["line"], **values)["line"]
            ours.append(line)
            theirs.append(v)
            background = np.zeros((x.size, 2 * len(lines)))
            background[:, 2 * k], background[:, 2 * k + 1] = 1.0, x / 25.0
            own.append(background)
        design = np.column_stack([np.concatenate(ours), np.concatenate(own) * wave])
        target = np.concatenate(theirs)
        rest = target - design @ np.linalg.lstsq(design, target, rcond=None)[0]
        heights = np.repeat([v.max() for v in theirs], [v.size for v in theirs])
        out[name, wave] = float(np.abs(rest / heights).max())
    return out


def planted_faults():
    """Shift of the polarizability by a fault that the fit does not know, against the shift that the budget calculates.

    The difference is taken over the calculated shift, or over 0.1% of the polarizability if the shift is smaller.
    """
    conditions, start = chapter.experiment(chapter.HOUR)
    fit, length = JointFit(conditions, start), {"length": (1.0, chapter.LENGTH)}
    matrix, k = fit.information(), fit.names.index("length")
    matrix[k, k] += chapter.LENGTH**-2
    plain = [i for i, n in enumerate(fit.names) if not size_of(n) and n != "beta"]
    covariance = np.linalg.inv(matrix[np.ix_(plain, plain)])
    row = covariance[[fit.names[i] for i in plain].index("alpha")]
    out = []
    for name in PLANTED:
        expected = row @ matrix[plain, fit.names.index(name)] * size_of(name)
        data, _ = chapter.experiment(chapter.HOUR)
        for c in data:
            quantities = c.quantities(start | {name: size_of(name)})
            shape = c.axis[name](c.sweeps[0][0]) * size_of(name) if name in c.axis else 0.0
            loss = quantities.pop("compression") / c.full_scale
            quantities = {k: v for k, v in quantities.items() if k not in c.axis and k != "center"}
            x, _, noise = c.sweeps[0]
            unit = c.sweeps[0][1].max() / c.line.evaluate(x, ["line"], **c_plain(c, start))["line"].max()
            v = unit * c.line.evaluate(x + shape, ["line"], **quantities)["line"]
            c.sweeps = [(x, v * (1 - loss * v), noise)]
            known = [q for q in c.depends if size_of(q)]
            for q in known:
                del c.depends[q]
            c.depends["gain"], c.depends["center"], c.axis = {"gain": 1.0}, {"zero": 1.0}, {}
            c.depends["lorentz"] = {"lorentz": 1.0}
        first = {k: v for k, v in start.items() if not size_of(k) and k not in ("beta", "gas")} | {"lorentz": 0.09}
        found = JointFit(data, first, length).run(iterations=60)["alpha"] - 1
        print(f"{name}: {found:+.4f}, calculated {expected:+.4f}")
        out.append((found - expected) / max(abs(expected), 1e-3))
    return out


def c_plain(condition, start):
    """Quantities of the line without imperfections."""
    return {k: v for k, v in condition.quantities(start).items() if not size_of(k) and k != "center"}


def main():
    lines = difference_of_the_programs()
    blind = chapter.compare()
    ours = [r for r in blind if r["quantity"] in ("alpha", "gain")]
    return write_checks(
        HERE,
        {
            "lines of the two programs": (max(v for (_, wave), v in lines.items() if not wave), 2e-5),
            "the same with the standing wave": (max(v for (_, wave), v in lines.items() if wave), 5e-5),
            "hidden values without noise": (max((r["without_noise"] for r in ours), key=abs), 0.01),
            "error bars, second program": (np.mean([r["inside"] for r in ours]) - 0.6827, 0.05),
            "planted faults": (max(planted_faults(), key=abs), 0.2),
        },
    )


if __name__ == "__main__":
    sys.exit(not main())
