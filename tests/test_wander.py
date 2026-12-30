"""Random walk of the laser frequency during a sweep."""

import numpy as np
import pytest

from rb5s6s.wander import REACH, drawn, growth, leaning, modes

FAR = np.linspace(-12.0, 12.0, 97)


def walk(x):
    """Covariance of a random walk that starts at zero and goes its own way on each side."""
    same_side = np.sign(x[:, None]) * np.sign(x[None, :]) > 0
    return growth() * np.where(same_side, np.minimum(np.abs(x[:, None]), np.abs(x[None, :])), 0.0)


def test_the_modes_add_up_to_a_random_walk():
    found = sum(np.outer(shape(FAR), shape(FAR)) * size**2 for shape, size in modes(number=400).values())
    assert found == pytest.approx(walk(FAR), abs=0.01 * growth() * REACH)


def test_the_mean_of_many_sweeps_wanders_less():
    one, hundred = modes(1), modes(100)
    assert all(hundred[name][1] == pytest.approx(0.1 * one[name][1]) for name in one)


def test_a_drawn_walk_has_the_same_spread():
    x, rng = np.arange(-20.0, 20.0, 0.05), np.random.default_rng(1)
    walks = np.array([drawn(x, rng, center=0.0) for _ in range(2000)])
    for place in (-10.0, 5.0):
        assert walks[:, np.argmin(np.abs(x - place))].var() == pytest.approx(growth() * abs(place), rel=0.1)


def test_the_part_that_makes_the_line_lean_is_equal_on_both_sides():
    """The mean of the walk and of its mirror image. Its covariance is that of the two sides together, over two."""
    whole = walk(FAR)
    even = 0.25 * (whole + whole[::-1] + whole[:, ::-1] + whole[::-1, ::-1])
    assert leaning(FAR, np.ones(FAR.size)) * growth() / growth(1.0) == pytest.approx(even)
