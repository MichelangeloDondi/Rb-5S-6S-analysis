"""Hyperfine levels of the two isotopes, and the four lines that they give over their Doppler backgrounds."""

import matplotlib.pyplot as plt
import numpy as np
from campaign import HYPERFINE, center
from optics import arrow, text
from style import COLOR, INK, MUTED, ORDER, WIDTH, letter, save

from rb5s6s.constants import PEAKS, RETRO, WAVELENGTH
from rb5s6s.line import lorentzian, thermal_speed

SHARE = {85: 0.7217, 87: 0.2783}  # natural abundance of the isotopes
WIDTH_MHZ = 5.3  # of the narrow lines


def splitting(isotope, level):
    """Distance of the two hyperfine levels in MHz, for the level 0 (5S) or 1 (6S)."""
    a, spin = HYPERFINE[isotope][level], HYPERFINE[isotope][2]
    return a * (spin + 0.5)


def population(peak):
    """Share of the atoms that start in the lower level of a component."""
    isotope, f = PEAKS[peak]["isotope"], PEAKS[peak]["F"]
    return SHARE[isotope] * (2 * f + 1) / (2 * (2 * HYPERFINE[isotope][2] + 1))


def levels(ax):
    for x, isotope, peaks in ((0.0, 85, ("4192", "4154")), (4.0, 87, ("4207", "4121"))):
        text(ax, x + 1.35, 6.25, f"$^{{{isotope}}}$Rb", size=9, weight="bold")
        for y, level, name, half in ((0.0, 0, "5S", 0.72), (4.6, 1, "6S", 0.34)):
            for sign, f in ((1, max(PEAKS[p]["F"] for p in peaks)), (-1, min(PEAKS[p]["F"] for p in peaks))):
                ax.plot([x, x + 2.2], [y + sign * half] * 2, color=INK, lw=1.4)
                text(ax, x + 2.32, y + sign * half, f"F = {f}", size=7.5, ha="left")
            text(ax, x - 0.12, y, name, size=8.5, ha="right")
            value = splitting(isotope, level)
            arrow(ax, (x + 0.28, y - half), (x + 0.28, y + half), MUTED, 0.8)
            arrow(ax, (x + 0.28, y + half), (x + 0.28, y - half), MUTED, 0.8)
            text(ax, x + 0.38, y, f"{value / 1000:.2f} GHz", size=7, color=MUTED, ha="left")
        for peak in peaks:
            upper = PEAKS[peak]["F"] == max(PEAKS[p]["F"] for p in peaks)
            sign, across = (1, x + 1.55) if upper else (-1, x + 1.9)
            start, end = sign * 0.72, 4.6 + sign * 0.34
            arrow(ax, (across, start), (across, 0.5 * (start + end)), COLOR[peak], 1.7)
            arrow(ax, (across, 0.5 * (start + end)), (across, end), COLOR[peak], 1.7)
    ax.set(xlim=(-0.6, 7.2), ylim=(-1.1, 6.6))
    ax.axis("off")


def main():
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.7), width_ratios=(1, 1.15), layout="constrained")
    levels(a)
    nu = np.linspace(-3500, 4500, 160001)
    total, highest = np.zeros_like(nu), population("4192") * lorentzian(0.0, WIDTH_MHZ)
    ratio = (1.0 + RETRO**2) / (4.0 * RETRO)  # pairs of photons from one beam over pairs from both
    for peak in ORDER:
        x = nu - center(peak)
        sigma = 2.0 * thermal_speed(130, PEAKS[peak]["isotope"]) / WAVELENGTH * 1e-6
        background = ratio * np.exp(-0.5 * (x / sigma) ** 2) / (sigma * np.sqrt(2 * np.pi))
        total += population(peak) * (lorentzian(x, WIDTH_MHZ) + background) / highest
        height = population(peak) / population("4192")
        name = f"$^{{{PEAKS[peak]['isotope']}}}$Rb\nF = {PEAKS[peak]['F']}"
        b.text(center(peak) + 90, 1.25 * height, name, color=COLOR[peak], va="bottom", ha="center", linespacing=1.05)
        b.plot([center(peak)] * 2, [2e-3, height], color=COLOR[peak], lw=1.6, zorder=3)
    b.semilogy(nu, total, color=INK, lw=0.9, zorder=2)
    b.set(xlim=(-3400, 4500), ylim=(4e-4, 8), xlabel="detuning of the two photons (MHz)", ylabel="signal (peak = 1)")
    letter(a, "a")
    letter(b, "b")
    save(fig, "wiki_hyperfine")
    print({p: (round(center(p)), round(population(p), 3)) for p in ORDER})


if __name__ == "__main__":
    main()
