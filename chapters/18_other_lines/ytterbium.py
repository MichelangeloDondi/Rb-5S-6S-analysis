"""Chapter 18. Three measured lines of ytterbium with a strong light shift, and the polarizability from their shape.

J. E. Stalnaker et al., Phys. Rev. A 73, 043416 (2006) measured the line 6s2 1S0 - 5d6s 3D1 at 408 nm in an atomic beam
that crosses the standing wave of a cavity. A static electric field allows the transition with one photon. The samples
of three lines are drawn in the file ScansFits.eps of the source of arXiv:physics/0512111. They are not part of this
repository. Unpack the source and set RB5S6S_YTTERBIUM to its folder.

python ytterbium.py       results/ytterbium*.csv, joint fit of the three lines, twenty minutes on eight processors
"""

import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.atom import Atom, cross, gauss  # noqa: E402
from rb5s6s.report import write_rows  # noqa: E402

#: Static field and amplitude of the light field in kV/cm for the three lines, and their places in the figure
LINES = {"a": (5.0, 7.1, 75.0), "b": (15.0, 2.2, 292.0), "c": (15.0, 6.8, 509.0)}
ALPHA, ALPHA_ERROR = 0.312, 0.034  # published polarizability in Hz/(V/cm)^2, shift = ALPHA E^2 / 2
BETA, BETA_ERROR = 2.18e-8, 0.10e-8  # strength in e a0/(V/cm), from Bowers et al., Phys. Rev. A 59, 3513 (1999)
FIELD_ERROR, SPEED_ERROR = 0.05, 0.05  # published errors of the polarizability by the power and by the speed
#: 3D1 lives 329 ns (Beloy et al., Phys. Rev. A 86, 051404 (2012)), 35% of the atoms return through 3P1 in 866 ns
ATOM = Atom(width=1e-6 / (2.0 * np.pi * 329.3e-9), back=0.35, storage=866e-9)
RADIUS = np.sqrt(408e-9 / (2.0 * np.pi) * np.sqrt(0.2601 * (0.5 - 0.2601)))  # m, 1/e of the field, from the cavity
SPEED = 270.0  # m/s, most probable speed in the oven
NU = np.linspace(-50.0, 50.0, 401)  # MHz
#: Transverse Doppler shifts in MHz: those for which the equations are solved, and those of the sum over the atoms
SOLVED = np.r_[np.arange(0, 3, 0.2), np.arange(3, 10, 0.35), 10, 12, 15, 19, 24, 30, 37, 46]
SIDE = np.r_[SOLVED[SOLVED < 10], np.arange(10, 46.1, 0.25)]


def light(line, alpha=ALPHA, beta=BETA):
    """Light shift and Rabi frequency in MHz at a maximum of the standing wave."""
    static, amplitude, _ = LINES[line]
    dipole = beta * static * 1e3 * 1.602_176_634e-19 * 5.291_772_109e-11  # C m
    return 0.5e-6 * alpha * (1e3 * amplitude) ** 2, 1e-6 * dipole * 1e5 * amplitude / 6.626_070_15e-34


def calculated(shift, rabi, n_speeds=9, n_heights=12):
    """Decays per atom [transverse Doppler shift of SOLVED, detuning of NU], averaged over the beam of atoms."""
    x, w = gauss(n_speeds)
    speeds, w_speeds = 0.15 + 1.25 * (x + 1.0), 1.25 * w
    w_speeds = w_speeds * 2.0 * speeds**3 * np.exp(-(speeds**2))  # flux from the hole of an oven
    y, w = gauss(n_heights)
    share, w_heights = np.exp(-((1.05 * (y + 1.0)) ** 2)), 1.05 * w  # field on a path above the axis
    out = np.zeros((SOLVED.size, NU.size))
    for k, side in enumerate(SOLVED):
        phases = 0.5 * np.pi * (np.arange(6 if side < 1.5 else 2) + 0.5) / (6 if side < 1.5 else 2)
        for v, w_v in zip(speeds * SPEED, w_speeds):
            half = 2.5 * RADIUS / v * 1e6  # µs
            n = int(4.0 * half * (NU[-1] + side + abs(shift) + 6.0)) + 1
            t = np.linspace(-half, half, 2 * n + 1)[:, None, None]
            wave = np.exp(-((v * t * 1e-6 / RADIUS) ** 2)) * np.cos(2.0 * np.pi * side * t + phases[None, None])
            field = (share[None, :, None] * wave).reshape(2 * n + 1, -1, 1)
            count = cross(ATOM, shift * field[1::2] ** 2, rabi * field[::2], NU[None], 2e-6 * half / n)
            out[k] += w_v * w_heights @ count.reshape(share.size, phases.size, -1).mean(1)
    return between(out)


def between(solved):
    """The lines for all shifts of SIDE. A fast atom has one peak for each of the two waves, and they move with it."""
    out = [solved[SOLVED < 10]]
    for side in SIDE[SIDE >= 10]:
        k = np.searchsorted(SOLVED, side, side="right") - 1
        k = min(k, SOLVED.size - 2)
        share = (side - SOLVED[k]) / (SOLVED[k + 1] - SOLVED[k])
        moved = [np.interp(NU + np.sign(NU) * (SOLVED[j] - side), NU, solved[j]) for j in (k, k + 1)]
        out.append([(1.0 - share) * moved[0] + share * moved[1]])
    return np.concatenate(out)


def samples(folder):
    """The measured lines as {name: (detuning in MHz, signal)}, from the coordinates in the figure of the authors."""
    text = (Path(folder) / "ScansFits.eps").read_text(errors="replace")
    text = text[text.index("%%EndProlog") :]
    out, color, place, points = {}, None, None, {}
    ticks, labels = {}, {}
    for line in text.splitlines():
        if m := re.search(r"([\d.-]+) ([\d.-]+) ([\d.-]+) SetFore", line):
            color = m.groups()
        if m := re.match(r"\s*(-?[\d.]+) (-?[\d.]+) translate", line):
            place = float(m[2])
        if m := re.search(r"gsave [\d.]+ ps ([\d.-]+) ([\d.-]+) ([\d.-]+) ([\d.-]+) 0 CapLine", line):
            ticks.setdefault(place, []).append([float(v) for v in m.groups()])
        if m := re.match(r"\s*\((-?[\d.]+)\) ([\d.-]+) ([\d.-]+) ([\d.]+) WS", line):
            labels.setdefault(place, []).append([float(v) for v in m.groups()])
        for x, y, step in re.findall(r"(-?[\d.]+) (-?[\d.]+) ([ML])\b", line):
            if color and float(color[0]) == 1.0:  # the samples are red
                points.setdefault(place, []).append((float(x), float(y)))
    for name, (*_, place) in LINES.items():
        x_axis, y_axis = [], []
        for value, x, y, width in labels[place]:
            for x0, y0, x1, y1 in ticks[place]:
                if x0 == x1 and y > 150 and abs(x0 - x - width / 2) < 4:
                    x_axis.append((x0, value))
                if y0 == y1 and y <= 165 and abs(y0 - y + 4.6) < 1.5:
                    y_axis.append((y0, value))
        p = np.array(points[place])
        p = p[np.r_[True, np.any(np.diff(p, axis=0) != 0, axis=1)]]
        x, y = (np.polyval(np.polyfit(*zip(*axis), 1), c) for axis, c in zip((x_axis, y_axis), p.T))
        order = np.argsort(x, kind="stable")
        out[name] = x[order], y[order]
    return out


def noise(x, y):
    """Standard deviation of every sample, constant plus shot noise, from the differences of neighbors."""
    square = (y[1:-1] - 0.5 * (y[:-2] + y[2:])) ** 2 / 1.5
    smooth = np.maximum(np.convolve(y, np.ones(15) / 15, "same"), 0.0)
    a, w = np.column_stack([np.ones(square.size), smooth[1:-1]]), np.ones(square.size)
    for _ in range(20):
        c = np.maximum(np.linalg.lstsq(a * w[:, None], square * w, rcond=None)[0], 1e-12)
        w = 1.0 / (a @ c)
    return np.sqrt(c[0] + c[1] * smooth)


def transverse(p, wings=True):
    """Weights of SIDE: distribution of the transverse Doppler shifts, with broad wings or without."""
    y = np.exp(-((SIDE / p[0]) ** p[1])) + (p[2] * np.exp(-0.5 * (SIDE / p[3]) ** 2) if wings else 0.0)
    y = y * np.gradient(SIDE)
    y[0] *= 0.5
    return y / y.sum()


def lagrange(x, nodes):
    return np.array([np.prod((x - np.delete(nodes, i)) / (n - np.delete(nodes, i))) for i, n in enumerate(nodes)])


class Fit:
    """Lines for a few sizes of the light shift and of the Rabi frequency, and the joint fit that interpolates them."""

    def __init__(self, data, pool, shift=(0.75, 1.0, 1.25), rabi=(0.85, 1.05, 1.25)):
        self.data, self.nodes = data, (np.array(shift), np.array(rabi))
        self.sigma = {n: noise(*d) for n, d in data.items()}
        jobs = {
            (n, i, j): pool.submit(calculated, light(n)[0] * a, light(n)[1] * b)
            for n in data
            for i, a in enumerate(shift)
            for j, b in enumerate(rabi)
        }
        self.table = {n: np.array([[jobs[n, i, j].result() for j in range(3)] for i in range(3)]) for n in data}

    def line(self, n, shift, rabi, side):
        weights = np.outer(lagrange(shift, self.nodes[0]), lagrange(rabi, self.nodes[1]))
        return side @ np.tensordot(weights, self.table[n], 2)

    def residuals(self, n, line, center):
        """Residuals of one spectrum over the noise, for the best height and background."""
        (x, y), s = self.data[n], self.sigma[n]
        a = np.column_stack([np.interp(x - center, NU, line), np.ones(x.size)]) / s[:, None]
        p = np.linalg.lstsq(a, y / s, rcond=None)[0]
        return y / s - a @ p, p

    def __call__(self, start=(1.0, 1.05), wings=True, single=False):
        """Best values, their covariance and the residuals. With `single` every line has its own shift and field."""
        m = len(self.data) if single else 1
        shape = [8.5, 1.5, 0.05, 20.0] if wings else [8.3, 1.3]
        p0 = np.r_[np.full(m, start[0]), np.full(m, start[1]), shape, np.zeros(len(self.data))]

        def rest(p):
            side = transverse(p[2 * m : 2 * m + len(shape)], wings)
            sizes = (p[:m], p[m : 2 * m])
            return [
                self.residuals(n, self.line(n, sizes[0][i % m], sizes[1][i % m], side), p[2 * m + len(shape) + i])[0]
                for i, n in enumerate(self.data)
            ]

        scale = np.maximum(0.03 * np.abs(p0), 0.03)
        found = least_squares(lambda p: np.concatenate(rest(p)), p0, x_scale=scale, max_nfev=60)
        return found.x, np.linalg.pinv(found.jac.T @ found.jac), rest(found.x)


def slow(rest, data, samples_=40):
    """How much more than white noise the residuals near the center scatter, from averages over 5 MHz."""
    out = []
    for r, (x, _) in zip(rest, data.values()):
        r = r[np.abs(x) < 20.0]
        out += [r[i : i + samples_].mean() ** 2 * samples_ for i in range(0, r.size - samples_, samples_)]
    return np.sqrt(np.mean(out))


def main():
    folder = os.environ.get("RB5S6S_YTTERBIUM")
    if not folder:
        sys.exit("Set RB5S6S_YTTERBIUM to the unpacked source of arXiv:physics/0512111")
    data = samples(folder)
    with ProcessPoolExecutor() as pool:
        first, *_ = Fit(data, pool)()
        near = np.array([0.88, 1.0, 1.12])
        fit = Fit(data, pool, first[0] * near, first[1] * near)
    p, cov, rest = fit(first[:2])
    plain, _, worse = fit(first[:2], wings=False)
    more = slow(rest, data)
    (a, b), (da, db) = p[:2], more * np.sqrt(np.diag(cov))[:2]
    slope = np.r_[1.0 / b**2, -2.0 * a / b**3]
    alone, d_alone = a / b**2, more * np.sqrt(slope @ cov[:2, :2] @ slope)
    form = abs(plain[0] - a) / 2.0, abs(plain[0] / plain[1] ** 2 - alone) / 2.0
    error = np.hypot(np.hypot(da, FIELD_ERROR * a), form[0])
    error_alone = np.sqrt(
        d_alone**2 + (2.0 * BETA_ERROR / BETA * alone) ** 2 + (SPEED_ERROR * alone) ** 2 + form[1] ** 2
    )
    chi2 = lambda r: sum(np.sum(v**2) for v in r)  # noqa: E731
    rows = {
        "polarizability with the measured power": (ALPHA * a, ALPHA * error),
        "polarizability without the measured power": (ALPHA * alone, ALPHA * error_alone),
        "polarizability with the measured power, fit alone": (ALPHA * a, ALPHA * da),
        "polarizability, simple distribution of the speeds": (ALPHA * plain[0], ALPHA * da),
        "strength of the transition, 1e-8 e a0/(V/cm)": (1e8 * BETA * b, 1e8 * BETA * db),
        "chi squared": (chi2(rest), sum(map(len, rest))),
        "chi squared, simple distribution of the speeds": (chi2(worse), sum(map(len, worse))),
        "scatter of the residuals over white noise": (more, 0.0),
    }
    table = [{"quantity": k, "value": f"{v:.5g}", "error": f"{e:.3g}"} for k, (v, e) in rows.items()]
    write_rows(HERE / "results" / "ytterbium.csv", table)
    q, cov, _ = fit(first[:2], single=True)
    error = more * np.sqrt(np.diag(cov))
    table, curves = [], [{"detuning_MHz": f"{x:g}"} for x in NU]
    side = transverse(p[2:6])
    for i, n in enumerate(data):
        shift, _ = light(n)
        field = LINES[n][1]
        table.append(
            {
                "line": n,
                "static_field": LINES[n][0],
                "field_from_the_power": field,
                "shift_MHz": f"{shift * q[i]:.4g}",
                "shift_error": f"{shift * error[i]:.3g}",
                "field_from_the_saturation": f"{field * q[3 + i]:.4g}",
                "field_error": f"{field * error[3 + i]:.3g}",
            }
        )
        line = fit.line(n, a, b, side)
        height, ground = fit.residuals(n, line, p[6 + i])[1]
        table[-1] |= {
            "center_MHz": f"{p[6 + i]:.4g}",
            "height": f"{height * line.max():.5g}",
            "ground": f"{ground:.4g}",
        }
        for row, v in zip(curves, line / line.max()):
            row[n] = f"{v:.5g}"
    write_rows(HERE / "results" / "ytterbium_shifts.csv", table)
    write_rows(HERE / "results" / "ytterbium_lines.csv", curves)
    for k, (v, e) in rows.items():
        print(f"{k}: {v:.4g} ± {e:.2g}")


if __name__ == "__main__":
    main()
