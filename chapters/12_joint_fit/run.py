"""Chapter 12. Joint fit of centers and shapes.

python run.py experiments    results/experiments.csv, 400 simulated experiments and their three analyses
python run.py                images/joint_fit.png and the numbers of the page
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.design import QUANTITIES, Run, errors, information  # noqa: E402
from rb5s6s.joint import JointFit  # noqa: E402
from rb5s6s.model import COMPLETE  # noqa: E402
from rb5s6s.reference import LABORATORIES, LENGTH, POWERS, START, length_effect  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import BLUE, GREEN, INK, MUTED, ORANGE, WIDTH, letter, save  # noqa: E402
from rb5s6s.three_ways import Series, by_center, by_moments  # noqa: E402

SWEEPS = 500
EXPERIMENTS = 400
RUNS = [Run(COMPLETE.with_(power=p), SWEEPS / len(POWERS)) for p in POWERS]
FIRST = {"alpha": 1.0, "gain": 1.0, "waist": 1.0, "length": 1.0, **START, "zero": 0.0}


def simulated(seed):
    """The five power runs of one experiment, with noise and with a random laser offset in every sweep."""
    rng, out = np.random.default_rng(seed), []
    for run in RUNS:
        c = run.condition(stable=True)
        x, _, noise = c.sweeps[0]
        moved = c.reference * rng.normal()
        row = c.line.evaluate(x - moved, ["line"], **truth_of(run))["line"]
        volts = c.sweeps[0][1].max() / c.line.evaluate(x, ["line"], **truth_of(run))["line"].max()
        c.sweeps = [(x, volts * row + noise * rng.normal(size=x.size), noise)]
        c.depends["lorentz"] = {"lorentz": 1.0}
        out.append(c)
    return out


def truth_of(run):
    here = run.condition(stable=True)
    grown = here.depends["lorentz"]["beta"]
    return {"lorentz": grown * QUANTITIES["beta"] + QUANTITIES["gas"], "sigma2": QUANTITIES["sigma2"]}


def experiment(seed):
    """Polarizability and its statistical error from one experiment, for the three analyses.

    "five" is the joint fit of five numbers for each line, its center and the four moments of chapter 11.
    """
    conditions = simulated(seed)
    known = {"length": (1.0 + LENGTH * np.random.default_rng([seed, 1]).normal(), LENGTH)}
    try:
        joint = JointFit(conditions, FIRST, known).run(iterations=60)
        laser = conditions[0].reference
        series = [Series(c.line, c.sweeps) for c in conditions]
        five = by_moments(series, reference=laser, start={k: v for k, v in FIRST.items() if k != "zero"}, known=known)
        for c in conditions:
            c.reference = np.inf
        start = {name: value for name, value in FIRST.items() if name != "zero"}
        for c in conditions:
            c.depends.pop("center")
        shape = JointFit(conditions, start, known).run(iterations=80)
        usual = by_center(series, reference=laser, start=dict(START))
    except (RuntimeError, np.linalg.LinAlgError):
        return None
    row = {"seed": seed, "usual": usual.alpha, "usual_error": usual.error}
    row |= {"shape": shape["alpha"], "shape_error": shape.error("alpha")}
    row |= {"joint": joint["alpha"], "joint_error": joint.error("alpha")}
    row |= {"five": five["alpha"][0], "five_error": five["alpha"][1]}
    row |= {"five_intensity": five["gain"][0], "five_intensity_error": five["gain"][1]}
    row |= {"intensity": joint["gain"], "intensity_error": joint.error("gain")}
    return row | {"waist": joint["waist"], "waist_error": joint.error("waist"), "chi2_per_dof": joint.chi2 / joint.dof}


def calculate():
    with ProcessPoolExecutor(5) as pool:
        rows = [r for r in pool.map(experiment, range(EXPERIMENTS), chunksize=4) if r]
    write_rows(HERE / "results" / "experiments.csv", [{k: f"{v:.6g}" for k, v in r.items()} for r in rows])


def read():
    with open(HERE / "results" / "experiments.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {name: np.array([float(r[name]) for r in rows]) for name in rows[0]}


def forecast(alone):
    """Error of the joint fit and of the line-center analysis against the recording time and the known intensity.

    `alone` is the statistical error of the line-center analysis for 500 sweeps. Both use the same prior uncertainty of
    the detected length."""
    names, matrix = information(RUNS)
    i, k = names.index("gain"), names.index("length")
    keep = ("beta",)  # one temperature does not separate the collisions from a constant width

    def joint(times, known):
        """For `times` 500 sweeps, with the intensity known to the relative error `known`."""
        grown = matrix * times
        grown[i, i] += known**-2
        grown[k, k] += LENGTH**-2
        return errors(grown, names, keep)["alpha"]

    length = length_effect()
    return joint, lambda times, known: np.sqrt(alone**2 / times + known**2 + length**2)


def main():
    found = read()
    factor = np.median(found["usual"])  # the line-center analysis divides by this factor of the model (chapter 10)
    found["usual"], found["usual_error"] = found["usual"] / factor, found["usual_error"] / factor
    rng = np.random.default_rng(7)
    outside = np.hypot(LABORATORIES["average"], length_effect())  # errors of the intensity and of the detected length
    laboratory = found["usual"] * (1 + outside * rng.normal(size=found["usual"].size))
    joint, usual = forecast(np.median(found["usual_error"]))
    draw(found, laboratory, joint, usual)
    inside = {}
    for name in ("usual", "shape", "joint", "five", "intensity", "five_intensity", "waist"):
        pull = (found[name] - 1) / found[f"{name}_error"]
        inside[name] = np.mean(np.abs(pull) < 1)
        print(name, found[name].mean(), found[name].std(ddof=1), np.median(found[f"{name}_error"]), inside[name])
    percent = lambda v: f"{100 * v:.1f}%"  # noqa: E731
    texts = {f"scatter, {k}": percent(found[k].std(ddof=1)) for k in ("shape", "joint", "intensity", "waist")}
    texts |= {f"inside, {k}": f"{100 * inside[k]:.0f}%" for k in ("shape", "joint", "intensity")}
    texts |= {"scatter, five": percent(found["five"].std(ddof=1)), "inside, five": f"{100 * inside['five']:.0f}%"}
    texts["scatter, five, intensity"] = percent(found["five_intensity"].std(ddof=1))
    texts |= {"usual, average": percent(usual(1, LABORATORIES["average"])), "one hour, joint": percent(joint(12, 10.0))}
    texts |= {f"one hour, {k}": percent(usual(12, v)) for k, v in LABORATORIES.items()}
    write_numbers(HERE, texts | {"experiments": f"{found['joint'].size}"})


def draw(found, laboratory, joint, usual):
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.35), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    rng = np.random.default_rng(3)
    for i, (name, values, color) in enumerate(
        (
            ("line center", laboratory, MUTED),
            ("line shape", found["shape"], ORANGE),
            ("moments", found["five"], GREEN),
            ("joint fit", found["joint"], BLUE),
        )
    ):
        p.plot(values, -i + 0.22 * rng.uniform(-1, 1, values.size), ".", color=color, ms=1.6, alpha=0.6)
        p.plot(values.mean() + values.std(ddof=1) * np.array([-1, 1]), [-i, -i], color=INK, lw=1.6)
        p.plot(values.mean(), -i, "o", color=INK, ms=3)
        p.text(0.805, -i + 0.37, name, color=color, va="center")
    p.axvline(1, color=INK, lw=0.6)
    q.plot(found["intensity"], found["joint"], ".", color=BLUE, ms=2)
    q.plot(1, 1, "+", color=INK, ms=8)
    known = np.geomspace(0.003, 0.3, 40)
    for times, style in ((1, "-"), (12, (0, (4, 2)))):
        r.loglog(100 * known, [100 * joint(times, k) for k in known], color=BLUE, ls=style)
        r.loglog(100 * known, [100 * usual(times, k) for k in known], color=MUTED, ls=style)
    minutes = np.geomspace(1, 600, 40)
    each = SWEEPS * 50 / 85 / 60  # minutes for 500 sweeps over 50 MHz at 85 MHz/s
    s.loglog(minutes, [100 * joint(m / each, 10.0) for m in minutes], color=BLUE)
    for known_to, style in zip(LABORATORIES.values(), ("-", (0, (4, 2)))):
        s.loglog(minutes, [100 * usual(m / each, known_to) for m in minutes], color=MUTED, ls=style)
    p.set(xlabel="polarizability / true value", xlim=(0.8, 1.2), ylim=(-3.5, 0.6), yticks=())
    q.set(xlabel="intensity / true value", ylabel="polarizability / true value")
    r.set(xlabel="intensity uncertainty (%)", ylabel="polarizability uncertainty (%)", ylim=(0.5, 30))
    s.set(xlabel="recording time (min)", ylabel="polarizability uncertainty (%)", ylim=(0.3, 10))
    for axis in (r.xaxis, r.yaxis, s.xaxis, s.yaxis):
        axis.set_major_formatter("{x:g}")
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "joint_fit.png")


if __name__ == "__main__":
    calculate() if "experiments" in sys.argv else main()
