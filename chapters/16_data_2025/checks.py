"""Checks of chapter 16. Needs no raw traces. Writes results/checks.csv."""

import importlib.util
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from rb5s6s.collisions import self_broadening  # noqa: E402
from rb5s6s.constants import COLLECTION_HALF_LENGTH  # noqa: E402
from rb5s6s.experiment import component, speed  # noqa: E402
from rb5s6s.model import Setting  # noqa: E402
from rb5s6s.reference import WIDTHS  # noqa: E402
from rb5s6s.report import write_checks  # noqa: E402
from rb5s6s.spectrum import nodes  # noqa: E402
from rb5s6s.window import seen  # noqa: E402

SPEC = importlib.util.spec_from_file_location("chapter", HERE / "run.py")
chapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chapter)
EACH = "laser noise of each line"


def weak_line(optics, points=512, step=2e-6, directions=12):
    """The line of the cut beam for weak light, from the fields alone.

    The program compares the product of the two fields at the places of an atom at two times and takes the mean over all
    places and velocities. It needs neither paths nor Bloch equations. The gradual ends of the detected length (chapter
    5) enter as weights."""
    x, both = step * (np.arange(points) - points // 2), 0.0
    y, w = np.polynomial.legendre.leggauss(4)
    for start, end in ((0.0, COLLECTION_HALF_LENGTH), (COLLECTION_HALF_LENGTH, 4.0 * COLLECTION_HALF_LENGTH)):
        for z, weight in zip(start + 0.5 * (end - start) * (y + 1.0), 0.5 * (end - start) * w):
            product = chapter.Returning(Setting(), z, optics)(*np.meshgrid(x, x, indexing="ij"))[1]
            weight = weight * float(seen(z, COLLECTION_HALF_LENGTH, 130.0))
            both = both + weight * np.fft.fftshift(np.fft.ifft2(np.abs(np.fft.fft2(product)) ** 2).real)
    way, angle = np.arange(points // 2 - 2), np.pi * (np.arange(directions) + 0.5) / directions
    places = [points // 2 + np.outer(np.cos(angle), way), points // 2 + np.outer(np.sin(angle), way)]
    both = map_coordinates(both, places, order=3).mean(axis=0)
    t, (y, w) = np.linspace(0.0, 1.2e-6, 6001), np.polynomial.legendre.leggauss(200)
    y, w = 2.25 * (y + 1.0), 2.25 * w
    both = (2.0 * w * y * np.exp(-(y**2))) @ np.interp(speed(130.0) * y[:, None] * t, step * way, both, right=0.0)
    both *= np.exp(-1e6 * np.pi * (component(85, 3).width + WIDTHS["lorentz"]) * t)
    half = nodes(64)[nodes(64) > 0.0]
    return np.trapezoid(both * np.cos(2e6 * np.pi * half[:, None] * t), t, axis=1)


def against_the_fields(optics):
    """Largest difference of the table of optics.csv at 25 mW from the weak line, over the height of the line."""
    half, rows = nodes(64)[nodes(64) > 0.0], chapter.read("optics")
    table = [float(r["ratio"]) for r in rows if chapter.optics_of(r) == optics and float(r["power_W"]) == 0.025]
    ratio = weak_line(optics) / weak_line(chapter.Optics())
    return np.abs(table - ratio)[half < 20.0].max() / ratio.max()


def sizes(**held):
    """Largest difference of the line with these sizes of the two effects from the complete line, over its height."""
    key = ("4192", 130, 225)
    nu, widths = np.linspace(-20.0, 20.0, 201), {"lorentz": 0.1, "sigma2": 0.1}
    here = chapter.TwoSizes(key).evaluate(nu, ["line"], **held, **widths)["line"]
    full = chapter.line_of(key).evaluate(nu, ["line"], **widths)["line"]
    return np.abs(here - full).max() / full.max()


def main():
    copies = chapter.read("copies")
    planted, found, error = (np.array([float(c[k]) for c in copies]) for k in ("planted", "found", "error"))
    off = found - planted
    each = [
        off[planted == b].mean() / (off[planted == b].std(ddof=1) / np.sum(planted == b) ** 0.5) for b in set(planted)
    ]
    joint = {r["case"]: r for r in chapter.read("joint")}
    best = joint["complete model, a width for each power"]
    rows = chapter.read("widths")
    means = chapter.power_series(rows)
    change = means[75][0] - means[225][0]
    theory, beta = self_broadening(130.0), float(best["beta"])
    one, spread = chapter.one_coefficient()
    better = [
        chapter.chi2_of(EACH, 1.0) - v
        for v in (chapter.chi2_of(EACH, 1.0, lambda o: o != chapter.Optics()), chapter.chi2_of(EACH))
    ]
    return write_checks(
        HERE,
        {
            "planted values from the simulated copy": (max(each, key=abs), 2.0),
            "scatter of the copies over their error": (off.std(ddof=1) / error.mean() - 1, 0.2),
            "chi squared of the measured sweeps": (float(best["chi2"]) / float(best["dof"]) - 1, 0.02),
            "lens 9 mm out of place, line against the fields at two times": (
                against_the_fields(chapter.Optics(lens_mm=9.0)),
                0.01,
            ),
            "beams 0.9 waists apart, line against the fields at two times": (
                against_the_fields(chapter.Optics(apart_waists=0.9)),
                0.01,
            ),
            "input beam of 1 mm, beams 64 µm apart, line against the fields at two times": (
                against_the_fields(chapter.Optics(before_mm=1.0, apart_waists=1.5)),
                0.01,
            ),
            "other optics with free laser noise, share of what less light gives": (better[0] / better[1], 0.25),
            "both sizes 1, line against the complete one": (sizes(saturation=1.0, trapped=1.0), 1e-9),
            "coefficient against the theory, in errors with that of the density": (
                (beta - theory["value"])
                / np.sqrt(float(best["beta_error"]) ** 2 + theory["error"] ** 2 + (0.13 * beta) ** 2),
                2.0,
            ),
            "one coefficient against the theory, in errors": (
                (one - theory["value"]) / np.hypot(spread, theory["error"]),
                2.0,
            ),
        },
        {
            "width independent of the power, in errors": (change / np.hypot(means[75][1], means[225][1]), 3.0),
            "both sizes 0, line against the complete one": (sizes(saturation=0.0, trapped=0.0), 0.05),
        },
    )


if __name__ == "__main__":
    sys.exit(not main())
