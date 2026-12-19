"""The reference point is read from the table of the line fits and computed from the assumed waist."""
from __future__ import annotations

import csv
import math

import pytest

from rb5s6s import config as C
from rb5s6s import constants as K
from rb5s6s.reference_point import REFERENCE_CONDITION, reference_point


def test_the_point_holds_the_tabulated_widths_and_the_transit_width_of_the_waist():
    p = reference_point()
    role, peak, T, P = REFERENCE_CONDITION
    with open(C.RESULTS_DIR / "linefit_conditions.csv", newline="", encoding="utf-8") as fh:
        row = next(r for r in csv.DictReader(fh) if (r["role"], r["peak"], r["T"], r["P"]) == (role, peak, T, P))
    assert p["gamma_coll"] == float(row["gamma_coll"]) and p["sigma_laser"] == float(row["sigma_laser"])
    assert p["transit_fwhm"] == K.transit_fwhm_from_w0(C.W0_CENTRAL_M, float(T))
    assert all(math.isfinite(v) and v > 0 for v in p.values())


def test_a_missing_condition_raises_an_error(tmp_path):
    (tmp_path / "linefit_conditions.csv").write_text("role,peak,T,P,gamma_coll,sigma_laser\np_sweep,4121,130,225,0.3,0.5\n")
    with pytest.raises(KeyError, match="no default value"):
        reference_point(str(tmp_path))


