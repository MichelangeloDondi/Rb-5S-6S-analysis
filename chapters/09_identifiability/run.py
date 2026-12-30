"""Chapter 9. Identifiability of the parameters. Writes images/identifiability.png and the tables."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.collisions import collision_width  # noqa: E402
from rb5s6s.design import QUANTITIES, Run, errors, information  # noqa: E402
from rb5s6s.model import COMPLETE, Setting, curves  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import BLUE, FAINT, GREEN, INK, MUTED, ORANGE, VIOLET, WIDTH, letter, save, technical  # noqa: E402

POWERS, TEMPERATURES = (0.025, 0.075, 0.125, 0.175, 0.225), (70.0, 85.0, 100.0)
SWEEPS = 500
CHANGES = {"power": 1, "temperature": 2, "waist": 3, "return": 4}
#: Exponents by hand: how each term grows with power, temperature, waist and power of the retroreflected beam
BY_HAND = {
    "light shift": (1, 0, -2, 0.94 / 1.94),
    "coupling": (1, 0, -2, 0.5),
    "transit": (0, 0.5, -1, 0),
    "asymmetry": (1, 1, -4, 0.94 / 1.94),
    "collisions": (0, 4040 * np.log(10) / 403.15 - 0.7, 0, 0),  # vapor pressure over temperature, and T^(3/10)
    "foreign gas": (0, 0, 0, 0),
    "laser noise": (0, 0, 0, 0),
}


#: Order of the terms in the figure
ROWS = ("light shift", "coupling", "transit", "asymmetry", "saturation", "collisions", "foreign gas", "laser noise")
ROWS += ("trapped light",)


def terms(power=0.225, temperature=130.0, waist=43e-6, retro=0.94) -> dict:
    """Size of every term of the line in MHz, or in its own unit, for one setting."""
    s = Setting(power=power, temperature=temperature, waist=waist, retro=retro)
    return {
        "light shift": s.shift,
        "coupling": s.coupling,
        "transit": s.transit,
        "asymmetry": 4 / 9 * s.shift * s.transit**2,
        "collisions": collision_width(temperature),
        "foreign gas": 0.05,
        "laser noise": 0.37,
    }


def held_back(**setting) -> dict:
    """Relative loss of height by the saturation and by radiation trapping (chapter 5).

    Both are taken in the weak-field limit. The loss by the saturation grows with the square of the coupling and with
    the time that an atom needs for the beam, which is longer for a wide beam and for slow atoms."""
    s = Setting(**setting)
    lost = lambda more, less: 1.0 - curves(s.with_(**more))["line"].max() / curves(s.with_(**less))["line"].max()  # noqa: E731
    return {"saturation": lost({}, {"strong": False}), "trapped light": lost({"trapped": True}, {"trapped": False})}


def exponents(terms=terms, h=1e-4, power=0.225) -> dict:
    """Relative change of every term over the relative change of a setting, from the program."""
    start = {"power": power, "temperature": 130.0, "waist": 43e-6, "retro": 0.94}
    out = {name: [] for name in terms(**start)}
    for name, value in start.items():
        # the temperature counts from absolute zero
        step = h * (value + 273.15) if name == "temperature" else h * value
        up, down = (terms(**(start | {name: value + d})) for d in (step, -step))
        for term in out:
            out[term].append(float(np.log(up[term] / down[term]) / (2 * h)))
    return out


def designs() -> dict:
    """Sets of runs with the same total time, and whether the laser is stable from sweep to sweep."""

    def run(power, temperature=COMPLETE.temperature, waist=43e-6, share=1.0, metered=True):
        setting = COMPLETE.with_(power=power, temperature=temperature, waist=waist)
        return Run(setting, SWEEPS * share, metered=metered)

    warm = [run(p, share=1 / 8) for p in POWERS] + [run(0.225, t, share=1 / 8) for t in TEMPERATURES]
    wide = [run(p, share=1 / 9) for p in POWERS] + [run(0.225, t, share=1 / 9) for t in TEMPERATURES]
    return {
        "one power": ([run(0.225)], True),
        "five powers": ([run(p, share=0.2) for p in POWERS], True),
        "five powers, laser without reference": ([run(p, share=0.2) for p in POWERS], False),
        "five powers, no power meter": ([run(p, share=0.2, metered=False) for p in POWERS], True),
        "with other temperatures": (warm, True),
        "with a second waist as well": (wide + [run(0.225, waist=30e-6, share=1 / 9)], True),
    }


NAMES = {
    "alpha": "polarizability",
    "gain": "intensity",
    "waist": "waist",
    "length": "detected length",
    "sigma2": "laser noise",
    "beta": "collisions",
    "gas": "foreign gas",
}


def relative_errors() -> dict:
    out = {}
    for design, (runs, stable) in designs().items():
        names, matrix = information(runs, stable)
        found = errors(matrix, names)
        found["gain"] = found.get("gain", found.get("gain at 225 mW"))
        out[design] = {name: found[name] / abs(QUANTITIES[name]) for name in NAMES}
    return out


def sizes(setting, values) -> dict:
    """Size of the terms for several values of one setting, divided by the size at 225 mW, 130 °C and 43 µm."""
    start = {"power": 0.225, "temperature": 130.0, "waist": 43e-6, "retro": 0.94}
    every = lambda s: terms(**s) | held_back(**s)  # noqa: E731
    first, rows = every(start), [every(start | {setting: v}) for v in values]
    return {name: np.array([r[name] for r in rows]) / first[name] for name in first}


#: The terms that are drawn, with their colors and names
CURVES = {
    "light shift": (BLUE, "light shift, Rabi frequency"),
    "saturation": (ORANGE, "saturation"),
    "transit": (GREEN, "transit"),
    "collisions": (VIOLET, "collisions"),
    "trapped light": (INK, "radiation trapping"),
}
AXES = {
    "power": (np.geomspace(0.05, 0.45, 9), 1e3, "power (mW)", (50, 100, 200, 400)),
    "temperature": (np.linspace(90, 140, 9), 1.0, "temperature (°C)", (90, 110, 130)),
    "waist": (np.geomspace(20e-6, 60e-6, 9), 1e6, "waist (µm)", (20, 30, 40, 60)),
}
MARKS = {
    "alpha": (BLUE, "o"),
    "gain": (ORANGE, "s"),
    "waist": (GREEN, "D"),
    "length": (MUTED, "^"),
    "sigma2": (MUTED, "v"),
    "beta": (VIOLET, "P"),
    "gas": (VIOLET, "X"),
}


def draw(found):
    fig, axes = plt.subplot_mosaic("abc;ddd", figsize=(WIDTH, 4.6), height_ratios=(1.0, 1.15), layout="constrained")
    for name, (setting, (x, unit, label, ticks)) in zip("abc", AXES.items()):
        ax, size = axes[name], sizes(setting, x)
        for term, (color, text) in CURVES.items():
            style = {"trapped light": "--", "collisions": (0, (6, 2))}.get(term, "-")
            ax.loglog(unit * x, size[term], color=color, ls=style, label=text)
        ax.set(xlabel=label, ylim=(0.02, 9))
        ax.set_xticks(ticks, [str(t) for t in ticks])
        ax.xaxis.set_minor_formatter("")
        ax.set_yticks((0.1, 1), ("0.1", "1"))
        letter(ax, name)
    axes["a"].set_ylabel("relative magnitude")
    fig.legend(*axes["a"].get_legend_handles_labels(), loc="outside upper center", ncols=5, columnspacing=1.2)
    ax = axes["d"]
    for i, (design, here) in enumerate(found.items()):
        values = [100 * here[n] for n in NAMES if np.isfinite(here[n])]
        ax.plot([min(values), max(values)], [-i, -i], color=FAINT, lw=1.0, zorder=1)
        for n in NAMES:
            color, marker = MARKS[n]
            full = {} if n != "sigma2" and n != "gas" else {"mfc": "white"}
            ax.plot(100 * here[n], -i, marker, color=color, ms=5.5, label=NAMES[n] if i == 0 else None, **full)
    ax.set_yticks([-i for i in range(len(found))], [technical(design) for design in found])
    ax.set(xscale="log", xlim=(0.3, 60), ylim=(-len(found) + 0.4, 0.6), xlabel="uncertainty (%)")
    ax.set_xticks((0.5, 1, 2, 5, 10, 20, 50), ("0.5", "1", "2", "5", "10", "20", "50"))
    ax.xaxis.set_minor_formatter("")
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5))
    letter(ax, "d")
    save(fig, HERE / "images" / "identifiability.png")


def main():
    every, found = exponents() | exponents(held_back, h=1e-2, power=0.05), relative_errors()
    grown = {name: every[name] for name in ROWS}
    draw(found)
    rows = [{"term": name} | dict(zip(CHANGES, np.round(v, 3))) for name, v in grown.items()]
    write_rows(HERE / "results" / "exponents.csv", rows)
    rows = [{"quantity": NAMES[n]} | {d: f"{found[d][n]:.4g}" for d in found} for n in NAMES]
    write_rows(HERE / "results" / "errors.csv", rows)
    keys = dict(zip(("one", "five", "lost", "unknown", "temperatures", "waists"), found))
    digits = lambda v: f"{100 * v:.1f}%" if v < 0.1 else f"{100 * v:.0f}%"  # noqa: E731
    texts = {f"alpha, {short}": digits(found[d]["alpha"]) for short, d in keys.items()}
    texts |= {"gain, five": digits(found[keys["five"]]["gain"])}
    write_numbers(HERE, texts | {"waist, waists": digits(found[keys["waists"]]["waist"])})


if __name__ == "__main__":
    main()
