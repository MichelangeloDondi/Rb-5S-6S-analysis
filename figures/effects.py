"""Bias of the polarizability if an analysis neglects one effect, from the tables of the chapters 3 to 8."""

import csv

import matplotlib.pyplot as plt
from style import BLUE, FAINT, FOLDER, INK, MUTED, ORANGE, WIDTH, save

#: Name in the figure, chapter, and name in its table
EFFECTS = (
    ("saturation and optical pumping", "03_strong_drive", None),
    ("laser noise, 0.37 MHz", "05_collisions_laser", "laser"),
    ("clipping by the aperture", "04_beams", "clipped"),
    ("atoms of low axial velocity", "07_background", "slow"),
    ("axial lens displacement, 0.6 mm", "04_beams", "focus"),
    ("detected length, 6.8 mm", "04_beams", "length"),
    ("radiation trapping", "05_collisions_laser", "trapped"),
    ("collisions, 0.12 MHz", "05_collisions_laser", "collisions"),
    ("lateral beam displacement, 0.1 waists", "04_beams", "distance"),
    ("detector compression, 0.3%", "08_recording", "compression"),
    ("sweep curvature, 20 kHz", "08_recording", "bend"),
    ("sweep ripple, 1 kHz", "08_recording", "ripple"),
)
ANALYSES = (
    ("usual", MUTED, "line center against power"),
    ("shape", ORANGE, "line shape alone"),
    ("joint", BLUE, "joint fit"),
)
LEAST = 0.05  # %, smaller errors are drawn here


def table(chapter):
    path = FOLDER.parent / "chapters" / chapter / "results" / "polarizability.csv"
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def errors(chapter, name) -> dict:
    """Error of the polarizability in % for the three analyses."""
    rows = table(chapter)
    if name is None:
        return {r["analysis"]: 100 * abs(float(r["without"])) for r in rows}
    row = next(r for r in rows if r["ignored"] == name)
    return {analysis: 100 * abs(float(row[analysis])) for analysis, _, _ in ANALYSES}


def main():
    fig, ax = plt.subplots(figsize=(WIDTH, 3.5), layout="constrained")
    noise = [100 * float(r["error"]) for r in table("02_light_shift")]
    ax.axvspan(min(noise), max(noise), color=FAINT, lw=0)
    ax.text(max(noise) * 1.04, -0.62, "statistical uncertainty, 500 sweeps", color=MUTED, va="center", size=7)
    effects = sorted(((label, errors(*where)) for label, *where in EFFECTS), key=lambda v: -max(v[1].values()))
    for i, (_, found) in enumerate(effects):
        values = [max(v, LEAST) for v in found.values()]
        ax.plot([min(values), max(values)], [i, i], color=FAINT, lw=1.0, zorder=0)
        for analysis, color, text in ANALYSES:
            small = found[analysis] < LEAST
            style = {"marker": "<", "mfc": "white"} if small else {"marker": "o"}
            shown = text if i == 0 else None
            ax.plot(max(found[analysis], LEAST), i, color=color, ls="", ms=5, label=shown, **style)
    ax.set_yticks(range(len(effects)), [label for label, _ in effects])
    ax.set(xscale="log", xlim=(0.8 * LEAST, 200), ylim=(len(EFFECTS) - 0.4, -1.0))
    ax.set_xticks((0.1, 1, 10, 100), ("0.1", "1", "10", "100"))
    ax.set_xlabel("bias of the polarizability if the effect is neglected (%)")
    ax.legend(loc="lower right", handletextpad=0.1, labelcolor=INK)
    save(fig, "effects")


if __name__ == "__main__":
    main()
