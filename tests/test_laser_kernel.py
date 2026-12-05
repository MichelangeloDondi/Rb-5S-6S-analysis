"""The laser kernel as a model-form systematic, as a guard on its result."""

import csv
import statistics
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "results" / "laser_kernel.csv"
HEADLINE = ROOT / "results" / "kernel_headline.csv"


def _rows(path=CSV):
    if not path.exists():
        pytest.skip(f"{path.name} is not present in this checkout")
    return list(csv.DictReader(open(path)))


def test_every_condition_was_fitted_under_both_kernels():
    rows = _rows()
    assert len(rows) >= 30, f"only {len(rows)} conditions"
    for r in rows:
        for k in ("chi2_red_gaussian", "chi2_red_lorentzian"):
            assert float(r[k]) > 0.0, (k, r)
        for k in ("gamma_coll_gaussian", "gamma_coll_lorentzian"):
            assert float(r[k]) >= 0.0, (k, r)


def test_the_kernel_choice_is_a_large_lever_on_the_HEADLINE_coefficient():
    """The lever claim, moved to the quantity that actually carries it."""
    rows = _rows(HEADLINE)
    shifts = [abs(float(r["beta_frac_shift"])) for r in rows]
    med = statistics.median(shifts)
    assert med > 0.20, (
        f"median headline shift {med:.1%} has collapsed below a fifth; re-read the kernel lever")
    beyond = sum(1 for r in rows if abs(float(r["beta_shift_in_sigma"])) > 3.0)
    assert beyond >= 2, (
        f"only {beyond} of {len(rows)} peaks move beyond three sigma under the kernel switch")


def test_the_gaussian_arm_cannot_fit_worse_because_it_CONTAINS_the_other():
    """Not evidence about the laser."""
    rows = _rows()
    worse = sum(1 for r in rows if float(r["delta_chi2"]) >= -0.05)
    assert worse == len(rows), (
        f"the Lorentzian kernel fits better at {len(rows) - worse} "
        f"condition(s). The Lorentzian model is CONTAINED in the Gaussian "
        f"one, so this cannot happen from the data. It means the Gaussian "
        f"arm's optimiser did not converge there, even at its boundary")
    assert all(r.get("gaussian_arm") in ("free", "boundary") for r in rows), \
        "the producer names which Gaussian fit it reports"


def test_the_nested_likelihood_ratio_is_reported_and_self_consistent():
    """The quantity that replaced the withdrawn sign test."""
    rows = _rows()
    for k in ("n_points", "dof", "delta_chi2"):
        assert k in rows[0], (
            f"{k} is missing: the nested likelihood ratio cannot be "
            f"recomputed from the CSV, so the numbers quoted in the docs "
            f"would be orphan literals")
    for r in rows:
        want = float(r["chi2_red_diff"]) * int(r["dof"])
        assert abs(float(r["delta_chi2"]) - want) < 0.5 * max(1.0, abs(want) * 1e-3), (
            f"delta_chi2 {r['delta_chi2']} does not match chi2_red_diff x dof "
            f"({want:.1f}) at {r['peak']} {r['T']}C {r['P']}mW")


def test_a_pure_lorentzian_laser_is_excluded_at_half_the_conditions():
    """The surviving claim, stated as a count rather than as a p-value."""
    dchi2 = [float(r["delta_chi2"]) for r in _rows()]
    strong = sum(1 for d in dchi2 if d > 9.0)      # three sigma, one parameter
    assert strong >= 12, (
        f"only {strong} of {len(dchi2)} conditions exclude a purely "
        f"Lorentzian laser contribution above three sigma; the record's "
        f"Gaussian assumption rests on this margin")
    assert statistics.median(dchi2) > 4.0, (
        f"median delta chi2 {statistics.median(dchi2):.1f} has collapsed")


def test_the_result_is_a_diagnostic_and_not_a_bound():
    """Nothing here measures a physical coefficient."""
    for r in _rows():
        assert r["status"] == "DIAGNOSTIC", r
