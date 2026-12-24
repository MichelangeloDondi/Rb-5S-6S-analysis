"""Chapter 18. The method on other lines and other atoms.

python run.py hydrogen    results/hydrogen.csv, joint fit of the published lines of 1S-2S, five minutes
python measured.py        results/measured_*.csv, the measured lines of 2S-6P, see there
python run.py             images/other_lines.png, images/measured_lines.png and the numbers of the page
"""

import csv
import importlib.util
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares
from scipy.special import voigt_profile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s import hydrogen  # noqa: E402
from rb5s6s.experiment import light_shift, transit_rate  # noqa: E402
from rb5s6s.other_lines import ratios  # noqa: E402
from rb5s6s.model import Setting  # noqa: E402
from rb5s6s.polarizability import DELTA_ALPHA, delta_alpha  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import BLUE, GREEN, INK, MUTED, ORANGE, VIOLET, WIDTH, letter, save  # noqa: E402
from rb5s6s.vapor import direct_line  # noqa: E402

PUBLISHED = HERE.parents[1] / "data" / "published" / "hydrogen_1s2s" / "gustafson_robicheaux_2021_fig2.csv"
EXAMPLE = HERE.parents[1] / "data" / "published" / "hydrogen_2s6p" / "example_line.csv"
WAIST = 200e-6  # m
CUSP = 2.0  # kHz around the center, where the published lines scatter because few atoms are slow enough
START = {"alpha": 0.8, "gain": 1.1, "waist": 0.95}  # first values over the published ones
#: Magic wavelengths in nm with the errors of the calculation (README)
MAGIC = {1203.6: 1.0, 1287.9: 0.2, 1339.57: 0.06}


def published():
    """The lines as {(temperature in mK, power in W): (detuning in kHz of the laser, rate)}."""
    out = {}
    with open(PUBLISHED, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = float(r["temperature_mK"]), float(r["power_W"])
            out.setdefault(key, []).append((float(r["laser_detuning_kHz"]), float(r["rate_cm2_per_s"])))
    return {key: np.array(v).T for key, v in out.items()}


GRID = np.concatenate([np.arange(-50, -12, 3.0), np.arange(-12, 12.5, 1.0), np.arange(13, 51, 3.0)])  # kHz


def one_line(arguments):
    """A line of hydrogen on GRID, for the light shift, the intensity and the waist over the published ones."""
    (temperature, power), alpha, gain, waist = arguments
    s = hydrogen.setting(power * gain, WAIST * waist, 1e-3 * temperature)
    return direct_line(hydrogen.ATOM, alpha * s["shift"], s["coupling"], s["transit"], 2e-3 * GRID, n_x=56, n_r=24)


def calculate(rounds=5):
    """Fit of all published lines with three common quantities, and a height and a center for every line."""
    data, p = published(), dict(START)
    history = [dict(p)]
    with ProcessPoolExecutor(5) as pool:
        for _ in range(rounds):
            steps = [dict(p)] + [p | {name: p[name] + 0.01} for name in p]
            jobs = [(key, *step.values()) for step in steps for key in data]
            lines = np.array(list(pool.map(one_line, jobs))).reshape(len(steps), len(data), -1)
            rows, target = [], []
            for i, (key, (x, v)) in enumerate(data.items()):
                keep = np.abs(x) > CUSP
                here, *others = (CubicSpline(GRID, line) for line in lines[:, i])
                line = here(x[keep])
                own = [line, here(x[keep], 1), *((o(x[keep]) - line) / 0.01 for o in others)]
                height = (line @ v[keep]) / (line @ line)
                block = np.zeros((keep.sum(), 2 * len(data) + 3))
                block[:, 2 * i], block[:, 2 * i + 1] = own[0], own[1]
                block[:, -3:] = height * np.array(own[2:]).T
                rows.append(block / v.max())
                target.append((v[keep]) / v.max())
            design = np.concatenate(rows)
            solution = np.linalg.lstsq(design, np.concatenate(target), rcond=None)[0]
            p = {name: p[name] + float(np.clip(d, -0.2, 0.2)) for name, d in zip(p, solution[-3:])}
            history.append(dict(p))
            print(p, flush=True)
    rows = [{"round": i, **{k: f"{v:.6f}" for k, v in q.items()}} for i, q in enumerate(history)]
    write_rows(HERE / "results" / "hydrogen.csv", rows)
    with ProcessPoolExecutor(5) as pool:
        lines = list(pool.map(one_line, [(key, *p.values()) for key in data]))
    rows = []
    for (key, (x, v)), line in zip(data.items(), lines):
        fine, far = CubicSpline(GRID, line)(x), np.abs(x) > CUSP
        fine = fine * (fine[far] @ v[far]) / (fine[far] @ fine[far])
        rows += [
            {"temperature_mK": key[0], "power_W": key[1], "laser_detuning_kHz": f"{a:g}"}
            | {"published": f"{b / v.max():.6f}", "fit": f"{c / v.max():.6f}"}
            for a, b, c in zip(x, v, fine)
        ]
    write_rows(HERE / "results" / "hydrogen_lines.csv", rows)


def read(name):
    with open(HERE / "results" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def usual(data):
    """Slope of the center of a symmetric profile against the power, over two thirds of the published light shift."""
    out = {}
    for temperature in sorted({key[0] for key in data}):
        powers, centers = [], []
        for (t, power), (x, v) in data.items():
            if t == temperature:
                keep = np.abs(x) > CUSP
                powers.append(power)
                centers.append(symmetric_center(2.0 * x[keep], v[keep] / v.max()))
        per_watt = 1e3 * hydrogen.setting(1.0, WAIST, 1e-3 * temperature)["shift"]
        out[temperature] = np.polyfit(powers, centers, 1)[0] / (2 / 3 * per_watt)
    return out


def symmetric_center(nu, v):
    """Center in kHz of a symmetric profile, the Fourier transform of exp(-a |t| - b t^2), on a constant background."""

    def rest(p):
        shape = voigt_profile(nu - p[0], abs(p[1]) + 1e-6, abs(p[2]) + 1e-6)
        design = np.column_stack([shape, np.ones(nu.size)])
        return design @ np.linalg.lstsq(design, v, rcond=None)[0] - v

    return least_squares(rest, [0.0, 5.0, 15.0], x_scale=[1.0, 5.0, 5.0]).x[0]


def magic_errors():
    """Errors of the magic wavelengths in nm: of the calculation, and of a measurement with the method of chapter 14.

    A second beam at the wavelength in question has the power and the focus of the beam at 993 nm. The error of its
    light shift is that of the light shift at 993 nm after one hour.
    """
    spec = importlib.util.spec_from_file_location("intensity", HERE.parent / "14_intensity" / "run.py")
    chapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(chapter)
    error = chapter.forecast("power and depth", 25e-6)[0] * abs(DELTA_ALPHA)
    slope = {w: (delta_alpha(w + 0.05) - delta_alpha(w - 0.05)) / 0.1 for w in MAGIC}
    return {w: (calculated, error / abs(slope[w])) for w, calculated in MAGIC.items()}


#: Experiments: transit rate b and light shift S0 in MHz from waist, temperature and power, and the place of the name
PLACES = {
    "cell, 43 µm": (Setting().transit, Setting().shift, "left", 0),
    "cell, 25 µm": (Setting(waist=25e-6).transit, Setting(waist=25e-6).shift, "left", 0),
    "hot fiber": (transit_rate(19e-6, 130.0), light_shift(0.02, 19e-6, 1.0), "left", 0),
    "cold fiber": (transit_rate(19e-6, 1e-4 - 273.15), light_shift(0.02, 19e-6, 1.0), "center", -9),
    "cold cloud": (transit_rate(16e-6, 1.5e-4 - 273.15), light_shift(0.02, 16e-6, 1.0), "center", 9),
    "hydrogen": (*(hydrogen.setting(1.0, WAIST, 0.01)[k] for k in ("transit", "shift")), "left", 0),
}


def draw(magic):
    fig, (p, q, r, s) = plt.subplots(
        1, 4, figsize=(WIDTH, 2.5), width_ratios=(1, 0.8, 1.25, 0.85), layout="constrained"
    )
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    rows = read("hydrogen_lines")
    for power, color in ((0.1, VIOLET), (0.5, GREEN), (1.0, BLUE)):
        here = [r_ for r_ in rows if float(r_["temperature_mK"]) == 10 and float(r_["power_W"]) == power]
        x, v, f = (np.array([float(r_[k]) for r_ in here]) for k in ("laser_detuning_kHz", "published", "fit"))
        p.plot(2 * x[::4], v[::4], "o", color=color, mfc="white", ms=2.5, mew=0.7, label=f"{power:g} W")
        p.plot(2 * x, f, color=color, lw=0.9)
    p.legend(loc="upper right", handletextpad=0.1, borderpad=0, labelspacing=0.25)
    lines = ratios()
    for i, (name, value) in enumerate(lines.items()):
        q.barh(-i, value, height=0.6, color=BLUE if i == 0 else MUTED, lw=0)
        q.text(value + 0.05, -i, f"{value:.1f}", va="center", size=7)
    q.set_yticks([-i for i in range(len(lines))], [n.replace(", ", chr(10)) for n in lines], size=7)
    b = np.geomspace(1.5e-4, 5, 50)
    r.loglog(b, np.sqrt(60) * b, color=MUTED, lw=0.9, ls=(0, (4, 2)))
    for name, (x, y, side, up) in PLACES.items():
        r.plot(x, y, "o", color=BLUE if "cell" in name else ORANGE if name == "hydrogen" else GREEN, ms=4)
        place = {"xytext": (0 if side == "center" else 6, up), "textcoords": "offset points"}
        r.annotate(name, (x, y), **place, ha=side, va="center", size=7)
    for i, (calculated, measured) in enumerate(magic.values()):
        s.plot([measured, calculated], [-i, -i], color=MUTED, lw=0.8)
        s.plot(calculated, -i, "o", color=INK, mfc="white", ms=4, label="calculated" if i == 0 else None)
        s.plot(measured, -i, "o", color=BLUE, ms=4, label="forecast" if i == 0 else None)
    s.set_yticks([-i for i in range(len(magic))], [f"{w:.0f} nm" for w in magic])
    s.legend(loc="lower right", handletextpad=0.1, borderpad=0, labelspacing=0.25)
    p.set(xlim=(-60, 60), ylim=(0, None), xlabel="detuning (kHz)", ylabel="signal / highest value")
    q.set(xlim=(0, 2.9), xlabel="light shift / coupling")
    r.set(xlabel="transit rate b (MHz)", ylabel="light shift $S_0$ (MHz)", ylim=(2e-3, 20), xlim=(1.5e-4, 300))
    s.set(xscale="log", ylim=(-3.2, 0.5), xlabel="error (nm)")
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "other_lines.png")


def sizes():
    """Measured and calculated size of the light force asymmetry in thousandths of the height, by line and power."""
    out = {}
    for row in read("measured_groups"):
        value, error, unit = (float(row[k]) for k in ("light_force", "light_force_error", "light_force_permille"))
        out.setdefault((row["line"], float(row["power_uW"])), []).append((value * unit, error * unit, unit))
    found = {}
    for key, rows in out.items():
        value, error, unit = np.array(rows).T
        weight = error**-2
        found[key] = (weight @ value) / weight.sum(), weight.sum() ** -0.5, unit.mean()
    return found


def draw_measured():
    fig, (p, q, r) = plt.subplots(1, 3, figsize=(WIDTH, 2.6), width_ratios=(1, 1, 0.95), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, wspace=0.05)
    with open(EXAMPLE, encoding="utf-8") as f:
        x, counts = np.array([[float(v) for v in row.values()] for row in csv.DictReader(f)]).T
    fine, curve, odd = np.array([[float(v) for v in row.values()] for row in read("measured_example")]).T
    p.plot(x, 1e-3 * counts, "o", color=BLUE, mfc="white", ms=3)
    p.plot(fine, 1e-3 * curve, color=BLUE, lw=1)
    top = p.twinx()
    top.plot(fine, odd, color=ORANGE, lw=1.2)
    top.set(ylim=(-1.5, 9), yticks=(-1, 0, 1))
    top.set_ylabel("light force (‰)", color=ORANGE, y=0.17)
    top.spines["right"].set_visible(True)
    p.set(xlim=(-20, 20), ylim=(-3, 9), xlabel="detuning (MHz)", ylabel="counts (thousands)", yticks=(0, 2, 4, 6, 8))
    for (line, color), shift in zip((("6P3/2", BLUE), ("6P1/2", GREEN)), (-0.15, 0.15)):
        here = sorted((power, *v) for (name, power), v in sizes().items() if name == line)
        power, value, error, unit = np.array(here).T
        q.errorbar(power + shift, value, error, fmt="o", color=color, mfc="white", ms=4, lw=1, label=f"2S-{line}")
        q.plot([0, *power], [0, *unit], color=color, lw=1)
    q.axhline(0, color=MUTED, lw=0.6)
    q.legend(loc="lower right", handletextpad=0.1, borderpad=0)
    q.set(xlim=(0, 33), ylim=(-0.6, 1.9), xlabel="power (µW)", ylabel="asymmetry (‰ of the height)")
    rows = read("measured_families")
    for i, row in enumerate(rows):
        value, error = float(row["light_force"]), float(row["light_force_error"])
        r.errorbar(value, -i, xerr=error, fmt="o", color=BLUE, mfc=BLUE if i == 0 else "white", ms=4, lw=1)
    r.axvline(1, color=INK, lw=0.8)
    r.axvline(0, color=MUTED, lw=0.6)
    r.set_yticks([-i for i in range(len(rows))], [row["family"] for row in rows], size=7)
    r.set(xlim=(-0.1, 1.6), ylim=(-len(rows) + 0.4, 0.6), xlabel="measured / calculated")
    for ax, name in zip((p, q, r), "abc"):
        letter(ax, name)
    save(fig, HERE / "images" / "measured_lines.png")


def measured_texts():
    """Numbers of the page for the measured lines, from the tables of measured.py."""
    pair = lambda row, name="light_force": f"{float(row[name]):.2f} ± {float(row[f'{name}_error']):.2f}"  # noqa: E731
    families = {row["family"]: row for row in read("measured_families")}
    light, _, angle = read("measured_tests")
    return {
        "scans": str(sum(int(row["scans"]) for row in read("measured_groups"))),
        "light force": pair(families["every sample"]),
        "light force, three moments": pair(families["moments 3, 5 and 7"]),
        "light force, simulated scans": pair(light),
        "interference": pair(families["every sample"], "interference"),
        "interference, wrong angle": pair(angle, "interference"),
    }


def main():
    magic = magic_errors()
    draw(magic)
    draw_measured()
    last = read("hydrogen")[-1]
    slopes = usual(published())
    off = lambda name: f"{100 * (float(last[name]) - 1):+.1f}%".replace("-", "−")  # noqa: E731
    texts = {f"hydrogen, {name}": off(name) for name in START}
    texts |= {f"usual, {t:g} mK": f"{v:.2f}" for t, v in slopes.items()}
    lines = ratios()
    texts |= {"smallest ratio": f"{min(lines.values()):.1f}", "largest ratio": f"{max(lines.values()):.1f}"}
    texts |= {f"measured, {w:.0f} nm": f"{m:.1g} nm" for w, (_, m) in magic.items()}
    texts |= measured_texts()
    write_numbers(HERE, texts)


if __name__ == "__main__":
    calculate() if "hydrogen" in sys.argv else main()
