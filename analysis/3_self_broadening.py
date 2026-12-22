"""Step 3. Self-broadening coefficient from all 159 line traces.

All traces are fitted at once. The collisional width is beta * density + offset, where the offset stands for every
Lorentzian broadening that does not depend on the density. The laser linewidth is free in each condition. The fit is
repeated for a range of assumed waists, without the offset, and with other choices of the analysis.
Writes results/self_broadening.csv, results/self_broadening_errors.csv and results/waist_from_the_line.csv, the waist
of the best fit. Needs the raw traces and step 1.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s.beam import GaussianBeam  # noqa: E402
from rb5s6s.campaign import best_waist, fit_campaign, load_campaign  # noqa: E402
from rb5s6s.constants import WAIST  # noqa: E402
from rb5s6s.density import relative_error  # noqa: E402
from rb5s6s.light_shift import peak_shift  # noqa: E402
from rb5s6s.line import Lines  # noqa: E402
from rb5s6s.tables import write_table  # noqa: E402

RESAMPLINGS = 100
WAISTS_UM = (41, 42, 42.5, 43, 43.5, 44, 45, 46)
records = lru_cache(load_campaign)

#: Name of the analysis, the conditions that it uses, the options of the beam, and the options of the fit
VARIANTS = [
    ("exact frequency axis", {}, {}, {"exact_axis": True}),
    ("fit within ±14 MHz", {}, {}, {"half_window": 14.0}),
    ("fit within ±24 MHz", {}, {}, {"half_window": 24.0}),
    ("one laser linewidth for all", {}, {}, {"one_laser": True}),
    ("with the calculated light shift", {}, {}, {"light_shift": None}),
    ("ideal Gaussian beam of 40.5 µm", {}, {"beam": GaussianBeam(40.5e-6)}, {}),  # its best waist
    ("collected length 2 mm shorter", {}, {"longer": -2e-3}, {}),
    ("collected length 2 mm longer", {}, {"longer": +2e-3}, {}),
    ("without 70 °C", {"temperature": (90, 110, 130)}, {}, {}),
    ("without 90 °C", {"temperature": (70, 110, 130)}, {}, {}),
    ("without 110 °C", {"temperature": (70, 90, 130)}, {}, {}),
    ("only 225 mW", {"power": (225,)}, {}, {}),
    ("only ⁸⁵Rb", {"peak": ("4154", "4192")}, {}, {}),
    ("only ⁸⁷Rb", {"peak": ("4121", "4207")}, {}, {}),
    ("vapor 2 °C warmer", {}, {}, {"warmer": 2.0}),
    ("vapor pressure of Nesmeyanov", {}, {}, {"vapor": "nesmeyanov"}),
]


def analyze(job):
    name, waist, chosen, beam, options, seed = job
    data = [
        r
        for r in records()
        if all(value in chosen.get(k, (value,)) for k, value in zip(("peak", "temperature", "power"), r.key))
    ]
    if seed is not None:  # draw the sweeps of each condition again, with replacement
        rng = np.random.default_rng(seed)
        data = [replace(r, traces=[r.traces[i] for i in rng.integers(0, len(r.traces), len(r.traces))]) for r in data]
    lines = Lines(waist, **beam)
    if "light_shift" in options:
        options = {"light_shift": peak_shift(1.0, lines.beam)}
    fit = fit_campaign(data, lines, density_law=True, **options)
    offset = options.get("offset", True)
    return {
        "analysis": name,
        "waist_um": round(1e6 * waist, 1),
        "beta_khz": 1e3 * fit["beta"],
        "beta_err_khz": 1e3 * fit.error("beta"),
        "offset_khz": 1e3 * fit["offset"] if offset else "",
        "offset_err_khz": 1e3 * fit.error("offset") if offset else "",
        "chi2": f"{fit.chi2:.1f}",
        "dof": fit.dof,
    }


def error_budget(rows) -> list[dict]:
    """Contributions to the uncertainty of the coefficient at the assumed waist of 43 +- 1 um."""
    beta = {(r["analysis"], r["waist_um"]): r["beta_khz"] for r in rows}
    center = beta["with offset", 43]
    parts = {
        "fit (noise and frequency axis)": next(
            r["beta_err_khz"] for r in rows if r["analysis"] == "with offset" and r["waist_um"] == 43
        ),
        "vapor density": relative_error() * center,
        "waist, 1 µm": 0.5 * abs(beta["with offset", 44] - beta["with offset", 42]),
        "light shift, calculated": abs(beta["with the calculated light shift", 43] - center),
        "collected length, 2 mm": 0.5
        * abs(beta["collected length 2 mm longer", 43] - beta["collected length 2 mm shorter", 43]),
    }
    parts["total"] = np.sqrt(sum(p**2 for p in parts.values()))
    return [{"contribution": name, "khz": value} for name, value in parts.items()]


def main():
    jobs = [("with offset", w * 1e-6, {}, {}, {}, None) for w in WAISTS_UM]
    jobs += [("without offset", w * 1e-6, {}, {}, {"offset": False}, None) for w in WAISTS_UM]
    jobs += [(name, WAIST, chosen, beam, options, None) for name, chosen, beam, options in VARIANTS]
    resampled = [("", WAIST, {}, {}, {}, seed) for seed in range(RESAMPLINGS)]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(analyze, jobs + resampled))
    beta = np.array([r["beta_khz"] for r in rows[len(jobs) :]])
    rows = rows[: len(jobs)] + [
        {
            "analysis": f"mean of {RESAMPLINGS} resamplings of the sweeps",
            "waist_um": round(1e6 * WAIST, 1),
            "beta_khz": beta.mean(),
            "beta_err_khz": beta.std(ddof=1),
            "offset_khz": "",
            "offset_err_khz": "",
            "chi2": "",
            "dof": "",
        }
    ]
    write_table("self_broadening", rows)
    budget = error_budget(rows)
    write_table("self_broadening_errors", budget)
    print("beta in kHz per 1e12 cm^-3")
    for r in rows:
        print(
            f"{r['analysis']:<36} {r['waist_um']} um   beta {r['beta_khz']:.2f} +- {r['beta_err_khz']:.2f}"
            + (f"   offset {r['offset_khz']:+.0f} +- {r['offset_err_khz']:.0f} kHz" if r["offset_khz"] != "" else "")
        )
    waists = []
    for name in ("with offset", "without offset"):
        scan = [(r["waist_um"], float(r["chi2"])) for r in rows if r["analysis"] == name]
        waist, error = best_waist(*zip(*scan))
        waists.append({"analysis": name, "waist_um": waist, "waist_err_um": error})
        print(f"{name}: smallest chi-squared for a waist of {waist:.1f} +- {error:.1f} um")
    write_table("waist_from_the_line", waists)
    print("uncertainty: " + ", ".join(f"{b['contribution']} {b['khz']:.2f}" for b in budget))


if __name__ == "__main__":
    main()
