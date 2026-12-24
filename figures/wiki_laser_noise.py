"""Slow and fast noise of a laser frequency, and the line for three sizes of the slow noise."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, INK, LIGHT, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.model import Line, Setting

LINE = Line(Setting(strong=False))


def frequency(rng, n=4000, seconds=0.4):
    """Laser frequency in MHz against the time in s: a slow part that remembers its value for 20 ms, and a fast one."""
    step = seconds / n
    slow = np.zeros(n)
    keep = np.exp(-step / 0.02)
    for i in range(1, n):
        slow[i] = keep * slow[i - 1] + np.sqrt(1 - keep**2) * 0.37 * rng.normal()
    return np.arange(n) * step, slow, slow + 0.12 * rng.normal(size=n)


def main():
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.6), width_ratios=(1.25, 1), layout="constrained")
    t, slow, both = frequency(np.random.default_rng(3))
    a.plot(1e3 * t, both, color=LIGHT, lw=0.4, alpha=0.6)
    a.plot(1e3 * t, slow, color=INK, lw=1.0)
    nu = np.linspace(-9, 9, 400)
    for sigma, color in ((0.0, MUTED), (0.37, BLUE), (1.5, ORANGE)):
        b.plot(nu, LINE.evaluate(nu, ["line"], alpha=0.0, sigma2=sigma**2)["line"], color=color, label=f"{sigma:g} MHz")
    b.legend(loc="upper right", title="slow noise (rms)", handlelength=1.2, borderpad=0)
    b.set_yticks([])
    a.set(xlim=(0, 400), xlabel="time (ms)", ylabel="laser frequency (MHz)")
    b.set(xlim=(-9, 9), ylim=(0, None), xlabel="detuning (MHz)", ylabel="signal")
    letter(a, "a")
    letter(b, "b")
    save(fig, "wiki_laser_noise")


if __name__ == "__main__":
    main()
