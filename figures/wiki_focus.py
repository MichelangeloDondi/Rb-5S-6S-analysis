"""Focus of a beam that the modulator clips, compared with a Gaussian beam of the same waist."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, FAINT, INK, ORANGE, WIDTH, letter, save

from rb5s6s.beam import ClippedBeam, GaussianBeam
from rb5s6s.constants import COLLECTION_HALF_LENGTH, LENS_F, WAIST, WAVELENGTH


def main():
    clipped, gaussian = ClippedBeam.with_waist(WAIST), GaussianBeam(WAIST)
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(WIDTH, 2.4), layout="constrained")
    fig.get_layout_engine().set(wspace=0.06)

    r = np.linspace(0, 160, 641)
    a.semilogy(r, gaussian.intensity(1e-6 * r, np.zeros_like(r)), color=ORANGE, lw=1.3)
    a.semilogy(r, clipped.intensity(1e-6 * r, np.zeros_like(r)), color=BLUE, lw=1.3)
    a.plot(43, np.exp(-2), "o", color=INK, ms=4)
    a.text(48, 0.17, "1/e² at 43 µm", va="center")
    a.text(58, 2.0e-4, "Gaussian\nbeam", color=ORANGE, ha="right", va="center", linespacing=1.1)
    a.text(98, 1.1e-2, "clipped beam", color=BLUE, ha="center", va="bottom")
    a.set(xlim=(0, 160), ylim=(2e-5, 1.5), xlabel="distance from the axis (µm)", ylabel="intensity (center = 1)")

    z = np.linspace(-7.5, 7.5, 301)
    b.axvspan(-1e3 * COLLECTION_HALF_LENGTH, 1e3 * COLLECTION_HALF_LENGTH, color=FAINT, alpha=0.6, lw=0)
    b.plot(z, gaussian.intensity(np.zeros_like(z), 1e-3 * z), color=ORANGE, lw=1.3)
    b.plot(z, clipped.intensity(np.zeros_like(z), 1e-3 * z), color=BLUE, lw=1.3)
    b.text(0, 0.07, "seen by\nthe detector", ha="center", va="bottom", linespacing=1.1)
    b.set(
        xlim=(-7.5, 7.5),
        ylim=(0, 1.08),
        yticks=(0, 0.5, 1),
        xlabel="distance along the axis (mm)",
        ylabel="intensity (center = 1)",
    )

    radii = np.linspace(0.8, 4.0, 33)
    c.plot(radii, [1e6 * ClippedBeam(1e-3 * w).waist for w in radii], color=BLUE, lw=1.3)
    c.plot(radii, 1e6 * WAVELENGTH * LENS_F / (np.pi * 1e-3 * radii), color=ORANGE, lw=1.3)
    c.axhspan(42, 44, color=FAINT, alpha=0.6, lw=0)
    c.text(2.45, 46.5, "with the 3 mm aperture", color=BLUE, ha="center", va="bottom")
    c.text(1.35, 22, "without", color=ORANGE, ha="center", va="center")
    c.set(
        xlim=(0.8, 4),
        ylim=(0, 72),
        xticks=(1, 2, 3, 4),
        xlabel="radius of the beam at\nthe modulator (mm)",
        ylabel="waist at the focus (µm)",
    )
    for w in (2.0, 2.5, 4.0):
        print(f"input radius {w} mm: waist {1e6 * ClippedBeam(1e-3 * w).waist:.1f} um")
    for ax, label in zip((a, b, c), "abc"):
        letter(ax, label)
    save(fig, "wiki_focus")


if __name__ == "__main__":
    main()
