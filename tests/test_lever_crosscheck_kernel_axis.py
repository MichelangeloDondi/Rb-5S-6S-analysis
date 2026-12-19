"""Tests of the third model-form axis (the laser-kernel component) of the lever cross-check."""
from __future__ import annotations

from pathlib import Path

import pytest

from rb5s6s import lever_crosscheck as LC

ROOT = Path(__file__).resolve().parents[1]


def component_range_mhz() -> tuple[float, float]:
    """Range of the values that `results/lorentzian_component.csv` fits for this component."""
    import csv
    vals = []
    with (ROOT / "results" / "lorentzian_component.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row.get("quantity") == "gamma_l_equiv" and row.get("value"):
                try:
                    vals.append(float(row["value"]))
                except ValueError:
                    pass
    assert len(vals) >= 4, (
        f"expected one fitted component per peak, found {len(vals)}: this "
        "guard's range would otherwise be derived from a population too small "
        "to bound anything")
    return min(vals), max(vals)


def test_the_measured_component_lies_inside_what_the_kernel_chain_fits():
    lo, hi = component_range_mhz()
    assert lo <= LC.GAMMA_L_MEASURED_MHZ <= hi, (
        f"GAMMA_L_MEASURED_MHZ={LC.GAMMA_L_MEASURED_MHZ} is outside the "
        f"{lo} to {hi} MHz that lorentzian_component.csv fits, so it is not the measured "
        "value this module says it is")


def test_the_kernel_cell_is_the_primary_corner_one_step_along_the_new_axis():
    assert LC.KERNEL_CELL[:2] == LC.PRIMARY, (
        "the kernel cell must differ from the primary corner in the new axis "
        f"only, otherwise its difference is not due to that axis: {LC.KERNEL_CELL} against "
        f"{LC.PRIMARY}")
    assert LC.KERNEL_CELL[2] == LC.GAMMA_L_MEASURED_MHZ


def test_the_axis_is_not_a_fourth_member_of_the_published_grid():
    """`beta_err_modelform` is defined over three grid cells; the kernel cell is not a fourth."""
    assert len(LC.GRID_CELLS) == 3, LC.GRID_CELLS
    assert all(len(c) == 2 for c in LC.GRID_CELLS), LC.GRID_CELLS
    assert LC.KERNEL_CELL not in LC.GRID_CELLS


def test_fit_hands_the_component_to_the_fitter(monkeypatch):
    """_fit passes the kernel component to fit_global (checked on the call itself)."""
    seen = {}

    def _spy(blocks, **kw):
        seen.update(kw)
        return {"beta_by_isotope": {}, "beta_err_by_isotope": {},
                "chi2_red": 1.0, "chi2_whitened": 1.0}

    monkeypatch.setattr(LC, "fit_global", _spy)
    LC._fit([], "exp", "per_T", 0.93, 110.0, LC.GAMMA_L_MEASURED_MHZ)
    assert seen.get("gamma_l") == LC.GAMMA_L_MEASURED_MHZ, (
        f"_fit did not pass the component through: fit_global saw "
        f"gamma_l={seen.get('gamma_l')!r}")


def test_the_default_call_still_asks_for_zero(monkeypatch):
    """The default component is an exact float zero, so existing cells are unchanged."""
    seen = {}

    def _spy(blocks, **kw):
        seen.update(kw)
        return {"beta_by_isotope": {}, "beta_err_by_isotope": {},
                "chi2_red": 1.0, "chi2_whitened": 1.0}

    monkeypatch.setattr(LC, "fit_global", _spy)
    LC._fit([], "exp", "per_T", 0.93, 110.0)
    assert seen.get("gamma_l") == 0.0 and isinstance(seen.get("gamma_l"), float)


@pytest.mark.parametrize("field", ["err_kernel", "kernel_cell", "kernel_beta",
                                   "kernel_chi2_red", "kernel_chi2_whitened",
                                   "primary_chi2_whitened"])
def test_the_result_reports_the_axis(field):
    """The result of lever_crosscheck_beta contains each field of the kernel axis."""
    import inspect
    src = inspect.getsource(LC.lever_crosscheck_beta)
    assert f'"{field}"' in src, (
        f"lever_crosscheck_beta no longer returns {field!r}, so the row of the "
        "script for the new axis would be missing")


def _component_rows():
    import csv
    from rb5s6s import config as C
    with (C.RESULTS_DIR / "lorentzian_component.csv").open(encoding="utf-8", newline="") as fh:
        rd = csv.DictReader(fh)
        return rd.fieldnames, list(rd)


def _write_rows(path, fieldnames, rows):
    import csv
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def test_the_component_is_the_kernel_chains_own_mean_row():
    """The component equals the weighted-mean row of lorentzian_component.csv, its single source."""
    _, rows = _component_rows()
    chain = [float(r["value"]) for r in rows
             if r.get("scope") == "all" and r.get("quantity") == "gamma_l_weighted_mean"]
    assert len(chain) == 1, f"expected one mean row in lorentzian_component.csv, found {len(chain)}"
    assert LC.GAMMA_L_MEASURED_MHZ == round(chain[0], 3)


@pytest.mark.parametrize("case", ["stale", "missing"])
def test_a_mean_row_that_differs_from_its_members_raises(tmp_path, monkeypatch, case):
    """A mean row that disagrees with its per-peak rows, and a file without a mean row, both
    raise an error.
    """
    from rb5s6s import config as C
    fieldnames, rows = _component_rows()
    out = []
    for r in rows:
        if r.get("scope") == "all" and r.get("quantity") == "gamma_l_weighted_mean":
            if case == "missing":
                continue
            r = dict(r, value=f"{float(r['value']) + 0.01:.6f}")
        out.append(r)
    _write_rows(tmp_path / "lorentzian_component.csv", fieldnames, out)
    monkeypatch.setattr(C, "RESULTS_DIR", tmp_path)
    with pytest.raises(ValueError):
        LC._gamma_l_weighted_mean_mhz()
