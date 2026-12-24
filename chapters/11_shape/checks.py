"""Checks of chapter 11. Needs the package twinfit. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from twinfit import families  # noqa: E402

from rb5s6s.model import COMPLETE, Line  # noqa: E402
from rb5s6s.reference import SAMPLES, VOLTS, WIDTHS  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.sweeps import Noise, sweeps  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)


def standardized(x, v, center, order):
    """Moment of |x - center|^order over the second one, and its derivatives by the samples."""
    weights = families.moments((0.0, 2.0, order), "distance")(x - center, v)
    reach = np.abs(x - center).max()
    zero, two, some = (float(w @ v) for w in weights)
    value = some / zero / (two / zero) ** (order / 2)
    by = np.array([(order / 2 - 1) * value / zero, -order / 2 * value / two, value / some])
    second = np.zeros((3, 3))
    a = np.array([order / 2 - 1, -order / 2, 1.0])
    m = np.array([zero, two, some])
    second = value * np.outer(a / m, a / m) - np.diag(value * a / m**2)
    return value, by, second, np.array(weights), reach


def noise_bias(order=4.0):
    """Mean change of a standardized moment by the noise: from 1000 sweeps, over the second derivatives by hand."""
    x = np.arange(-12.0, 12.0, 1 / SAMPLES)
    line = Line(COMPLETE.with_(power=0.075, wave=False))
    _, signal, sigma = sweeps(line, 1, x, VOLTS, Noise(), None, **WIDTHS)[0]
    value, by, second, weights, _ = standardized(x, signal, 0.17, order)
    covariance = (weights * sigma**2) @ weights.T
    expected = 0.5 * np.sum(second * covariance)
    rng = np.random.default_rng(4)
    changes = []
    for _ in range(1000):  # the linear part of the change has no mean and is taken away
        noisy = signal + 8.0 * sigma * rng.normal(size=x.size)
        changes.append(standardized(x, noisy, 0.17, order)[0] - value - by @ (weights @ (noisy - signal)))
    return np.mean(changes) / (64.0 * expected) - 1


def main():
    orders = (0.5, 1.0, 1.7, 3.0, 5.0)
    limit = max(abs(chapter.window_moment(k, 0.05)[0] / (3 ** (k / 2) / (k + 1)) - 1) for k in orders)
    # the same moment of the same sweep with the weights of twinfit and from the line itself
    x, w = np.polynomial.legendre.leggauss(400)
    x = 6.0 * x
    line = Line(COMPLETE.with_(wave=False)).evaluate(x + 0.4, ["line"], **WIDTHS)["line"]
    rule = families.moments((3,), "power")(x, line)[0]
    from_twinfit = float((rule * w) @ line) * np.abs(x).max() ** 3
    from_core = float((w * line * x**3).sum())
    return write_checks(
        HERE,
        {
            "window to zero": (limit, 1e-3),
            "twinfit against the core": (from_twinfit / from_core - 1, 1e-6),
            "bias of the noise": (noise_bias(), 0.1),
        },
        {"window of 5 MHz": (chapter.window_moment(3.0, 5.0)[0] / (3**1.5 / 4) - 1, 1e-3)},
    )


if __name__ == "__main__":
    sys.exit(not main())
