"""The self-broadening coefficient for other choices of the analysis, and the contributions to its uncertainty."""

import matplotlib.pyplot as plt
from style import BLUE, INK, MUTED, WIDTH, letter, save

from rb5s6s.collisions import self_broadening
from rb5s6s.tables import read_table

GROUPS = (
    (
        "fit",
        (
            "exact frequency axis",
            "fit within ±14 MHz",
            "fit within ±24 MHz",
            "one laser linewidth for all",
            "mean of 100 resamplings of the sweeps",
        ),
    ),
    (
        "line model",
        (
            "with the calculated light shift",
            "ideal Gaussian beam of 40.5 µm",
            "collected length 2 mm shorter",
            "collected length 2 mm longer",
        ),
    ),
    ("data used", ("without 70 °C", "without 90 °C", "without 110 °C", "only 225 mW", "only ⁸⁵Rb", "only ⁸⁷Rb")),
    ("vapor density", ("vapor 2 °C warmer", "vapor pressure of Nesmeyanov")),
)
NAMES = {
    "only ⁸⁵Rb": "only $^{85}$Rb",
    "only ⁸⁷Rb": "only $^{87}$Rb",
    "mean of 100 resamplings of the sweeps": "mean of 100 resamplings",
}


def main():
    rows = {(r["analysis"], r["waist_um"]): r for r in read_table("self_broadening")}
    budget = {r["contribution"]: r["khz"] for r in read_table("self_broadening_errors")}
    center, theory = rows["with offset", 43], self_broadening(130.0)
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 3.6), width_ratios=(1.5, 1), layout="constrained")
    fig.get_layout_engine().set(wspace=0.08)

    a.axvspan(theory["value"] - theory["error"], theory["value"] + theory["error"], color=MUTED, alpha=0.22, lw=0)
    a.axvline(center["beta_khz"], color=MUTED, lw=0.7)
    y, ticks, labels = 0.0, [0.0], ["reference analysis"]
    a.errorbar(
        center["beta_khz"], 0, xerr=center["beta_err_khz"], fmt="o", color=INK, ms=5.5, mec="white", mew=0.5, lw=1.4
    )
    for group, names in GROUPS:
        y -= 0.55
        a.text(9.05, y - 1.0, group, ha="right", va="center", color=MUTED, style="italic")
        for name in names:
            y -= 1.0
            r = rows[name, 43]
            a.errorbar(r["beta_khz"], y, xerr=r["beta_err_khz"], fmt="o", color=BLUE, mec="white", mew=0.5, lw=1.0)
            ticks.append(y)
            labels.append(NAMES.get(name, name).replace("collected", "detected"))
    a.text(theory["value"], 0.95, "theory", ha="center", va="bottom")
    a.set(
        xlim=(2.6, 9.1),
        ylim=(y - 0.7, 0.9),
        yticks=ticks,
        yticklabels=labels,
        xlabel="coefficient (kHz per 10$^{12}$ cm$^{-3}$)",
    )
    a.tick_params(axis="y", length=0)
    a.spines["left"].set_visible(False)

    names = {
        "fit (noise and frequency axis)": "fit",
        "vapor density": "vapor density",
        "waist, 1 µm": "waist, ±1 µm",
        "light shift, calculated": "light shift",
        "collected length, 2 mm": "detected length, ±2 mm",
        "total": "total",
    }
    for i, (key, name) in enumerate(names.items()):
        b.barh(-i, budget[key], height=0.55, color=INK if key == "total" else BLUE, lw=0)
        b.text(budget[key] + 0.02, -i, f"{budget[key]:.2f}", va="center")
    b.set(
        yticks=[-i for i in range(len(names))],
        yticklabels=list(names.values()),
        xlim=(0, 1.3),
        ylim=(-len(names) + 0.4, 0.6),
        xlabel="uncertainty (kHz per 10$^{12}$ cm$^{-3}$)",
    )
    b.tick_params(axis="y", length=0)
    b.spines["left"].set_visible(False)
    letter(a, "a", x=-0.42)
    letter(b, "b", x=-0.5)
    save(fig, "robustness")


if __name__ == "__main__":
    main()
