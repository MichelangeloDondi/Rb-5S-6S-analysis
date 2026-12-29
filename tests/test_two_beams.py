"""Two beams that do not match: the table against the path-by-path calculation from the fields of both beams."""

import math

import numpy as np
import pytest

from rb5s6s.beams import Fields, oval_line
from rb5s6s.experiment import component, speed
from rb5s6s.model import COMPLETE, Setting
from rb5s6s.paths import path_line
from rb5s6s.spectrum import area, at, nodes, transform
from rb5s6s.two_beams import RealCopies, RealLine, _RealBeams, changes, mean_beam, ring_of_fiber, seen_by_background
from rb5s6s.vapor import table

THIN = Setting(waist=25e-6, temperature=110.0)


def by_paths(name, size, nu):
    """Change of the line by one of the four numbers, path by path. Two directions are enough for a square."""
    round_ = name in ("width", "focus")
    options = {"directions": 1 if round_ else 2, "n_x": 14, "n_r": 12 if round_ else 18, "edge": 3.0, "workers": 1}

    def line(**numbers):
        light, u = Fields(THIN, **numbers), speed(THIN.temperature)
        return path_line(component(85, 3), light, THIN.waist, u, nu, **options)

    # a wider beam and a narrower one are not the same, since the powers of the two beams differ
    return 0.5 * (line(**{name: size}) + line(**{name: -size})) - line()


@pytest.mark.parametrize("name", ["distance", "angle", "width", "focus"])
def test_every_difference_changes_the_line_as_the_paths_say(name):
    nu = nodes(64)[14:50:3]  # from -7 to 6 MHz
    expected, found = 0.1**2 * at(changes(THIN)[name], nu), by_paths(name, 0.1, nu)
    assert np.abs(found - expected).max() < 0.03 * np.abs(expected).max()


def test_the_numbers_turn_along_the_beam():
    """A distance of the axes at the focus is an angle as well at any other place, and the light that is lost stays."""
    for z in (0.0, 0.7, 2.0):
        turn = math.atan(z)
        for e, c in ((0.02, 0.0), (0.0, 0.02), (0.01, -0.015)):
            _, _, h0, h1, q = mean_beam(z, e, c)
            local = e * math.cos(2 * turn) + c * math.sin(2 * turn), c * math.cos(2 * turn) - e * math.sin(2 * turn)
            assert (0.5 * h1, 0.5 * q) == pytest.approx(local, abs=2e-5)
            assert h0 == pytest.approx(-0.5 * h1, abs=2e-5)


def test_the_background_shows_the_real_parts():
    seen = seen_by_background(COMPLETE.with_(waist=25e-6))
    assert seen["distance"] + seen["angle"] == pytest.approx(1.0)
    assert seen["width"] + seen["focus"] == pytest.approx(1.0)
    thin = seen_by_background(THIN)
    assert (thin["distance"], thin["angle"]) == pytest.approx((1.0, 0.0))


def test_a_weak_drive_gives_the_closed_formulas():
    """The area follows the integral of the product of both intensities, and the mean shift the sum of both."""
    share = 0.02  # of the coupling, at the full light shift
    found = changes(THIN, share)
    line = table(component(85, 3)).line(THIN.shift, share * THIN.coupling, THIN.transit)["line"]
    for name, lost in (("distance", 1.0), ("angle", 0.0), ("width", 0.25), ("focus", 1.0)):
        assert area(found[name]) / area(line) == pytest.approx(-lost, abs=0.01), name

    def mean(values, t=2e-3):
        """Center of gravity, from the phase of the Fourier transform at a short time."""
        return np.angle(transform(values, [t])[0]) / (2 * math.pi * t)

    # the mean light shift falls by the factor exp(-a^2 / 2) of both beams and grows by a^2 / 6 through their distance
    small = 0.05
    moved = mean(line + small**2 * found["distance"]) / mean(line) - 1
    assert moved == pytest.approx(small**2 * (1 / 6 - 1 / 2), rel=0.02)


def test_an_oval_focus_against_the_exact_formula():
    atom, s = table(component(85, 3)), THIN
    line = lambda transit: atom.line(s.shift, s.coupling, transit)["line"]
    exact = oval_line(line, s.transit, 1.05 / 0.95) - line(s.transit)
    # there both foci have the same area, while two_beams.py keeps the mean of the two waists
    g = 1 / (1.05 * 0.95)
    same = g**-0.5 * oval_line(
        lambda b: atom.line(g * s.shift, g * s.coupling, b)["line"], s.transit * g**0.5, 1.05 / 0.95
    )
    found = changes(s)["oval"] * 0.1**2
    assert np.abs(same - line(s.transit) - found).max() < 0.03 * np.abs(found).max()
    assert np.abs(exact).max() < 0.02 * line(s.transit).max()


def test_real_lines_add_the_changes():
    nu, setting = np.linspace(-20, 20, 81), COMPLETE.with_(waist=25e-6)
    for line, own in ((RealLine(setting), {}), (RealCopies(setting, 40.0, 4), {"index": 1.43})):
        plain = line.evaluate(nu, ["line"], sigma2=0.1, **own)["line"]
        real = line.evaluate(nu, ["line", "ring", "detuning"], sigma2=0.1, ring=0.02, **own)
        assert real["line"] - plain == pytest.approx(0.02 * real["ring"], abs=1e-12)
        assert real["detuning"][1:-1] == pytest.approx(np.gradient(real["line"], nu)[1:-1], abs=0.02)


def test_the_beam_of_a_fiber():
    assert [ring_of_fiber(v) for v in (2.0, 2.2, 2.4)] == pytest.approx([0.084, 0.060, 0.040], abs=1e-3)


def as_a_fit_sees(row, line, detuning):
    """A row without the parts that a fit of the height, the background and the center takes away."""
    own = np.column_stack([line, np.ones(line.size), detuning])
    return row - own @ np.linalg.lstsq(own, row, rcond=None)[0]


@pytest.mark.parametrize("exact", [False, True])
@pytest.mark.parametrize("far", [{}, {"alpha": 1.1213, "gain": 0.7277, "waist": 1.0605}])
@pytest.mark.parametrize("name", ["alpha", "gain", "waist", "length", "speed", "sigma2", "index"])
def test_the_slopes_of_real_beams_are_those_of_their_line(name, far, exact, monkeypatch):
    """A fit needs the derivatives of the changed line, and one that misses an effect ends far from the nominal values.

    Those of the ideal line are 7 to 10% too large, and those of the nominal values 3 to 4% wrong at the second place.
    Those of rounded values are right to 1%. A fit in which two quantities nearly compensate each other needs more.
    """
    monkeypatch.setattr(_RealBeams, "exact", exact)
    line, nu = RealCopies(COMPLETE.with_(waist=25e-6), 40.0, 3), np.arange(-60.0, 60.0, 0.5)
    here = {"alpha": 1.0, "gain": 1.0, "waist": 1.0, "length": 1.0, "speed": 1.0, "sigma2": 0.137, "index": 1.43} | far
    here |= {"distance": 0.01, "angle": 0.01, "width": 0.01, "focus": 0.01, "ring": 0.06}
    step = 0.002 * here[name]
    up, down = (line.evaluate(nu, ["line"], **(here | {name: here[name] + s}))["line"] for s in (step, -step))
    rows = line.evaluate(nu, ["line", "detuning", name], **here)
    found, true = (as_a_fit_sees(v, rows["line"], rows["detuning"]) for v in (rows[name], (up - down) / (2.0 * step)))
    assert np.linalg.norm(found - true) < (5e-4 if exact else 0.01) * np.linalg.norm(true)
