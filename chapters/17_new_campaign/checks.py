"""Checks of chapter 17. Writes results/checks.csv."""

import csv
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


def time_at_the_lines() -> float:
    """Largest relative difference between the time that the averages spend at a line, by their noise, and the hours."""
    settings, count = chapter.every_setting(), len(chapter.COMPONENTS)
    ratios = []
    for number, c in enumerate(chapter.campaign()):
        x, v, noise = c.sweeps[0]
        near = np.abs(x) < 10.0
        setting = settings[number // (2 * count)]
        one = chapter.noise_of(v[near], np.gradient(v[near], x[near]), chapter.height_of(setting))
        seconds = (one / noise[near]) ** 2 * chapter.SECONDS / chapter.POINTS / chapter.STEP  # for each MHz
        hours = chapter.SETTINGS_HOURS * (2 if number < 2 * count else 1)
        ratios.append(np.median(seconds) / (1800.0 * hours / (chapter.TO - chapter.FROM)))  # half of them each way
    return max(ratios, key=lambda r: abs(r - 1)) - 1


def main():
    blind = chapter.read_blind()
    pulls = {n: (b["found"] - b["hidden"]) / b["error"] for n, b in blind.items()}
    own = {n: v for n, v in pulls.items() if n in chapter.NAMES}
    with open(HERE / "results" / "forecast.csv", encoding="utf-8") as f:
        rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    day = chapter.day()
    near = min(rows, key=lambda r: abs(np.log(r["hours"] / day)))
    t, nu, _ = chapter.record((chapter.POWER, 130.0, 1.43), np.random.default_rng(1))
    turns = np.count_nonzero(np.diff(np.sign(np.diff(nu[::100]))))
    further = chapter.deviations()[:, 0]  # polarizability, limits of three standard errors
    with open(HERE / "results" / "blind_deviations.csv", encoding="utf-8") as f:
        squares = [float(r["mean_square"]) for r in csv.DictReader(f)]
    start = {n: abs(chapter.first()[n] - b["hidden"]) / b["error"] for n, b in blind.items() if n in chapter.NAMES}
    return write_checks(
        HERE,
        {
            "planted values, blind": (max(own.values(), key=abs), 3.3),  # exceeded by chance in one of 100
            "further campaigns, mean square of the deviations of all quantities but the copies": (
                np.mean(squares) - 1,
                0.1,
            ),
            "further campaigns, bias of the polarizability": (further.mean(), 0.2),
            "further campaigns, error of the polarizability": (further.std(ddof=1) - 1, 0.15),
            "error of the fit against the forecast": (blind["alpha"]["error"] / near["total"] - 1, 0.35),
            "time at the lines, by the noise of the averages over the hours": (time_at_the_lines(), 0.02),
            "samples and passes of a record": (abs(t.size - 500_000) + abs(turns - 5), 0.0),
        },
        {"values before the fit, largest deviation in errors": (max(start.values()), 3.0)},
    )


if __name__ == "__main__":
    sys.exit(not main())
