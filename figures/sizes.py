"""Sizes of the terms of the model at 130 °C, 225 mW and a waist of 43 µm, for chapters/TERMS.md."""

import sys

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, FAINT, FOLDER, INK, ORANGE, WIDTH, save

sys.path.insert(0, str(FOLDER.parent / "chapters"))
from terms import magnetic  # noqa: E402

from rb5s6s.collisions import SHIFT_OVER_WIDTH, collision_width
from rb5s6s.constants import COLLECTION_HALF_LENGTH, E_6S_CM, KB, MASS, TAU_6S, WAVELENGTH, C
from rb5s6s.model import Setting, curves
from rb5s6s.spectrum import at

X = np.linspace(-10, 10, 8001)  # MHz
LASER, ANGLE = 0.37, 1e-3  # MHz (rms) and rad


def width(setting, **quantities) -> float:
    """Full width at half maximum of a line in MHz."""
    y = at(curves(setting, **({"alpha": 0.0} | quantities))["line"], X)
    inside = np.flatnonzero(y > 0.5 * y.max())
    edge = lambda i, j: np.interp(0.5 * y.max(), [y[i], y[j]], [X[i], X[j]])  # noqa: E731
    return edge(inside[-1] + 1, inside[-1]) - edge(inside[0] - 1, inside[0])


def sizes() -> tuple[dict, dict]:
    """Contributions to the width and displacements of the line, both in MHz."""
    weak, strong = Setting(strong=False), Setting()
    seen = strong.with_(length=COLLECTION_HALF_LENGTH, soft=True)
    bare, natural = width(weak), 1e-6 / (2 * np.pi * TAU_6S)
    doppler = ANGLE * np.sqrt(KB * 403.15 / MASS[85]) / WAVELENGTH * 1e-6  # rms, for an angle between the beams
    widths = {
        "natural width of 6S": natural,
        "time in the beam": 2 * np.log(2) * weak.transit,
        "trapped light": width(seen.with_(trapped=True)) - width(seen),
        "saturation": width(strong) - bare,
        "laser noise, 0.37 MHz (rms)": width(weak, sigma2=LASER**2) - bare,
        "collisions": width(weak, lorentz=collision_width(130.0)) - bare,
        "angle of 1 mrad between the beams": width(weak, sigma2=doppler**2) - bare,
        "distribution of the light shifts": width(weak, alpha=1.0) - bare,
    }
    square = 3 * KB * 403.15 / MASS[85]  # mean square of the speed
    shifts = {
        "light shift, mean": 2 / 3 * strong.shift,
        "collisions ": SHIFT_OVER_WIDTH * collision_width(130.0),
        "magnetic field of the Earth": 1e-3 * magnetic(0.5),
        "time dilation": -1e-6 * 100 * C * E_6S_CM * square / (2 * C**2),
        "heat radiation": -0.0002,
    }
    return widths, shifts


def main():
    widths, shifts = sizes()
    fig, ax = plt.subplots(figsize=(0.8 * WIDTH, 3.3), layout="constrained")
    rows = [(name, v, BLUE) for name, v in widths.items()] + [None] + [(n, v, ORANGE) for n, v in shifts.items()]
    for i, row in enumerate(rows):
        if row:
            _, value, color = row
            ax.plot([1e-4, abs(value)], [-i, -i], color=FAINT, lw=0.8, zorder=0)
            ax.semilogx(abs(value), -i, "o", color=color, mfc="white" if value < 0 else color, ms=5)
            words = f"{value:.2f} MHz" if abs(value) >= 0.0995 else f"{1e3 * value:.2g} kHz"
            ax.text(1.4 * abs(value), -i, words.replace("-", "−"), va="center", color=INK, size=7)
    ax.set_yticks([-i for i, row in enumerate(rows) if row], [row[0].strip() for row in rows if row])
    ax.text(60, -5, "width", color=BLUE, ha="right"), ax.text(60, -12, "displacement", color=ORANGE, ha="right")
    ax.set(xlim=(1e-4, 80), ylim=(-len(rows) + 0.4, 0.6), xlabel="size on the axis of the transition (MHz)")
    save(fig, "sizes")
    print({name: round(v, 4) for name, v in (widths | shifts).items()})


if __name__ == "__main__":
    main()
