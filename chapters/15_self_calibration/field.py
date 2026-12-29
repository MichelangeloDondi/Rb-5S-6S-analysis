"""Chapter 15. The magnetic field at the atoms from the shape of the line, with a coil whose current is reversed.

python field.py    images/field.png, results/field.csv and results/field_fits.csv, two minutes

The linear shifts of 5S and 6S in a magnetic field are equal and cancel. The quadratic shift is left. It depends on the
sublevel m, and the sublevels m = F and m = -F do not move at all. The field b of a coil adds to the unknown field B
along its axis, so the shift holds the product 2 b B, which changes its sign with the current.
"""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.background import HYPERFINE  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import COMPLETE, Line  # noqa: E402
from rb5s6s.reference import SAMPLES, STEP, WIDTHS, volts  # noqa: E402
from rb5s6s.report import write_rows  # noqa: E402
from rb5s6s.style import BLUE, INK, MUTED, ORANGE, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402

BOHR, G_FACTOR = 1.399624, 2.0023  # MHz/G, Bohr magneton over the Planck constant, and g factor of 5S and of 6S
SETTING = COMPLETE.with_(power=0.225, waist=43e-6, temperature=130.0)  # strongest line of 2025, F = 3 of 85Rb
SWEEPS = 1200  # sweeps of 1 s for each of the three currents, together one hour
X = np.arange(-42.5, 42.5, STEP)  # MHz, one sweep
EARTH = 0.3  # G, a field across the axis of the coil. It adds only its square, 0.09, to b squared
LARGEST = 0.5  # G, the unknown field along the coil lies between its two signs, as that of the Earth
COILS = (8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0, 40.0, 50.0, 70.0)  # G
FITTED = (15.0, 20.0, 30.0, 50.0)  # G, coils for which whole hours are simulated and fitted
HOURS = 40  # simulated hours for each of them


def level(splitting, field, m, spin=2.5):
    """Energy in MHz of the sublevel m of the upper hyperfine level F = I + 1/2 (Breit and Rabi), for I = 5/2.

    Constants and the small magnetic moment of the nucleus are left out, since they are the same in 5S and in 6S.
    """
    x = G_FACTOR * BOHR * field / splitting
    return 0.5 * splitting * np.sqrt(1.0 + 4.0 * m * x / (2.0 * spin + 1.0) + x**2)


def shifts(field):
    """Shift in MHz of the line for every sublevel m = -3 to 3 of F = 3, against the line without a field."""
    ground, excited, spin, _ = HYPERFINE[85]
    m = np.arange(-3, 4)
    moved = [level((spin + 0.5) * a, field, m) - level((spin + 0.5) * a, 0.0, m) for a in (excited, ground)]
    return moved[0] - moved[1]


class InField:
    """The line in the field of the coil, as the sum over the seven sublevels with equal populations.

    `coil` is the field of the coil over its nominal value `nominal`, and `field` the unknown field along it in G.
    """

    def __init__(self, nominal, setting=SETTING):
        self.nominal, self.line, self.setting, self.power = nominal, Line(setting), setting, setting.power

    def evaluate(self, nu, names, coil=1.0, field=0.0, **quantities) -> dict:
        along, step = coil * self.nominal + field, 1e-3
        total = np.hypot(along, EARTH)
        slope = (shifts(total + step) - shifts(total - step)) / (2.0 * step)
        own = [n for n in dict.fromkeys(("line", "detuning", *names)) if n not in ("coil", "field")]
        parts = [self.line.evaluate(nu - moved, own, **quantities) for moved in shifts(total)]
        out = {n: sum(part[n] for part in parts) / len(parts) for n in own}
        by_total = -sum(part["detuning"] * s for part, s in zip(parts, slope)) / len(parts)
        return out | {"field": by_total * along / total, "coil": by_total * along / total * self.nominal}


START = {"coil": 1.0, "field": 0.0, "gas": WIDTHS["lorentz"], "sigma2": WIDTHS["sigma2"], "gain": 1.0, "alpha": 1.0}
PRIORS = {"gain": (1.0, 0.1), "alpha": (1.0, 0.2)}  # intensity to 10% and polarizability to 20%


def hour(nominal, seed=None, currents=(1.0, 0.0, -1.0)):
    """The hidden field in G and the mean sweeps of one hour, with the current in both directions and switched off.

    With a seed the field, the intensity, the polarizability and the center of each mean sweep are drawn at random, and
    the sweeps have noise.
    """
    rng, unit = np.random.default_rng(seed), volts(SETTING)
    here = {"lorentz": WIDTHS["lorentz"], "sigma2": WIDTHS["sigma2"], "gain": 1.0, "alpha": 1.0}
    hidden = 0.35
    if seed is not None:
        hidden = rng.uniform(-LARGEST, LARGEST)
        here |= {name: rng.normal(*PRIORS[name]) for name in PRIORS}
    depends = {n: {n: 1.0} for n in ("coil", "field", "sigma2", "gain", "alpha")} | {"lorentz": {"gas": 1.0}}
    out = []
    for current in currents:
        line = InField(current * nominal)
        center = 0.0 if seed is None else rng.normal(0.0, 0.3)
        rows = line.evaluate(X - center, ["line", "detuning"], coil=1.0, field=hidden, **here)
        signal = unit * rows["line"]
        noise = Noise().sigma(signal, unit * rows["detuning"], signal.max()) / (SWEEPS * SAMPLES * STEP) ** 0.5
        if seed is not None:
            signal = signal + noise * rng.normal(size=X.size)
        out.append(Condition(line, [(X, signal, noise)], depends))
    return hidden, out


def error(nominal, currents=(1.0, 0.0, -1.0)):
    """Calculated error of the unknown field and of the coil constant after one hour."""
    hidden, conditions = hour(nominal, currents=currents)
    fit = JointFit(conditions, START | {"field": hidden}, PRIORS)
    covariance = np.linalg.inv(fit.information())
    return [covariance[fit.names.index(n), fit.names.index(n)] ** 0.5 for n in ("field", "coil")]


def found(arguments):
    """What the fit finds in one simulated hour. It starts without a field and with a coil constant that is 2% off."""
    nominal, seed = arguments
    hidden, conditions = hour(nominal, seed)
    fit = JointFit(conditions, START | {"coil": 1.02}, PRIORS).run(iterations=60)
    return {
        "coil_G": nominal,
        "seed": seed,
        "hidden_mG": f"{1e3 * hidden:.2f}",
        "found_mG": f"{1e3 * fit['field']:.2f}",
        "error_mG": f"{1e3 * fit.error('field'):.2f}",
        "coil_constant": f"{fit['coil']:.6f}",
        "chi2_per_dof": f"{fit.chi2 / fit.dof:.3f}",
    }


def calculate():
    rows = [(b, *error(b)) for b in COILS]
    table = [{"coil_G": b, "field_error_mG": f"{1e3 * e:.3f}", "coil_error": f"{k:.2e}"} for b, e, k in rows]
    write_rows(HERE / "results" / "field.csv", table)
    with ProcessPoolExecutor(5) as pool:
        jobs = [(b, int(1000 * b) + i) for b in FITTED for i in range(HOURS)]
        write_rows(HERE / "results" / "field_fits.csv", list(pool.map(found, jobs)))


def read(name):
    with open(HERE / "results" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fits():
    """For each coil the rms deviation from the hidden field in mG, and the same over the reported errors."""
    out = {}
    for b in FITTED:
        rows = [r for r in read("field_fits") if float(r["coil_G"]) == b]
        value, hidden, errors = (np.array([float(r[k]) for r in rows]) for k in ("found_mG", "hidden_mG", "error_mG"))
        out[b] = np.mean((value - hidden) ** 2) ** 0.5, np.mean(((value - hidden) / errors) ** 2) ** 0.5
    return out


def draw():
    fig, (p, q, r) = plt.subplots(1, 3, figsize=(WIDTH, 2.2), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, wspace=0.05)
    b = np.linspace(-50.0, 50.0, 201)
    moved = np.array([shifts(v) for v in b]).T
    for m, color in ((0, INK), (1, BLUE), (2, ORANGE), (3, MUTED)):
        p.plot(b, moved[3 + m], color=color)
        p.plot(b, moved[3 - m], color=color, lw=0.8, ls=(0, (4, 2)))
        p.text(52.0, moved[3 + m][-1], f"{m}", color=color, size=7.5, va="center")
    p.text(52.0, 6.1, "m", color=MUTED, size=7.5, style="italic")
    p.set(xlim=(-50, 60), ylim=(-0.3, 6.6), xticks=(-50, 0, 50), xlabel="magnetic field (G)", ylabel="shift (MHz)")
    x = np.arange(-15.0, 20.0, 0.05)
    lines = {c: InField(50.0).evaluate(x, ["line"], coil=c, **WIDTHS, gain=1.0, alpha=1.0)["line"] for c in (0.0, 1.0)}
    top = lines[0.0].max()
    for c, color, name in ((0.0, MUTED, "no field"), (1.0, BLUE, "50 G")):
        q.plot(x, lines[c] / top, color=color)
    q.text(-4.0, 0.92, "no field", color=MUTED, size=7.5, ha="right")
    q.text(8.2, 0.42, "50 G", color=BLUE, size=7.5)
    q.set(xlim=(-15, 20), ylim=(0, 1.08), xlabel="detuning (MHz)", ylabel="line")
    rows = read("field")
    r.loglog([float(v["coil_G"]) for v in rows], [float(v["field_error_mG"]) for v in rows], color=BLUE)
    for coil, (scatter, _) in fits().items():
        r.plot(coil, scatter, "o", color=BLUE, mfc="white", ms=4.5, mew=0.9)
    r.set(xlim=(8, 75), ylim=(0.5, 500), xlabel="field of the coil (G)", ylabel="error of the field (mG)")
    r.set_xticks((10, 20, 50), ("10", "20", "50"))
    r.set_yticks((1, 10, 100), ("1", "10", "100"))
    r.minorticks_off()
    for ax, name in zip((p, q, r), "abc"):
        letter(ax, name)
    save(fig, HERE / "images" / "field.png")


if __name__ == "__main__":
    calculate()
    draw()
