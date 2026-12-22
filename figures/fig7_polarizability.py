"""Fig. 7. Polarizabilities of 5S and 6S, the magic wavelengths, and the parts of their difference at 993 nm."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, INK, LIGHT, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.constants import E_6S_CM
from rb5s6s.polarizability import P_LEVELS, WAVELENGTH_NM, alpha, contributions, magic_wavelengths


def main():
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.8), width_ratios=(1.9, 1), layout="constrained")
    fig.get_layout_engine().set(wspace=0.05)

    # The curve of 6S is cut at its resonances with 5P, 7P and 8P.
    poles = sorted(1e7 / abs(e - E_6S_CM) for n in (5, 7, 8) for e in P_LEVELS[n])
    edges = [960.0, *poles, 1420.0]
    for lo, hi in zip(edges, edges[1:]):
        x = np.linspace(lo + 0.05, hi - 0.05, 1500)
        a.plot(x, [alpha("6S", w) for w in x], color=ORANGE)
    x = np.linspace(960, 1420, 300)
    a.plot(x, [alpha("5S", w) for w in x], color=BLUE)
    a.axhline(0, color=MUTED, lw=0.6, zorder=0)
    a.annotate(
        "",
        (WAVELENGTH_NM, alpha("6S")),
        (WAVELENGTH_NM, alpha("5S")),
        arrowprops={
            "arrowstyle": "-|>,head_width=0.2,head_length=0.4",
            "color": LIGHT,
            "lw": 1.6,
            "shrinkA": 0,
            "shrinkB": 0,
        },
    )
    a.text(WAVELENGTH_NM, 1010, "drive\n993 nm", color=LIGHT, ha="center", va="bottom", linespacing=1.1)
    for wavelength, (dx, dy) in zip(magic_wavelengths(), ((0, 620), (-37, -1100), (42, 620))):
        y = alpha("5S", wavelength)
        a.plot(wavelength, y, "o", ms=5.5, mfc="white", mec=INK, mew=1.2, zorder=5)
        a.annotate(
            f"{wavelength:.0f} nm",
            (wavelength, y),
            (wavelength + dx, y + dy),
            ha="center",
            va="center",
            arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.7, "shrinkB": 4},
        )
    a.text(1090, 760, "5S", color=BLUE, ha="center")
    a.text(1090, -330, "6S", color=ORANGE, ha="center")
    a.set(xlim=(960, 1420), ylim=(-1500, 2500), xlabel="wavelength (nm)", ylabel="polarizability (atomic units)")

    five, six = contributions("5S"), contributions("6S")
    steps = [("−α(5S)", -sum(five.values()), BLUE)]
    steps += [(f"6S–{n}P", six[f"{n}P"], ORANGE) for n in (5, 6, 7, 8)]
    steps += [("other terms", sum(v for k, v in six.items() if k not in ("5P", "6P", "7P", "8P")), ORANGE)]
    position = 0.0
    for i, (name, value, color) in enumerate(steps):
        b.barh(-i, value, left=position, height=0.55, color=color, lw=0)
        b.text(120, -i, f"{name}:  {value:+.0f}".replace("-", "−"), ha="left", va="center")
        if i < len(steps) - 1:
            b.plot([position + value] * 2, [-i - 0.275, -i - 0.725], color=MUTED, lw=0.6)
        position += value
    b.plot([position] * 2, [-len(steps) + 1.275, -len(steps) + 0.45], color=INK, lw=1.0)
    b.text(position, -len(steps) + 0.35, f"α(6S) − α(5S) = −{abs(position):.0f}", ha="center", va="top")
    b.axvline(0, color=MUTED, lw=0.6)
    b.set(
        xlim=(-1250, 1150),
        ylim=(-len(steps) - 0.45, 0.55),
        yticks=[],
        xticks=(-1000, -500, 0),
        xlabel="sum of the terms at 993 nm (atomic units)",
    )
    b.spines["left"].set_visible(False)
    letter(a, "a")
    letter(b, "b")
    save(fig, "fig7_polarizability")
    print({name: round(value, 1) for name, value, _ in steps}, round(position, 1))


if __name__ == "__main__":
    main()
