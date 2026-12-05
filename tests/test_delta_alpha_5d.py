"""The Hamilton-anchored 5D differential, which two producers now share."""
from __future__ import annotations

import math

import pytest

from rb5s6s import polarizability as pol


def test_it_vanishes_at_the_measured_magic_wavelength():
    """The construction's DEFINING property, and the one anchor it has."""
    assert pol.delta_alpha_5d(pol.MAGIC_5S5D52_EXP_NM) == pytest.approx(0.0, abs=1e-9)


def test_the_drive_value_is_the_one_the_projections_producer_publishes():
    """The magnitude `results/projections.csv` carries for this rung."""
    lam = 2e7 / pol.E_5D52_CM
    assert abs(pol.delta_alpha_5d(lam)) == pytest.approx(28648.7, rel=1e-4)


def test_the_sign_is_opposite_to_the_6S_differential():
    """The 5D rung sits on the far side of its own pole from 5S, so its differential carries the
    opposite sign to 6S's.
    """
    lam = 2e7 / pol.E_5D52_CM
    assert pol.delta_alpha_5d(lam) * pol.delta_alpha(2e7 / pol.E_6S_CM) < 0.0


@pytest.mark.parametrize("lam", [778.1042e-9, 7.781e-7, 1.0])
def test_the_units_trap_is_inherited(lam):
    """It calls `alpha_5s`, which traps metres passed for nanometres."""
    with pytest.raises(ValueError, match="NANOMETRES"):
        pol.delta_alpha_5d(lam)


def test_just_above_the_trap_it_answers():
    """The other side of the same probe, so the guard is shown to be a trap on a unit mistake and
    not a range restriction.
    """
    value = pol.delta_alpha_5d(60.0)
    assert math.isfinite(value), "just above the trap the routine must answer"
    assert abs(value) < 1e6
    assert math.isfinite(pol.delta_alpha_5d(50.0)), \
        "50.0 is inside the trap's admitted range and must answer"
    with pytest.raises(ValueError, match="NANOMETRES"):
        pol.delta_alpha_5d(49.0)


def test_it_moves_away_from_the_anchor_and_in_one_direction():
    """A tolerance probe on both sides: the differential is monotone in the 1.9 nm between the
    magic wavelength and the drive, since one near-resonant pole dominates it there.
    """
    mag = pol.MAGIC_5S5D52_EXP_NM
    vals = [pol.delta_alpha_5d(mag + d) for d in (0.4, 0.8, 1.2, 1.6, 1.9)]
    assert all(b > a for a, b in zip(vals, vals[1:])) or \
           all(b < a for a, b in zip(vals, vals[1:]))
