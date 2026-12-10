"""Figure 3 of the README: what each addition to the 2025 measurement would identify.

Ported from the full study's figure of the same name. Columns are the four quantities of the line, rows the 2025 data
and four configurations that each add one measurement to the 2025 data. The fill is the status a quantity reaches, the
hatch marks a status that needs new data. Only the first row is a result: the other rows are the full study's
assessment of what each configuration would reach under the line model. None of them has been run, and the statuses
below are set by hand from that assessment.

    python scripts/make_fig_identifiability.py      writes figures/fig_identifiability.png
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "figures" / "fig_identifiability.png"
MEASURED, IDENTIFIED, BOUNDED, NOT_IDENTIFIED = 3, 2, 1, 0
FILL = {MEASURED: "#2F5D50", IDENTIFIED: "#7C9A6E", BOUNDED: "#D9C48A", NOT_IDENTIFIED: "#EFEDE6"}
NAME = {MEASURED: "measured", IDENTIFIED: "identified", BOUNDED: "bounded", NOT_IDENTIFIED: "not identified"}
TEXT = {MEASURED: "white", IDENTIFIED: "#2A2A26", BOUNDED: "#2A2A26", NOT_IDENTIFIED: "#6B6A64"}
COLUMNS = ["collision\ncoefficient", "laser\nwidth", "light-shift\namplitude", "beam\nwaist"]
ROWS = [          # (row, [(status, needs new data) for each column])
    ("the 2025 data", [(BOUNDED, False), (BOUNDED, False), (BOUNDED, False), (NOT_IDENTIFIED, False)]),
    ("plus an independent\nlaser-width measurement", [(IDENTIFIED, True), (MEASURED, True), (BOUNDED, False), (NOT_IDENTIFIED, False)]),
    ("plus a wide span with\nthe pedestal fitted", [(IDENTIFIED, True), (IDENTIFIED, True), (BOUNDED, False), (NOT_IDENTIFIED, False)]),
    ("plus a randomized\npower ladder", [(IDENTIFIED, True), (IDENTIFIED, True), (MEASURED, True), (NOT_IDENTIFIED, False)]),
    ("plus a beam profile\nmeasured on the day", [(IDENTIFIED, True), (IDENTIFIED, True), (IDENTIFIED, True), (MEASURED, True)]),
]


def main() -> None:
    fig, ax = plt.subplots(figsize=(11, 5.6))
    for j, (_, cells) in enumerate(ROWS):
        for i, (status, new) in enumerate(cells):
            ax.add_patch(mpatches.Rectangle((i, -j), 0.94, 0.9, facecolor=FILL[status], edgecolor="#9A9890",
                                            linewidth=0.8, hatch="///" if new else None))
            ax.text(i + 0.47, -j + 0.45, NAME[status], ha="center", va="center", fontsize=12, color=TEXT[status])
    ax.set_xlim(-0.05, len(COLUMNS))
    ax.set_ylim(-len(ROWS) + 0.75, 1.05)
    ax.set_xticks([i + 0.47 for i in range(len(COLUMNS))])
    ax.set_xticklabels(COLUMNS, fontsize=12.5)
    ax.xaxis.set_ticks_position("top")
    ax.set_yticks([-j + 0.45 for j in range(len(ROWS))])
    ax.set_yticklabels([r[0] for r in ROWS], fontsize=12.5)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
    handles = [mpatches.Patch(facecolor=FILL[s], edgecolor="#9A9890", label=NAME[s]) for s in (MEASURED, IDENTIFIED, BOUNDED, NOT_IDENTIFIED)]
    handles.append(mpatches.Patch(facecolor="white", edgecolor="#9A9890", hatch="///", label="needs new data"))
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, fontsize=12)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT, dpi=110)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
