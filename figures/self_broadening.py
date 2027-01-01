"""Fig. 5. Collisional width against the density of the vapor, and the self-broadening coefficient."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, COLOR, INK, MARKER, MUTED, ORANGE, ORDER, WIDTH, letter, peak_label, save

from rb5s6s.collisions import self_broadening
from rb5s6s.tables import read_table


def mean_width(rows):
    """Weighted mean of the collisional widths over the drive powers, in kHz, and its error.

    The noise averages out over the powers. The error of the frequency axis is common to them and does not.
    """
    width, error, noise = (
        1e3 * np.array([r[k] for r in rows])
        for k in ("collisional_mhz", "collisional_err_mhz", "collisional_err_noise_mhz")
    )
    weight = noise**-2
    axis = np.median(np.maximum(error**2 - noise**2, 0.0))
    return np.sum(weight * width) / np.sum(weight), np.sqrt(1.0 / np.sum(weight) + axis)


def main():
    widths, analyses = read_table("line_fits"), read_table("self_broadening")
    fit = next(r for r in analyses if r["analysis"] == "with offset" and r["waist_um"] == 43)
    theory = self_broadening(130.0)
    densities = {r["temperature_C"]: r["density_1e12_cm3"] for r in widths}
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 2.75), width_ratios=(1.3, 1), layout="constrained")
    fig.get_layout_engine().set(wspace=0.06)

    n = np.linspace(0, 40, 50)
    a.plot(n, fit["offset_khz"] + fit["beta_khz"] * n, color=INK, lw=1.2, zorder=1)
    for i, peak in enumerate(ORDER):
        points = [
            (
                density + 0.5 * (i - 1.5),
                *mean_width([r for r in widths if (r["peak"], r["temperature_C"]) == (float(peak), t)]),
            )
            for t, density in densities.items()
        ]
        x, y, error = np.array(points).T
        a.errorbar(
            x,
            y,
            error,
            fmt=MARKER[peak],
            color=COLOR[peak],
            ms=4.5,
            lw=1.0,
            mec="white",
            mew=0.5,
            label=peak_label(peak),
        )
    a.set(
        xlim=(-1.5, 40),
        ylim=(-260, 360),
        xlabel="density of the vapor (10$^{12}$ cm$^{-3}$)",
        ylabel="collisional width (kHz)",
    )
    a.legend(loc="lower right", ncols=2, columnspacing=1.2, handletextpad=0.3)
    top = a.secondary_xaxis("top")
    top.set_xticks(list(densities.values()), [f"{t:.0f}" for t in densities])
    top.set_xlabel("temperature (°C)")
    top.spines["top"].set_visible(False)

    b.axhspan(theory["value"] - theory["error"], theory["value"] + theory["error"], color=MUTED, alpha=0.22, lw=0)
    b.text(46.15, theory["value"], "theory", ha="right", va="center", color=INK)
    for name, color, place, text in (
        ("with offset", BLUE, (41.75, 7.75), "width at zero\ndensity free"),
        ("without offset", ORANGE, (43.35, 8.95), "width at zero\ndensity fixed\nat zero"),
    ):
        rows = [r for r in analyses if r["analysis"] == name]
        x, y, e = (np.array([r[k] for r in rows]) for k in ("waist_um", "beta_khz", "beta_err_khz"))
        b.fill_between(x, y - e, y + e, color=color, alpha=0.2, lw=0)
        b.plot(x, y, "o-", color=color, mec="white", mew=0.5)
        b.text(*place, text, color=color, ha="center", va="center")
    b.annotate(
        "",
        (42, 0.55),
        (44, 0.55),
        arrowprops={"arrowstyle": "|-|,widthA=0.25,widthB=0.25", "color": INK, "lw": 0.9, "shrinkA": 0, "shrinkB": 0},
    )
    b.text(43, 0.75, "assumed waist", ha="center", va="bottom")
    b.set(
        xlim=(40.8, 46.2),
        ylim=(0, 10),
        xlabel="waist used in the fit (µm)",
        ylabel="self-broadening coefficient\n(kHz per 10$^{12}$ cm$^{-3}$)",
    )
    letter(a, "a", x=-0.14)
    letter(b, "b")
    save(fig, "self_broadening")


if __name__ == "__main__":
    main()
