"""Step 1. Sweep rate of every calibration block, from the 105 traces recorded with the modulator on.

Writes results/calibration_traces.csv (one row per trace), results/sweep_linearity.csv (deviation of the sweep from a
straight line) and results/sweep_rates.csv (the rates that all later steps use). Needs the raw traces.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s.calibration import fit_centers, fit_comb, to_rate  # noqa: E402
from rb5s6s.constants import MODULATION_MHZ, PEAKS, TEMPERATURES_C  # noqa: E402
from rb5s6s.noise import noise_model  # noqa: E402
from rb5s6s.tables import write_table  # noqa: E402
from rb5s6s.traces import groups, load_trace  # noqa: E402

LINEARITY = 0.002  # relative error of the rate from deviations of the sweep from a straight line


def fit_block(item):
    (series, peak, temperature, _, block), rows = item
    traces = [load_trace(r) for r in rows]
    model = noise_model([v for _, v in traces])
    out, deviations = [], []
    for row, (t, v) in zip(rows, traces):
        fit = fit_comb(t, v, model)
        out.append(
            {
                "file": row["file"],
                "series": series,
                "peak": peak,
                "temperature_C": temperature,
                "block": block,
                "spacing_ms": fit["spacing_ms"],
                "spacing_err_ms": fit["spacing_err_ms"],
                "width_ms": fit["width_ms"],
                "chi2_red": fit["chi2_red"],
            }
        )
        order, center, error = fit_centers(t, v, model, fit)
        inside = (center - t[0] > fit["width_ms"]) & (t[-1] - center > fit["width_ms"])  # not cut off by the ends
        order, center, error = order[inside], center[inside], error[inside]
        if order.size >= 4 and temperature > 70:  # deviation of each line from an evenly spaced comb
            design = np.column_stack([np.ones_like(center), order]) / error[:, None]
            offset, spacing = np.linalg.lstsq(design, center / error, rcond=None)[0]
            scale = MODULATION_MHZ / spacing
            deviations += zip(center - t[0], (center - offset - spacing * order) * scale, error * scale)
    return out, deviations


def weighted(values, errors):
    """Weighted mean and its uncertainty."""
    weights = errors**-2
    return np.average(values, weights=weights), weights.sum() ** -0.5


def main():
    with ProcessPoolExecutor() as pool:
        results = list(pool.map(fit_block, groups("calibration").items()))
    traces = [row for rows, _ in results for row in rows]
    write_table("calibration_traces", traces)

    time, deviation, error = np.array([d for _, block in results for d in block]).T
    of_block = np.repeat(np.arange(len(results)), [len(block) for _, block in results])
    rows = []
    for a in range(0, 1000, 100):  # ms since the start of the sweep
        use = (time >= a) & (time < a + 100)
        mean, noise = weighted(deviation[use], error[use])
        blocks = [weighted(deviation[use & (of_block == i)], error[use & (of_block == i)]) for i in set(of_block[use])]
        values, errors = np.array(blocks).T
        scatter = np.sqrt(np.average((values - mean) ** 2, weights=errors**-2) / (len(blocks) - 1))
        rows.append(
            {
                "time_ms": a + 50,
                "lines": int(use.sum()),
                "deviation_mhz": mean,
                "error_mhz": max(noise, scatter),  # the scatter is that between the calibration blocks
            }
        )
    write_table("sweep_linearity", rows)

    def block(series, peak, temperature, name=None):
        rows = [
            r
            for r in traces
            if (r["series"], r["peak"], r["temperature_C"]) == (series, peak, temperature)
            and name in (None, r["block"])
        ]
        return np.array([r["spacing_ms"] for r in rows]), np.array([r["spacing_err_ms"] for r in rows])

    # Scatter of the rate from sweep to sweep, beyond the noise of the traces, in the blocks above 70 C.
    excess, freedom = 0.0, 0
    blocks = [("power", p, 130, b) for p in PEAKS for b in ("before", "after")]
    blocks += [("temperature", p, T, None) for p in PEAKS for T in TEMPERATURES_C[1:3]]
    for key in blocks:
        spacing, noise = block(*key)
        excess += np.sum((spacing / spacing.mean() - 1.0) ** 2) - np.sum((noise / spacing.mean()) ** 2) * (
            1 - 1 / spacing.size
        )
        freedom += spacing.size - 1
    scatter = np.sqrt(excess / freedom)

    # Change of the rate between the calibrations before and after each power series.
    ends = {p: [np.median(block("power", p, 130, b)[0]) for b in ("before", "after")] for p in PEAKS}
    drift = np.sqrt(np.mean([((a - b) / (a + b)) ** 2 for a, b in ends.values()]))
    print(
        f"scatter from sweep to sweep {100 * scatter:.2f} %, half change across a power series {100 * drift:.2f} % rms"
    )

    rows = []
    for series, temperatures in (("power", (130,)), ("temperature", TEMPERATURES_C[:3])):
        for peak in PEAKS:
            for temperature in temperatures:
                spacing, noise = block(series, peak, temperature)
                center = np.mean(ends[peak]) if series == "power" else np.median(spacing)
                statistics = 1.25 * np.sqrt((scatter**2 + np.median(noise / center) ** 2) / spacing.size)
                rows.append(
                    {
                        "series": series,
                        "peak": peak,
                        "temperature_C": temperature,
                        "traces": spacing.size,
                        "rate_mhz_per_ms": to_rate(center),
                        "relative_error": np.sqrt(statistics**2 + drift**2 + LINEARITY**2),
                        "sweep_scatter": scatter,
                    }
                )
    write_table("sweep_rates", rows)


if __name__ == "__main__":
    main()
