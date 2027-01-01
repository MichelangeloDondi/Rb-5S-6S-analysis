"""Chapter 17. The proposal of a new campaign, tested on simulated measurements.

python run.py measure 251 350   results/measurements.csv: simulated measurements 251 to 350, recording by recording,
                             and their joint fits. One of them takes ten minutes to an hour, and four run at the same
                             time. The analysis was completed on the numbers 1 to 24 and 201 to 232
python run.py signs 401 420     results/signs.csv: the same for measurements whose polarizability has a random sign.
                             Every one is fitted from first values with either sign, which takes twice as long
python run.py settings       results/settings.csv and results/separation.csv: calculated errors while the settings are
                             added, two minutes
python run.py faults         results/faults.csv: joint fits of spectra with an unexpected imperfection, half an hour
python run.py axis           results/axis.csv: error of the frequency axis of the recordings, two minutes
python run.py                images and numbers of the page, a minute
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
from averages import usual  # noqa: E402
from calibration import JITTER, RATE, grid, measure  # noqa: E402
from fit import MAIN, SharedFit, at_rest, fit, fit_either_sign, slow_noise, spectrum  # noqa: E402
from focus import flight  # noqa: E402
from plan import COMPONENTS, COPY, FAR, FROM, OF_BEAMS, PLACE, SECONDS, SETTINGS, STEP, STRONGEST, TO, WAYS  # noqa: E402
from plan import first, hidden, law, line, noise, of_line, priors, schedule, setting, volts  # noqa: E402
from recordings import BEFORE, KINDS, WALK, Experiment  # noqa: E402

from rb5s6s.design import errors  # noqa: E402
from rb5s6s.model import Copies, Line, evaluate  # noqa: E402
from rb5s6s.modulator import push  # noqa: E402
from rb5s6s.reference import LABORATORIES  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import BLUE, FAINT, GREEN, INK, LIGHT, MUTED, ORANGE, VIOLET, WIDTH, letter, save  # noqa: E402
from rb5s6s.wide import without_others  # noqa: E402

HOURS = sum(s.hours for s in SETTINGS)
#: Scatter from recording to recording of the variance of the laser frequency in a mean spectrum, in MHz^2, and the
#: error in MHz of the mean frequency of one recording by its trigger and its sweep, as the simulations show them
FLICKER, OF_SWEEP = {"wide": 0.054, "narrow": 0.013}, {"wide": 0.15, "narrow": 0.14}
SLOW = 0.08  # MHz^2, variance of the flicker noise of the laser, the mean of the simulated measurements
CROSSED = {"wide": 2, "narrow": 50}  # times that a recording crosses a line in one state and direction
NAMES = {
    "alpha": "polarizability",
    "power": "intensity",
    "size": "saturation scale factor",
    "M2": "M²",
    "ratio": "power ratio of the beams",
    "waist": "waist",
    "beta": "self-broadening",
    "gas": "width at zero density",
    "trapped": "radiation trapping",
    "loss": "detector compression",
}


def light_shift(p):
    """Light shift in the middle of the focus over the calculated one for the parameters `p`, and its derivatives."""
    r = SETTINGS[0].returned
    value = p["alpha"] * p["power"] * (1 + r * p["ratio"]) / (1 + r) / p["waist"] ** 2
    by = {"alpha": value / p["alpha"], "power": value / p["power"], "waist": -2 * value / p["waist"]}
    return value, by | {"ratio": value * r / (1 + r * p["ratio"])}


def one_measurement(seed):
    """Hidden values, fitted values and uncertainties of one simulated measurement."""
    experiment, measured = measure(seed)
    found = fit(measured, workers=1)
    rows = [(name, experiment.values[name], found[name], found.error(name)) for name in MAIN]
    shift, by = light_shift(found)
    slopes = np.array([by.get(name, 0.0) for name in found.names])
    rows.append(("shift", light_shift(experiment.values)[0], shift, (slopes @ found.covariance @ slopes) ** 0.5))
    rows.append(("chi2", found.dof, found.chi2, (2 * found.dof) ** 0.5))
    form = {"hidden": "{:.6g}", "found": "{:.6g}", "error": "{:.4g}"}
    return [
        {"measurement": seed, "quantity": name} | {k: text.format(v) for (k, text), v in zip(form.items(), values)}
        for name, *values in rows
    ]


def calculate_measurements(start, end, workers=4):
    """Measurements `start` to `end`. One that the table already has stays until its new result is ready."""
    path = HERE / "results" / "measurements.csv"
    with ProcessPoolExecutor(workers) as pool:
        for done in as_completed([pool.submit(one_measurement, seed) for seed in range(start, end + 1)]):
            found = done.result()  # stored at once
            seed = int(found[0]["measurement"])
            others = [r for r in read("measurements") if int(r["measurement"]) != seed] if path.exists() else []
            write_rows(path, sorted(others + found, key=lambda r: int(r["measurement"])))
            print(f"measurement {seed} is stored", flush=True)


def one_sign(seed):
    """A simulated measurement whose polarizability has a random sign, fitted from first values with either sign."""
    sign = int(np.random.default_rng([31, seed]).choice([-1, 1]))
    experiment, measured = measure(seed, alpha=sign * hidden(seed)["alpha"])
    fits = fit_either_sign(measured, workers=1)
    best = min(fits.values(), key=lambda found: found.chi2)
    row = {"measurement": seed, "hidden": f"{experiment.values['alpha']:.6g}", "found": f"{best['alpha']:.6g}"}
    chi2 = {f"chi2 from {name}": f"{fits[s].chi2:.1f}" if s in fits else "" for name, s in (("plus", 1), ("minus", -1))}
    return row | {"error": f"{best.error('alpha'):.4g}"} | chi2 | {"dof": best.dof}


def calculate_signs(start, end, workers=4):
    """Measurements `start` to `end` with a random sign, each stored at once."""
    path = HERE / "results" / "signs.csv"
    with ProcessPoolExecutor(workers) as pool:
        for done in as_completed([pool.submit(one_sign, seed) for seed in range(start, end + 1)]):
            row = done.result()
            others = [r for r in read("signs") if int(r["measurement"]) != row["measurement"]] if path.exists() else []
            write_rows(path, sorted([*others, row], key=lambda r: int(r["measurement"])))
            print(f"measurement {row['measurement']} is stored", flush=True)


def read(name):
    with open(HERE / "results" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---- mean spectra without noise, as they are expected after some hours


def expected(number, kind, hours, halves=(True, False), fault=None, p=None, other=None):
    """Conditions of the joint fit for the expected mean spectra of one setting and kind of recording.

    They belong to the parameters `p`, or to the first values. `fault` changes the quantities of the lines that the
    experiment would show, but not those of the model, and `other` gives a relative change of the lines themselves.
    `halves` holds True for the half of the sweeps with the modulator on.
    """
    recordings = 3600 * hours / SECONDS
    crossed, p, out = recordings * CROSSED[kind], p or first(), []
    for component in COMPONENTS if kind == "wide" else (STRONGEST,):
        for on in (half or SETTINGS[number].always_on for half in halves):
            for way in WAYS:
                background = kind == "wide" and not on and component == STRONGEST
                x = grid(on or kind == "narrow")
                step = np.full(x.size, STEP)
                if background:
                    nu = np.arange(FROM + 0.5 * FAR, TO, FAR)
                    far = nu - PLACE[component]
                    near = (nu > min(PLACE.values()) - 700) & (nu < max(PLACE.values()) + 700)
                    far = far[near & without_others(far, away=155.0) & (np.abs(far) > 155.0)]
                    x, step = np.append(x, far), np.append(step, np.full(far.size, FAR))
                    order = np.argsort(x)
                    x, step = x[order], step[order]
                own = number, component, way, on, kind == "narrow", background
                values = of_line(law(p, *own)[0])
                values |= fault(SETTINGS[number], number, on, values) if fault else {}
                rows = line(number, component, on, background).evaluate(x, ["line", "detuning"], **values)
                v, slope = (volts(SETTINGS[number], component) * rows[name] for name in ("line", "detuning"))
                sigma = noise(v, slope, number) / (crossed * step / RATE) ** 0.5
                v = v * (1 + other(SETTINGS[number], on, x)) if other else v
                v = v * (1 - p["loss"] / 4.4 * v)
                reference = (JITTER**2 / crossed + OF_SWEEP[kind] ** 2 / recordings) ** 0.5
                more = {"flicker": FLICKER[kind] / recordings**0.5, "slow": slow_noise(SLOW, crossed)}
                out.append(spectrum(own, (x, v, sigma), reference, **more))
    return out


def hours_of(numbers, narrow=0.5):
    """Hours of the campaign by setting and kind of recording if it has only some of the settings."""
    stretched = HOURS / sum(SETTINGS[n].hours for n in numbers)
    shares = {"wide": 1 - narrow} | ({"narrow": narrow} if narrow else {})
    return {(n, kind): SETTINGS[n].hours * stretched * share for n in numbers for kind, share in shares.items()}


def known(hours, **more):
    """Prior knowledge. The uncertainty of the laser frequency of a setting decreases with its number of recordings."""
    laser = {(n, kind): 1.0 for n in range(len(SETTINGS)) for kind in KINDS}
    for (n, kind), h in hours.items():
        if not SETTINGS[n].alone:
            own = {"wide": 0.05, "narrow": 0.02}[kind]  # MHz, for one recording
            laser[n, kind] = ((WALK**2 + own**2) / (3600 * h / SECONDS)) ** 0.5
    return priors(laser, **more)


def information(job):
    """Information of one hour of one setting, kind of recording and half of the sweeps on the parameters, and the
    flicker noise of the laser adds to it."""
    number, kind, half = job
    joint = SharedFit(expected(number, kind, 1.0, (half,)), first(), {})
    kept = joint._normal(joint.start, joint.first_offsets(joint.start), keep=True)[4]
    return np.array([joint.information(), joint.by_slow_noise(kept)])


def forecast(info, hours, modulated=0.5, **more):
    """Errors of all parameters after the given hours. The modulator is on for the share `modulated` of the time."""
    names, shares = list(first()), {True: 2 * modulated, False: 2 * (1 - modulated)}
    parts = [h * share * info[n, kind, on] for (n, kind), h in hours.items() for on, share in shares.items()]
    matrix, shared = sum(parts)
    for name, (_, error) in known(hours, **more).items():
        matrix[names.index(name), names.index(name)] += error**-2
    return errors(matrix, names, shared=shared)


STEPS = {  # settings, share of the time with the modulator, share of narrow recordings
    "one setting": ((0,), 0.0, 0.0),
    "modulator": ((0,), 0.5, 0.0),
    "depths and powers": (range(7), 0.5, 0.0),
    "temperatures": ((*range(7), 8, 9), 0.5, 0.0),
    "weak returning beam": (range(10), 0.5, 0.0),
    "focus and magnification": (range(12), 0.5, 0.0),
    "narrow recordings": (range(12), 0.5, 0.5),
}


def separation(info, hours, modulated=0.5):
    """Errors in percent of the intensity at the atoms, of the polarizability and of their product, the light shift,
    with the correlation of the first two."""
    names, shares = list(first()), {True: 2 * modulated, False: 2 * (1 - modulated)}
    parts = [h * share * info[n, kind, on] for (n, kind), h in hours.items() for on, share in shares.items()]
    matrix, shared = sum(parts)
    for name, (_, error) in known(hours).items():
        matrix[names.index(name), names.index(name)] += error**-2
    free = np.flatnonzero(np.diag(matrix) > 0)
    scale = np.diag(matrix)[free] ** -0.5
    inverse = np.linalg.pinv(matrix[np.ix_(free, free)] * np.outer(scale, scale), 1e-9, True) * np.outer(scale, scale)
    covariance = inverse + inverse @ shared[np.ix_(free, free)] @ inverse
    rows = np.zeros((3, len(names)))
    r = SETTINGS[0].returned
    # the intensity that excites the atoms follows the root of the product of both beams, the light shift their sum
    for name, coupling, shift in (("power", 1.0, 1.0), ("waist", -2.0, -2.0), ("ratio", 0.5, r / (1 + r))):
        rows[0, names.index(name)], rows[2, names.index(name)] = coupling, shift
    rows[1, names.index("alpha")] = rows[2, names.index("alpha")] = 1.0
    found = rows[:, free] @ covariance @ rows[:, free].T
    error = np.sqrt(np.diag(found))
    out = dict(zip(("intensity", "polarizability", "light shift"), 100 * error))
    return out | {"correlation": found[0, 1] / error[0] / error[1]}


def calculate_settings():
    """Errors while the settings are added, always for the same hours, and those of the plan if more is known."""
    jobs = [(n, kind, on) for n in range(len(SETTINGS)) for kind in KINDS for on in (True, False)]
    with ProcessPoolExecutor(4) as pool:
        info = dict(zip(jobs, pool.map(information, jobs)))
    cases = {name: (hours_of(n, narrow), on, {}) for name, (n, on, narrow) in STEPS.items()}
    planes = [{"case": name} | separation(info, hours, on) for name, (hours, on, _) in cases.items()]
    planes = [{k: v if k == "case" else f"{v:.4g}" for k, v in r.items()} for r in planes]
    write_rows(HERE / "results" / "separation.csv", planes)
    plan = hours_of(range(len(SETTINGS)))
    beams = {name: (value, 5 * error) for name, (value, error) in OF_BEAMS.items()}
    cases |= {"beams five times less known": (plan, 0.5, beams)}
    cases |= {"measured intensity": (plan, 0.5, {"power": (1.0, LABORATORIES["very good"])})}
    cases |= {"known size of the saturation": (plan, 0.5, {"size": (1.0, 1e-6)})}
    rows = []
    for name, (hours, modulated, more) in cases.items():
        found = forecast(info, hours, modulated, **more)
        rows.append({"case": name} | {k: f"{found[k]:.4g}" for k in NAMES})
    write_rows(HERE / "results" / "settings.csv", rows)


# ---- imperfections that the fit does not include


def low(s):
    """1 at 75 mW and 0 at 225 mW."""
    return (0.225 - s.power) / 0.150


FAULTS = {
    "none": lambda s, n, on, q: {},
    "laser noise larger at low power": lambda s, n, on, q: {"sigma2": q["sigma2"] + 0.10 * low(s)},
    "focus 3% smaller at low power": lambda s, n, on, q: {
        "waist": q["waist"] * (1 - 0.03 * low(s)),
        "gain": q["gain"] / (1 - 0.03 * low(s)) ** 2,
    },
    "modulator takes 1% of the power": lambda s, n, on, q: {"gain": q["gain"] * 0.99} if on else {},
    "saturation 40% weaker than calculated": lambda s, n, on, q: {"size": 0.6},
    "light of the vapor 40% stronger": lambda s, n, on, q: {"trapped": 0.4},
    "returning beam off by 0.3 radii": lambda s, n, on, q: {"distance": 0.09},
    "halo with 5% of the power": lambda s, n, on, q: {"halo": 0.05},
    "filter of the returning beam 10% wrong": lambda s, n, on, q: (
        {"gain": q["gain"] * 0.95, "alpha": q["alpha"] * (1 + 0.9 * s.returned) / (1 + s.returned) / 0.9**0.5}
        if s.returned < 0.5
        else {}
    ),
    "magnification 5% wrong": lambda s, n, on, q: {"length": q["length"] * 1.05} if s.magnification < 1 else {},
    "pumping: 5% more decays return": lambda s, n, on, q: {"back": 0.05},
}


def second_program(s, on, x):
    """Relative difference between the lines of the second program (flight.c) and of the library at the detunings `x`.

    It was calculated at the first setting, without modulation and for two replicas of the line behind the modulator.
    The difference follows the square of the coupling, and further replicas have that of the second one."""
    here = SETTINGS[0]
    nu, rest, _, line = flight(here.power, here.index if on else 0.0)
    rest = rest / line * (s.power / here.power) ** 2 * (here.waist / s.waist) ** 4 * s.returned / here.returned
    if on:
        first, second = nu < 0.5 * COPY, nu > 0.5 * COPY
        after = [(nu[second] + (k - 1) * COPY, rest[second]) for k in range(1, 5)]
        before = [(-place[::-1], v[::-1]) for place, v in after[::-1]]
        nu, rest = (np.concatenate(rows) for rows in zip(*before, (nu[first], rest[first]), *after))
    return np.interp(x, nu, rest) * (np.abs(x) < 145)


def with_fault(name, size=None):
    """Joint fit of the expected mean spectra of the whole campaign with one imperfection, or with a true `size` of the
    saturation that is the first value of the fit."""
    hours, start = hours_of(range(len(SETTINGS))), first() | ({"size": size} if size is not None else {})
    more = {"fault": FAULTS.get(name, lambda s, n, on, q: {"size": size})}
    more = {"other": second_program} if name == "line of the second program" else more
    conditions = [c for (n, kind), h in hours.items() for c in expected(n, kind, h, **more)]
    found = at_rest(lambda p: SharedFit(conditions, p, known(hours)), start)
    row = {"fault": name, "polarizability": found["alpha"] - 1, "error": found.error("alpha")}
    row |= {"intensity": found["power"] - 1, "size": found["size"], "size_error": found.error("size")}
    return {k: v if isinstance(v, str) else f"{v:.4g}" for k, v in (row | {"chi2": found.chi2}).items()}


def calculate_faults():
    with ProcessPoolExecutor(4) as pool:
        names = [*FAULTS, "line of the second program", "no saturation"]
        rows = list(pool.map(with_fault, names, [None] * (len(names) - 1) + [0.0]))
    write_rows(HERE / "results" / "faults.csv", rows)


# ---- the frequency axis


def calculate_axis(seed=2026):
    """Root mean square error of the axis of the wide recordings, for a linear axis and after the calibration."""
    kind, share = KINDS["wide"], 0.04
    experiment, measured = measure(seed, share)
    plan, times = schedule(share), kind.times
    drift, x, rows = experiment.drift(len(plan)), np.arange(FROM + 200, TO - 199, 20.0), {}
    for i, (_, name) in enumerate(plan):
        if name == "wide":
            true, w = experiment.axis_of(kind, i)[0] + drift[i], measured.changes[i]
            for q in range(kind.sweeps):
                way, nu = 1 - 2 * (q % 2), measured.axes.nu["wide", q % 2]
                s, time = (nu - FROM) / kind.span, (q + 0.5 + 0.5 * times) / kind.sweeps - 0.5
                moved = w[0] + w[1] * (s - 0.5) + way * (w[2] + w[3] * 4 * s * (1 - s)) + w[4] * time
                straight = kind.start + kind.span * (0.5 + 0.5 * way * times)
                for axis, found in (("linear", straight), ("calibrated", nu - moved)):
                    error = np.interp(x, true[q][::way], (found - true[q])[::way])
                    rows.setdefault(f"{axis}, {'up' if way > 0 else 'down'}", []).append(error)
    table = {name: np.sqrt(np.mean(np.square(e), 0)) for name, e in rows.items()}
    write_rows(
        HERE / "results" / "axis.csv",
        [{"frequency_MHz": f"{v:.0f}"} | {name: f"{e[i]:.4g}" for name, e in table.items()} for i, v in enumerate(x)],
    )


# ---- figures and numbers


def deviations():
    """Deviation of every parameter from its hidden value over its error, by measurement."""
    rows = [r for r in read("measurements") if r["quantity"] in NAMES]
    value = {(int(r["measurement"]), r["quantity"]): [float(r[k]) for k in ("hidden", "found", "error")] for r in rows}
    seeds = sorted({seed for seed, _ in value})
    return np.array([[(v[1] - v[0]) / v[2] for v in (value[seed, name] for name in NAMES)] for seed in seeds])


def measured_values(quantity="alpha"):
    """Hidden values, fitted values and uncertainties of one quantity, by default the polarizability."""
    rows = [r for r in read("measurements") if r["quantity"] == quantity]
    return np.array([[float(r[k]) for r in rows] for k in ("hidden", "found", "error")])


def mean(y, n):
    return y[: y.size // n * n].reshape(-1, n).mean(1)


def show_sweeps(ax, count, long, top, on):
    """The voltage of the sweep above the signal, and the sweeps with the modulator on."""
    k = np.arange(count + 1)
    ax.plot(k * long, np.where(k % 2 == 0, 1.08, 1.26) * top, color=MUTED, lw=0.8)
    for q in np.flatnonzero(on[:count]):
        ax.axvspan(q * long, (q + 1) * long, color=BLUE, alpha=0.13, lw=0)


def draw_campaign(experiment, pulls):
    kind, number = KINDS["wide"], BEFORE + 500
    fig = plt.figure(figsize=(WIDTH, 4.5), layout="constrained")
    above, below = fig.subfigures(2, 1, height_ratios=(1, 1.35))
    p, (q, r, s) = above.subplots(), below.subplots(1, 3, width_ratios=(1, 1.25, 1.1))
    v, _ = experiment.record(0, kind, number)
    short = mean(v.ravel(), 10)
    top, on = short.max(), kind.on(number)
    show_sweeps(p, kind.sweeps, SECONDS / kind.sweeps, top, on)
    p.plot((np.arange(short.size) + 0.5) * SECONDS / short.size, short, color=INK, lw=0.4)
    for k, state in enumerate(on):
        time = SECONDS / kind.sweeps * (k + 0.5)
        p.text(time, 1.43 * top, "on" if state else "off", ha="center", va="center", size=7)
    p.set(xlim=(0, SECONDS), ylim=(-0.06 * top, 1.6 * top), xlabel="time (s)", ylabel="signal (V)")
    true = experiment.axis(kind) - PLACE[STRONGEST]
    for state, color, name in ((False, MUTED, "off"), (True, BLUE, "on")):
        k = np.flatnonzero(on == state)[0]
        near = np.abs(true[k]) < 145
        q.plot(mean(true[k][near], 6), mean(v[k][near], 6), color=color, lw=0.8, label=name)
    q.set(xlim=(-135, 135), xticks=(-80, 0, 80), xlabel="detuning (MHz)", ylabel="signal (V)")
    q.legend(title="modulator", title_fontsize=7, loc="upper left", handlelength=0.9, borderaxespad=0.1)
    h, found, e = measured_values()
    r.axhline(0, color=MUTED, lw=0.8)
    r.errorbar(h, 100 * (found / h - 1), 100 * e / h, fmt="o", ms=3, lw=0.8, color=BLUE)
    r.set(xlim=(0.66, 1.44), xlabel="true / calculated polarizability", ylabel="deviation (%)")
    s.axvspan(-2, 2, color=BLUE, alpha=0.08, lw=0)
    s.axvspan(-1, 1, color=BLUE, alpha=0.12, lw=0)
    for i, d in enumerate(pulls.T):
        s.plot(d, np.full(d.size, -i), "o", ms=2.2, color=BLUE, alpha=0.5, mew=0)
        s.errorbar(d.mean(), -i, xerr=d.std(ddof=1) / d.size**0.5, fmt="D", ms=3.4, color=INK, mfc="white", lw=1.2)
    s.set_yticks([-i for i in range(len(NAMES))], list(NAMES.values()), size=7)
    limit = 1.05 * max(3.2, np.abs(pulls).max())
    s.set(xlim=(-limit, limit), xlabel="(fitted − true) / uncertainty")
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "new_campaign.png")


def of_replicas(index=SETTINGS[0].index):
    """The strongest line in the first setting without and with modulation, and for its five middle replicas the loss of
    height in percent and the shift by the other replicas in kHz."""
    strong, weak = (setting(SETTINGS[0], STRONGEST, strong=strong) for strong in (True, False))
    nu, widths = np.arange(-100.0, 100.01, 0.05), {"sigma2": 0.12, "lorentz": 0.08}
    names, orders = ["line", "detuning", "square"], range(-2, 3)
    found, faint = (Copies(s, COPY, 4).curves(index=index, **widths) for s in (strong, weak))
    parts = {k: evaluate(c, nu - k * COPY, names) for k, c in found.items()}
    weakly = {k: evaluate(faint[k], nu - k * COPY, ["line"])["line"] for k in orders}
    lost = [100 * (1 - parts[k]["line"].max() / weakly[k].max()) for k in orders]
    moved = []
    for k in orders:  # the displacement whose slope describes the change of the replica best
        change, slope = push(k, strong.coupling, index, COPY) * parts[k]["square"], parts[k]["detuning"]
        moved.append(-1e3 * (change @ slope) / (slope @ slope))
    alone = [Line(s).evaluate(nu, ["line"], **widths)["line"] for s in (strong, weak)]
    whole = {"alone": alone[0], "modulated": sum(part["line"] for part in parts.values())}
    return nu, whole, 100 * (1 - alone[0].max() / alone[1].max()), np.array(lost), np.array(moved), strong.shift


def draw_principle(planes, measurements):
    """What the light does to each replica of a line, and the plane of the intensity and the polarizability."""
    nu, lines, lost_alone, lost, moved, shift = of_replicas()
    fig = plt.figure(figsize=(0.95 * WIDTH, 3.3), layout="constrained")
    grid = fig.add_gridspec(4, 2, height_ratios=(2.4, 1, 1, 1), width_ratios=(1.25, 1), wspace=0.06, hspace=0.04)
    p, q, r, s = (fig.add_subplot(grid[i, 0]) for i in range(4))
    plane = fig.add_subplot(grid[:, 1])
    top, places = lines["alone"].max(), COPY * np.arange(-2, 3)
    p.plot(nu, lines["alone"] / top, color=MUTED, lw=1.0)
    p.plot(nu, lines["modulated"] / top, color=BLUE)
    p.text(5, 0.85, "without modulation", color=MUTED)
    p.text(98, 0.42, "with modulation", color=BLUE, ha="right")
    p.set(ylim=(0, 1.08), yticks=(0, 0.5, 1), ylabel="signal")
    panels = (
        (q, np.full(5, shift), "light shift\n(MHz)", (0, 3.4), (0, 2)),
        (r, lost, "loss of\nheight (%)", (0, 21), (0, 10, 20)),
        (s, moved, "shift by other\nreplicas (kHz)", (-24, 24), (-20, 0, 20)),
    )
    for ax, values, text, limits, ticks in panels:
        ax.vlines(places, 0, values, color=BLUE, lw=1.0)
        ax.plot(places, values, "o", color=BLUE)
        ax.set(ylim=limits, yticks=ticks, ylabel=text)
    r.plot(0, lost_alone, "o", color=MUTED)
    s.axhline(0, color=MUTED, lw=0.6)
    for ax in (p, q, r, s):
        ax.set(xlim=(-100, 100), xticks=(-80, -40, 0, 40, 80))
        ax.tick_params(labelbottom=ax is s)
    s.set_xlabel("detuning (MHz)")
    fig.align_ylabels((p, q, r, s))
    x, full = np.linspace(0.78, 1.22, 200), planes["narrow recordings"]
    band, wide = 0.01 * float(full["light shift"]), 0.01 * float(full["intensity"])
    plane.fill_between(x, (1 - band) / x, (1 + band) / x, color=BLUE, alpha=0.3, lw=0, label="light shift")
    plane.axvspan(1 - wide, 1 + wide, color=ORANGE, alpha=0.3, lw=0, label="intensity")
    angle = np.linspace(0, 2 * np.pi, 200)
    stages = {"one setting": ("one setting", MUTED), "modulator": ("with modulation", BLUE)}
    for case, (name, color) in (stages | {"narrow recordings": ("all settings", INK)}).items():
        a, b, c = (float(planes[case][k]) for k in ("intensity", "polarizability", "correlation"))
        y = c * np.cos(angle) + (1 - c**2) ** 0.5 * np.sin(angle)
        plane.plot(1 + 0.01 * a * np.cos(angle), 1 + 0.01 * b * y, color=color, lw=1.2, label=name, zorder=3)
    ratio = {}
    for row in measurements:
        ratio.setdefault(row["measurement"], {})[row["quantity"]] = float(row["found"]) / float(row["hidden"])
    dots = np.array([(m["power"] / m["waist"] ** 2 * m["ratio"] ** 0.5, m["alpha"]) for m in ratio.values()])
    plane.plot(*dots.T, "o", color=ORANGE, ms=2.0, mew=0, label="simulated", zorder=2)
    plane.legend(loc="upper right", borderaxespad=0.0, labelspacing=0.3)
    ticks = (0.8, 0.9, 1.0, 1.1, 1.2)
    plane.set(xlim=(0.8, 1.2), ylim=(0.8, 1.2), xticks=ticks, yticks=ticks)
    plane.set(xlabel="intensity / calculated value", ylabel="polarizability / calculated value")
    for ax, name in zip((p, q, r, s, plane), "abcde"):
        letter(ax, name)
    save(fig, HERE / "images" / "principle.png")
    return {"product": (dots[:, 0] * dots[:, 1]).std(), "intensity": dots[:, 0].std(), "alpha": dots[:, 1].std()}


def draw_settings(rows):
    fig, ax = plt.subplots(figsize=(WIDTH, 2.7), layout="constrained")
    ticks = {
        "one setting": "one setting",
        "modulator": "modulation\non and off",
        "depths and powers": "four depths,\nfour powers",
        "temperatures": "110 and\n125 °C",
        "weak returning beam": "attenuated\nretroreflection",
        "focus and magnification": "43 µm, half\nmagnification",
        "narrow recordings": "narrow\nrecordings",
    }
    shown = {"alpha": (INK, "o"), "power": (BLUE, "s"), "size": (LIGHT, "D"), "M2": (GREEN, "^")}
    shown |= {"ratio": (ORANGE, "v"), "beta": (VIOLET, "P"), "trapped": (MUTED, "X")}
    for name, (color, mark) in shown.items():
        unit = first()["beta"] if name == "beta" else 1.0
        y = np.array([100 * float(rows[step][name]) / unit for step in ticks])
        y[y > 60] = np.nan
        wide = name == "alpha"
        style = {"lw": 1.8 if wide else 0.9, "ms": 5 if wide else 4, "mfc": color if wide else "white"}
        ax.semilogy(range(len(ticks)), y, marker=mark, color=color, label=NAMES[name], zorder=2 + wide, **style)
    ax.set_xticks(range(len(ticks)), list(ticks.values()))
    ax.set_yticks((1, 2, 5, 10, 20), ("1", "2", "5", "10", "20"))
    ax.minorticks_off()
    ax.set(xlim=(-0.4, len(ticks) - 0.6), ylim=(1, 90), ylabel="uncertainty (%)")
    ax.grid(axis="y", color=FAINT, lw=0.5)
    ax.legend(ncols=4, loc="upper right", columnspacing=1.2, handletextpad=0.5)
    save(fig, HERE / "images" / "settings.png")


def draw_axis(experiment):
    fig, (p, q) = plt.subplots(1, 2, figsize=(WIDTH, 2.2), width_ratios=(1.1, 1), layout="constrained")
    kind, number = KINDS["narrow"], BEFORE + 600
    v, long = experiment.record(0, kind, number)[0], SECONDS / kind.sweeps
    short = mean(v[:8].ravel(), 5)
    top = short.max()
    show_sweeps(p, 8, 1e3 * long, top, kind.on(number))
    p.plot((np.arange(short.size) + 0.5) * 8e3 * long / short.size, short, color=INK, lw=0.5)
    p.set(xlim=(0, 8e3 * long), ylim=(-0.07 * top, 1.36 * top), xlabel="time (ms)", ylabel="signal (V)")
    rows = read("axis")
    x = 1e-3 * np.array([float(r["frequency_MHz"]) for r in rows])
    inside = (x > 1e-3 * min(PLACE.values()) - 0.5) & (x < 1e-3 * max(PLACE.values()) + 0.5)
    for axis, color in (("linear", ORANGE), ("calibrated", BLUE)):
        for way, style in (("up", "-"), ("down", (0, (4, 2)))):
            y = np.array([float(r[f"{axis}, {way}"]) for r in rows])
            q.semilogy(x[inside], y[inside], color=color, ls=style, lw=1.1)
    for place in PLACE.values():
        q.axvline(1e-3 * place, color=MUTED, lw=0.6, ls=(0, (1, 2)), zorder=0)
    q.text(-0.3, 45, "linear axis", color=ORANGE, size=7, ha="center")
    q.text(0.1, 2.2, "after the calibration", color=BLUE, size=7, ha="center")
    q.set(xlim=(x[inside].min(), x[inside].max()), ylim=(0.05, 400), xlabel="frequency (GHz)")
    q.yaxis.set_major_formatter("{x:g}")
    q.set_ylabel("error of the axis (MHz)")
    for ax, name in zip((p, q), "ab"):
        letter(ax, name)
    save(fig, HERE / "images" / "calibration.png")


def draw_signs():
    """The line at two powers for either sign of the light shift, and the measurements with a random sign."""
    rows, nu, widths = read("signs"), np.arange(-9.0, 9.01, 0.05), {"sigma2": 0.12, "lorentz": 0.08}
    fig, (p, q) = plt.subplots(1, 2, figsize=(0.85 * WIDTH, 2.6), layout="constrained")
    for alpha, color, name in ((1.0, BLUE, "calculated sign"), (-1.0, ORANGE, "opposite sign")):
        for choice, style in ((SETTINGS[4], "--"), (SETTINGS[0], "-")):  # 75 and 225 mW
            curve = Line(setting(choice, STRONGEST)).evaluate(nu, ["line"], alpha=alpha, **widths)["line"]
            p.plot(nu, curve / curve.max(), style, color=color, lw=1.1, label=name if style == "-" else None)
        true, found, error = ([float(r[k]) for r in rows] for k in ("hidden", "found", "error"))
        own = np.sign(true) == alpha
        q.errorbar(*(np.array(v)[own] for v in (true, found, error)), fmt="o", ms=3, lw=0.8, color=color)
    p.set(xlim=(-9, 9), ylim=(0, 1.35), yticks=(0, 0.5, 1), xlabel="detuning (MHz)", ylabel="signal / maximum")
    p.legend(loc="upper center", ncols=2, handlelength=1.2, columnspacing=1.0)
    q.plot((-1.5, 1.5), (-1.5, 1.5), color=MUTED, lw=0.8, zorder=0)
    ticks = (-1, 0, 1)
    q.set(xlim=(-1.55, 1.55), ylim=(-1.55, 1.55), xticks=ticks, yticks=ticks)
    p.set_xticks((-5, 0, 5))
    q.set(xlabel="true / calculated polarizability", ylabel="fitted / calculated polarizability")
    for ax, name in zip((p, q), "ab"):
        letter(ax, name)
    save(fig, HERE / "images" / "signs.png")


def signed(value, error):
    return f"{value:+.2f} ± {error:.2f}".replace("-", "−")


def rms_error(deviations):
    """Error of the root mean square of deviations, from the scatter of their squares."""
    squares = deviations**2
    return float(squares.std(ddof=1) / (2 * (squares.mean() * squares.size) ** 0.5))


def scatter(pulls):
    """Root mean square of deviations over their errors, with its own error."""
    rms = float(np.sqrt(np.mean(pulls**2)))
    return f"{rms:.2f} ± {rms / (2 * pulls.size) ** 0.5:.2f}"


def numbers(pulls):
    h, found, e = measured_values()
    h_shift, _, e_shift = measured_values("shift")
    settings, faults = ({r[k]: r for r in read(name)} for name, k in (("settings", "case"), ("faults", "fault")))
    percent = lambda v, digits=1: f"{100 * v:.{digits}f}%"
    of = lambda case, name="alpha": float(settings[case][name])
    wrong = {name: abs(float(r["polarizability"])) for name, r in faults.items()}
    worst = "modulator takes 1% of the power"
    others = [v for name, v in wrong.items() if name in FAULTS and name != worst]
    average, chance = pulls.mean(0), pulls.std(0, ddof=1) / len(pulls) ** 0.5
    most = 1 + int(np.argmax(np.abs(average[1:]) / chance[1:]))  # beside the polarizability
    axis = [[float(r[k]) for k in ("calibrated, up", "calibrated, down")] for r in read("axis")]
    x = np.array([float(r["frequency_MHz"]) for r in read("axis")])
    near = np.min([np.abs(x - v) for v in PLACE.values()], 0) < 150
    between = (x > min(PLACE.values()) - 150) & (x < max(PLACE.values()) + 150)
    rms = lambda v: float(np.sqrt(np.mean(np.square(v))))
    linear = [[float(r[k]) for k in ("linear, up", "linear, down")] for r in read("axis")]
    return {
        "hours": f"{HOURS:.1f}",
        "settings": str(len(SETTINGS)),
        "recordings": str(len(schedule())),
        "measurements": str(h.size),
        "deviation": percent(rms(found / h - 1)),
        "deviation, error": percent(rms_error(found / h - 1)),
        "error": percent(float(np.median(e / h))),
        "within 3%": str(int(np.sum(np.abs(found / h - 1) < 0.03))),
        "largest deviation": percent(np.abs(found / h - 1).max(), 0),
        "within one": str(int(np.sum(np.abs(pulls[:, 0]) < 1))),
        "within two": str(int(np.sum(np.abs(pulls[:, 0]) < 2))),
        "expected within one": f"{0.6827 * h.size:.0f}",
        "expected within two": f"{0.9545 * h.size:.0f}",
        "mean deviation": signed(average[0], chance[0]),
        "scatter": scatter(pulls[:, 0]),
        "scatter, first half": scatter(pulls[: h.size // 2, 0]),
        "scatter, second half": scatter(pulls[h.size // 2 :, 0]),
        "light shift": percent(float(np.median(e_shift / h_shift))),
        "most significant": list(NAMES.values())[most],
        "its mean deviation": signed(average[most], chance[most]),
        "smallest scatter": f"{pulls.std(0, ddof=1).min():.1f}",
        "largest scatter": f"{pulls.std(0, ddof=1).max():.1f}",
        "calculated": percent(of("narrow recordings")),
        "calculated, intensity": percent(of("narrow recordings", "power")),
        "calculated, size": percent(of("narrow recordings", "size")),
        "one setting": percent(of("one setting"), 0),
        "modulator": percent(of("modulator")),
        "wide recordings": percent(of("focus and magnification")),
        "poor beams": percent(of("beams five times less known")),
        "measured intensity": percent(of("measured intensity")),
        "no saturation": percent(float(faults["no saturation"]["error"])),
        "fault, modulator": percent(wrong[worst]),
        "other faults": percent(max(others)),
        "faults": str(len(FAULTS) - 1),
        "second program": percent(wrong["line of the second program"]),
        "usual, average": percent(usual(LABORATORIES["average"])),
        "usual, very good": percent(usual(LABORATORIES["very good"])),
        "axis, linear": f"{10 * round(np.max(np.array(linear)[between]) / 10)} MHz",
        "axis, near": f"{rms(np.array(axis)[near]):.1f} MHz",
        "axis, between": f"{rms(np.array(axis)[between]):.1f} MHz",
    }


def numbers_of_signs():
    """How often the analysis finds the sign, and what becomes of the fits that start from the other one."""
    rows, right, worse = read("signs"), 0, []
    for r in rows:
        chi2 = {s: float(r[f"chi2 from {name}"] or "inf") for s, name in ((1.0, "plus"), (-1.0, "minus"))}
        true = float(np.sign(float(r["hidden"])))
        right += float(np.sign(float(r["found"]))) == true
        worse.append(chi2[-true] - chi2[true])
    ended = [v for v in worse if np.isfinite(v)]
    out = {"random signs": str(len(rows)), "right signs": str(right), "wrong starts that end": str(len(ended))}
    out["wrong sign, worse by at least"] = f"{min(ended) // 1000 * 1000:,.0f}" if ended else "none"
    return out | {"sign, degrees of freedom": f"{round(int(rows[0]['dof']), -3):,}"}


def main():
    experiment, pulls = Experiment(2026), deviations()
    draw_campaign(experiment, pulls)
    scatter = draw_principle({r["case"]: r for r in read("separation")}, read("measurements"))
    draw_settings({r["case"]: r for r in read("settings")})
    draw_axis(experiment)
    draw_signs()
    names = {"product": "scatter of the light shift", "intensity": "scatter of the intensity"}
    more = {name: f"{100 * scatter[key]:.1f}%" for key, name in names.items()}
    write_numbers(HERE, numbers(pulls) | more | numbers_of_signs())


if __name__ == "__main__":
    modes = {"settings": calculate_settings, "faults": calculate_faults, "axis": calculate_axis}
    if sys.argv[1:2] in (["measure"], ["signs"]):
        {"measure": calculate_measurements, "signs": calculate_signs}[sys.argv[1]](*map(int, sys.argv[2:]))
    else:
        next((calculate for name, calculate in modes.items() if name in sys.argv), main)()
