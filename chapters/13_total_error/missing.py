"""Appendix of chapter 13. Bias of the polarizability if the model omits an effect, and detection of the omission.

python missing.py fits     results/missing.csv, the reference experiment without noise fitted with incomplete models,
                           three minutes on five processors
python missing.py size     results/size.csv, the same if the strong excitation has another size than calculated, seconds
python missing.py count    results/missing_count.csv, the same for three models in 200 noisy experiments, ten minutes
python missing.py          images/missing.png and the numbers of the page

The joint fit has free intensity, waist, detected length and widths, as in chapter 12. Its lines hold no noise, so the
chi squared of the fit is the noncentrality of the distribution that noisy sweeps would give. The probability to exceed
its limit for 5% of false alarms follows from the noncentral distribution.
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import chi2, ncx2

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s import model  # noqa: E402
from rb5s6s.design import Run  # noqa: E402
from rb5s6s.experiment import component  # noqa: E402
from rb5s6s.joint import OF_THE_SWEEP, lowest  # noqa: E402
from rb5s6s.model import COMPLETE, Line, Sized  # noqa: E402
from rb5s6s.reference import COUNT, LABORATORIES, LENGTH, POWERS  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import BLUE, FAINT, GREEN, MUTED, ORANGE, WIDTH, letter, save, technical  # noqa: E402
from rb5s6s.three_ways import Series, fit_moments  # noqa: E402

FIRST = {"alpha": 1.0, "gain": 1.0, "waist": 1.0, "length": 1.0, "lorentz": 0.1, "sigma2": 0.14}
STARTS = ({}, {"gain": 1.25, "alpha": 0.8}, {"gain": 0.8, "alpha": 1.25})  # an incomplete model has several minima
ALARMS = 0.05
INTENSITY = LABORATORIES["very good"]  # relative error of an intensity measured at the atoms

#: Omitted effects, as (changes of its settings, change of its atom, quantities that are not fitted). Without the strong
#: excitation it has neither saturation nor optical pumping nor trapped radiation. Without the detected length all light
#: comes from the plane of the focus, so the growth of the beam and the gradual ends are missing together.
MISSING = {
    "nothing": ({}, {}, ()),
    "strong drive": ({"strong": False}, {}, ()),
    "loss into the other F": ({}, {"back": 1.0}, ()),
    "trapped light": ({"trapped": False}, {}, ()),
    "collisions": ({}, {}, ("lorentz",)),
    "laser noise": ({}, {}, ("sigma2",)),
    "slow atoms": ({"wave": False}, {}, ()),
    "detected length": ({"length": 0.0, "soft": False}, {}, ("length",)),
    "soft ends": ({"soft": False}, {}, ()),
}


@contextmanager
def atom_with(change):
    """The atoms of the model with this change. Afterwards the right ones are back in place."""
    kept = model.component
    try:
        if change:
            model.component = lambda isotope, F: replace(component(isotope, F), **change)
        yield
    finally:
        model.component = kept


def experiment():
    """The lines of the reference experiment at five powers, without noise and with its size."""
    out = []
    for power in POWERS:
        c = Run(COMPLETE.with_(power=power), COUNT).condition(stable=True)
        c.depends["lorentz"] = {"lorentz": 1.0}
        out.append(c)
    return out


def probability(misfit, dof):
    """Share of noisy experiments whose chi squared exceeds the limit for ALARMS false alarms."""
    return float(ncx2.sf(chi2.isf(ALARMS, dof), dof, max(misfit, 1e-9)))


def fitted(name):
    """Joint fits with an incomplete model: all samples, all samples with a measured intensity, and moments.

    Without the strong excitation the lines contain only the product of polarizability and intensity, which has no
    single solution. The intensity is then fixed, and the polarizability counts as not determined."""
    settings, change, gone = MISSING[name]
    made, lost = experiment(), name == "strong drive"
    left = (*gone, "gain") if lost else gone
    known = {} if "length" in gone else {"length": (1.0, LENGTH)}
    starts = lambda gone: [{n: v for n, v in (FIRST | s).items() if n not in gone} for s in STARTS]  # noqa: E731
    with atom_with(change):
        for c in made:
            c.line = Line(c.line.setting.with_(**settings))
            c.depends = {q: d for q, d in c.depends.items() if q not in gone}
        own = [c.depends for c in made]
        measured = known | {"gain": (1.0, INTENSITY)}
        bright = lowest(made, [s | {"zero": 0.0} for s in starts(gone)], measured, iterations=200)
        for c, depends in zip(made, own):
            c.depends = {q: d for q, d in depends.items() if q not in left}
        fit = lowest(made, [s | {"zero": 0.0} for s in starts(left)], known, iterations=200)
        series, ends = [Series(c.line, c.sweeps) for c in made], []
        for start in starts(left):
            try:
                ends.append(fit_moments(series, reference=made[0].reference, known=known, start=start))
            except RuntimeError:  # this start does not converge
                continue
        few = min(ends, key=lambda f: f.chi2)
    row = {"missing": name}
    for kind, f in (("samples", fit), ("measured intensity", bright), ("moments", few)):
        hidden = lost and f is not bright
        row |= {f"{kind}, polarizability": "" if hidden else f"{f['alpha'] - 1.0:.4f}"}
        row |= {f"{kind}, error": "" if hidden else f"{f.error('alpha'):.4f}", f"{kind}, misfit": f"{f.chi2:.2f}"}
        if f is fit:
            row["samples, intensity"] = "" if hidden else f"{f['gain'] - 1.0:.4f}"
        row |= {f"{kind}, dof": f.dof, f"{kind}, detected": f"{probability(f.chi2, f.dof):.3f}"}
        row |= {f"{kind}, one size": f"{probability(f.chi2, 1):.3f}"}
    return row


def calculate():
    for _, change, _ in MISSING.values():  # the table of the changed atom, before several processes need it at once
        if change:
            model.table(replace(component(85, 3), **change))
    with ProcessPoolExecutor(5) as pool:
        rows = []
        for row in pool.map(fitted, MISSING):
            rows.append(row)
            print(row, flush=True)
    write_rows(HERE / "results" / "missing.csv", rows)


#: The fits of `with_size` as (size of the strong excitation in the lines, whether the fit may change it, relative error
#: of a measured intensity)
SIZES = ((0.9, False, None), (1.0, True, None), (1.0, True, INTENSITY), (0.9, True, INTENSITY))


def with_size(arguments):
    """Joint fit of lines with another scale factor of saturation, optical pumping and radiation trapping.

    The size multiplies the effects of saturation, optical pumping and trapped radiation together.
    """
    size, free, intensity = arguments
    made, first = experiment(), FIRST | {"zero": 0.0, "size": 1.0}
    for c in made:
        c.line = Sized(c.line, Line(c.line.setting.with_(strong=False)))
        x, v, noise = c.sweeps[0]
        values = {q: value for q, value in c.quantities(first).items() if q not in OF_THE_SWEEP}
        full, here = (c.line.evaluate(x, ["line"], **values, size=s)["line"] for s in (1.0, size))
        c.sweeps = [(x, v.max() / full.max() * here, noise)]
        c.depends |= {"size": {"size": 1.0}} if free else {}
    known = {"length": (1.0, LENGTH)} | ({"gain": (1.0, intensity)} if intensity else {})
    starts = [{q: v for q, v in (first | s).items() if free or q != "size"} for s in STARTS]
    fit = lowest(made, starts, known, iterations=200)
    row = {"size": size, "free": free, "error of a measured intensity": intensity or ""}
    row |= {"polarizability": f"{fit['alpha'] - 1.0:.4f}", "error": f"{fit.error('alpha'):.4f}"}
    row |= {"intensity": f"{fit['gain'] - 1.0:.4f}", "misfit": f"{fit.chi2:.2f}"}
    found = {"found size": f"{fit['size']:.4f}", "error of the size": f"{fit.error('size'):.4f}"} if free else {}
    return row | {"found size": "", "error of the size": ""} | found


def calculate_sizes():
    write_rows(HERE / "results" / "size.csv", [with_size(case) for case in SIZES])


def sizes():
    """Numbers of the page on the scale factor of the strong excitation."""
    with open(HERE / "results" / "size.csv", encoding="utf-8") as f:
        weaker, alone, measured, _ = csv.DictReader(f)
    percent = lambda v, digits=0: f"{100 * float(v):.{digits}f}%"  # noqa: E731
    return {
        "weaker drive": f"+{percent(weaker['polarizability'])}",
        "weaker drive, chi2": f"{float(weaker['misfit']):.2f}",
        "free size": percent(alone["error"]),
        "free size, measured intensity": percent(measured["error"], 1),
        "error of the size": percent(measured["error of the size"]),
    }


COUNTED = ("nothing", "slow atoms", "detected length")  # models of the noisy experiments


def noisy(seed):
    """Chi squared of both fits for three models in one noisy experiment, over the limit for ALARMS false alarms."""
    rng, row = np.random.default_rng([13, seed]), {"seed": seed}
    length, sweeps = 1.0 + LENGTH * rng.normal(), []
    for c in experiment():
        x, v, noise = c.sweeps[0]
        v = np.interp(x - c.reference * rng.normal(), x, v)
        sweeps.append((x, v + noise * rng.normal(size=x.size), noise))
    for name in COUNTED:
        settings, _, gone = MISSING[name]
        made = experiment()
        for c, sweep in zip(made, sweeps):
            c.line, c.sweeps = Line(c.line.setting.with_(**settings)), [sweep]
            c.depends = {q: d for q, d in c.depends.items() if q not in gone}
        first = {n: v for n, v in FIRST.items() if n not in gone}
        known = {} if "length" in gone else {"length": (length, LENGTH)}
        every = lowest(made, [first | {"zero": 0.0}], known, iterations=200)
        few = fit_moments(
            [Series(c.line, c.sweeps) for c in made], reference=made[0].reference, known=known, start=first
        )
        row |= {
            f"{name}, {k}": f"{f.chi2 / chi2.isf(ALARMS, f.dof):.4f}" for k, f in (("samples", every), ("moments", few))
        }
    return row


def count(experiments=200):
    with ProcessPoolExecutor(5) as pool:
        write_rows(HERE / "results" / "missing_count.csv", list(pool.map(noisy, range(experiments))))


def counted():
    """Shares of the noisy experiments that show a missing effect, at a limit with ALARMS false alarms among them.

    The limit comes from the same experiments. The error of a share therefore follows from drawing whole experiments
    again and setting the limit anew each time.
    """
    rng = np.random.default_rng(13)
    with open(HERE / "results" / "missing_count.csv", encoding="utf-8") as f:
        rows, texts = list(csv.DictReader(f)), {}
    for kind in ("samples", "moments"):
        over = {n: np.array([float(r[f"{n}, {kind}"]) for r in rows]) for n in COUNTED}
        drawn = rng.integers(0, len(rows), (4000, len(rows)))
        limit = lambda v: np.quantile(v, 1.0 - ALARMS, axis=-1)[..., None]  # noqa: E731
        texts[f"counted false alarms, {kind}"] = f"{100 * np.mean(over['nothing'] > 1.0):.0f}%"
        for name in COUNTED[1:]:
            share = np.mean(over[name] > limit(over["nothing"]))
            error = np.std((over[name][drawn] > limit(over["nothing"][drawn])).mean(-1))
            texts[f"counted {name}, {kind}"] = f"{100 * share:.0f} ± {100 * error:.0f}%"
    return texts | {"experiments": f"{len(rows)}"}


def main():
    with open(HERE / "results" / "missing.csv", encoding="utf-8") as f:
        rows = {r["missing"]: r for r in csv.DictReader(f)}
    error = float(rows.pop("nothing")["samples, error"])
    size = lambda r: abs(float(r["samples, polarizability"])) / error if r["samples, polarizability"] else np.inf  # noqa: E731
    names = sorted(rows, key=lambda n: -size(rows[n]))
    fig, (p, q) = plt.subplots(1, 2, figsize=(WIDTH, 2.5), width_ratios=(1.15, 1), sharey=True, layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, wspace=0.05)
    p.axvspan(0, 1 / 3, color=FAINT, lw=0)
    texts = {"error": f"{100 * error:.1f}%"}
    percent = lambda r, kind, digits=0: f"{100 * float(r[kind]):+.{digits}f}%".replace("-", "−")  # noqa: E731
    for i, name in enumerate(names):
        r, x = rows[name], min(size(rows[name]), 7.2)
        color = BLUE if size(r) > 1 / 3 else MUTED
        p.plot((0, x), (-i, -i), color=color, lw=1.1, alpha=0.5)
        texts[f"without {name}, measured intensity"] = percent(r, "measured intensity, polarizability")
        if np.isfinite(size(r)):
            bright = abs(float(r["measured intensity, polarizability"])) / error
            p.plot(bright, -i, "o", color=GREEN, mfc="white", mew=1.0, ms=4.0, zorder=3)
            p.plot(x, -i, "o", color=color, ms=4.5)
            p.text(max(x, bright) + 0.22, -i, percent(r, "samples, polarizability"), size=7, va="center")
            texts[f"without {name}"] = percent(r, "samples, polarizability")
            texts[f"intensity without {name}"] = percent(r, "samples, intensity")
        else:
            p.plot(x, -i, ">", color=color, ms=4.5)
            p.text(x - 0.25, -i + 0.33, "undetermined", size=7, ha="right", va="center")
        seen = {k: 100 * float(r[k]) for k in ("samples, detected", "moments, detected", "samples, one size")}
        q.plot((min(seen.values()), max(seen.values())), (-i, -i), color=FAINT, lw=1.4, zorder=1)
        q.plot(seen["samples, one size"], -i, "D", color=MUTED, ms=3.4, zorder=2)
        q.plot(seen["moments, detected"], -i, "o", color=ORANGE, ms=4.5, zorder=4)
        q.plot(seen["samples, detected"], -i, "o", color=BLUE, mfc="white", mew=1.0, ms=4.5, zorder=3)
        texts |= {f"{name}, {k}": f"{v:.0f}%" for k, v in seen.items()}
        texts[f"{name}, one size, measured intensity"] = f"{100 * float(r['measured intensity, one size']):.0f}%"
    q.axvline(100 * ALARMS, color=MUTED, lw=0.7, ls=(0, (1, 1.5)), zorder=0)
    q.text(58, -3.05, "all samples", color=BLUE, size=7, va="center")
    q.text(58, -3.6, "center and four moments", color=ORANGE, size=7, va="center")
    p.set_yticks([-i for i in range(len(names))], [technical(name) for name in names])
    p.set(xlim=(0, 7.6), ylim=(0.45 - len(names), 0.8), xlabel="polarizability bias / uncertainty")
    q.set(xlim=(-4, 104), xticks=(0, 25, 50, 75, 100), xlabel="detection probability (%)")
    letter(p, "a")
    letter(q, "b")
    save(fig, HERE / "images" / "missing.png")
    write_numbers(HERE, texts | sizes() | counted(), "APPENDIX.md")


if __name__ == "__main__":
    {"fits": calculate, "size": calculate_sizes, "count": count}.get("".join(sys.argv[1:2]), main)()
