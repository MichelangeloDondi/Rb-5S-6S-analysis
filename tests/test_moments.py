"""The generalized moments of a sweep."""

import numpy as np
import pytest

from rb5s6s.model import Line, Setting
from rb5s6s.moments import FOUR, Moment, read

X = np.linspace(-25.0, 25.0, 1177)
SOME = (*FOUR, Moment("even", 0.5, 7.0), Moment("odd", 3.0, 7.0), Moment("log", 0.0, 7.0), Moment("decay", 1.0, 12.0))


@pytest.fixture(scope="module")
def line():
    return Line(Setting()).evaluate(X, ["line"])["line"]


def test_height_background_and_place_do_not_matter(line):
    first = read(X, line, SOME)
    other = read(X, 0.1 + 0.002 * X + 3.0 * line, SOME)
    np.testing.assert_allclose(other.values, first.values, atol=1e-9)
    assert other.center == pytest.approx(first.center, abs=1e-9)
    moved = read(X, Line(Setting()).evaluate(X - 0.4, ["line"])["line"], SOME)
    np.testing.assert_allclose(moved.values, first.values, atol=1e-4)
    assert moved.center == pytest.approx(first.center + 0.4, abs=1e-4)


def test_the_response_is_the_derivative(line):
    rng = np.random.default_rng(1)
    change = 1e-6 * line.max() * rng.normal(size=X.size)
    up, down = (read(X, line + sign * change, SOME) for sign in (1, -1))
    found = np.r_[up.center - down.center, up.values - down.values] / 2.0
    np.testing.assert_allclose(read(X, line, SOME).response @ change, found, rtol=1e-4)


def test_the_covariance_is_that_of_simulated_noise(line):
    rng, sigma = np.random.default_rng(2), 0.01 * line.max() * np.ones(X.size)
    found = [read(X, line + sigma * rng.normal(size=X.size), FOUR) for _ in range(400)]
    scatter = np.std([np.r_[r.center, r.values] for r in found], axis=0, ddof=1)
    expected = np.sqrt(np.diag(read(X, line, FOUR).covariance(sigma)))
    np.testing.assert_allclose(scatter, expected, rtol=0.15)


def test_only_the_light_shift_moves_the_sine():
    """Collisions and a slow laser noise leave the phase of the transform, and nearly so the sine in its window."""
    curves = [
        Line(Setting()).evaluate(X, ["line"], **q)["line"]
        for q in ({}, {"alpha": -1.0}, {"alpha": 0.0}, {"lorentz": 0.3, "sigma2": 0.3})
    ]
    right, mirrored, none, broad = (read(X, v, FOUR).values[-1] for v in curves)
    assert mirrored == pytest.approx(-right, rel=1e-6)
    assert abs(none) < 1e-6
    assert broad == pytest.approx(right, rel=0.35)
