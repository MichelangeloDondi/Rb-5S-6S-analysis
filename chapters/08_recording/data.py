"""The noise, the repeated sweeps and the wandering laser of 2025. Needs the raw traces.

Writes results/noise_2025.csv, the variance of the noise against signal and slope for the 32 conditions,
results/repeats_2025.csv, the width of every sweep from a fit of its own, and results/wander_2025.csv, how much the
laser frequency wanders while a sweep crosses the line. One of the words noise, repeats and wander selects one of them.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.calibration import sweep_rates  # noqa: E402
from rb5s6s.campaign import load_campaign  # noqa: E402
from rb5s6s.constants import PEAKS  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import Line, Setting  # noqa: E402
from rb5s6s.noise import running_mean, signal_level  # noqa: E402
from rb5s6s.report import write_rows  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402
from rb5s6s.wander import leaning  # noqa: E402

WINDOW = 18.0  # MHz on each side of the line
SIGMA2 = 0.37**2  # MHz^2, slow laser noise


def noise_of(record):
    """Level, squared slope and variance in twelve groups of samples, from second differences of the signal."""
    level, square, slope = [], [], []
    for x, v, _ in record.traces:
        level.append(signal_level(v)[1:-1])
        slope.append(np.gradient(running_mean(v, 9), x)[1:-1] ** 2)
        square.append((v[2:] - 2 * v[1:-1] + v[:-2]) ** 2 / 6)
    level, square, slope = (np.concatenate(k) for k in (level, square, slope))
    height, edges = np.quantile(level, 0.9999), np.quantile(level, np.linspace(0, 1, 13))
    rows = []
    for low, high in zip(edges[:-1], edges[1:]):
        inside = (level >= low) & (level <= high)
        inside &= square < 25 * np.median(square[inside]) / 0.455  # without outliers
        rows.append(
            {
                "component": record.key[0],
                "temperature_C": record.key[1],
                "power_mW": record.key[2],
                "height_V": f"{height:.4f}",
                "signal_V": f"{level[inside].mean():.4e}",
                "slope2_V2_per_MHz2": f"{slope[inside].mean():.4e}",
                "variance_V2": f"{square[inside].mean():.4e}",
                "samples": int(inside.sum()),
            }
        )
    return rows


def setting_of(key) -> Setting:
    peak = PEAKS[key[0]]
    return Setting(power=1e-3 * key[2], temperature=key[1], isotope=peak["isotope"], F=peak["F"], length=3.4e-3)


def widths(key, sweeps):
    """Lorentzian width of every sweep beyond the natural one, with its error, from a fit of the sweep alone.

    The light shift is left out, because the direction of the sweeps was not recorded.
    """
    line, out = Line(setting_of(key)), []
    for x, v in sweeps:
        keep = np.abs(x - x[np.argmax(signal_level(v))]) < WINDOW
        x, v = x[keep] - x[keep].mean(), v[keep]
        noise = Noise().sigma(signal_level(v), np.gradient(running_mean(v, 9), x), signal_level(v).max())
        condition = Condition(line, [(x, v, noise)], {"lorentz": {"w": 1.0}}, {"alpha": 0.0, "sigma2": SIGMA2})
        fit = JointFit([condition], {"w": 0.2}).run()
        out.append((fit["w"], fit.error("w"), fit.chi2 / fit.dof))
    return out


def repeats(record):
    found = widths(record.key, [(x, v) for x, v, _ in record.traces])
    names = {"component": record.key[0], "temperature_C": record.key[1], "power_mW": record.key[2]}
    return [
        names | {"sweep": i + 1, "width_MHz": f"{w:.4f}", "error_MHz": f"{e:.4f}", "chi2_per_dof": f"{c:.3f}"}
        for i, (w, e, c) in enumerate(found)
    ]


#: Sizes of the wander that are tried, in 1e-3 MHz^2 Hz. The spectrum of the laser frequency is the size over f^2
WANDER = (0.0, 0.3, 0.6, 1.0, 1.5, 2.0, 2.6, 3.3, 4.2, 5.5, 7.5, 10.0, 14.0, 20.0, 30.0)


def binned(values, n=3):
    return values[: values.size - values.size % n].reshape(-1, n).mean(1)


def wander(arguments):
    """Logarithm of the likelihood of each size of the wander, for the sweeps of one condition.

    Only the part of the wander counts that makes the line lean to one side. Height, background, center, stretch of the
    axis and both widths are free for every sweep and integrated out. The light shift is left out.
    """
    record, rate = arguments
    keep = [np.abs(x - x[np.argmax(signal_level(v))]) < WINDOW for x, v, _ in record.traces]
    sweeps = [(x[k] - x[k].mean(), v[k], e[k]) for (x, v, e), k in zip(record.traces, keep)]
    line, depends = Line(setting_of(record.key)), {"lorentz": {"width": 1.0}, "sigma2": {"laser": 1.0}}
    condition = Condition(line, sweeps, depends, {"alpha": 0.0}, scatter=0.0075)
    start = {"width": 0.2, "laser": SIGMA2}
    fit = JointFit([condition], start, positive=("laser",)).run(iterations=100, keep=True)
    out = np.zeros(len(WANDER))
    for (nu, rest, _, own), (_, _, noise) in zip(fit.residuals, sweeps):
        names = ["line", "detuning", "lorentz", "sigma2"]
        rows = line.evaluate(nu, names, alpha=0.0, lorentz=fit["width"], sigma2=fit["laser"])
        slope = own[0] * rows["detuning"]
        free = [*rows.values(), nu * rows["detuning"], np.ones(nu.size), nu]
        columns = np.array([binned(c) for c in (*free, rest * noise)]).T
        variance, lean = binned(noise**2) / 3, leaning(binned(nu), binned(slope), rate)
        for i, size in enumerate(WANDER):
            root = np.linalg.cholesky(np.diag(variance) + 1e-3 * size * lean)
            q, r = np.linalg.qr(np.linalg.solve(root, columns))
            # the last column of r holds the residual, and its last number what the free parameters cannot take
            out[i] -= np.log(np.diag(root)).sum() + np.log(np.abs(np.diag(r)[:-1])).sum() + 0.5 * r[-1, -1] ** 2
    return out


def wanders(records, pool):
    """The most likely size for every power and temperature, with the range of one standard error."""
    rates = sweep_rates()
    found, total = pool.map(wander, [(r, 1e3 * rates[r.block][0]) for r in records]), {}
    for record, values in zip(records, found):
        for key in ((record.key[2], record.key[1]), ("all", "all")):
            total[key] = total.get(key, 0.0) + values
    rows = []
    for (power, temperature), values in total.items():
        likely = [s for s, v in zip(WANDER, values) if v > values.max() - 0.5]
        rows.append({"power_mW": power, "temperature_C": temperature, "size": WANDER[int(np.argmax(values))]})
        rows[-1] |= {"from": min(likely), "to": max(likely), "chi2_without": f"{2 * (values.max() - values[0]):.1f}"}
    return rows


def main():
    records, wanted = load_campaign(), set(sys.argv[1:]) or {"noise", "repeats", "wander"}
    with ProcessPoolExecutor(4) as pool:
        if "noise" in wanted:
            write_rows(HERE / "results" / "noise_2025.csv", [r for rows in pool.map(noise_of, records) for r in rows])
        if "repeats" in wanted:
            write_rows(HERE / "results" / "repeats_2025.csv", [r for rows in pool.map(repeats, records) for r in rows])
        if "wander" in wanted:
            write_rows(HERE / "results" / "wander_2025.csv", wanders(records, pool))


if __name__ == "__main__":
    main()
