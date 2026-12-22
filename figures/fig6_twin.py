"""Fig. 6. The digital twin: test of the analysis, effect of a wrong waist, and forecast of the next campaign."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, GREEN, INK, MUTED, ORANGE, WIDTH, letter, save

from rb5s6s.collisions import self_broadening
from rb5s6s.tables import read_table


def strip(ax, x, values, color, rng, width):
    """The single campaigns as dots, with their mean and standard deviation beside them."""
    ax.plot(x + width * rng.uniform(-1.45, -0.45, values.size), values, ".", ms=2.4, color=color, alpha=0.45, mew=0)
    ax.errorbar(x, values.mean(), values.std(ddof=1), fmt="o", color=color, mec="white", mew=0.5, ms=4.5, lw=1.2)


def main():
    recovery, forecast = read_table("twin_recovery"), read_table("campaign_forecast")
    rng = np.random.default_rng(1)
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(WIDTH, 2.6), width_ratios=(1, 1.05, 1.25), layout="constrained")
    fig.get_layout_engine().set(wspace=0.06)

    def recovered(injected, waist, offset):
        return np.array(
            [
                r["beta_khz"]
                for r in recovery
                if (r["injected_khz"], r["assumed_waist_um"], r["offset"]) == (injected, waist, offset)
            ]
        )

    a.plot([-2, 13], [-2, 13], color=MUTED, lw=0.8)
    for injected in (0.0, 3.5, 7.0, 10.5):
        strip(a, injected, recovered(injected, 43, "yes"), BLUE, rng, 0.9)
    a.set(
        xlim=(-1.5, 12.5),
        ylim=(-3, 13.5),
        xticks=(0, 3.5, 7, 10.5),
        yticks=(0, 3.5, 7, 10.5),
        xlabel="injected (kHz per 10$^{12}$ cm$^{-3}$)",
        ylabel="recovered (kHz per 10$^{12}$ cm$^{-3}$)",
    )

    b.axhline(3.5, color=MUTED, lw=0.8)
    b.text(4.42, 3.62, "injected", ha="right", va="bottom", color=INK, size=7.5)
    for i, (waist, offset, color) in enumerate(
        ((41, "yes", BLUE), (43, "yes", BLUE), (45, "yes", BLUE), (41, "no", ORANGE), (45, "no", ORANGE))
    ):
        strip(b, i, recovered(3.5, waist, offset), color, rng, 0.3)
    b.set(
        xlim=(-0.65, 4.45),
        ylim=(-0.8, 7.6),
        xticks=range(5),
        xticklabels=("41", "43", "45", "41", "45"),
        xlabel="waist used in the fit (µm)",
        ylabel="recovered (kHz per 10$^{12}$ cm$^{-3}$)",
    )
    b.text(0.9, 7.35, "offset free", color=BLUE, ha="center", va="top")
    b.text(3.4, 7.35, "offset zero", color=ORANGE, ha="center", va="top")

    for design, color, text, place in (
        ("as in 2025", MUTED, "calibration of 2025", (640, 0.94)),
        (
            "frequency scale in every sweep and measured waist",
            BLUE,
            "frequency scale in every\nsweep, measured waist",
            (640, 0.6),
        ),
        ("and vapor density from absorption", GREEN, "and vapor density\nfrom absorption", (640, 0.285)),
    ):
        rows = [r for r in forecast if r["design"] == design]
        n, total = (np.array([r[k] for r in rows]) for k in ("sweeps_per_condition", "total_khz"))
        c.plot(n, total, "o-", color=color, mec="white", mew=0.5)
        c.text(*place, text, color=INK if color == MUTED else color, ha="right", va="center", linespacing=1.1)
    theory = self_broadening(130.0)["error"]
    c.axhline(theory, color=INK, lw=0.8, ls=(0, (4, 3)))
    c.text(640, theory + 0.012, "error of the theory", ha="right", va="bottom")
    c.set(
        xscale="log",
        xlim=(4, 700),
        ylim=(0, 1.1),
        xticks=(5, 20, 100, 500),
        xticklabels=("5", "20", "100", "500"),
        xlabel="sweeps per condition",
        ylabel="standard error of the coefficient\n(kHz per 10$^{12}$ cm$^{-3}$)",
    )
    c.minorticks_off()
    for ax, name in zip((a, b, c), "abc"):
        letter(ax, name)
    save(fig, "fig6_twin")


if __name__ == "__main__":
    main()
