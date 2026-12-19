"""Figure 4 of the README: scalar polarizabilities of 5S and 6S and their crossings between 1050 and 1420 nm.

The upper panel shows the difference of the two polarizabilities, the lower panel each of them. The three magic
wavelengths and their 16 to 84 percent intervals are read from results/polarizability.csv, which
scripts/run_polarizability.py writes. The curves are computed by rb5s6s.polarizability. Both states have J = 1/2, so
the tensor polarizability vanishes and the scalar term is the complete shift for linear polarization.

The search of run_polarizability.py excludes 1.5 nm on each side of a resonance. The difference has one more zero in
the drawn range, 0.75 nm from the 6S to 7P1/2 resonance, which the figure marks with a dotted gray line.

    python scripts/make_fig4_magic_wavelengths.py      writes figures/fig4_magic_wavelengths.png
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rb5s6s import polarizability as P  # noqa: E402
from rb5s6s.config import RESULTS_DIR  # noqa: E402

OUT = ROOT / "figures" / "fig4_magic_wavelengths.png"
LO_NM, HI_NM = 1050.0, 1420.0
CLIP = 2500.0                    # a.u., the curves are not drawn beyond it
BLUE, GREEN, ORANGE, RED = "#0072B2", "#009E73", "#E69F00", "#D55E00"
LABEL_OFFSET = [(0, 46), (-112, -62), (70, 40)]      # points, one per magic wavelength in order of wavelength


def magic_rows() -> list:
    """The magic wavelengths with their intervals, in nm, in order of wavelength."""
    with open(RESULTS_DIR / "polarizability.csv", newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["quantity"] == "magic_5s6s"]
    out = sorted((float(r["value"]), float(r["err_lo16"]), float(r["err_hi84"])) for r in rows)
    if not out or any(not lo <= lam <= hi for lam, lo, hi in out):
        raise SystemExit("results/polarizability.csv has no magic_5s6s rows with an interval around each value; "
                         "run scripts/run_polarizability.py first")
    return out


def curves():
    """Wavelength grid, alpha(5S), alpha(6S). The grid is refined near each resonance and broken at it."""
    poles = np.array(sorted(p for p in set(P._POLES_5S_NM) | set(P._POLES_6S_NM) if LO_NM < p < HI_NM))
    step = np.geomspace(1e-3, 5.0, 140)
    near = np.concatenate([np.concatenate((p - step, p + step)) for p in poles])
    near = near[(near > LO_NM) & (near < HI_NM)]
    grid = np.unique(np.concatenate([np.linspace(LO_NM, HI_NM, 4000), near]))
    a5 = np.array([P.alpha_5s(x) for x in grid])
    a6 = np.array([P.alpha_6s(x) for x in grid])
    cut = np.searchsorted(grid, poles)
    return np.insert(grid, cut, poles), np.insert(a5, cut, np.nan), np.insert(a6, cut, np.nan)


def other_zeros(grid, diff, listed) -> list:
    """Zeros of the difference on the drawn curve that are not among the listed magic wavelengths."""
    ok = np.isfinite(diff[:-1]) & np.isfinite(diff[1:])
    out = []
    for i in np.where(ok & (np.sign(diff[:-1]) * np.sign(diff[1:]) < 0))[0]:
        x = float(grid[i] + abs(diff[i]) / (abs(diff[i]) + abs(diff[i + 1])) * (grid[i + 1] - grid[i]))
        if min(abs(x - lam) for lam in listed) > 0.05:
            out.append(x)
    return out


def main() -> None:
    magic = magic_rows()
    grid, a5, a6 = curves()
    diff = a6 - a5
    extra = other_zeros(grid, diff, [m[0] for m in magic])
    a6_drawn = np.where(np.abs(a6) > CLIP, np.nan, a6)
    diff_drawn = np.where(np.abs(diff) > CLIP, np.nan, diff)

    plt.rcParams.update({"font.size": 12, "axes.linewidth": 0.8})
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(8.6, 6.8), sharex=True,
                                      gridspec_kw={"height_ratios": [1.15, 1.0]})
    top.axhline(0, color="0.55", lw=0.9)
    top.plot(grid, diff_drawn, color=BLUE, lw=1.8)
    for (lam, lo, hi), (dx, dy) in zip(magic, LABEL_OFFSET):
        top.axvspan(lo, hi, color=RED, alpha=0.16, lw=0, zorder=0)
        top.axvline(lam, color=RED, ls="--", lw=1.1)
        top.annotate(f"{lam:.2f} nm\n[{lo:.2f}, {hi:.2f}]", (lam, 0.0), xytext=(dx, dy), textcoords="offset points",
                     ha="center", fontsize=10.5, color=RED,
                     bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.85),
                     arrowprops=dict(arrowstyle="-", color=RED, lw=0.7, alpha=0.6))
    top.set_ylabel(r"$\alpha$(6S) $-$ $\alpha$(5S) (a.u.)")
    top.set_ylim(-CLIP * 1.05, CLIP * 1.05)

    bottom.axhline(0, color="0.7", lw=0.7)
    bottom.plot(grid, a5, color=GREEN, lw=1.8, label=r"5S$_{1/2}$")
    bottom.plot(grid, a6_drawn, color=ORANGE, lw=1.8, label=r"6S$_{1/2}$")
    for lam, _, _ in magic:
        bottom.axvline(lam, color=RED, ls=":", lw=1.0)
    bottom.set_ylim(-CLIP * 1.05, CLIP * 1.05)
    bottom.set_xlabel("wavelength (nm)")
    bottom.set_ylabel(r"$\alpha$ (a.u.)")
    bottom.legend(loc="lower left", frameon=True, framealpha=1.0)
    for ax in (top, bottom):
        for x in extra:
            ax.axvline(x, color="0.45", ls=(0, (1, 2)), lw=1.0)
        ax.grid(alpha=0.25)
        ax.set_xlim(LO_NM - 15, HI_NM + 15)
    fig.tight_layout()
    fig.savefig(OUT, dpi=140, metadata={"Software": None})   # no version stamp, so a redraw is byte-identical
    for x in extra:
        print(f"zero of the difference outside the listed magic wavelengths: {x:.2f} nm")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
