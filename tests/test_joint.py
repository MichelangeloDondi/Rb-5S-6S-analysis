"""The joint fit: several minima if the model lacks a part of the signal, laws that are not linear, and the laser noise
of a single sweep."""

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


def test_a_start_outside_the_table_of_the_line_is_refused():
    """The joint fit of chapter 17 gives an infinite chi squared there, so that a step that leads outside is taken back.
    Before the first values there is no step."""

    class Outside(JointFit):
        def _normal(self, p, local, keep=False):
            return np.inf, 0.0, 0.0, [None], []

    with pytest.raises(RuntimeError, match="first values"):
        Outside(two_peaks(), {"place": 3.5}).run()


@pytest.mark.parametrize("start", (1.0, -1.0))
def test_a_ratio_changes_by_a_fifth_at_most_and_keeps_its_sign(start):
    fit = JointFit([], {"gain": start, "place": start})
    for push in (30.0, -30.0):  # a step of 30 in both parameters
        (gain, place), _ = fit._step(fit.start, np.zeros((0, 3)), (0.0, np.eye(2), np.full(2, push), [], []), 0.0)
        assert place == start + push
        assert gain * start > 0.0 and abs(np.log(gain / start)) == pytest.approx(0.2)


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


class Product(Condition):
    """A peak whose place is the product of two shared parameters."""

    def quantities(self, parameters):
        return {"place": parameters["a"] * parameters["b"]}

    def links(self, parameters):
        return [("a", "place", parameters["b"]), ("b", "place", parameters["a"])]


def test_a_law_that_is_not_linear():
    nu = np.linspace(-10.0, 10.0, 401)
    sweep = nu, np.exp(-0.5 * (nu - 3.0) ** 2), np.full(nu.size, 0.01)
    condition = Product(Peak(), [sweep], {}, reference=1e-6)
    found = JointFit([condition], {"a": 1.0, "b": 2.6}, {"b": (2.5, 0.1)}).run(iterations=100)
    assert found["a"] * found["b"] == pytest.approx(3.0, abs=1e-4) and found["b"] == pytest.approx(2.5, abs=1e-3)
    assert found.error("a") == pytest.approx(3.0 * 0.1 / 2.5**2, rel=0.02)  # the error of b, since the place is known


class Wide(Peak):
    """The same peak at the place zero with a free variance, whose derivative follows from the heat equation."""

    def evaluate(self, nu, names, sigma2=0.0):
        s = 1.0 + sigma2
        line = np.exp(-0.5 * nu**2 / s) / s**0.5
        rows = {"line": line, "detuning": -nu / s * line, "sigma2": 0.5 * (nu**2 / s - 1.0) / s * line}
        return {name: rows[name] for name in names}


def test_every_sweep_may_have_its_own_laser_noise():
    nu, noise = np.linspace(-10.0, 10.0, 401), np.full(401, 0.001)
    own = 0.02, -0.01, 0.005, -0.015  # changes of the variance, with the mean zero
    sweeps = [(nu, Wide().evaluate(nu, ["line"], sigma2=0.3 + d)["line"], noise) for d in own]
    one = {"reference": 1e-6}
    depends = {"sigma2": {"sigma2": 1.0}}
    free = JointFit([Condition(Wide(), sweeps, depends, **one, flicker=0.02)], {"sigma2": 0.2}).run()
    fixed = JointFit([Condition(Wide(), sweeps, depends, **one)], {"sigma2": 0.2}).run()
    known = [Condition(Wide(), [s], depends, **one, blur=d) for s, d in zip(sweeps, own)]
    known = JointFit(known, {"sigma2": 0.2}).run()
    assert free["sigma2"] == pytest.approx(0.3, abs=1e-3) and known["sigma2"] == pytest.approx(0.3, abs=2e-4)
    assert free.chi2 < 10.0 and known.chi2 < 1.0 < 50.0 < fixed.chi2
    assert free.error("sigma2") > 0.02 / 4**0.5 > 2.0 * fixed.error("sigma2")  # the scatter of four sweeps


def test_noise_that_neighboring_samples_share():
    """The laser moves slowly while it crosses two lines. The fit then has the errors that its results show."""
    nu, noise, place = np.linspace(-10.0, 10.0, 401), np.full(401, 0.01), {"place": {"place": 1.0}}
    covariance = lambda distance: 0.02**2 * np.exp(-distance / 5.0)  # noqa: E731
    slow = np.linalg.cholesky(covariance(np.abs(nu[:, None] - nu)) + 1e-12 * np.eye(nu.size))
    rng, off, told = np.random.default_rng(2), [], []
    for _ in range(60):
        moved = slow @ rng.normal(size=nu.size)
        sweep = nu, np.exp(-0.5 * (nu + moved - 1.0) ** 2) + noise * rng.normal(size=nu.size), noise
        found = JointFit([Condition(Peak(), [sweep], place, reference=1e-6, slow=covariance)], {"place": 0.9}).run()
        off.append(found["place"] - 1.0)
        told.append(found.error("place"))
    plain = JointFit([Condition(Peak(), [sweep], place, reference=1e-6)], {"place": 0.9}).run()
    assert found["place"] == plain["place"] and np.std(off) == pytest.approx(np.mean(told), rel=0.25)
    assert np.mean(told) > 3.0 * plain.error("place")


def test_a_blurred_line_has_the_derivatives_of_a_wider_one():
    nu, names = np.linspace(-10.0, 10.0, 801), ["line", "detuning", "sigma2"]
    found = joint._blurred(Wide().evaluate(nu, names, sigma2=0.3), nu, 0.03)
    wider = Wide().evaluate(nu, names, sigma2=0.33)
    for name, limit in zip(names, (1e-4, 1e-3, 2e-3)):
        assert found[name] == pytest.approx(wider[name], abs=limit), name
    plain = Wide().evaluate(nu, names, sigma2=0.3)
    assert all(np.abs(plain[name] - wider[name]).max() > 5e-3 for name in names)
