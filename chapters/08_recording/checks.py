"""Checks of chapter 8: the noise law against the 32 conditions of 2025. Writes results/checks.csv."""

import csv
import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.model import COMPLETE, Line  # noqa: E402
from rb5s6s.reference import VOLTS, WIDTHS  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.sweeps import Noise, sweeps  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)


def deviations(noise):
    """Mean deviation of the noise of every condition from the law."""
    ratios = {}
    with open(HERE / "results" / "noise_2025.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            signal, slope2, height = (float(r[k]) for k in ("signal_V", "slope2_V2_per_MHz2", "height_V"))
            law = noise.sigma(signal, slope2**0.5, height)
            key = (r["component"], r["temperature_C"], r["power_mW"])
            ratios.setdefault(key, []).append(float(r["variance_V2"]) ** 0.5 / law)
    return np.array([np.mean(v) - 1 for v in ratios.values()])


def main():
    off = deviations(Noise())
    # the simulated noise has the variance of the law, at the top and on the slope of the line
    x = np.repeat([0.4, 2.5, 15.0], 20000)
    setting = COMPLETE.with_(wave=False)
    _, signal, sigma = sweeps(Line(setting), 1, x, VOLTS, Noise(), None, **WIDTHS)[0]
    noisy = sweeps(Line(setting), 1, x, VOLTS, Noise(), np.random.default_rng(1), **WIDTHS)[0][1]
    spread = [(noisy - signal)[x == v].std() / sigma[x == v][0] - 1 for v in (0.4, 2.5, 15.0)]
    ordered = np.sort(np.abs(off))
    widths = chapter.repeated_widths()
    rate = chapter.rate_scatter(widths)[0]
    parts = {name: {k: v for k, v in widths.items() if k[0] == name} for name in ("4121", "4154", "4192", "4207")}
    return write_checks(
        HERE,
        {
            "noise law of 2025": (float(ordered[-1]), 0.16),
            "noise law of 2025, second largest deviation": (float(ordered[-2]), 0.11),
            "noise of the simulated samples": (float(np.abs(spread).max()), 0.02),
            "scatter of the repeats, each component": (
                max((chapter.spread(v, rate) - 1 for v in parts.values()), key=abs),
                0.25,
            ),
        },
        {
            "noise of the background independent of the signal": (
                float(np.abs(deviations(Noise((1.6e-6, 0, 0)))).max()),
                0.16,
            ),
            "scatter of the repeats by noise alone": (
                max((chapter.spread(v) - 1 for v in parts.values()), key=abs),
                0.25,
            ),
        },
    )


if __name__ == "__main__":
    sys.exit(not main())
