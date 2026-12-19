"""The table of the wing check (results/wing_check.csv): a null result at every temperature."""

import csv
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from rb5s6s import config as C  # noqa: E402

CSV = C.RESULTS_DIR / "wing_check.csv"


def rows():
    return list(csv.DictReader(open(CSV)))


def val(quantity, key):
    for r in rows():
        if r["quantity"] == quantity and r["key"] == key:
            return float(r["value"]), float(r["err"] or "nan")
    raise KeyError((quantity, key))


def test_the_table_has_a_summary_row_with_an_uncertainty():
    v, e = val("f_wing_red_130C", "summary")
    assert e > 0


def test_the_asymmetry_at_the_highest_density_is_compatible_with_zero():
    """At 130 C, where the density is 48 times that at 70 C, the difference of the red and blue
    wings is compatible with zero with an uncertainty below 0.5 percent of the peak.
    """
    v, e = val("asymmetry_130C", "summary")
    assert e < 0.005
    assert abs(v) < 3 * e


def test_the_asymmetry_is_compatible_with_zero_at_every_temperature():
    for T in ("T70", "T90", "T110", "T130"):
        v, e = val("asymmetry_red_minus_blue", T)
        assert abs(v) < 3 * e, (T, v, e)


def test_the_red_wing_does_not_grow_with_the_density():
    """A collisional satellite would make the red fraction at 130 C much larger than at 70 C."""
    v70, e70 = val("f_wing_red_mean", "T70")
    v130, e130 = val("f_wing_red_mean", "T130")
    assert v130 - v70 < 3 * (e70**2 + e130**2) ** 0.5


def test_all_sixteen_conditions_are_present_on_both_sides():
    n = sum(1 for r in rows() if r["quantity"] in ("f_wing_red", "f_wing_blue")
            and "_T" in r["key"])
    assert n == 32, n
