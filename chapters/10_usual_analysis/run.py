"""Chapter 10. Line-center analysis. Writes images/usual_analysis.png and the tables."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import least_squares
from scipy.special import voigt_profile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.model import COMPLETE, Line, Setting, curves  # noqa: E402
from rb5s6s.reference import (  # noqa: E402
    COUNT,
    LABORATORIES,
    SAMPLES,
    STABILITY,
    STEP,
    X,
    length_effect,
    volts,
    widths,
)
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import at  # noqa: E402
from rb5s6s.style import BLUE, LIGHT, MUTED, ORANGE, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise, sweeps  # noqa: E402

THIN = COMPLETE.with_(length=0.0)  # atoms in a thin slice at the focus
PARTS = np.array([1, 3, 5, 7, 9]) / 9  # powers of a series over the highest one, as in 2025


def center(nu, signal, noise=1.0):
    """Center of a symmetric profile with Lorentzian and Gaussian width, height and a straight background."""
    top = signal.max()

    def shape(p):
        profile = voigt_profile(nu - p[0], abs(p[1]) + 1e-6, abs(p[2]) + 1e-6)
        design = np.column_stack([profile, np.ones(nu.size), nu]) / np.broadcast_to(noise, nu.shape)[:, None]
        target = signal / top / noise
        return design @ np.linalg.lstsq(design, target, rcond=None)[0] - target

    fit = least_squares(shape, [nu[signal.argmax()], 0.7, 2.0], x_scale=[0.1, 0.5, 0.5], xtol=1e-12, ftol=1e-14)
    return fit.x[0], np.sqrt(np.linalg.inv(fit.jac.T @ fit.jac)[0, 0]) * top


def series(setting, powers, count=COUNT):
    """Centers of the lines of a power series and their errors, with the scatter of the laser."""
    out = []
    for power in powers:
        line = Line(setting.with_(power=power))
        nu, signal, noise = sweeps(line, 1, X, volts(setting), Noise(), None, **widths(setting.temperature))[0]
        scale = signal.max()
        found, error = center(nu, signal, noise / scale / (count * SAMPLES * STEP) ** 0.5)
        out.append((found, np.hypot(error / scale, STABILITY / count**0.5)))
    return np.array(out).T


def straight(powers, centers, errors):
    """Slope and value at zero power of a straight line, with their errors."""
    design = np.column_stack([powers, np.ones(len(powers))]) / errors[:, None]
    covariance = np.linalg.inv(design.T @ design)
    return covariance @ design.T @ (centers / errors), np.sqrt(np.diag(covariance))


def factor(setting, top):
    """Result of the line-center analysis over the true polarizability, if the center is taken as 2/3 of the light
    shift."""
    powers = top * PARTS
    (slope, zero), errors = straight(powers, *series(setting, powers))
    unit = 2 / 3 * setting.shift / setting.power
    return slope / unit, zero, errors[0] / unit


def weak_factor(shift_over_b, waist):
    """The same for one line in the weak-field limit, all samples alike."""
    s = Setting(waist=waist, strong=False)
    alpha = shift_over_b * s.transit / s.shift
    half = 3.0 * (3.5 + 2 * s.transit)
    nu = np.linspace(-half, half, 401)
    line = at(curves(s, alpha=alpha)["line"], nu)
    return center(nu, line)[0] / (2 / 3 * alpha * s.shift)


def draw(tops, factors, chart):
    fig, (p, q, r, s) = plt.subplots(1, 4, figsize=(WIDTH, 2.35), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05)
    q.axhline(0, color=MUTED, lw=0.6)
    for top, color in ((0.225, BLUE), (0.5, DARK)):
        powers = top * PARTS
        centers, errors = series(COMPLETE, powers)
        (slope, zero), _ = straight(powers, centers, errors)
        x = np.array([0, top])
        p.plot(1e3 * x, zero + slope * x, color=color, lw=1.0)
        p.plot(1e3 * powers, centers, "o", color=color, mfc="white", ms=3.5)
        rest = 1e3 * (centers - zero - slope * powers)
        q.plot(1e3 * powers, rest, "o-", color=color, mfc="white", ms=3.5, lw=1.0)
    p.text(250, 0.33, "225 mW", color=BLUE)
    p.text(330, 0.9, "500 mW", color=DARK, ha="right")
    for name, color, y in (("thin slice", MUTED, 0.99), ("3.4 mm", BLUE, 0.905)):
        r.plot(1e3 * tops, factors[name], color=color)
        r.text(480, y, name, color=color, ha="right", va="center")
    for (waist, values), color in zip(chart.items(), (LIGHT, ORANGE, BLUE, MUTED)):
        s.plot(SHIFTS[: len(values)], values, color=color, label=f"{1e6 * waist:.0f} µm")
    s.legend(loc="lower right", handlelength=1.2, borderpad=0, labelspacing=0.25)
    p.set(xlim=(0, 520), ylim=(0, 1.15), xlabel="power (mW)", ylabel="line center (MHz)")
    q.set(xlim=(0, 520), ylim=(-7, 7), xlabel="power (mW)", ylabel="center − regression (kHz)")
    r.set(xlim=(0, 500), ylim=(0.8, 1.0), xlabel="highest power (mW)", ylabel="result / true value")
    s.set(xlim=(0, 6), ylim=(0.92, 1.0), xlabel="light shift $S_0$ / b", ylabel="fitted center / mean of the line")
    for ax in (r, s):
        ax.set_yticks(np.arange(*((0.8, 1.01, 0.05) if ax is r else (0.92, 1.01, 0.02))))
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    save(fig, HERE / "images" / "usual_analysis.png")


DARK = "#123f7a"
SHIFTS = np.linspace(0.05, 6, 16)
WAISTS = (22e-6, 30e-6, 43e-6, 80e-6)


def main():
    tops = np.array([0.03, 0.075, 0.125, 0.175, 0.225, 0.3, 0.4, 0.5])
    found = {name: [factor(s, top) for top in tops] for name, s in (("thin slice", THIN), ("3.4 mm", COMPLETE))}
    reach = {w: 7.9 / Setting(waist=w).transit for w in WAISTS}  # the table ends at a light shift of 8 MHz
    chart = {w: [weak_factor(x, w) for x in SHIFTS if x < reach[w]] for w in WAISTS}
    draw(tops, {name: [f[0] for f in v] for name, v in found.items()}, chart)
    rows = [
        {"highest_power_mW": round(1e3 * t)} | {n: round(found[n][i][0], 4) for n in found} for i, t in enumerate(tops)
    ]
    write_rows(HERE / "results" / "factor.csv", rows)
    rows = [
        {"shift_over_b": round(x, 3)}
        | {f"{1e6 * w:.0f}_um": round(chart[w][i], 4) if i < len(chart[w]) else "" for w in WAISTS}
        for i, x in enumerate(SHIFTS)
    ]
    write_rows(HERE / "results" / "chart.csv", rows)
    here, strong = found["3.4 mm"][4], found["3.4 mm"][-1]
    others = np.hypot(here[2] / here[0], length_effect())  # noise of the sweeps and the detected length
    write_numbers(
        HERE,
        {
            "low power": f"{weak_factor(0.05, 43e-6):.3f}",
            "factor at 225 mW": f"{here[0]:.2f}",
            "factor at 500 mW": f"{strong[0]:.2f}",
            "thin slice at 225 mW": f"{found['thin slice'][4][0]:.2f}",
            "zero at 225 mW": f"{1e3 * here[1]:.0f} kHz",
            "zero at 500 mW": f"{1e3 * strong[1]:.0f} kHz",
            "statistical error": f"{100 * here[2] / here[0]:.1f}%",
            "length": f"{100 * length_effect():.1f}%",
            "error, average laboratory": f"{100 * np.hypot(others, LABORATORIES['average']):.1f}%",
            "error, good laboratory": f"{100 * np.hypot(others, LABORATORIES['very good']):.1f}%",
        },
    )


if __name__ == "__main__":
    main()
