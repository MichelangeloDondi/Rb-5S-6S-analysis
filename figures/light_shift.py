"""How the light shift enters the line: its distribution over the beam, the line, and the third central moment."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, INK, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.beam import GaussianBeam
from rb5s6s.line import GRID, Lines, atomic_line, shift_distribution

SHIFTS = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0])  # MHz at the center of the focus


def central_moments(line):
    """Mean, variance and third central moment of a line on GRID."""
    p = line / line.sum()
    mean = GRID @ p
    return mean, (GRID - mean) ** 2 @ p, (GRID - mean) ** 3 @ p


def main():
    lines, gaussian = Lines(), GaussianBeam()
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(WIDTH, 2.5), layout="constrained")
    fig.get_layout_engine().set(wspace=0.06)

    x = np.linspace(0, 1.0, 81)
    a.stairs(shift_distribution(gaussian, x, half_length=0.0, n_r=400001), x, color=ORANGE, lw=1.4)
    a.stairs(shift_distribution(lines.beam, x), x, color=BLUE, lw=1.4)
    a.text(0.3, 0.95, "thin slice", color=ORANGE, ha="right")
    a.text(0.33, 2.45, "clipped beam,\ncollected length", color=BLUE, ha="center", linespacing=1.1)
    a.set(
        xlim=(0, 1.02),
        ylim=(0, 3.1),
        xlabel="light shift / largest light shift",
        ylabel="density of the signal",
        xticks=(0, 0.5, 1),
    )

    for shift, color in ((0.0, INK), (2.0, "#e0776f"), (4.0, "#8c241f")):
        profile = lines(130, 85, light_shift=shift).profile(0.22, 0.41)
        b.plot(GRID, profile, color=color)
        peak = GRID[profile.argmax()]
        b.text(
            peak + (0.0 if shift else -0.3),
            profile.max() + 0.002,
            f"{shift:.0f}",
            color=color,
            ha="center",
            va="bottom",
        )
    b.text(10.8, 0.132, "light shift at the\ncenter (MHz)", ha="right", va="center", linespacing=1.1)
    b.set(
        xlim=(-8, 11),
        ylim=(0, 0.148),
        xlabel="detuning (MHz)",
        ylabel="line of unit area (MHz$^{-1}$)",
        yticks=(0, 0.05, 0.1),
    )

    thin = np.array([central_moments(atomic_line(gaussian, 130, 85, s, half_length=0.0, n_x=1024)) for s in SHIFTS])
    full = np.array([central_moments(lines(130, 85, light_shift=s).atoms) for s in SHIFTS])
    fine = np.linspace(0, 4, 100)
    c.axhline(0, color=MUTED, lw=0.6)
    c.plot(fine, 2 / 9 * fine * thin[0, 1] - fine**3 / 135, color=ORANGE, lw=1.2)
    c.plot(SHIFTS, thin[:, 2], "o", color=ORANGE, mec="white", mew=0.5)
    c.plot(SHIFTS, full[:, 2], "o-", color=BLUE, mec="white", mew=0.5, lw=1.2)
    c.plot(fine, -(fine**3) / 135, color=MUTED, ls=(0, (4, 2)), lw=1.2)
    c.text(2.05, 1.32, "thin slice", color=ORANGE, ha="right")
    c.text(4.05, 0.62, "clipped beam,\ncollected length", color=BLUE, ha="right", va="bottom", linespacing=1.1)
    c.text(2.4, -0.33, "independent transit\nand light shift", color=MUTED, ha="right", va="center", linespacing=1.1)
    c.set(
        xlim=(-0.1, 4.15),
        ylim=(-0.6, 1.7),
        xlabel="light shift at the center (MHz)",
        ylabel="third central moment (MHz³)",
        xticks=range(5),
    )
    for s, t, f in zip(SHIFTS, thin, full):
        print(
            f"{s:.1f} MHz: thin slice mean {t[0]:.3f} variance {t[1]:.3f} third {t[2]:.3f} "
            f"(formula {2 / 9 * s * thin[0, 1] - s**3 / 135:.3f}),"
            f" collected length mean {f[0]:.3f} variance {f[1]:.3f} third {f[2]:.3f}"
        )
    for ax, name in zip((a, b, c), "abc"):
        letter(ax, name)
    save(fig, "light_shift")


if __name__ == "__main__":
    main()
