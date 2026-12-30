"""Figure of the wiki page on saturation: one atom at rest, and height and width of the line of the vapor."""

import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq
from style import BLUE, LIGHT, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.constants import GAMMA_NAT
from rb5s6s.model import Setting, curves
from rb5s6s.spectrum import at


def height_and_width(setting):
    line = curves(setting)["line"]
    nu = np.linspace(-3, 5, 1601)
    values = at(line, nu)
    top, height = nu[values.argmax()], values.max()
    right, left = (brentq(lambda x: at(line, [x])[0] - 0.5 * height, top, top + side) for side in (20, -20))
    return height, right - left


def main():
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(WIDTH, 2.3), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.05, wspace=0.06)
    nu = np.linspace(-15, 15, 601)
    for coupling, color in ((0.5, "#9cc3ef"), (1.0, BLUE), (3.0, "#123f7a")):
        s = 2 * (coupling / GAMMA_NAT) ** 2
        a.plot(nu, 0.5 * s / (1 + s + (2 * nu / GAMMA_NAT) ** 2), color=color, label=f"{coupling:g} MHz")
    a.axhline(0.5, color=MUTED, lw=0.7, ls=(0, (4, 3)))
    a.legend(loc="center left", bbox_to_anchor=(0.0, 0.62), handlelength=1.0, borderpad=0, labelspacing=0.25)
    power = np.linspace(0.01, 0.5, 26)
    strong, weak = (np.array([height_and_width(Setting(power=p, strong=v)) for p in power]) for v in (True, False))
    unit = weak[-1, 0]
    b.plot(1e3 * power, weak[:, 0] / unit, color=MUTED, ls=(0, (4, 2)))
    b.plot(1e3 * power, strong[:, 0] / unit, color=LIGHT)
    b.text(370, 0.62, "square law", color=MUTED, ha="right")
    b.text(495, 0.2, "with saturation", color=LIGHT, ha="right")
    c.plot(1e3 * power, weak[:, 1], color=MUTED, ls=(0, (4, 2)))
    c.plot(1e3 * power, strong[:, 1], color=LIGHT)
    c.text(490, 5.09, "light shift alone", color=MUTED, ha="right", va="top")
    c.text(290, 5.5, "with saturation", color=LIGHT, ha="right")
    for ax in (b, c):
        ax.axvspan(25, 225, color=ORANGE, alpha=0.1, lw=0)
    a.set(xlim=(-15, 15), ylim=(0, 0.55), xlabel="detuning (MHz)", ylabel="fraction of the time in 6S")
    b.set(xlim=(0, 500), ylim=(0, 1), xlabel="power (mW)", ylabel="height of the line")
    c.set(xlim=(0, 500), ylim=(5, 5.9), xlabel="power (mW)", ylabel="width of the line (MHz)")
    for ax, name in zip((a, b, c), "abc"):
        letter(ax, name)
    save(fig, "wiki_saturation")


if __name__ == "__main__":
    main()
