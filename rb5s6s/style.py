"""Common style of the figures: page width, fonts, colors, letters of the panels and saving."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .constants import PEAKS  # noqa: E402

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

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


#: Technical terms that the figures show for the short names of the tables
TERMS = {
    "usual": "line center",
    "shape": "line shape",
    "joint": "joint fit",
    "average": "typical",
    "very good": "precise",
    "trapped light": "radiation trapping",
    "light of the vapor": "radiation trapping",
    "slow atoms": "low axial velocity",
    "strong drive": "strong excitation",
    "loss into the other F": "optical pumping",
    "soft ends": "fluorescence scattering",
    "beam grows along z": "beam divergence",
    "two copies at once": "two resonant replicas",
    "in the focus": "focal plane",
    "along the beam": "detected length",
    "saturation, loss": "saturation, pumping",
    "all": "all effects",
    "detector loses 0.3%": "detector compression 0.3%",
    "sweep bends by 20 kHz": "sweep curvature 20 kHz",
    "sweep ripples by 1 kHz": "sweep ripple 1 kHz",
    "trapped light off by 20%": "radiation trapping off by 20%",
    "whole orders": "integer orders",
    "weak returning beam": "weak retroreflected beam",
    "laser not stable": "unstable laser",
    "laser wanders in a sweep": "random walk of the laser",
    "five powers, laser without reference": "five powers, unstable laser",
    "five powers, no power meter": "five powers, unknown ratios",
    "with other temperatures": "with a temperature series",
    "with a second waist as well": "with a second waist",
    "depth": "modulation depth",
    "one spectrum": "single spectrum",
    "temperature of the atoms": "atomic temperature",
    "constant width": "width at zero density",
    "shift by collisions": "collisional shift",
    "frequency without light": "unperturbed frequency",
    "bend of the sweep": "sweep curvature",
    "loss of the detector": "detector compression",
    "mismatch of the beams": "beam mismatch",
    "light held in the vapor": "radiation trapping",
}


def technical(name: str) -> str:
    """The technical term for a short name of the tables, or the name itself."""
    return TERMS.get(name, name)


def save(fig, path) -> None:
    """Write the figure as PNG, and as PDF with the option --pdf."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, metadata={"Software": None})
    if "--pdf" in sys.argv:
        fig.savefig(path.with_suffix(".pdf"))
    plt.close(fig)
    print(f"wrote {path.parent.name}/{path.name}")
