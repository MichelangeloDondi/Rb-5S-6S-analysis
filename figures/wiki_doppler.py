"""Doppler-free two-photon absorption: an atom between two beams, and the spectrum of one hyperfine component."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle
from optics import arrow, text
from style import BLUE, INK, LIGHT, ORANGE, WIDTH, letter, save

from rb5s6s.constants import GAMMA_NAT, RETRO, WAVELENGTH
from rb5s6s.line import GRID, Lines, lorentzian, thermal_speed

COLLISIONAL, LASER = 0.2, 0.4  # MHz, widths of the narrow line


def atom(ax):
    ax.add_patch(Circle((0, 0), 0.32, fc=BLUE, ec="none"))
    arrow(ax, (0.42, 0), (1.35, 0), BLUE, 1.6)
    text(ax, 0.9, 0.3, "speed v", color=BLUE, size=8)
    for side in (-1, 1):
        arrow(ax, (side * 4.2, -1.1), (side * 0.75, -1.1), LIGHT, 1.8)
    text(ax, -2.5, -0.72, "co-propagating photon", size=8)
    text(ax, 2.5, -0.72, "counter-propagating photon", size=8)
    text(ax, -2.5, -1.55, "frequency f (1 − v/c)", color=LIGHT, size=8)
    text(ax, 2.5, -1.55, "frequency f (1 + v/c)", color=LIGHT, size=8)
    text(ax, 0, -2.35, "sum = 2f for every speed", weight="bold", size=8.5)
    ax.set(xlim=(-4.4, 4.4), ylim=(-2.9, 0.9), aspect="equal")
    ax.axis("off")


def main():
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.35), width_ratios=(1.15, 1), layout="constrained")
    atom(a)

    # The rate of pairs from opposite beams stands to that of pairs from one beam as 4 rho to 1 + rho^2.
    narrow, broad = 4.0 * RETRO, 1.0 + RETRO**2
    nu = np.linspace(-1500, 1500, 30001)
    sigma = 2.0 * thermal_speed(130, 85) / WAVELENGTH * 1e-6  # MHz, both photons from the same side
    pedestal = broad * np.exp(-0.5 * (nu / sigma) ** 2) / (sigma * np.sqrt(2 * np.pi))
    tail = lorentzian(nu, GAMMA_NAT + COLLISIONAL)  # far from the center only the Lorentzian is left
    near = np.interp(nu, GRID, Lines()(130, 85).profile(COLLISIONAL, LASER))
    line = narrow * np.where(np.abs(nu) < 50.0, near, tail)
    top = (line + pedestal).max()
    b.semilogy(nu, (line + pedestal) / top, color=INK, lw=1.1)
    b.fill_between(nu, 1e-6, pedestal / top, color=ORANGE, alpha=0.35, lw=0)
    b.text(90, 0.3, "one photon from each beam", va="center")
    b.text(520, 6e-3, "two photons from\nthe same beam", color=ORANGE, va="center", linespacing=1.1)
    b.set(
        xlim=(-1500, 1500),
        ylim=(1e-4, 1.6),
        xticks=(-1000, 0, 1000),
        xlabel="detuning of the two photons (MHz)",
        ylabel="signal (peak = 1)",
    )
    print(f"pedestal: FWHM {2.3548 * sigma:.0f} MHz, height {pedestal.max() / top:.2e} of the line")
    letter(a, "a")
    letter(b, "b")
    save(fig, "wiki_doppler")


if __name__ == "__main__":
    main()
