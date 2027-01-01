"""A sweep with the modulator on, the linearity of the sweep, and the sweep rates. Needs the raw traces."""

import matplotlib.pyplot as plt
import numpy as np
from style import BLUE, COLOR, INK, MARKER, MUTED, ORDER, WIDTH, letter, peak_label, save

from rb5s6s.calibration import comb, fit_comb
from rb5s6s.constants import MODULATION_MHZ
from rb5s6s.noise import noise_model
from rb5s6s.tables import read_table
from rb5s6s.traces import groups, load_trace

SWEEP = "rulers_p/4192nm_T130C_P225mWi_RFon_before_r4.csv"


def main():
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(WIDTH, 2.55), width_ratios=(1.35, 0.85, 1.25), layout="constrained")
    fig.get_layout_engine().set(wspace=0.05)

    rows = next(rows for rows in groups("calibration").values() if any(r["file"] == SWEEP for r in rows))
    traces = [load_trace(r) for r in rows]
    t, v = traces[[r["file"] for r in rows].index(SWEEP)]
    fit = fit_comb(t, v, noise_model([v for _, v in traces]))
    model = comb(t, fit["center_ms"], fit["spacing_ms"], fit["width_ms"]) @ fit["heights"]
    start = t[0]
    a.plot(t - start, v, ".", ms=1.4, color=BLUE, alpha=0.5, rasterized=True)
    a.plot(t - start, model, color=INK, lw=1.0)
    first, second = (fit["center_ms"] + k * fit["spacing_ms"] - start for k in (0, 1))
    y = 1.06 * v.max()
    a.annotate(
        "",
        (first, y),
        (second, y),
        arrowprops={
            "arrowstyle": "<|-|>,head_width=0.15,head_length=0.3",
            "color": INK,
            "lw": 0.9,
            "shrinkA": 0,
            "shrinkB": 0,
        },
    )
    a.text(
        0.5 * (first + second),
        1.09 * v.max(),
        f"laser {0.5 * MODULATION_MHZ:g} MHz\ntwo photons {MODULATION_MHZ:g} MHz",
        ha="center",
        va="bottom",
        linespacing=1.15,
    )
    a.set(xlim=(0, t[-1] - start), ylim=(-0.03 * v.max(), 1.36 * v.max()), xlabel="time (ms)", ylabel="signal (V)")

    line = read_table("sweep_linearity")
    x, d, e = (np.array([r[k] for r in line]) for k in ("time_ms", "deviation_mhz", "error_mhz"))
    b.axhline(0, color=MUTED, lw=0.6)
    b.errorbar(x, 1e3 * d, 1e3 * e, fmt="o", color=BLUE, mec="white", mew=0.5, lw=1.0)
    b.set(xlim=(0, 1000), ylim=(-180, 60), xlabel="time (ms)", ylabel="deviation from a\nlinear sweep (kHz)")

    position = 0
    for series, temperatures in (("power", (130,)), ("temperature", (110, 90, 70))):
        for temperature in temperatures:
            block = [
                r for r in read_table("sweep_rates") if r["series"] == series and r["temperature_C"] == temperature
            ]
            for i, peak in enumerate(ORDER):
                r = next(r for r in block if r["peak"] == float(peak))
                rate = 1e3 * r["rate_mhz_per_ms"]
                c.errorbar(
                    position + 0.18 * (i - 1.5),
                    rate,
                    rate * r["relative_error"],
                    fmt=MARKER[peak],
                    color=COLOR[peak],
                    ms=4.2,
                    mec="white",
                    mew=0.5,
                    lw=1.0,
                    label=peak_label(peak) if position == 0 else None,
                )
            position += 1
    c.set(
        xlim=(-0.5, 3.5),
        ylim=(82.6, 88.4),
        xticks=range(4),
        xticklabels=("130", "110", "90", "70"),
        xlabel="temperature (°C)",
        ylabel="sweep rate,\ntransition axis (MHz/s)",
    )
    c.legend(loc="upper center", ncols=2, columnspacing=0.8, handletextpad=0.2, borderaxespad=0.1, fontsize=7)
    for ax, name in zip((a, b, c), "abc"):
        letter(ax, name)
    save(fig, "calibration")


if __name__ == "__main__":
    main()
