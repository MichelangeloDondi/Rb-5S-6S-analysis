"""Chapter 9. Which quantities a set of sweeps can tell apart. Writes images/identifiability.png and the tables."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.collisions import collision_width  # noqa: E402
from rb5s6s.design import QUANTITIES, Run, errors, information  # noqa: E402
from rb5s6s.model import COMPLETE, Setting, curves  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.style import INK, MUTED, WIDTH, letter, save  # noqa: E402

POWERS, TEMPERATURES = (0.025, 0.075, 0.125, 0.175, 0.225), (70.0, 85.0, 100.0)
SWEEPS = 500
CHANGES = {"power": 1, "temperature": 2, "waist": 3, "return": 4}
#: Exponents by hand: how each term grows with power, temperature, waist and power of the returning beam
BY_HAND = {
    "light shift": (1, 0, -2, 0.94 / 1.94),
    "coupling": (1, 0, -2, 0.5),
    "transit": (0, 0.5, -1, 0),
    "asymmetry": (1, 1, -4, 0.94 / 1.94),
    "saturation": (2, 0, -4, 1),
    "collisions": (0, 4040 * np.log(10) / 403.15 - 0.7, 0, 0),  # vapor pressure over temperature, and T^(3/10)
    "foreign gas": (0, 0, 0, 0),
    "laser noise": (0, 0, 0, 0),
}


def terms(power=0.225, temperature=130.0, waist=43e-6, retro=0.94) -> dict:
    """Size of every term of the line in MHz, or in its own unit, for one setting."""
    s = Setting(power=power, temperature=temperature, waist=waist, retro=retro)
    return {
        "light shift": s.shift,
        "coupling": s.coupling,
        "transit": s.transit,
        "asymmetry": 4 / 9 * s.shift * s.transit**2,
        "saturation": s.coupling**2,
        "collisions": collision_width(temperature),
        "foreign gas": 0.05,
        "laser noise": 0.37,
    }


def held_back(**setting) -> dict:
    """Share of the height that the line loses by the light that stays in the vapor (chapter 5), for a weak drive."""
    s = Setting(**setting)
    return {"trapped light": 1.0 - np.divide(*(curves(s.with_(trapped=v))["line"].max() for v in (True, False)))}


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
        "one\npower": ([run(0.225)], True),
        "five\npowers": ([run(p, share=0.2) for p in POWERS], True),
        "centers\nlost": ([run(p, share=0.2) for p in POWERS], False),
        "no power\nmeter": ([run(p, share=0.2, metered=False) for p in POWERS], True),
        "and tem-\nperatures": (warm, True),
        "and a\nsecond\nwaist": (wide + [run(0.225, waist=30e-6, share=1 / 9)], True),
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


def draw(grown, found):
    fig, (p, q) = plt.subplots(1, 2, figsize=(WIDTH, 3.0), width_ratios=(0.8, 1.2), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, wspace=0.05)
    red_blue = LinearSegmentedColormap.from_list("signs", ["#7fb0ea", "#ffffff", "#f0a58a"])
    table = np.array(list(grown.values()))
    p.imshow(np.sign(table) * np.minimum(np.abs(table), 4), cmap=red_blue, vmin=-5, vmax=5, aspect="auto")
    for (i, j), v in np.ndenumerate(table):
        text = "0" if abs(v) < 1e-9 else f"{v:.0f}" if abs(v - round(v)) < 0.02 else f"{v:.1f}"
        p.text(j, i, text.replace("-", "−"), ha="center", va="center", color=MUTED if text == "0" else INK)
    p.set_xticks(range(4), ("power", "temper-\nature", "waist", "return"))
    p.set_yticks(range(len(grown)), list(grown))

    good = LinearSegmentedColormap.from_list("errors", ["#4f93e0", "#cfe2f7", "#ffffff"])
    values = np.array([[found[d][name] for d in found] for name in NAMES])
    q.imshow(np.log10(np.minimum(values, 1.0)), cmap=good, vmin=-2.6, vmax=0, aspect="auto")
    for (i, j), v in np.ndenumerate(values):
        text = "—" if not np.isfinite(v) else ">100%" if v > 1 else f"{100 * v:.1f}%" if v < 0.1 else f"{100 * v:.0f}%"
        q.text(j, i, text, ha="center", va="center")
    q.set_xticks(range(len(found)), list(found))
    q.set_yticks(range(len(NAMES)), list(NAMES.values()))
    for ax, name in zip((p, q), "ab"):
        ax.tick_params(length=0, top=False, labeltop=True, labelbottom=False)
        ax.spines[:].set_visible(False)
        letter(ax, name, x=-0.42 if name == "a" else -0.25, y=1.06)
    save(fig, HERE / "images" / "identifiability.png")


def main():
    grown, found = exponents() | exponents(held_back, h=1e-2, power=0.05), relative_errors()
    draw(grown, found)
    rows = [{"term": name} | dict(zip(CHANGES, np.round(v, 3))) for name, v in grown.items()]
    write_rows(HERE / "results" / "exponents.csv", rows)
    rows = [{"quantity": NAMES[n]} | {d.replace("\n", " "): f"{found[d][n]:.4g}" for d in found} for n in NAMES]
    write_rows(HERE / "results" / "errors.csv", rows)
    keys = {"one": "one\npower", "five": "five\npowers", "lost": "centers\nlost", "unknown": "no power\nmeter"}
    keys |= {"waists": "and a\nsecond\nwaist"}
    digits = lambda v: f"{100 * v:.1f}%" if v < 0.1 else f"{100 * v:.0f}%"  # noqa: E731
    texts = {f"alpha, {short}": digits(found[d]["alpha"]) for short, d in keys.items()}
    texts |= {"gain, five": digits(found[keys["five"]]["gain"])}
    write_numbers(HERE, texts | {"waist, waists": digits(found[keys["waists"]]["waist"])})


if __name__ == "__main__":
    main()
