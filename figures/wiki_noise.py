"""Noise of a sweep, and the error bar of a width with the other parameters held or fitted again."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, INK, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.campaign import fit_campaign
from rb5s6s.twin import Truth, settings_2025, simulate

KEY = ("4192", 130, 225)


def main():
    settings = [s for s in settings_2025() if s.key == KEY]
    truth = Truth()
    fit = fit_campaign(simulate(settings, truth, np.random.default_rng(4)), truth.lines)
    sweep = fit.traces[KEY, 0]
    x, rest = sweep["detuning"], sweep["signal"] - sweep["model"]
    sigma = np.abs(rest / sweep["residuals"])

    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.6), width_ratios=(1.25, 1), layout="constrained")
    a.plot(x, 1e3 * rest, ".", color=BLUE, ms=1.8)
    order = np.argsort(x)
    for sign in (-1, 1):
        a.plot(x[order], sign * 1e3 * sigma[order], color=INK, lw=1.0)
    a.set(xlim=(-20, 20), xlabel="detuning (MHz)", ylabel="sweep − line (mV)")
    a.text(6.5, 135, "standard deviation\nof the noise", color=INK, linespacing=1.1)

    name = ("collisional", KEY)
    i = fit.names.index(name)
    fitted = np.sqrt(fit.covariance[i, i])
    used = np.flatnonzero(np.diag(fit.covariance) > 0)
    held = np.linalg.inv(fit.covariance[np.ix_(used, used)])[list(used).index(i), list(used).index(i)] ** -0.5
    d = np.linspace(-0.09, 0.09, 200)
    for error, color, words, at in (
        (held, ORANGE, "others\nfixed", (0.036, 6.6)),
        (fitted, BLUE, "others\nfitted again", (0.058, 2.3)),
    ):
        b.plot(fit[name] + d, (d / error) ** 2, color=color)
        b.text(fit[name] + at[0], at[1], words, color=color, linespacing=1.1)
        b.plot([fit[name] - error, fit[name] + error], [1, 1], "o", color=color, ms=4)
    b.axhline(1.0, color=MUTED, lw=0.8, ls=(0, (4, 2)))
    b.set(xlabel="collisional width (MHz)", ylabel="χ² − smallest χ²")
    b.set(ylim=(0, 9), xlim=(fit[name] - 0.09, fit[name] + 0.11))
    letter(a, "a")
    letter(b, "b")
    save(fig, "wiki_noise")
    print(f"error {fitted:.4f} MHz, with the others held {held:.4f} MHz")
    print(f"noise {1e3 * sigma.min():.0f} to {1e3 * sigma.max():.0f} mV")


if __name__ == "__main__":
    main()
