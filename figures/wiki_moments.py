"""The weights that make the first three moments of a line, and the third moment against the light shift."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, GREEN, INK, ORANGE, WIDTH, letter, save

from rb5s6s.model import Line, Setting

HALF = 6.0  # MHz, half width of the window
X, W = np.polynomial.legendre.leggauss(200)


def moments(line, center, **quantities):
    """Mean, variance and third central moment of a line in the window around `center`."""
    nu = center + HALF * X
    weight = W * line.evaluate(nu, ["line"], **quantities)["line"]
    weight = weight / weight.sum()
    mean = weight @ nu
    return mean, weight @ (nu - mean) ** 2, weight @ (nu - mean) ** 3


def main():
    line = Line(Setting(power=0.225))
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.6), width_ratios=(1.25, 1), layout="constrained")
    nu = np.linspace(-9, 9, 500)
    signal = line.evaluate(nu, ["line"])["line"]
    inside = np.abs(nu - 0.5) < HALF
    a.fill_between(nu[inside], signal[inside] / signal.max(), color=BLUE, alpha=0.18, lw=0)
    a.plot(nu, signal / signal.max(), color=INK)
    x = (nu[inside] - 0.5) / HALF
    for order, color, name in ((1, BLUE, "first"), (2, GREEN, "second"), (3, ORANGE, "third")):
        a.plot(nu[inside], x**order, color=color, lw=1.0, label=name)
    a.legend(loc="lower right", title="weight of the moment", handlelength=1.2, borderpad=0)
    alpha = np.linspace(0, 4, 21)
    third = []
    for value in alpha:
        center = moments(line, 0.0, alpha=value)[0]
        for _ in range(8):  # the window follows the mean
            center = moments(line, center, alpha=value)[0]
        third.append(moments(line, center, alpha=value)[2])
    b.plot(alpha * line.setting.shift, third, color=ORANGE)
    a.set(xlim=(-9, 9), xlabel="detuning (MHz)", ylabel="signal, weights")
    b.set(xlim=(0, 3.2), ylim=(0, None), xlabel="light shift at the focus (MHz)", ylabel="third moment (MHz³)")
    letter(a, "a")
    letter(b, "b")
    save(fig, "wiki_moments")


if __name__ == "__main__":
    main()
