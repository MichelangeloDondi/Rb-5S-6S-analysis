"""The four-peak design's rows carry the contrasts the record can read."""
import csv
import math
from pathlib import Path

import pytest

from rb5s6s import constants as K

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "results" / "four_peak_contrasts.csv"


def _rows():
    if not CSV.is_file():
        pytest.skip("results/four_peak_contrasts.csv not committed yet")
    return list(csv.DictReader(CSV.open(encoding="utf-8")))


def test_the_isotope_law_is_the_root_of_the_mass_ratio():
    rows = _rows()
    law = next(r for r in rows if r["quantity"] == "predicted_isotope_contrast")
    assert abs(float(law["value"]) - (math.sqrt(K.M_RB87_KG / K.M_RB85_KG) - 1.0)) < 1e-5


def test_every_contrast_carries_an_error_and_a_pooled_row():
    rows = _rows()
    for name in ("isotope", "F87", "F85", "interaction"):
        per = [r for r in rows if r["quantity"] == f"contrast_{name}" and not r["key"].startswith("pooled")]
        pooled = [r for r in rows if r["quantity"] == f"contrast_{name}" and r["key"].startswith("pooled")]
        assert per and pooled, name
        assert all(r["err"].strip() for r in per + pooled), f"{name}: an errless contrast"
        assert all("predicted" in r["note"] for r in per), f"{name}: a contrast without its prediction"


def test_the_branching_differences_are_the_cascade_tables():
    from rb5s6s.cascade import BRANCHING_F
    rows = _rows()
    b87 = next(r for r in rows if r["quantity"] == "branching_difference" and r["key"] == "87Rb_F2_minus_F1")
    assert abs(float(b87["value"]) - (BRANCHING_F["4207"] - BRANCHING_F["4121"])) < 1e-4


def test_the_amplitude_face_is_carried_with_its_sign_and_its_bar():
    """The F-dependent term has two faces: the width contrasts and the amplitudes' deviation from
    the thermal law.
    """
    rows = _rows()
    pred = [r for r in rows if r["quantity"] == "amplitude_face_predicted"]
    meas = [r for r in rows if r["quantity"] == "amplitude_face_measured"]
    cyc = [r for r in rows if r["quantity"] == "cycles_per_crossing_axis" and r["key"].endswith("_wcentral")]
    assert pred and meas and len(cyc) == 5
    assert all(float(r["value"]) > 0 for r in pred)
    vals = [float(r["value"]) for r in cyc]
    assert vals == sorted(vals) and vals[-1] > 10 * vals[0]
    assert all(r["err"].strip() and "between-block systematic" in r["note"] for r in meas)

    ladder = [r for r in rows if r["quantity"] == "cycles_per_crossing_axis"
              and r["key"].startswith("P225_w")]
    def _w_um(key):
        tail = key.split("_w")[1]
        return K.W0_CENTRAL_M * 1e6 if tail == "central" else float(tail)
    by_waist = sorted(ladder, key=lambda r: -_w_um(r["key"]))
    assert len(by_waist) >= 4, f"the waist ladder is {len(by_waist)} rows"
    vals_w = [float(r["value"]) for r in by_waist]
    waists = [_w_um(r["key"]) for r in by_waist]
    import importlib.util as _il
    _s = _il.spec_from_file_location("_fp", ROOT / "scripts" / "run_four_peak_contrasts.py")
    _fp = _il.module_from_spec(_s); _s.loader.exec_module(_fp)
    _grid = [14.0 + 0.1 * i for i in range(61)]          # 14.0 to 20.0 um
    _cyc = [_fp._cycles_per_crossing(0.225, w * 1e-6) for w in _grid]
    turnover = _grid[max(range(len(_grid)), key=lambda i: _cyc[i])]
    assert 15.0 < turnover < 18.0, f"the turnover moved to {turnover} um; re-read this guard"
    for (wa, va), (wb, vb) in zip(zip(waists, vals_w), list(zip(waists, vals_w))[1:]):
        near_a, near_b = abs(wa - turnover), abs(wb - turnover)
        if near_a == near_b:
            continue
        closer_is_b = near_b < near_a
        assert (vb > va) == closer_is_b, (
            f"the cycles per crossing are not single-peaked about the measured "
            f"turnover at {turnover:.2f} um: w={wa} gives {va} and w={wb} gives "
            f"{vb}, but {'the latter' if closer_is_b else 'the former'} is the "
            "rung nearer the peak and should carry the larger value. This is "
            "what the weak-drive closed form got wrong, and asserting bare "
            "monotonicity hid it twice: "
            + ", ".join(f"{r['key']}={r['value']}" for r in by_waist))
