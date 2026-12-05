"""The ramp's coded side and the adopted polarizability must agree."""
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
    """Neither side is ambiguous, so a disagreement is real and not noise."""
    y = stark_ramp(_GRID, 1.0)
    blue, red = y[_GRID > 0].sum(), y[_GRID < 0].sum()
    assert min(blue, red) < 1e-6 * max(blue, red), (
        "the ramp is two-sided, so 'which side' has no answer and this "
        "guard's premise is wrong")
    assert DELTA_ALPHA_AU != 0.0


def test_the_ramp_side_matches_the_adopted_polarizability():
    """A level shifts by dE = -alpha E^2 / 4, so a negative differential polarizability moves the
    transition BLUE, and the kernel was the statement that changed: `lineshape.stark_ramp` now
    carries its mass at positive detuning.
    """
    assert _ramp_side() == _polarizability_side(), (
        f"the adopted Delta_alpha = {DELTA_ALPHA_AU} a.u. implies a "
        f"{'blue' if _polarizability_side() > 0 else 'red'} shift, and "
        f"stark_ramp carries its mass on the "
        f"{'blue' if _ramp_side() > 0 else 'red'} side")


def test_both_halves_are_on_the_side_the_ruling_names():
    """Pins each half separately, so a change in either is visible here."""
    assert _polarizability_side() == 1, "the adopted value no longer implies blue"
    assert _ramp_side() == 1, "the kernel is no longer blue-sided"
