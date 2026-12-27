"""Chapter 18. The sign of the light shift of 5S-6S from measured lines of cold rubidium atoms around a nanofiber.

V. Gokhroo, F. Le Kien and S. Nic Chormaic, J. Phys. B 55, 125301 (2022), measured the fluorescence of the atoms for
four powers of the light at 993 nm, which enters the nanofiber from both ends. The points are read from the image of
their Fig. 6, fig6.png in the source of arXiv:2201.06000. They are not part of this repository. Unpack the source and
set RB5S6S_NANOFIBER to its folder.

python nanofiber.py       results/nanofiber*.csv, joint fits of the four lines for many light shifts, one minute
"""

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.constants import GAMMA_NAT  # noqa: E402
from rb5s6s.nanofiber import INDEX_795, Mode, attraction, coupling, light_shift  # noqa: E402
from rb5s6s.polarizability import DELTA_ALPHA  # noqa: E402
from rb5s6s.report import write_rows  # noqa: E402

#: Colors of the four series in the figure, by the power in mW at the output of the nanofiber
COLORS = {0.2: (165, 82, 0), 0.6: (16, 148, 0), 1.5: (8, 132, 156), 2.4: (115, 49, 231)}
RADIUS = 200e-9  # m
NU = np.r_[np.arange(-150, -30, 3.0), np.arange(-30, 30, 1.0), np.arange(30, 141, 3.0)]  # MHz
SIZES = np.arange(-6, 7) / 4.0  # light shift over the calculated one
ORSON = 1093.0 / DELTA_ALPHA  # the same for the value of Orson et al., J. Phys. B 54, 175001 (2021)
#: Highest power at the nanofiber over that at the output: from the losses of an earlier nanofiber, and nearly free
LIMITS = (1.8, 6.0)
KEYS = ("power", "center", "width", "loss_0.6", "loss_1.5", "loss_2.4")
SECOND = ("center_2", "width_2", "loss_2_0.2", "loss_2_0.6", "loss_2_1.5", "loss_2_2.4")
#: Dips from which the search for the best fit starts: center, width and the three depths
DIPS = (
    (3, 15, 0.3, 0.5, 0.6),
    (-9.9, 59, 0.01, 0.2, 0.5),
    (6, 44, 0.6, 0.8, 0.94),
    (0, 20, 0.1, 0.4, 0.7),
    (14, 55, 0.2, 0.6, 0.7),
)


def samples(folder):
    """The measured points {power in mW: (detuning in MHz, counts, half length of the error bar)} of the figure.

    A marker is a place where its color fills most of a small square. One marker at 2.4 mW lies behind another one and
    is missing. The bars run through the markers in the same color.
    """
    image = np.asarray(Image.open(Path(folder) / "fig6.png").convert("RGB")).astype(int)
    out = {}
    for power, color in COLORS.items():
        same = np.abs(image - color).max(-1) <= 45
        same[:640, 2150:] = False  # legend
        smooth = ndimage.gaussian_filter(same.astype(float), 5.0)
        top = (smooth == ndimage.maximum_filter(smooth, 23)) & (ndimage.uniform_filter(same.astype(float), 17) > 0.5)
        label, n = ndimage.label(ndimage.binary_dilation(top, np.ones((3, 3))))
        points = []
        for row, column in np.rint(ndimage.center_of_mass(top, label, range(1, n + 1))).astype(int):
            near = np.arange(-9, 10)
            weight = np.clip(smooth[row - 9 : row + 10, column - 9 : column + 10] - 0.45, 0.0, None)
            y, x = row + weight.sum(1) @ near / weight.sum(), column + weight.sum(0) @ near / weight.sum()
            # the ticks of the axes give the two scales
            points.append(((x - 1672.5) / 7.3104, 3.0 - (y - 400.5) / 458.86, bar(same, y, x) / 458.86))
        out[power] = np.array(sorted(points)).T
    return out


def bar(same, y, x):
    """Half the length in pixels of the line through a marker, or nan if other series cover too much of it."""

    def end(line, step):
        last = row = int(round(y))
        while abs(row - last) <= 14 and 0 < row < line.size - 1:
            row += step
            last = row if line[row] else last
        return abs(last - y)

    found = [(end(line, -1), end(line, 1)) for line in same[:, int(round(x)) - 5 : int(round(x)) + 6].T]
    found = [up + down for up, down in found if min(up, down) > 40 and abs(up - down) < 14]
    return 0.5 * max(found) if found else np.nan


class Atoms:
    """Atoms at rest around the nanofiber, with their light shift and coupling for 1 mW, half of it from each end."""

    def __init__(self, polarization, n_r=420, n_angle=6, n_z=6):
        light, seen = Mode(RADIUS), Mode(RADIUS, 794.979e-9, INDEX_795)
        x, w = np.polynomial.legendre.leggauss(n_r)
        far = 1e-6  # m, from the glass
        distance, w = far * (0.022 + 0.978 * (0.5 * (x + 1.0)) ** 2), w * (x + 1.0)
        r = RADIUS + distance
        angle = (np.arange(n_angle) + 0.5) * 0.5 * np.pi / n_angle
        z = (np.arange(n_z) + 0.5) * np.pi / n_z / light.beta
        square, product = light.standing_wave(*np.meshgrid(r, angle, z, indexing="ij"), 0.5e-3, polarization)
        self.shift, self.coupling = light_shift(square).ravel(), coupling(product).ravel()
        # atoms that come from the side of the glass are missing, and the nanofiber collects the light near its surface
        w = w * r * (1.0 - np.arcsin(RADIUS / r) / np.pi) * sum(abs(e) ** 2 for e in seen.field(r))
        self.weight = np.repeat(w / w.sum(), n_angle * n_z) / (n_angle * n_z)
        self.glass = -attraction() / np.repeat(1e6 * distance, n_angle * n_z) ** 3

    def line(self, power, size):
        """Mean population of 6S for the detunings NU, for `power` in mW and a light shift of `size` times ours."""
        center = size * power * self.shift + self.glass
        strong = 0.5 * (power * self.coupling) ** 2
        return np.array(
            [0.5 * np.sum(self.weight * strong / ((nu - center) ** 2 + 0.25 * GAMMA_NAT**2 + strong)) for nu in NU]
        )

    def lines(self, size, powers=np.geomspace(0.09, 15.0, 120)):
        """The same as a smooth function of the logarithm of the power."""
        return CubicSpline(np.log(powers), [self.line(p, size) for p in powers])


def dip(nu, center, width, depth):
    """Share of the atoms that remain. The authors explain the dip near zero with atoms that the light pushes away."""
    return 1.0 - depth / (1.0 + (2.0 * (nu - center) / width) ** 2)


class Fit:
    """Joint fit of the four lines: power at the nanofiber, dips, and one height and one background for all lines."""

    def __init__(self, data, polarization, size, mirrored=False, bars=False):
        self.data = {p: v[:, ::-1] * [[-1], [1], [1]] for p, v in data.items()} if mirrored else data
        self.lines = Atoms(polarization).lines(size)
        self.y = np.concatenate([v[1] for v in self.data.values()])
        # the errors are assumed, somewhat larger than the scatter of neighboring points, or the bars of the figure
        self.error = np.concatenate([v[2] for v in self.data.values()]) if bars else 0.10 + 0.04 * self.y
        self.use = np.isfinite(self.error)

    def curves(self, p):
        out = [self.lines(np.log(power * p[0])) for power in self.data]
        out = [line * dip(NU, p[1], p[2], depth) for line, depth in zip(out, (0.0, *p[3:6]))]
        return [line * dip(NU, p[6], p[7], depth) for line, depth in zip(out, p[8:])] if len(p) > 6 else out

    def solve(self, p):
        """Residuals over the errors with the best height and background, and these two."""
        columns = np.concatenate([np.interp(v[0], NU, c) for v, c in zip(self.data.values(), self.curves(p))])
        design = np.column_stack([columns, np.ones(columns.size)])[self.use] / self.error[self.use, None]
        target = self.y[self.use] / self.error[self.use]
        height = np.linalg.lstsq(design, target, rcond=None)[0]
        return design @ height - target, height

    def search(self, starts, limit):
        """Lowest sum of squares from many first values. It can have several minima."""
        n = len(starts[0])
        low = np.array([0.5, -10, 4, 0, 0, 0, -45, 4, 0, 0, 0, 0])[:n]
        high = np.array([limit, 15, 60, 0.95, 0.95, 0.95, -8, 60, 0.95, 0.95, 0.95, 0.95])[:n]
        inside = [np.clip(s, low + 1e-6, high - 1e-6) for s in starts]
        rest = lambda p: self.solve(p)[0]  # noqa: E731
        found = [least_squares(rest, s, bounds=(low, high), x_scale="jac", max_nfev=200).x for s in inside]
        return min([*found, *map(np.asarray, starts)], key=lambda p: self.score(p, low, high))

    def score(self, p, low=-np.inf, high=np.inf):
        """The sum Q of the squared residuals over the errors."""
        return np.sum(self.solve(p)[0] ** 2) if np.all((p >= low) & (p <= high)) else np.inf

    def all(self):
        """Best fits {(limit, number of dips): parameters}.

        Every search also starts from the results of the others that lie inside its limits, so that no wider problem
        ends higher than a narrower one.
        """
        out = {}
        more = ((-20, 15, 0.1, 0.1, 0.2, 0.2), (-44, 59, 0.5, 0.1, 0.2, 0.4), (-30, 30, 0.0, 0.0, 0.0, 0.0))
        for limit in LIMITS:
            out[limit, 1] = self.search([(share * limit, *d) for share in (0.3, 0.8, 0.99) for d in DIPS], limit)
            starts = [(*out[limit, 1], *m) for m in more]
            starts += [(share * limit, *DIPS[2], *m) for share in (0.7, 0.95) for m in more]
            out[limit, 2] = self.search(starts, limit)
        for limit, dips in out:
            starts = [p for (_, n), p in out.items() if n == dips]
            starts += [(*p, *more[2]) for (_, n), p in out.items() if n < dips]
            out[limit, dips] = self.search(starts, limit)
        return out


def one(case, data):
    fit = Fit(data, *case)
    return {
        k: (fit.score(p), p, [fit.solve(p)[1] @ (c, np.ones(NU.size)) for c in fit.curves(p)])
        for k, p in fit.all().items()
    }


def main():
    folder = os.environ.get("RB5S6S_NANOFIBER")
    if not folder:
        sys.exit("Set RB5S6S_NANOFIBER to the unpacked source of arXiv:2201.06000")
    data = samples(folder)
    print({power: line.shape[1] for power, line in data.items()}, "points")
    cases = [("linear", size) for size in (*SIZES, ORSON)]
    cases += [(p, size) for p in ("crossed", "circular") for size in (1.0, 0.0, ORSON)]
    cases += [("linear", size, True) for size in (1.0, ORSON)]
    cases += [("linear", size, False, True) for size in (1.0, 0.0, ORSON)]
    with ProcessPoolExecutor() as pool:
        results = list(pool.map(one, cases, repeat(data)))
    rows, curves = [], [{"detuning_MHz": f"{x:g}"} for x in NU]
    for (polarization, size, *rest), found in zip(cases, results):
        mirrored, bars = (*rest, False, False)[:2]
        name = {"polarization": polarization, "light_shift": f"{size:.4g}", "axis_reversed": mirrored}
        for (limit, dips), (score, p, lines) in found.items():
            row = name | {
                "errors": "bars" if bars else "assumed",
                "highest_power": limit,
                "dips": dips,
                "Q": f"{score:.1f}",
            }
            rows.append(row | {k: f"{v:.3f}" for k, v in zip(KEYS + SECOND, (*p, *[np.nan] * 6))})
            if (
                (polarization, limit, dips) == ("linear", LIMITS[0], 1)
                and size in (1.0, ORSON)
                and not mirrored
                and not bars
            ):
                for power, line in zip(data, lines):
                    for r, v in zip(curves, line):
                        r[f"{power:g} mW, {size:.4g}"] = f"{v:.4f}"
    write_rows(HERE / "results" / "nanofiber.csv", rows)
    write_rows(HERE / "results" / "nanofiber_lines.csv", curves)
    for row in rows:
        print(*list(row.values())[:8])


if __name__ == "__main__":
    main()
