"""What each effect does to the polarizability if an analysis ignores it, from the tables of the chapters 3 to 8."""

import csv

import matplotlib.pyplot as plt
from style import BLUE, FAINT, FOLDER, INK, MUTED, ORANGE, WIDTH, save

#: Name in the figure, chapter, and name in its table
EFFECTS = (
    ("saturation and loss of atoms", "03_strong_drive", None),
    ("noise of the laser, 0.37 MHz", "05_collisions_laser", "laser"),
    ("edge of the beam cut off", "04_beams", "clipped"),
    ("slow atoms in the standing wave", "07_background", "slow"),
    ("lens behind the cell off by 0.6 mm", "04_beams", "focus"),
    ("beam seen over 6.8 mm", "04_beams", "length"),
    ("trapped light of the vapor", "05_collisions_laser", "trapped"),
    ("collisions, 0.12 MHz", "05_collisions_laser", "collisions"),
    ("return beam off by 0.1 waists", "04_beams", "distance"),
    ("loss of the detector, 0.3%", "08_recording", "compression"),
    ("bend of the sweep, 20 kHz", "08_recording", "bend"),
    ("ripples of the sweep, 1 kHz", "08_recording", "ripple"),
)
ANALYSES = (("usual", MUTED, "center against power"), ("shape", ORANGE, "shape alone"), ("joint", BLUE, "joint fit"))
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
    ax.text(max(noise) * 1.04, -0.62, "noise of 500 sweeps", color=MUTED, va="center", size=7)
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
    ax.set_xlabel("error of the polarizability if the effect is ignored (%)")
    ax.legend(loc="lower right", handletextpad=0.1, labelcolor=INK)
    save(fig, "effects")


if __name__ == "__main__":
    main()
