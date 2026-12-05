"""The third model-form axis is WIRED, not merely declared."""
from __future__ import annotations

from pathlib import Path

import pytest

from rb5s6s import lever_crosscheck as LC

ROOT = Path(__file__).resolve().parents[1]


def kernel_k3_range_mhz() -> tuple[float, float]:
    """What `results/kernel_k3.csv` FITS for this component, read from the file."""
    import csv
    vals = []
    with (ROOT / "results" / "kernel_k3.csv").open(encoding="utf-8") as fh:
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
    lo, hi = kernel_k3_range_mhz()
    assert lo <= LC.GAMMA_L_MEASURED_MHZ <= hi, (
        f"GAMMA_L_MEASURED_MHZ={LC.GAMMA_L_MEASURED_MHZ} is outside the "
        f"{lo} to {hi} MHz that kernel_k3.csv fits, so it is not the measured "
        "value this module says it is")


def test_the_kernel_cell_is_the_primary_corner_one_step_along_the_new_axis():
    assert LC.KERNEL_CELL[:2] == LC.PRIMARY, (
        "the kernel cell must differ from the primary corner in the new axis "
        f"ALONE, or its difference is not that axis: {LC.KERNEL_CELL} against "
        f"{LC.PRIMARY}")
    assert LC.KERNEL_CELL[2] == LC.GAMMA_L_MEASURED_MHZ


def test_the_axis_is_not_a_fourth_member_of_the_published_grid():
    """`beta_err_modelform` is a pushed number defined over three cells."""
    assert len(LC.GRID_CELLS) == 3, LC.GRID_CELLS
    assert all(len(c) == 2 for c in LC.GRID_CELLS), LC.GRID_CELLS
    assert LC.KERNEL_CELL not in LC.GRID_CELLS


def test_fit_hands_the_component_to_the_fitter(monkeypatch):
    """The wiring itself, read at the call rather than at the flag."""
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
    """Every existing cell must be byte-identical, which means an exact zero."""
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
    """A guard on the RETURN shape, so a consumer cannot silently drop the row."""
    import inspect
    src = inspect.getsource(LC.lever_crosscheck_beta)
    assert f'"{field}"' in src, (
        f"lever_crosscheck_beta no longer returns {field!r}, so the producer's "
        "row for the new axis would vanish without any test failing")


def _kernel_k3_rows():
    import csv
    from rb5s6s import config as C
    with (C.RESULTS_DIR / "kernel_k3.csv").open(encoding="utf-8", newline="") as fh:
        rd = csv.DictReader(fh)
        return rd.fieldnames, list(rd)


def _write_rows(path, fieldnames, rows):
    import csv
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def test_the_component_is_the_kernel_chains_own_mean_row():
    """The repair reads the chain's row, so the constant has one producer."""
    _, rows = _kernel_k3_rows()
    chain = [float(r["value"]) for r in rows
             if r.get("scope") == "all" and r.get("quantity") == "k2p5_gamma_l_weighted_mean"]
    assert len(chain) == 1, f"expected one mean row in kernel_k3.csv, found {len(chain)}"
    assert LC.GAMMA_L_MEASURED_MHZ == round(chain[0], 3)


@pytest.mark.parametrize("plant", ["stale", "missing"])
def test_a_mean_row_that_left_its_members_is_refused(tmp_path, monkeypatch, plant):
    """Both ways: a mean row moved off its per-peak rows, and a file without one."""
    from rb5s6s import config as C
    fieldnames, rows = _kernel_k3_rows()
    out = []
    for r in rows:
        if r.get("scope") == "all" and r.get("quantity") == "k2p5_gamma_l_weighted_mean":
            if plant == "missing":
                continue
            r = dict(r, value=f"{float(r['value']) + 0.01:.6f}")
        out.append(r)
    _write_rows(tmp_path / "kernel_k3.csv", fieldnames, out)
    monkeypatch.setattr(C, "RESULTS_DIR", tmp_path)
    with pytest.raises(ValueError):
        LC._kernel_k3_weighted_mean_mhz()
