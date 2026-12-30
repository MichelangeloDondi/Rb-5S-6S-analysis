"""Chapter 2. The light shift on the path of every atom. Writes images/single_atom.png, images/light_shift.png and the
tables of the page."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s import closed  # noqa: E402
from rb5s6s.experiment import component  # noqa: E402
from rb5s6s.joint import Condition, JointFit  # noqa: E402
from rb5s6s.model import WEAK, Line, Setting  # noqa: E402
from rb5s6s.reference import X, three_ways  # noqa: E402
from rb5s6s.report import write_numbers, write_rows  # noqa: E402
from rb5s6s.spectrum import at, moments, transform  # noqa: E402
from rb5s6s.style import BLUE, LIGHT, MUTED, ORANGE, WIDTH, letter, save  # noqa: E402
from rb5s6s.sweeps import Noise, sweeps  # noqa: E402
from rb5s6s.vapor import table  # noqa: E402

SHIFT = 3.0  # MHz, larger than in the experiment so that the eye can see it


def remainder(setting):
    """Residual of the best symmetric profile for a line with light shift, relative to its height."""
    line = Line(setting)
    x, signal, noise = sweeps(line, 1, X, 1.0 / line.curves()["line"].max(), Noise(), None)[0]
    shape = {"lorentz": {"lorentz": 1.0}, "sigma2": {"sigma2": 1.0}}
    condition = Condition(Line(setting), [(x, signal, noise)], shape, fixed={"alpha": 0.0})
    fit = JointFit([condition], {"lorentz": 0.05, "sigma2": 0.05}).run(keep=True)
    return x, fit.residuals[0][1] * noise


def draw(setting):
    atom, b = table(component(85, 3)), setting.transit
    fig, axes = plt.subplot_mosaic("pqrs;tqrs", figsize=(WIDTH, 2.4), height_ratios=(1.5, 1), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.03, wspace=0.05, hspace=0.02)
    p, q, r, s, t = (axes[k] for k in "pqrst")

    nu = np.linspace(-11, 15, 801)
    still, shifted = (at(atom.line(x, WEAK, b)["line"], nu) for x in (0.0, SHIFT))
    p.plot(nu, still / still.max(), color=MUTED, lw=1.0)
    p.plot(nu, shifted / still.max(), color=LIGHT)
    p.text(-2.4, 0.8, "no shift", color=MUTED, ha="right")
    p.text(4.9, 0.8, f"$S_0$ = {SHIFT:.0f} MHz", color=LIGHT, ha="left")
    x, rest = remainder(setting)
    t.axhline(0, color=MUTED, lw=0.6)
    t.plot(x, 1e3 * rest, color=LIGHT, lw=1.0)

    x = np.linspace(0, 8.6, 200)
    q.axhline(0, color=MUTED, lw=0.6)
    q.plot(x, closed.moments(x, 1.0)[2], color=BLUE)
    q.plot(x, -(x**3) / 135, color=ORANGE, ls=(0, (4, 2)))
    small = 0.8  # MHz, a transit rate for which the table reaches the change of sign
    points = np.linspace(0.75, 8.25, 6)
    lines = [atom.line(k * small, WEAK, small)["line"] for k in points]
    calculated = [moments(line, atom.atom.width, small)[2] / small**3 for line in lines]
    q.plot(points, calculated, "o", color=BLUE, mfc="white")
    q.text(3.2, 1.62, "correlated", color=BLUE, ha="center")
    q.text(2.9, -1.55, "independent", color=ORANGE, ha="center")

    time = np.linspace(1e-4, 0.4, 200)
    for shift, extra, color in ((0.0, 0.0, MUTED), (SHIFT, 0.0, LIGHT), (0.0, 1.0, BLUE)):
        f = transform(atom.line(shift, WEAK, b, extra)["line"], time)
        r.semilogy(time, np.abs(f / f[0]), color=color)
        s.plot(time, np.unwrap(np.angle(f)) - 2 * np.pi * 2 / 3 * shift * time, color=color)
    r.text(0.235, 0.06, "no shift", color=MUTED)
    r.text(0.03, 0.02, "light shift", color=LIGHT)
    r.text(0.02, 0.004, "collisions", color=BLUE)
    s.text(0.02, -0.105, "light\nshift", color=LIGHT)
    s.text(0.03, 0.01, "collisions", color=BLUE)

    p.set(xlim=(-11, 15), ylim=(0, 1.08), ylabel="line", yticks=(0, 0.5, 1), xticks=(-10, 0, 10), xticklabels=())
    t.set(xlim=(-11, 15), ylim=(-4, 4), xlabel="detuning (MHz)", ylabel="residual (‰)", yticks=(-3, 0, 3))
    t.set_xticks((-10, 0, 10))
    q.set(xlim=(0, 8.6), ylim=(-3, 2), xlabel="light shift $S_0$ / b", ylabel="third moment / b³")
    q.set_xticks((0, 2, 4, 6, 8))
    r.set(xlim=(0, 0.4), ylim=(1e-3, 1), xlabel="time (µs)", ylabel="modulus of the transform")
    s.set(xlim=(0, 0.4), ylim=(-0.15, 0.08), xlabel="time (µs)", ylabel="phase without the center (rad)")
    for ax, name in zip((p, q, r, s), "abcd"):
        letter(ax, name)
    fig.align_ylabels((p, t))
    save(fig, HERE / "images" / "light_shift.png")
    return np.abs(rest).max()


def draw_single_atoms(setting):
    """Light shift against the time for two trajectories at the most probable speed, and the spectra of the two atoms
    without decay with their mirror images about the mean."""
    fig, (p, q) = plt.subplots(1, 2, figsize=(0.8 * WIDTH, 2.3), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.05, wspace=0.05)
    rate = 1.0 / (2 * np.pi * setting.transit)  # µs, waist over most probable speed
    time, nu = np.linspace(-4.0, 4.0, 4001) * rate, np.linspace(-2.5, 7.5, 501)
    step, highest = time[1] - time[0], None
    for distance, color, name in ((0.0, LIGHT, "center"), (0.5, BLUE, "w$_0$/2")):
        u = np.exp(-2 * distance**2 - 2 * (time / rate) ** 2)
        chirp = np.exp(2j * np.pi * SHIFT * np.cumsum(u) * step)
        around = SHIFT * (u**3).sum() / (u**2).sum()  # mean frequency of the spectrum
        spectrum, mirror = (
            np.abs(np.exp(-2j * np.pi * np.outer(x, time)) @ (u * chirp) * step) ** 2 for x in (nu, 2 * around - nu)
        )
        highest = highest or spectrum.max()
        p.plot(time, SHIFT * u, color=color)
        q.plot(nu, mirror / highest, color=color, lw=0.9, ls=(0, (3, 1.6)))
        q.plot(nu, spectrum / highest, color=color)
    p.text(0.10, 2.35, "through\nthe center", color=LIGHT, va="center")
    p.text(-0.275, 1.35, "at a distance\nof w$_0$/2", color=BLUE, va="center")
    q.text(4.0, 0.80, "center", color=LIGHT)
    q.text(-0.35, 0.36, "w$_0$/2", color=BLUE, ha="right")
    q.text(7.45, 0.62, "dashed:\nmirror image", color=MUTED, ha="right", va="center")
    p.set(xlim=(-0.3, 0.3), ylim=(0, 3.3), xlabel="time (µs)", ylabel="light shift (MHz)")
    q.set(xlim=(-2.5, 7.5), ylim=(0, 1.08), xlabel="detuning (MHz)", ylabel="spectrum of the atom", yticks=(0, 0.5, 1))
    for ax, name in ((p, "a"), (q, "b")):
        letter(ax, name)
    save(fig, HERE / "images" / "single_atom.png")


def main():
    setting = Setting(strong=False)
    draw_single_atoms(setting)
    rest = draw(setting)
    s, b = setting.shift, setting.transit
    found = three_ways(setting)
    rows = [{"analysis": k, "error": round(found[k][1], 4)} for k in ("usual", "shape", "joint")]
    write_rows(HERE / "results" / "polarizability.csv", rows)
    write_numbers(
        HERE,
        {
            "light shift at 225 mW": f"{s:.2f} MHz",
            "mean": f"{closed.moments(s, b)[0]:.2f} MHz",
            "third moment": f"{closed.moments(s, b)[2]:.2f} MHz³",
            "change of sign": f"{60**0.5 * b:.1f} MHz",
            "rest": f"{1e3 * rest:.1f}‰",
            "power of the change of sign": f"{60**0.5 * b / s * setting.power:.1f} W",
            **{f"error, {k}": f"{100 * found[k][1]:.1f}%" for k in ("usual", "shape", "joint")},
        },
    )


if __name__ == "__main__":
    main()
