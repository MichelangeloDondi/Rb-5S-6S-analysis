"""Fig. 2. The four hyperfine components at 130 °C and 225 mW with their fits. Needs the raw traces."""

import matplotlib.pyplot as plt
from style import COLOR, INK, MUTED, ORDER, WIDTH, letter, peak_label, save

from rb5s6s.campaign import fit_campaign, load_campaign
from rb5s6s.line import Lines
from rb5s6s.tables import read_table

TEMPERATURE, POWER, REPEAT = 130, 225, 0


def main():
    lines = Lines()
    records = load_campaign(lambda peak, temperature, power: (temperature, power) == (TEMPERATURE, POWER))
    fits = {r.key[0]: fit_campaign([r], lines).traces[r.key, REPEAT] for r in records}
    table = {
        r["peak"]: r for r in read_table("line_fits") if (r["temperature_C"], r["power_mW"]) == (TEMPERATURE, POWER)
    }

    fig, axes = plt.subplots(
        2, 4, figsize=(WIDTH, 2.8), sharex=True, sharey="row", height_ratios=(3.2, 1), layout="constrained"
    )
    fig.get_layout_engine().set(w_pad=0.03, h_pad=0.02, wspace=0.02, hspace=0.02)
    for (top, bottom), peak, name in zip(axes.T, ORDER, "abcd"):
        t = fits[peak]
        base = t["background"][0] + t["background"][1] * (t["detuning"] - t["detuning"].mean())
        height = (t["model"] - base).max()
        top.plot(
            t["detuning"], (t["signal"] - base) / height, ".", ms=1.6, color=COLOR[peak], alpha=0.55, rasterized=True
        )
        top.plot(t["detuning"], (t["model"] - base) / height, color=INK, lw=1.0)
        row = table[float(peak)]
        top.text(
            0.97,
            0.93,
            f"FWHM\n{row['total_mhz']:.2f} ± {row['total_err_mhz']:.2f}\nMHz",
            transform=top.transAxes,
            ha="right",
            va="top",
        )
        top.set_title(peak_label(peak), loc="center", pad=5)
        letter(top, name)
        bottom.axhspan(-1, 1, color=MUTED, alpha=0.15, lw=0)
        bottom.plot(t["detuning"], t["residuals"], ".", ms=1.2, color=COLOR[peak], alpha=0.7, rasterized=True)
        bottom.set(xlim=(-18, 18), ylim=(-5, 5), yticks=(-4, 0, 4), xticks=(-10, 0, 10))
    axes[0, 0].set(ylabel="fluorescence\n(peak = 1)", ylim=(-0.06, 1.12), yticks=(0, 0.5, 1))
    axes[1, 0].set_ylabel("residual / σ")
    fig.supxlabel("detuning of the two-photon transition (MHz)", size=8)
    save(fig, "fig2_spectra")


if __name__ == "__main__":
    main()
