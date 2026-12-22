"""Common style of the figures: page width, fonts, colors and saving.

Every script of this folder writes the figure of the same name. With the option --pdf it also writes a PDF for print.
"""

import logging
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))

WIDTH = 7.0  # inches, the width of a page
INK, MUTED, FAINT = "#1f1f1e", "#6b6a65", "#d9d8d3"
BLUE, ORANGE, GREEN, VIOLET = "#2a78d6", "#eb6834", "#1baf7a", "#4a3aa7"
LIGHT = "#c8403a"  # the 993 nm beam

#: One color and one marker for each hyperfine component, in all figures
COLOR = {"4192": BLUE, "4154": VIOLET, "4207": ORANGE, "4121": GREEN}
MARKER = {"4192": "o", "4154": "D", "4207": "s", "4121": "^"}
ORDER = ("4192", "4154", "4207", "4121")

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
        "mathtext.fontset": "custom",
        "mathtext.rm": "Arial",
        "mathtext.it": "Arial:italic",
        "mathtext.bf": "Arial:bold",
        "font.size": 8.0,
        "axes.labelsize": 8.0,
        "axes.titlesize": 8.0,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5,
        "legend.frameon": False,
        "legend.handlelength": 1.6,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.labelcolor": INK,
        "ytick.labelcolor": INK,
        "axes.linewidth": 0.6,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "lines.linewidth": 1.4,
        "lines.markersize": 4.0,
        "errorbar.capsize": 0.0,
        "savefig.dpi": 300,
        "figure.dpi": 100,
        "pdf.fonttype": 42,
    }
)


def peak_label(peak: str) -> str:
    """Name of a hyperfine component for a figure."""
    from rb5s6s.constants import PEAKS

    p = PEAKS[peak]
    return rf"$^{{{p['isotope']}}}$Rb  F = {p['F']} → {p['F']}"


def letter(ax, text, x=0.0, y=1.0, pad=4.0):
    """Write the letter of a panel at the upper left corner of its axes."""
    ax.annotate(
        text,
        (x, y),
        xycoords="axes fraction",
        xytext=(0, pad),
        textcoords="offset points",
        weight="bold",
        size=9.5,
        ha="left",
        va="bottom",
    )


def save(fig, name: str) -> None:
    """Write figures/<name>.png, and the PDF with the option --pdf."""
    fig.savefig(FOLDER / f"{name}.png", metadata={"Software": None})
    if "--pdf" in sys.argv:
        fig.savefig(FOLDER / f"{name}.pdf")
    plt.close(fig)
    print(f"wrote figures/{name}.png")
