"""Injection-recovery test: deviations from the injected value in units of the reported error, and the coverage."""

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import norm
from style import BLUE, INK, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.tables import read_table


def deviations(waists, offset, injected=None):
    """(recovered - injected) / reported error of the simulated campaigns that were fitted in the given way."""
    return np.array(
        [
            (r["beta_khz"] - r["injected_khz"]) / r["beta_err_khz"]
            for r in read_table("twin_recovery")
            if r["assumed_waist_um"] in waists and r["offset"] == offset and injected in (None, r["injected_khz"])
        ]
    )


def main():
    right, wrong = deviations((43,), "yes"), {w: deviations((w,), "no") for w in (41, 45)}
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(WIDTH, 2.35), layout="constrained")
    fig.get_layout_engine().set(wspace=0.06)

    x = np.linspace(-5, 5, 400)
    bins = np.arange(-4, 4.01, 0.5)
    a.hist(right, bins, density=True, color=BLUE, alpha=0.45, lw=0)
    a.plot(x, norm.pdf(x), color=INK, lw=1.2)
    a.set(xlim=(-4, 4), ylim=(0, 0.55), yticks=(0, 0.2, 0.4), ylabel="density of the campaigns")
    a.text(0, 0.545, f"correct waist, {right.size} campaigns", ha="center", va="top", size=7.5)

    k = np.linspace(0, 3, 61)
    expected = 2 * norm.cdf(k) - 1
    error = np.sqrt(expected * (1 - expected) / right.size)
    b.fill_between(k, expected - error, expected + error, color=MUTED, alpha=0.25, lw=0)
    b.plot(k, expected, color=INK, lw=1.2)
    marks = np.arange(0.5, 3.01, 0.5)
    b.plot(marks, [np.mean(np.abs(right) < m) for m in marks], "o", color=BLUE, mec="white", mew=0.5, ms=5)
    b.set(
        xlim=(0, 3.1),
        ylim=(0, 1.05),
        yticks=(0, 0.5, 1),
        xlabel="half width of the interval (standard uncertainties)",
        ylabel="fraction of intervals with\nthe injected value",
    )

    wide = np.arange(-10, 9.01, 0.5)
    for waist, color in ((41, ORANGE), (45, BLUE)):
        c.hist(wrong[waist], wide, density=True, color=color, alpha=0.45, lw=0)
        mean = wrong[waist].mean()
        c.text(mean, 0.62, f"{waist} µm", color=color, ha="center", va="top")
        print(f"assumed waist {waist}, no offset: mean {mean:+.2f}, standard deviation {wrong[waist].std(ddof=1):.2f}")
    c.plot(x, norm.pdf(x), color=INK, lw=1.2)
    c.set(xlim=(-10, 8.5), ylim=(0, 0.65), yticks=(0, 0.2, 0.4, 0.6), ylabel="density of the campaigns")
    for ax in (a, c):
        ax.set_xlabel("deviation / reported uncertainty")
    print(f"correct waist: mean {right.mean():+.3f}, standard deviation {right.std(ddof=1):.3f}, n = {right.size}")
    print("coverage", {float(m): round(float(np.mean(np.abs(right) < m)), 3) for m in (1, 2)})
    for ax, name in zip((a, b, c), "abc"):
        letter(ax, name)
    save(fig, "wiki_recovery")


if __name__ == "__main__":
    main()
