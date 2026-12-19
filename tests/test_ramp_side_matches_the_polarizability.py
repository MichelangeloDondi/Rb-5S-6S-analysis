"""The side of the AC-Stark ramp in the code must agree with the adopted polarizability."""
from __future__ import annotations

import numpy as np

from rb5s6s.constants import DELTA_ALPHA_AU
from rb5s6s.lineshape import stark_ramp

_GRID = np.linspace(-2.0, 2.0, 401)


def _ramp_side() -> int:
    """+1 if the kernel carries its mass blue, -1 if red."""
    y = stark_ramp(_GRID, 1.0)
    return 1 if y[_GRID > 0].sum() > y[_GRID < 0].sum() else -1


def _polarizability_side() -> int:
    """+1 for a blue shift, from dE = -alpha E^2/4 and the adopted value."""
    return 1 if DELTA_ALPHA_AU < 0 else -1


def test_the_two_sides_are_each_well_defined():
    """Each side is unambiguous, so a disagreement between them is real."""
    y = stark_ramp(_GRID, 1.0)
    blue, red = y[_GRID > 0].sum(), y[_GRID < 0].sum()
    assert min(blue, red) < 1e-6 * max(blue, red), (
        "the ramp is two-sided, so 'which side' has no answer and this "
        "test's premise does not hold")
    assert DELTA_ALPHA_AU != 0.0


def test_the_ramp_side_matches_the_adopted_polarizability():
    """A level shifts by dE = -alpha E^2 / 4, so a negative differential polarizability moves the
    transition to the blue, and `lineshape.stark_ramp` carries its mass at positive detuning.
    """
    assert _ramp_side() == _polarizability_side(), (
        f"the adopted Delta_alpha = {DELTA_ALPHA_AU} a.u. implies a "
        f"{'blue' if _polarizability_side() > 0 else 'red'} shift, and "
        f"stark_ramp carries its mass on the "
        f"{'blue' if _ramp_side() > 0 else 'red'} side")


def test_both_halves_are_on_the_side_the_ruling_names():
    """Pin each side separately, so that a change in either is visible here."""
    assert _polarizability_side() == 1, "the adopted value no longer implies a blue shift"
    assert _ramp_side() == 1, "the kernel no longer lies on the blue side"
