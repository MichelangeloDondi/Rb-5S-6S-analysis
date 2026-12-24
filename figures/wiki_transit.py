"""Transit-time broadening: spectra of atoms with different speeds, the line of a thermal vapor, and its width."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, INK, LIGHT, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.beam import GaussianBeam
from rb5s6s.constants import transit_fwhm
from rb5s6s.line import GRID, atomic_line, fwhm

SPEEDS = ((100, "#8c241f"), (200, LIGHT), (400, "#e8978f"))  # m/s, across the beam
WAISTS = np.arange(30, 66, 5)  # µm


def main():
    beam = GaussianBeam()
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(WIDTH, 2.4), layout="constrained")
    fig.get_layout_engine().set(wspace=0.06)

    t = np.linspace(-1.0, 1.0, 2001)  # µs
    for speed, color in SPEEDS:
        seen = np.exp(-2.0 * (speed * t / 43.0) ** 2)  # m/s times µs gives µm
        a.plot(t, seen, color=color, lw=1.3)
        spectrum = np.exp(-((np.pi * GRID * 43.0 / speed) ** 2))  # square of the Fourier transform of `seen`
        b.plot(GRID, spectrum, color=color, lw=1.3)
        print(f"{speed} m/s: width {fwhm(spectrum):.2f} MHz")
    for i, (speed, color) in enumerate(SPEEDS):
        a.text(0.93, 0.97 - 0.12 * i, f"{speed} m/s", color=color, ha="right", va="center")
    vapor = atomic_line(beam, 130, 85, half_length=0.0)
    b.plot(GRID, vapor / vapor.max(), color=INK, lw=1.6)
    a.set(
        xlim=(-0.75, 0.95), ylim=(0, 1.08), yticks=(0, 0.5, 1), xlabel="time (µs)", ylabel="intensity seen by the atom"
    )
    b.set(
        xlim=(-4, 4),
        ylim=(0, 1.08),
        yticks=(0, 0.5, 1),
        xlabel="detuning of the two photons (MHz)",
        ylabel="spectrum (peak = 1)",
    )

    fine = np.linspace(28, 67, 100)
    for temperature, color in ((130, ORANGE), (70, BLUE)):
        c.plot(fine, [transit_fwhm(1e-6 * w, temperature, 85) for w in fine], color=color, lw=1.2)
        widths = [fwhm(atomic_line(GaussianBeam(1e-6 * w), temperature, 85, half_length=0.0)) for w in WAISTS]
        c.plot(WAISTS, widths, "o", color=color, mec="white", mew=0.5)
        print(temperature, np.round(widths, 3))
    c.axvline(43, color=MUTED, lw=0.7, ls=(0, (4, 3)))
    c.text(44, 2.06, "assumed waist", color=MUTED, va="center")
    c.text(51, 1.29, "130 °C", color=ORANGE, ha="left", va="bottom")
    c.text(47.5, 1.04, "70 °C", color=BLUE, ha="left", va="top")
    c.set(xlim=(28, 67), ylim=(0.8, 2.2), xlabel="waist of the beam (µm)", ylabel="transit width (MHz)")
    for ax, label in zip((a, b, c), "abc"):
        letter(ax, label)
    save(fig, "wiki_transit")


if __name__ == "__main__":
    main()
