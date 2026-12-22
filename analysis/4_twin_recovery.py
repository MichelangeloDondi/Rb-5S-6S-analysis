"""Step 4. The analysis of step 3 applied to simulated campaigns with a known self-broadening coefficient.

The digital twin repeats the 2025 campaign many times, with the heights and noise of its 32 conditions and with the
errors of its frequency axis. Each simulated campaign goes through the same analysis as the data. Writes
results/twin_recovery.csv for the coefficient and results/twin_waist.csv for the waist, with one row per campaign. Needs
steps 1 and 2 and no raw traces.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s.campaign import best_waist, fit_campaign  # noqa: E402
from rb5s6s.line import Lines  # noqa: E402
from rb5s6s.tables import write_table  # noqa: E402
from rb5s6s.twin import Truth, settings_2025, simulate  # noqa: E402

CAMPAIGNS = 60  # per case
BETAS_KHZ = (0.0, 3.5, 7.0, 10.5)  # injected coefficients, kHz per 1e12 atoms per cm^3
CASES = [(beta, 43, True) for beta in BETAS_KHZ] + [(3.5, w, offset) for w in (41, 45) for offset in (True, False)]
lines = lru_cache(lambda waist_um: Lines(waist_um * 1e-6))


def one_campaign(job):
    """Simulate a campaign with a 43 um focus and analyze it with an assumed waist."""
    beta_khz, assumed_um, offset, seed = job
    records = simulate(settings_2025(), Truth(beta=1e-3 * beta_khz, lines=lines(43)), np.random.default_rng(seed))
    fit = fit_campaign(records, lines(assumed_um), density_law=True, offset=offset)
    return {
        "injected_khz": beta_khz,
        "assumed_waist_um": assumed_um,
        "offset": "yes" if offset else "no",
        "beta_khz": 1e3 * fit["beta"],
        "beta_err_khz": 1e3 * fit.error("beta"),
    }


SCAN_UM = (41.5, 42.5, 43.5, 44.5)
WAIST_CAMPAIGNS = 24


def waist_of_one_campaign(seed):
    """Simulate a campaign with a 43 um focus and find the waist that fits it best."""
    records = simulate(settings_2025(), Truth(lines=lines(43)), np.random.default_rng(seed))
    waist, error = best_waist(SCAN_UM, [fit_campaign(records, lines(w), density_law=True).chi2 for w in SCAN_UM])
    return {"focus_um": 43, "waist_um": waist, "waist_err_um": error}


def main():
    jobs = [(*case, 1000 * i + n) for i, case in enumerate(CASES) for n in range(CAMPAIGNS)]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(one_campaign, jobs, chunksize=4))
        waists = list(pool.map(waist_of_one_campaign, range(9000, 9000 + WAIST_CAMPAIGNS)))
    write_table("twin_recovery", rows)
    write_table("twin_waist", waists)
    found, error = np.array([(r["waist_um"], r["waist_err_um"]) for r in waists]).T
    print(
        f"waist of the best fit for a focus of 43 um: {found.mean():.2f} um, scatter {found.std(ddof=1):.2f} um, "
        f"reported error {np.median(error):.2f} um"
    )
    for i, (beta, waist, offset) in enumerate(CASES):
        found, error = np.array(
            [(r["beta_khz"], r["beta_err_khz"]) for r in rows[i * CAMPAIGNS : (i + 1) * CAMPAIGNS]]
        ).T
        print(
            f"injected {beta:4.1f}  assumed waist {waist} um  offset {'free' if offset else 'zero'}:  "
            f"recovered {found.mean():5.2f} +- {found.std(ddof=1) / np.sqrt(CAMPAIGNS):.2f}  "
            f"scatter {found.std(ddof=1):.2f}  reported error {np.median(error):.2f}  "
            f"rms pull {np.sqrt(np.mean(((found - beta) / error) ** 2)):.2f}"
        )


if __name__ == "__main__":
    main()
