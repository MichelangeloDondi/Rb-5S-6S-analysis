"""Density of the rubidium vapor against the temperature, and what it does to the width of the line."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, INK, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.collisions import self_broadening
from rb5s6s.constants import GAMMA_NAT, TEMPERATURES_C, WAIST, transit_fwhm
from rb5s6s.density import density


def main():
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.5), layout="constrained")
    fig.get_layout_engine().set(wspace=0.08)
    t = np.linspace(60, 145, 86)
    a.semilogy(t, [density(x) for x in t], color=BLUE, lw=1.4)
    a.semilogy(t, [density(x, "nesmeyanov") for x in t], color=MUTED, lw=1.1, ls=(0, (4, 2)))
    a.semilogy(TEMPERATURES_C, [density(x) for x in TEMPERATURES_C], "o", color=BLUE, mec="white", mew=0.5, ms=5)
    a.text(97, 9.5, "Alcock et al. (1984)", color=BLUE, ha="right", va="bottom")
    a.text(112, 7.2, "Nesmeyanov (1963)", color=MUTED, ha="left", va="top")
    a.set(
        xlim=(60, 145), ylim=(0.25, 100), xlabel="temperature of the cell (°C)", ylabel="density (10$^{12}$ cm$^{-3}$)"
    )

    per_density = 1e-3 * self_broadening()["value"]
    terms = (
        ("natural width", [GAMMA_NAT] * t.size, INK, (62, 4.0)),
        ("transit through the beam", [transit_fwhm(WAIST, x, 85) for x in t], ORANGE, (62, 1.56)),
        ("collisions", [per_density * density(x) for x in t], BLUE, (95, 0.030)),
    )
    for name, widths, color, place in terms:
        b.semilogy(t, widths, color=color, lw=1.4)
        b.text(*place, name, color=color, va="bottom", ha="left" if name != "collisions" else "right")
    b.set(xlim=(60, 145), ylim=(1e-3, 9), xlabel="temperature of the cell (°C)", ylabel="width alone (MHz)")
    for x in TEMPERATURES_C:
        print(f"{x} C: density {density(x):.2f}, collisional width {per_density * density(x):.4f} MHz")
    letter(a, "a")
    letter(b, "b")
    save(fig, "wiki_density")


if __name__ == "__main__":
    main()
