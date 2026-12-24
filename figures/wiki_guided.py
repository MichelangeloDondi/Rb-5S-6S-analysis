"""Light shifts of atoms in three geometries: a focused beam, a hollow-core fiber and a nanofiber."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle
from scipy.optimize import brentq
from scipy.special import j0, j1, jn_zeros, jvp, kv, kvp
from style import BLUE, INK, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.constants import WAIST, WAVELENGTH

CORE = 24.5e-6  # m, radius of the hollow core
FIBER, GLASS = 200e-9, 1.4506  # m, radius of the nanofiber, and the refractive index of silica at 993 nm
SHADES = LinearSegmentedColormap.from_list("light", ["#ffffff", "#f6cfca", "#e0776f"])


def focused_beam(r):
    return np.exp(-2.0 * (r / WAIST) ** 2)


def hollow_core(r):
    """Fundamental mode of a hollow core, which is zero at the wall."""
    return np.where(r < CORE, j0(jn_zeros(0, 1)[0] * r / CORE) ** 2, 0.0)


def nanofiber():
    """Intensity of the fundamental mode HE11 outside the glass, averaged over the angle (Le Kien et al. 2004)."""
    k, a, n2 = 2.0 * np.pi / WAVELENGTH, FIBER, GLASS**2

    def terms(beta):
        h, q = np.sqrt(n2 * k**2 - beta**2), np.sqrt(beta**2 - k**2)
        return h, q, kvp(1, q * a) / (q * a * kv(1, q * a))

    def excess(beta):
        h, q, outside = terms(beta)
        x, y = 1.0 / (h * a) ** 2, 1.0 / (q * a) ** 2
        root = np.sqrt(((n2 - 1) / (2 * n2) * outside) ** 2 + (beta / k) ** 2 / n2 * (x + y) ** 2)
        return j0(h * a) / (h * a * j1(h * a)) + (n2 + 1) / (2 * n2) * outside - x + root

    beta = brentq(excess, k * (1 + 1e-7), k * GLASS * (1 - 1e-7))
    h, q, outside = terms(beta)
    s = (1 / (h * a) ** 2 + 1 / (q * a) ** 2) / (jvp(1, h * a) / (h * a * j1(h * a)) + outside)
    w, f = 2 * (q / (beta * (1 - s))) ** 2, ((1 + s) / (1 - s)) ** 2
    print(f"nanofiber: effective index {beta / k:.4f}, decay length of the field {1e9 / q:.0f} nm")
    return lambda r: kv(0, q * r) ** 2 + w * kv(1, q * r) ** 2 + f * kv(2, q * r) ** 2


def distribution(intensity, inner, outer, bins):
    """Light shifts of atoms that fill the space uniformly, weighted with the two-photon signal."""
    r = np.linspace(inner, outer, 400001)
    u = intensity(r)
    u = u / u.max()
    counts = np.histogram(u, bins=bins, weights=u**2 * r)[0]
    return counts / (counts.sum() * np.diff(bins))


def main():
    outside = nanofiber()
    surface = outside(np.array([FIBER]))[0]
    cases = (
        ("focused beam", focused_beam, 0.0, 5 * WAIST, 80e-6, 1e6, "µm"),
        ("hollow-core fiber", hollow_core, 0.0, CORE, 32e-6, 1e6, "µm"),
        ("nanofiber", lambda r: outside(np.maximum(r, FIBER)) / surface, FIBER, 15 * FIBER, 700e-9, 1e9, "nm"),
    )
    bins = np.linspace(0, 1, 51)
    fig, axes = plt.subplots(2, 3, figsize=(WIDTH, 4.1), height_ratios=(1.25, 1), layout="constrained")
    for column, (name, intensity, inner, outer, view, unit, label) in enumerate(cases):
        above, below = axes[:, column]
        x = np.linspace(-view, view, 501)
        r = np.hypot(*np.meshgrid(x, x))
        image = intensity(r)
        if name == "nanofiber":
            image = np.where(r < FIBER, 0.0, image)
        edge = view * unit
        above.imshow(image, extent=(-edge, edge, -edge, edge), origin="lower", cmap=SHADES, vmin=0, vmax=1)
        if name == "hollow-core fiber":
            above.add_patch(Circle((0, 0), CORE * unit, fc="none", ec=INK, lw=1.2))
        if name == "nanofiber":
            above.add_patch(Circle((0, 0), FIBER * unit, fc="#dbe8f7", ec=INK, lw=1.2))
        above.set(title=name, xlabel=f"x ({label})", ylabel=f"y ({label})")
        for side in above.spines.values():
            side.set_visible(True)
        below.stairs(
            distribution(intensity, inner, outer, bins),
            bins,
            color=(ORANGE, BLUE, "#1baf7a")[column],
            fill=True,
            alpha=0.45,
        )
        below.plot([0, 1], [0, 2], color=MUTED, lw=0.9, ls=(0, (4, 3)))
        below.set(xlim=(0, 1), ylim=(0, 3), xticks=(0, 0.5, 1), xlabel="light shift / largest light shift")
        letter(above, "abc"[column])
        letter(below, "def"[column])
        mean = np.average(0.5 * (bins[1:] + bins[:-1]), weights=distribution(intensity, inner, outer, bins))
        print(f"{name}: mean light shift {mean:.2f} of the largest")
    axes[1, 0].set_ylabel("density of the signal")
    save(fig, "wiki_guided")


if __name__ == "__main__":
    main()
