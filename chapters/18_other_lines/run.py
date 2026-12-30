"""Chapter 18. Tests of the model on other transitions.

python run.py hydrogen    results/hydrogen.csv, joint fit of the published lines of 1S-2S, five minutes
python measured.py        results/measured_*.csv, the measured lines of 2S-6P, see there
python positronium.py     results/positronium_*.csv, the line of positronium, see there
python ytterbium.py       results/ytterbium*.csv, the measured lines of ytterbium, see there
python nanofiber.py       results/nanofiber*.csv, the measured lines of rubidium near a nanofiber, see there
python run.py             the images and the numbers of the page
"""

import csv
import importlib.util
import os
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
from rb5s6s.nanofiber import attraction  # noqa: E402
from rb5s6s.other_lines import ratios  # noqa: E402
from rb5s6s.model import Setting  # noqa: E402
from rb5s6s.polarizability import DELTA_ALPHA, delta_alpha  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import BLUE, FAINT, GREEN, INK, MUTED, ORANGE, VIOLET, WIDTH, letter, save  # noqa: E402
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
    q.set(xlim=(0, 2.9), xlabel="light shift / Rabi frequency")
    r.set(xlabel="transit rate b (MHz)", ylabel="light shift $S_0$ (MHz)", ylim=(2e-3, 20), xlim=(1.5e-4, 300))
    s.set(xscale="log", ylim=(-3.2, 0.5), xlabel="uncertainty (nm)")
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


def draw_distance():
    """Shift of the atoms near the nanofiber against their distance from the glass, at the lowest and highest power."""
    around = script("nanofiber").Atoms("linear")
    shape = (-1, 36)  # distances, then six angles and six phases of the standing wave
    distance = 1e3 * (attraction() / -around.glass.reshape(shape)[:, 0]) ** (1 / 3)
    glass, light = around.glass.reshape(shape)[:, 0], around.shift.reshape(shape).mean(1)
    fig, ax = plt.subplots(figsize=(0.55 * WIDTH, 2.4), layout="constrained")
    ax.axhline(0, color=MUTED, lw=0.6)
    ax.plot(distance, 2.4 * light + glass, color=BLUE, lw=1.8, label="2.4 mW")
    ax.plot(distance, 0.2 * light + glass, color=BLUE, lw=0.9, label="0.2 mW")
    ax.plot(distance, glass, color=MUTED, lw=1.2, ls=(0, (1, 1.5)), label="without light")
    opposite = -0.9656 * 2.4 * light + glass
    ax.plot(distance, opposite, color=ORANGE, lw=1.4, ls=(0, (4, 2)), label="2.4 mW, light shift of Orson et al.")
    ax.legend(loc="lower right", handlelength=2.4, borderaxespad=0.2)
    ax.set(xlim=(0, 400), ylim=(-30, 15), xlabel="distance from the glass (nm)", ylabel="shift (MHz)")
    save(fig, HERE / "images" / "distance.png")


def draw_nanofiber():
    """Rubidium near a nanofiber. The measured points are not in the repository, see nanofiber.py."""
    folder = os.environ.get("RB5S6S_NANOFIBER")
    if not folder:
        print("images/nanofiber.png is not drawn again without RB5S6S_NANOFIBER")
        return
    data = script("nanofiber").samples(folder)
    curves = read("nanofiber_lines")
    nu = np.array([float(row["detuning_MHz"]) for row in curves])
    fig = plt.figure(figsize=(WIDTH, 2.3))
    left = fig.add_gridspec(1, 4, left=0.05, right=0.74, bottom=0.2, top=0.9, wspace=0.08)
    axes = [fig.add_subplot(left[i]) for i in range(4)] + [fig.add_axes((0.815, 0.2, 0.18, 0.7))]
    looks = {"1": (BLUE, "-"), "-0.9656": (ORANGE, (0, (4, 2)))}
    for i, (ax, (power, (x, y, error))) in enumerate(zip(axes, data.items())):
        ax.errorbar(x, y, error, fmt="o", color=MUTED, ecolor=FAINT, elinewidth=0.6, ms=2.2, mew=0, zorder=1)
        for size, (color, style) in looks.items():
            ax.plot(nu, [float(row[f"{power:g} mW, {size}"]) for row in curves], color=color, lw=1.2, ls=style)
        ax.set(xlim=(-125, 125), ylim=(-0.45, 3.7), xticks=(-100, 0, 100), yticks=(0, 1, 2, 3))
        ax.set_xlabel("detuning (MHz)")
        ax.text(0.97, 0.95, f"{power:g} mW", transform=ax.transAxes, ha="right", va="top")
        if i:
            ax.set_yticklabels([])
    axes[0].set_ylabel("counts in 0.1 ms")
    p = axes[4]
    keys = {"polarization": "linear", "axis_reversed": "False", "errors": "assumed", "dips": "1"}
    plain = [r for r in read("nanofiber") if all(r[k] == v for k, v in keys.items())]
    for limit, style in (("1.8", "-"), ("6.0", (0, (4, 2)))):
        rows = {r["light_shift"]: 1e-3 * float(r["Q"]) for r in plain if r["highest_power"] == limit}
        sizes = sorted(rows, key=float)
        p.plot([float(s) for s in sizes], [rows[s] for s in sizes], color=INK, lw=1.1, ls=style)
        for size, (color, _) in looks.items():
            p.plot(float(size), rows[size], "o", color=color, ms=4.5)
    p.text(1.0, 0.62, "this work", ha="center", size=7)
    p.text(-1.5, 1.3, "Orson" + chr(10) + "et al.", va="top", size=7)
    p.set(xlim=(-1.6, 1.6), ylim=(0, 2.1), xticks=(-1, 0, 1), xlabel="light shift / calculated")
    p.set_ylabel("$Q$ (thousands)")
    for ax, name in zip(axes, "abcde"):
        letter(ax, name)
    save(fig, HERE / "images" / "nanofiber.png")


def draw_published():
    """Ytterbium and positronium. The samples of ytterbium are not in the repository, see ytterbium.py."""
    folder = os.environ.get("RB5S6S_YTTERBIUM")
    if not folder:
        print("images/published_lines.png is not drawn again without RB5S6S_YTTERBIUM")
        return
    data, theory = (script(name) for name in ("ytterbium", "positronium"))
    fig = plt.figure(figsize=(WIDTH, 4.9))
    top = fig.add_gridspec(
        2, 3, left=0.07, right=0.99, top=0.95, bottom=0.555, height_ratios=(3, 1), hspace=0, wspace=0.09
    )
    low = fig.add_gridspec(1, 2, left=0.07, right=0.99, top=0.42, bottom=0.09, wspace=0.2)
    shifts = read("ytterbium_shifts")
    nu, *lines = np.array([[float(v) for v in row.values()] for row in read("ytterbium_lines")]).T
    for i, (row, line, (x, y)) in enumerate(zip(shifts, lines, data.samples(folder).values())):
        p, q = (fig.add_subplot(top[k, i]) for k in (0, 1))
        x, y = x - float(row["center_MHz"]), (y - float(row["ground"])) / float(row["height"])
        near = np.abs(x) < 32
        p.plot(x[near], y[near], ".", color=MUTED, ms=1.6, mew=0)
        p.plot(nu, line, color=BLUE, lw=1.1)
        q.plot(x[near], 100 * (y - np.interp(x, nu, line))[near], ".", color=MUTED, ms=1.6, mew=0)
        q.axhline(0, color=BLUE, lw=0.8)
        p.set(xlim=(-32, 32), ylim=(-0.05, 1.42), xticks=(), yticks=(0, 0.5, 1))
        q.set(xlim=(-32, 32), ylim=(-14, 14), yticks=(-10, 0, 10), xlabel="detuning (MHz)")
        if i:
            p.set_yticklabels([])
            q.set_yticklabels([])
        p.text(
            0.98,
            0.9,
            f"{row['field_from_the_power']}, {row['static_field'][:-2]} kV/cm",
            transform=p.transAxes,
            ha="right",
            size=7,
        )
        letter(p, "abc"[i])
        if i == 0:
            p.set_ylabel("signal")
            q.set_ylabel("res. (%)")
    p = fig.add_subplot(low[0])
    field = np.linspace(0, 80, 9)
    size, error = data.ALPHA, data.ALPHA_ERROR
    p.fill_between(field, 0.5 * (size - error) * field, 0.5 * (size + error) * field, color=FAINT, lw=0)
    p.plot(field, 0.5 * size * field, color=INK, lw=0.9)
    keys = ("field_from_the_power", "field_from_the_saturation", "field_error", "shift_MHz", "shift_error")
    power, light, light_error, shift, shift_error = np.array([[float(row[k]) for k in keys] for row in shifts]).T
    p.errorbar(power**2, shift, shift_error, 0.05 * power**2, "o", color=BLUE, ms=4, lw=1)
    p.errorbar(light**2, shift, shift_error, 2 * light * light_error, "o", color=ORANGE, mfc="white", ms=4, lw=1)
    p.set(xlim=(0, 80), ylim=(0, 12), xlabel="square of the light field (kV²/cm²)", ylabel="light shift (MHz)")
    letter(p, "d")
    q = fig.add_subplot(low[1])
    x, counts, error = theory.read("spectrum").T
    ours, _ = read("positronium_spectrum")
    nu, line, theirs = np.array([[float(v) for v in row.values()] for row in read("positronium_line")]).T
    place, height, ground = (float(ours[k]) for k in ("position_MHz", "height", "ground"))
    q.errorbar(x - theory.ps.FREQUENCY, 1e4 * counts, 1e4 * error, fmt="o", color=MUTED, ms=3.2, lw=1)
    q.plot(nu + place, 1e4 * (height * line + ground), color=BLUE, lw=1.1)
    q.plot((nu + place)[::3], 1e4 * (height * theirs + ground)[::3], "o", color=ORANGE, mfc="none", ms=3, mew=0.8)
    q.set(xlim=(-480, 300), ylim=(-0.4, 9), xlabel="detuning (MHz)", ylabel="counts for 10,000 pulses")
    q.set_xticks(range(-400, 300, 100))
    letter(q, "e")
    save(fig, HERE / "images" / "published_lines.png")


def script(name):
    """A script of this folder as a module."""
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def nanofiber_texts():
    """Numbers of the page for the lines near a nanofiber, from the table of nanofiber.py."""
    keys = ("polarization", "axis_reversed", "errors", "dips", "highest_power", "light_shift")
    fits = {tuple(r[k] for k in keys): r for r in read("nanofiber")}

    def q(size, limit="1.8", dips="1", polarization="linear", errors="assumed", axis="False"):
        return f"{float(fits[polarization, axis, errors, dips, limit, size]['Q']):.0f}"

    out = {}
    for size, name in (("1", "ours"), ("0", "none"), ("-0.9656", "opposite")):
        out[f"nanofiber, {name}"] = q(size)
        out[f"nanofiber, {name}, free power"] = q(size, "6.0")
        others = [q(size, polarization=p) for p in ("crossed", "circular")]
        out[f"nanofiber, {name}, others"] = " and ".join(others)
        out[f"nanofiber, {name}, second dip"] = q(size, dips="2")
        out[f"nanofiber, {name}, second dip, free power"] = q(size, "6.0", "2")
        out[f"nanofiber, {name}, bars"] = q(size, errors="bars")
    reversed_ = [q(size, "6.0", axis="True") for size in ("1", "-0.9656")]
    return out | {"nanofiber, axis reversed": " and ".join(reversed_)}


def published_texts():
    """Numbers of the page for ytterbium and positronium, from the tables of their scripts."""
    found = {row["quantity"]: (float(row["value"]), float(row["error"])) for row in read("ytterbium")}
    pair = lambda name: "−{:.2f} ± {:.2f}".format(*found[f"polarizability {name} the measured power"])  # noqa: E731
    speeds = read("positronium_one_speed")
    worst = {k: max(float(row[f"{k}_largest_difference"]) for row in speeds) for k in ("excited", "ionized")}
    _, ours, theirs = np.array([[float(v) for v in row.values()] for row in read("positronium_line")]).T
    line, _ = read("positronium_spectrum")
    return {
        "ytterbium": pair("with"),
        "ytterbium, without the power": pair("without"),
        "positronium, excited": f"{100 * worst['excited']:.1f}%",
        "positronium, ionized": f"{100 * worst['ionized']:.2f}%",
        "positronium, line": f"{100 * np.abs(ours - theirs).max() / theirs.max():.1f}%",
        "positronium, position": f"{float(line['position_MHz']):.1f} ± {float(line['error_MHz']):.1f} MHz".replace(
            "-", "−"
        ),
    }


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
    draw_distance()
    draw_nanofiber()
    draw_published()
    last = read("hydrogen")[-1]
    slopes = usual(published())
    off = lambda name: f"{100 * (float(last[name]) - 1):+.1f}%".replace("-", "−")  # noqa: E731
    texts = {f"hydrogen, {name}": off(name) for name in START}
    texts |= {f"usual, {t:g} mK": f"{v:.2f}" for t, v in slopes.items()}
    lines = ratios()
    texts |= {"smallest ratio": f"{min(lines.values()):.1f}", "largest ratio": f"{max(lines.values()):.1f}"}
    texts |= {f"measured, {w:.0f} nm": f"{m:.1g} nm" for w, (_, m) in magic.items()}
    texts |= measured_texts() | nanofiber_texts() | published_texts()
    write_numbers(HERE, texts)
    appendix = {k: v for k, v in texts.items() if k.startswith("nanofiber")}
    write_numbers(HERE, appendix, "APPENDIX.md")


if __name__ == "__main__":
    calculate() if "hydrogen" in sys.argv else main()
