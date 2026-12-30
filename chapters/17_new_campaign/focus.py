"""Appendix 17A. Line shape at a waist of 25 µm, and choice of the waist.

python focus.py choice     results/focus.csv, error of the campaign for several focuses, two minutes
python focus.py ignored    results/ignored.csv, polarizability of the campaign if the fit omits one effect, an
                           hour. The first run calculates a table of atoms for a quarter of an hour
python focus.py            images/small_focus.png, images/corrections.png and the numbers of the page, a minute
"""

import csv
import importlib.util
import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize_scalar

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
from rb5s6s import model, two_beams  # noqa: E402
from rb5s6s.atom import PATH, cross  # noqa: E402
from rb5s6s.background import area_ratio, doppler_sigma  # noqa: E402
from rb5s6s.design import errors  # noqa: E402
from rb5s6s.experiment import component, speed  # noqa: E402
from rb5s6s.joint import Condition, JointFit, lowest  # noqa: E402
from rb5s6s.model import COMPLETE, Copies, Line, curves  # noqa: E402
from rb5s6s.moments import FOUR, read  # noqa: E402
from rb5s6s.reference import LABORATORIES, SAMPLES, STEP, volts, widths  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import NU, area  # noqa: E402
from rb5s6s.style import BLUE, GREEN, LIGHT, MUTED, ORANGE, VIOLET, WIDTH, letter, save, technical  # noqa: E402
from rb5s6s.sweeps import Noise, sweeps  # noqa: E402

SPEC = importlib.util.spec_from_file_location("campaign", HERE / "averages.py")
campaign = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(campaign)

SMALL, WIDE, WARM = 25e-6, 43e-6, campaign.BASE
FOCUSES = (18e-6, 20e-6, 22.5e-6, 25e-6, 27.5e-6, 30e-6, 35e-6, 39e-6, 43e-6)
SLICE = {"length": 0.0, "wave": False, "trapped": False}


def table(name):
    with open(HERE / "results" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# --- the campaign at another waist, or with a model that omits an effect ---


def at_focus(waist, **without):
    """Let the campaign use this focus, and a model without some of its parts."""
    campaign.WAIST, campaign.COMPLETE = waist, COMPLETE.with_(**without)
    campaign.height_of.cache_clear()
    campaign.line_of.cache_clear()


def one_focus(waist):
    """Errors of the whole campaign with the calculated shares of the decays that return, and with four free ones."""
    at_focus(waist)
    plain = campaign.quantities, campaign.first
    shares = [f"back {isotope} F = {F}" for isotope, F in campaign.COMPONENTS]
    campaign.quantities = lambda setting, own, *a: (
        plain[0](setting, own, *a) | {"back": {f"back {own[0]} F = {own[1]}": 1.0}}
    )
    campaign.first = lambda *a: plain[1](*a) | dict.fromkeys(shares, 0.0)
    fit = JointFit(campaign.campaign(), campaign.first(), campaign.priors())
    matrix, names = fit.information(), fit.names
    campaign.quantities, campaign.first = plain
    known, free = errors(matrix, names, known=shares), errors(matrix, names)
    s = COMPLETE.with_(waist=waist, temperature=WARM, power=campaign.POWER)
    lost = [1.0 - np.divide(*(curves(s.with_(**v))["line"].max() for v in (on, off))) for on, off in LOSSES]
    row = {
        "focus_um": f"{1e6 * waist:g}",
        "polarizability": f"{known['alpha']:.5f}",
        "intensity": f"{known['gain']:.5f}",
    }
    row |= {"polarizability, shares free": f"{free['alpha']:.5f}"} | {name: f"{free[name]:.4f}" for name in shares}
    return row | {"lost by saturation": f"{lost[0]:.4f}", "lost by the vapor": f"{lost[1]:.4f}"}


#: Effects that reduce the height of the line, as the setting with and without the effect
LOSSES = (({"trapped": False}, {"trapped": False, "strong": False, "wave": False}), ({}, {"trapped": False}))


def calculate_choice():
    with ProcessPoolExecutor(4) as pool:
        write_rows(HERE / "results" / "focus.csv", list(pool.map(one_focus, FOCUSES)))


#: Effects that a model may omit, as (settings of the model, change of the atom, constant quantities of the line).
#: Without the strong excitation it has neither saturation nor optical pumping nor trapped radiation.
PARTS = {
    "strong drive": ({"strong": False}, {}, {}),
    "loss into the other F": ({}, {"back": 1.0}, {}),
    "laser noise": ({}, {}, {"sigma2": 0.0}),
    "collisions": ({}, {}, {"lorentz": 0.0}),
    "beam grows along z": ({"length": 0.0}, {}, {"length": 1.0}),
    "slow atoms": ({"wave": False}, {}, {}),
    "light of the vapor": ({"trapped": False}, {}, {}),
    "soft ends": ({"soft": False}, {}, {}),
    "two copies at once": ({}, {}, {}),
}


#: The fits of `ignored` as (focus, part, relative error of a measured intensity). Without the strong excitation the
#: lines do not give the intensity. For the two effects that change chi squared only slightly, the fit is repeated with
#: 1.7%.
CASES = [(w, name, 0.01 if name == "strong drive" else None) for name in PARTS for w in (SMALL, WIDE)]
CASES += [(SMALL, name, LABORATORIES["very good"]) for name in ("loss into the other F", "laser noise")]


def reference(waist):
    """The averaged sweeps of the complete campaign at this focus, without noise."""
    at_focus(waist)
    return [condition.sweeps for condition in campaign.campaign()]


@contextmanager
def lacking(waist, name):
    """The campaign at this waist with a model that omits one effect. Afterwards the complete model is restored."""
    settings, atom, _ = PARTS[name]
    kept = model.component, two_beams.component, model.meeting
    try:
        at_focus(waist, **settings)
        if atom:
            model.component = two_beams.component = lambda isotope, F: replace(component(isotope, F), **atom)
        if name == "two copies at once":
            model.meeting = lambda *_: np.zeros(2)
        yield
    finally:
        model.component, two_beams.component, model.meeting = kept
        at_focus(SMALL)


def without(arguments):
    """Joint fit of the campaign without noise, made with the complete model and fitted with an incomplete one.

    `sweeps` comes from `reference`, so that every case is fitted to the same campaign. `measured` is the relative
    error of an intensity that is measured at the atoms, or None if the intensity is free.
    """
    waist, name, sweeps, measured = arguments
    fixed, gone = PARTS[name][2], set()
    with lacking(waist, name):
        conditions, start, known = campaign.campaign(), campaign.first(), campaign.priors()
        for condition, here in zip(conditions, sweeps):
            condition.sweeps = here
            gone |= {p for quantity in fixed for p in condition.depends.get(quantity, {})}
            condition.depends = {k: v for k, v in condition.depends.items() if k not in fixed}
            condition.fixed = condition.fixed | fixed
        start, known = ({k: v for k, v in d.items() if k not in gone} for d in (start, known))
        if measured:
            known = known | {"gain": (1.0, measured)}
        fit = lowest(conditions, [start | at for at in campaign.STARTS], known, iterations=300, tolerance=0.1)
    row = {"focus_um": f"{1e6 * waist:g}", "left out": name, "error of a measured intensity": measured or ""}
    row |= {"polarizability": f"{fit['alpha'] - 1:.4f}", "error": f"{fit.error('alpha'):.4f}"}
    row |= {"intensity": f"{fit['gain'] - 1:.4f}"}
    return row | {"chi2_of_the_misfit": f"{fit.chi2:.0f}", "dof": fit.dof}


def calculate_ignored():
    for _, change, _ in PARTS.values():  # the table of the changed atom, before several processes need it at once
        if change:
            model.table(replace(component(85, 3), **change))
    made = {waist: reference(waist) for waist in (SMALL, WIDE)}
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(without, [(w, name, made[w], measured) for w, name, measured in CASES]))
    write_rows(HERE / "results" / "ignored.csv", rows)


# --- the second program ---


def flight(power, index):
    """Detunings of flight.c, its line minus that of the library, its error, and the line of the library.

    The library calculates the broad background in the weak-field limit. A straight line takes up the small rest, as in
    every fit."""
    rows = [r for r in table("flight") if (float(r["power_W"]), float(r["index"])) == (power, index)]
    nu, signal, error = (np.array([float(r[k]) for r in rows]) for k in ("detuning_MHz", "signal", "error"))
    setting = COMPLETE.with_(waist=SMALL, temperature=WARM, power=power, trapped=False, soft=False)
    line, own = (Copies(setting, campaign.COPY, 5), {"index": index}) if index else (Line(setting), {})
    ours = line.evaluate(nu, ["line"], **own)["line"]
    weak, sigma = area(curves(setting.with_(strong=False, wave=False))["line"]), doppler_sigma(WARM)
    wide = area_ratio(power=setting.retro) * weak * np.exp(-0.5 * (nu / sigma) ** 2) / ((2.0 * np.pi) ** 0.5 * sigma)
    rest = signal - ours - wide
    straight = np.column_stack([np.ones(nu.size), nu])
    far = np.abs(nu - campaign.COPY * np.round(nu / campaign.COPY) * (index > 0)) > 9.0
    return nu, rest - straight @ np.linalg.lstsq(straight[far], rest[far], rcond=None)[0], error, ours


def against_the_flight(power, index):
    """Largest difference between flight.c and the library, over the height, and the error of flight.c."""
    _, rest, error, ours = flight(power, index)
    return np.abs(rest).max() / ours.max(), error.max() / ours.max()


# --- the line itself ---


def symmetric_fit(setting):
    """Center of the best symmetric profile, and its residuals relative to the height, at the detunings X."""
    width, x = widths(setting.temperature), np.arange(-30.0, 30.0, STEP)
    line = Line(setting)
    x, v, noise = sweeps(line, 1, x, volts(setting), Noise(), None, **width)[0]
    noise = noise / (100 * SAMPLES * STEP) ** 0.5
    start = {"lorentz": 0.2, "sigma2": 0.2}
    c = Condition(line, [(x, v, noise)], {k: {k: 1.0} for k in start}, fixed={"alpha": 0.0})
    fit = JointFit([c], start).run(keep=True)
    return fit.centers[0], x, fit.residuals[0][1] * noise / v.max()


def odd_part(setting):
    """Largest odd part of the line about its center, over the height."""
    x = np.arange(-30.0, 30.0, 0.05)
    y = Line(setting).evaluate(x, ["line"], **widths(setting.temperature))["line"]
    center, away = read(x, y / y.max(), FOUR).center, np.arange(0.0, 12.0, 0.02)
    return 0.5 * np.abs(np.interp(center + away, x, y) - np.interp(center - away, x, y)).max() / y.max()


#: The effects that make the line asymmetric, added one after the other
SOURCES = (
    ("in the focus", SLICE | {"strong": False}),
    ("along the beam", {"strong": False, "wave": False, "trapped": False}),
    ("saturation, loss", {"wave": False, "trapped": False}),
    ("all", {}),
)


def lost_atoms(setting, distances, speeds=(0.5, 1.0, 1.5)):
    """Share of the atoms that end in the other ground level, by their distance from the axis (in waists) and speed."""
    atom, out = component(setting.isotope, setting.F), []
    for y in speeds:
        x, n = y * speed(setting.temperature, setting.isotope) / setting.waist, 4000
        u, a = np.exp(-2.0 * np.linspace(-PATH, PATH, 2 * n + 1) ** 2), np.exp(-2.0 * distances**2)[:, None]
        nu = np.linspace(-1.0, 4.0, 51)
        found = cross(
            atom,
            u[1::2, None, None] * a * setting.shift,
            u[::2, None, None] * a * setting.coupling,
            nu,
            2.0 * PATH / x / n,
        )
        top = curves(setting)["line"].argmax()
        out.append((1.0 - atom.back) * np.array([np.interp(NU[top], nu, row) for row in found]))
    return np.array(out)


def symmetric(x, v):
    """An averaged sweep without the part of each line that is odd about its best center."""
    curve, out, top = CubicSpline(x, v), v.copy(), v.max()
    u, reach = np.linspace(0.0, 15.0, 151), 0.5 * campaign.COPY
    for place in np.arange(-3, 4) * campaign.COPY:
        near = np.abs(x - place) < reach
        if near.any() and v[near].max() > 0.03 * top:
            odd = lambda c, at=place: np.sum((curve(at + c + u) - curve(at + c - u)) ** 2)  # noqa: E731
            center = place + minimize_scalar(odd, bounds=(-3.0, 6.0), method="bounded", options={"xatol": 1e-7}).x
            out[near] = 0.5 * (curve(x[near]) + curve(2.0 * center - x[near]))
    return out


def odd_over_noise(waist):
    """The odd parts of all lines of the campaign together, over their noise."""
    at_focus(waist)
    sweeps_ = [c.sweeps[0] for c in campaign.campaign()]
    return float(np.sqrt(sum(np.sum(((v - symmetric(x, v)) / noise) ** 2) for x, v, noise in sweeps_)))


def draw_small_focus():
    """Lines at two waists, residuals of a symmetric profile, their asymmetry, and the line-center analysis."""
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.45), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    base, texts = COMPLETE.with_(temperature=WARM), {}
    nu = np.linspace(-15, 34, 981)
    cases = (
        ("43 µm, 225 mW", WIDE, 0.225, MUTED),
        ("25 µm, 225 mW", SMALL, 0.225, BLUE),
        ("25 µm, 450 mW", SMALL, 0.450, ORANGE),
    )
    for i, (name, waist, power, color) in enumerate(cases):
        here = base.with_(waist=waist, power=power)
        line = Line(here).evaluate(nu, ["line"], **widths(WARM))["line"]
        p.plot(nu, line / line.max(), color=color)
        p.text(33.5, 0.95 - 0.09 * i, name, color=color, ha="right", size=7)
        _, x, rest = symmetric_fit(here)
        q.plot(x, 100 * rest, color=color)
        texts[f"symmetric, {name}"] = f"{100 * np.abs(rest).max():.1f}%"
        texts[f"odd part, {name}"] = f"{100 * odd_part(here):.1f}%"
    powers = np.array([0.025, 0.075, 0.150, 0.225, 0.300, 0.375, 0.450])
    for (name, change), color in zip(SOURCES, (LIGHT, GREEN, VIOLET, BLUE)):
        odd = [100 * odd_part(base.with_(waist=SMALL, power=v, **change)) for v in powers]
        r.plot(1e3 * powers, odd, color=color)
        moved = {"all": 0.2, "saturation, loss": -0.2}.get(name, 0.0)  # the two labels are close
        r.text(455, odd[-1] + moved, technical(name), color=color, size=6.5, va="center")
        texts[f"odd part, {name}"] = f"{odd[3]:.1f}%"
    r.plot(1e3 * powers, [100 * odd_part(base.with_(waist=WIDE, power=v)) for v in powers], color=MUTED, ls=(0, (4, 2)))
    for waist, color in ((WIDE, MUTED), (35e-6, GREEN), (SMALL, BLUE)):
        settings = [base.with_(waist=waist, power=v) for v in powers]
        centers, shifts = [symmetric_fit(v)[0] for v in settings], [v.shift for v in settings]
        slope = [np.polyfit(shifts[: k + 1], centers[: k + 1], 1)[0] * 1.5 for k in range(1, powers.size)]
        s.plot(1e3 * powers[1:], slope, color=color)
        s.text(455, slope[-1], f"{1e6 * waist:.0f} µm", color=color, size=7, va="center")
        texts[f"usual, {1e6 * waist:.0f} µm"] = f"{slope[2]:.2f}"
        texts[f"usual, {1e6 * waist:.0f} µm, 450 mW"] = f"{slope[-1]:.2f}"
    p.set(xlim=(-15, 34), ylim=(0, 1.05), xlabel="detuning (MHz)", ylabel="line / height")
    q.set(xlim=(-15, 17), xlabel="detuning (MHz)", ylabel="residual of a symmetric fit (%)")
    r.set(xlim=(0, 640), ylim=(0, None), xlabel="power (mW)", ylabel="largest odd part (% of the height)")
    s.set(xlim=(0, 560), ylim=(0.5, 1.0), xlabel="highest power (mW)", ylabel="line-center result / true value")
    for ax in (r, s):
        ax.set_xticks((0, 150, 300, 450))
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "small_focus.png")
    return texts


def signed(value):
    value = 100 * float(value)
    return f"{value:+.{abs(value) < 10:d}f}%".replace("-", "−")


def draw_corrections():
    """Optical pumping, loss of height against the waist, omitted effects, and uncertainty against the waist."""
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.45), width_ratios=(1, 1, 1.35, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    distances, texts = np.linspace(0.0, 1.6, 33), {}
    small = COMPLETE.with_(temperature=WARM, waist=SMALL)
    for lost, style in zip(lost_atoms(small, distances), ((0, (1, 1.2)), "-", (0, (4, 2)))):
        p.plot(1e6 * SMALL * distances, 100 * lost, color=BLUE, ls=style)
        texts.setdefault("lost, slow", f"{100 * lost[0]:.0f}%")
    texts["lost, most probable speed"] = f"{100 * lost_atoms(small, distances[:1], (1.0,))[0, 0]:.0f}%"
    texts["lost, 43 µm"] = f"{100 * lost_atoms(small.with_(waist=WIDE), distances[:1], (1.0,))[0, 0]:.0f}%"
    for y, name in ((0.62, "half speed"), (0.52, "most probable"), (0.42, "1.5 times")):
        p.text(0.96, y + 0.3, name, transform=p.transAxes, ha="right", size=7, color=BLUE)
    rows = table("focus")
    x = [float(v["focus_um"]) for v in rows]
    for key, color, name in (
        ("lost by saturation", BLUE, "saturation,\npumping"),
        ("lost by the vapor", ORANGE, "trapping"),
    ):
        y = [100 * float(v[key]) for v in rows]
        q.plot(x, y, color=color)
        q.text(45, 18.0 if key == "lost by saturation" else 2.4, name, color=color, ha="right", size=7)
    parts = [n for n in PARTS]
    ignored = table("ignored")
    again = [v for v in ignored if v["left out"] != "strong drive" and v["error of a measured intensity"]]
    for shift, waist, color in ((0.18, SMALL, BLUE), (-0.18, WIDE, MUTED)):
        here = {v["left out"]: v for v in ignored if float(v["focus_um"]) == 1e6 * waist and v not in again}
        wrong = [100 * abs(float(here[n]["polarizability"])) for n in parts]
        r.barh([-i + shift for i in range(len(parts))], np.maximum(wrong, 0.011), height=0.34, color=color, lw=0)
        for n in parts:
            texts[f"without {n}, {1e6 * waist:.0f} µm"] = signed(here[n]["polarizability"])
            if waist == SMALL:
                texts[f"chi2 without {n}"] = here[n]["chi2_of_the_misfit"]
                texts[f"intensity without {n}"] = signed(here[n]["intensity"])
    for v in again:
        texts[f"without {v['left out']}, measured intensity"] = signed(v["polarizability"])
    r.set_yticks([-i for i in range(len(parts))], [technical(part) for part in parts], size=7)
    s.semilogy(x, [100 * float(v["polarizability"]) for v in rows], color=BLUE)
    s.semilogy(x, [100 * float(v["polarizability, shares free"]) for v in rows], color=BLUE, ls=(0, (4, 2)))
    s.text(26, 13.0, "free branching\nratios", color=BLUE, size=7)
    s.axvline(1e6 * SMALL, color=MUTED, lw=0.7, ls=(0, (1, 1.5)))
    near = next(v for v in rows if float(v["focus_um"]) == 1e6 * SMALL)
    of_share = [float(v) for k, v in near.items() if k.startswith("back")]
    texts |= {"error": f"{100 * float(near['polarizability']):.1f}%", "share": f"{np.mean(of_share):.2f}"}
    texts["error, shares free"] = f"{100 * float(near['polarizability, shares free']):.1f}%"
    for v in rows:
        texts[f"error, {v['focus_um']} µm"] = f"{100 * float(v['polarizability']):.1f}%"
        free = 100 * float(v["polarizability, shares free"])
        texts[f"error, shares free, {v['focus_um']} µm"] = f"{free:.{free < 10:d}f}%"
    texts["height, 25 µm"] = f"{100 * float(near['lost by saturation']):.0f}%"
    texts["vapor, 25 µm"] = f"{100 * float(near['lost by the vapor']):.1f}%"
    p.set(xlim=(0, 40), ylim=(0, None), xlabel="distance from the axis (µm)", ylabel="atoms pumped into F = 2 (%)")
    q.set(xlim=(17, 46), ylim=(0, None), xlabel="waist (µm)", ylabel="loss of height (%)")
    r.set(xscale="log", xlim=(0.01, 200), xlabel="polarizability bias (%)")
    s.set(xlim=(17, 46), ylim=(0.5, 20), xlabel="waist (µm)", ylabel="polarizability uncertainty (%)")
    s.set_yticks((0.5, 1, 2, 5, 10, 20), ("0.5", "1", "2", "5", "10", "20"))
    s.minorticks_off()
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "corrections.png")
    return texts


def main():
    texts = draw_small_focus() | draw_corrections()
    small, wide = (COMPLETE.with_(temperature=WARM, waist=v, power=campaign.POWER) for v in (SMALL, WIDE))
    texts |= {"shift": f"{small.shift:.1f} MHz", "coupling": f"{small.coupling:.1f} MHz"}
    for name, s in (("25 µm", small), ("43 µm", wide)):
        texts[f"excited, {name}"] = f"{lost_atoms(s, np.zeros(1), (1.0,))[0, 0] / (1.0 - component(85, 3).back):.2f}"
        texts[f"odd over noise, {name}"] = f"{odd_over_noise(s.waist):.0f}"
    for name, case in (("225 mW", (0.225, 0.0)), ("450 mW", (0.450, 0.0)), ("modulated", (0.225, 1.43))):
        difference, error = against_the_flight(*case)
        texts |= {f"flight, {name}": f"{100 * difference:.2f}%", f"error of the flight, {name}": f"{100 * error:.2f}%"}
    write_numbers(HERE, texts, "APPENDIX.md")


if __name__ == "__main__":
    {"choice": calculate_choice, "ignored": calculate_ignored}.get("".join(sys.argv[1:2]), main)()
