"""Fig. 4. What the spectra constrain: the change of the line with each parameter, and the fit of the waist."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, GREEN, MUTED, ORANGE, VIOLET, WIDTH, letter, save

from rb5s6s.line import GRID, Lines
from rb5s6s.noise import noise
from rb5s6s.tables import read_table

HEIGHT, NOISE = 4.2, (2.1e-4, 9e-4)  # V, of the line of Fig. 2a
COLLISIONAL, LASER = 0.22, 0.41  # MHz
SHIFT = 1.0  # MHz, light shift at the center of the focus. An illustration
NAMES = {
    "waist": ("beam waist", BLUE),
    "collisional": ("collisional width", ORANGE),
    "laser": ("laser linewidth", GREEN),
    "shift": ("light shift", VIOLET),
}


def changes(nu):
    """Change of the line with each parameter, after the height, center and background are fitted again.

    A fit can only see this part, because these four are free in every sweep. The curves are divided by the noise.
    """
    lines, near = Lines(), Lines(42.5e-6)
    line = lines(130, 85)
    profile, d_collisional, d_laser2, d_nu = line.derivatives(COLLISIONAL, LASER**2)
    # A smaller waist, more collisions and a broader laser all broaden the line.
    raw = {
        "waist": near(130, 85).profile(COLLISIONAL, LASER) - profile,
        "collisional": d_collisional,
        "laser": d_laser2,
        "shift": lines(130, 85, light_shift=SHIFT).profile(COLLISIONAL, LASER) - profile,
    }
    weight = 1.0 / noise(HEIGHT * profile / profile.max(), NOISE)
    free = np.column_stack([np.interp(nu, GRID, c * weight) for c in (profile, d_nu, np.ones_like(GRID), GRID)])
    q, _ = np.linalg.qr(free)
    out = {}
    for name, curve in raw.items():
        c = np.interp(nu, GRID, curve * weight)
        c = c - q @ (q.T @ c)
        out[name] = c / np.abs(c).max()
    return out


def main():
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.6), width_ratios=(1.35, 1.0), layout="constrained")
    fig.get_layout_engine().set(wspace=0.06)

    nu = GRID[np.abs(GRID) <= 18.0][::4]
    curves = changes(nu)
    for name, (label, color) in NAMES.items():
        a.plot(nu, curves[name], color=color, label=label, lw=1.3, ls=(0, (4, 1.5)) if name == "shift" else "-")
    a.axhline(0, color=MUTED, lw=0.6, zorder=0)
    a.set(
        xlim=(-18, 18),
        ylim=(-1.1, 1.1),
        xticks=(-10, 0, 10),
        yticks=(-1, 0, 1),
        xlabel="detuning (MHz)",
        ylabel="change of the line (scaled)",
    )
    a.legend(loc="lower right", handletextpad=0.5, borderaxespad=0.1)

    rows = read_table("self_broadening")
    for name, color, text, place in (
        ("with offset", BLUE, "offset free", (45.35, 12)),
        ("without offset", ORANGE, "offset zero", (43.95, 52)),
    ):
        x, y = np.array([(r["waist_um"], r["chi2"]) for r in rows if r["analysis"] == name]).T
        curve = np.polynomial.Polynomial.fit(x, y, 3)
        fine = np.linspace(41, 46, 200)
        b.plot(fine, curve(fine) - curve(fine).min(), color=color)
        b.plot(x, y - curve(fine).min(), "o", color=color, mec="white", mew=0.5)
        b.text(*place, text, color=color, ha="center")
        print(name, "minimum at", round(fine[curve(fine).argmin()], 2))
    b.set(
        xlim=(40.7, 46.3),
        ylim=(-4, 95),
        xticks=range(41, 47),
        xlabel="waist used in the fit (µm)",
        ylabel="χ² above its minimum",
    )
    names = list(NAMES)
    print(
        {
            (i, j): round(
                float(abs(curves[i] @ curves[j]) / np.sqrt((curves[i] @ curves[i]) * (curves[j] @ curves[j]))), 2
            )
            for n, i in enumerate(names)
            for j in names[n + 1 :]
        }
    )
    letter(a, "a")
    letter(b, "b")
    save(fig, "fig4_identifiability")


if __name__ == "__main__":
    main()
