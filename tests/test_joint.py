"""The joint fit of a model that lacks a part of the signal: it has several minima, and the lowest one counts."""

import numpy as np
import pytest

from rb5s6s import joint
from rb5s6s.joint import Condition, JointFit, lowest


class Peak:
    """One Gaussian peak at a free place, with the interface of the lines of model.py."""

    def evaluate(self, nu, names, place=0.0):
        line = np.exp(-0.5 * (nu - place) ** 2)
        rows = {"line": line, "place": (nu - place) * line, "detuning": (place - nu) * line}
        return {name: rows[name] for name in names}


def two_peaks():
    """A sweep with a small peak at -4 and one of twice its height at +4, for a model that knows only one peak."""
    nu = np.linspace(-10.0, 10.0, 401)
    signal = 0.5 * np.exp(-0.5 * (nu + 4.0) ** 2) + np.exp(-0.5 * (nu - 4.0) ** 2)
    return [Condition(Peak(), [(nu, signal, np.full(nu.size, 0.01))], {"place": {"place": 1.0}}, reference=1e-6)]


def test_the_lowest_minimum_counts():
    near, far = (JointFit(two_peaks(), {"place": v}).run(iterations=200) for v in (-3.5, 3.5))
    assert near["place"] == pytest.approx(-4.0, abs=0.1) and far["place"] == pytest.approx(4.0, abs=0.1)
    assert near.chi2 > 2.0 * far.chi2
    for starts in (({"place": -3.5}, {"place": 3.5}), ({"place": 3.5}, {"place": -3.5})):
        found = lowest(two_peaks(), starts, iterations=200)
        assert found.chi2 == pytest.approx(far.chi2) and found["place"] == pytest.approx(far["place"])


def test_a_start_whose_fit_does_not_end_is_left_out():
    assert lowest(two_peaks(), ({"place": 3.5},), iterations=200).chi2 > 0.0
    with pytest.raises(RuntimeError):
        lowest(two_peaks(), ({"place": 3.5},), iterations=1, tolerance=0.0)


def test_a_restart_that_ends_higher_is_not_at_rest(monkeypatch):
    ends = iter([10.0] + 7 * [25.0] + [30.0, 30.2])

    class Fit:
        def __init__(self, conditions, start, *_):
            self.names, self.values, self.chi2 = list(start), list(start.values()), next(ends)

        def run(self, **_):
            return self

    monkeypatch.setattr(joint, "JointFit", Fit)
    assert lowest([], ({"a": 1.0}, {"a": 2.0})).chi2 == 30.0  # the first start never comes back to 10


def test_a_fit_at_its_minimum_ends_although_rounding_raises_chi_squared():
    class Rough(JointFit):
        """Every calculation after the first one gives a chi squared that is a little too high, as in a large fit."""

        count = 0

        def _normal(self, *arguments, **options):
            self.count += 1
            chi2, *others = super()._normal(*arguments, **options)
            return chi2 + 0.002 * (self.count > 1), *others

    exact = JointFit(two_peaks(), {"place": 3.9}).run()
    again = Rough(two_peaks(), {"place": exact["place"]})
    found = again.run(iterations=30, tolerance=0.1)
    assert found["place"] == exact["place"] and again.count == 3
    assert found.chi2 == pytest.approx(exact.chi2, abs=1e-3)  # the lower point counts
