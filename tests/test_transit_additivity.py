"""The guided transit kernel enters the width at SECOND order, and stays so."""
from __future__ import annotations

import csv

import pytest

from rb5s6s import config as C
from rb5s6s.fibre import TRANSIT_KERNEL_FACTOR

CSV = C.RESULTS_DIR / "transit_additivity.csv"
BRANCHES = ("single_velocity", "ensemble_flux", "ensemble_speed")


def _rows():
    if not CSV.is_file():
        pytest.skip(f"{CSV.name} not produced yet")
    with CSV.open(newline="") as fh:
        return list(csv.DictReader(fh))


def _val(rows, branch, quantity):
    for r in rows:
        if r["branch"] == branch and r["quantity"] == quantity:
            return float(r["value"])
    raise AssertionError(f"no row {branch}/{quantity} in {CSV.name}")


@pytest.mark.parametrize("branch", BRANCHES)
def test_the_producers_kernel_is_the_records_kernel(branch):
    """A producer computing its own kernel answers its own question."""
    d = _val(_rows(), branch, "kernel_fwhm_vs_package")
    assert d < 1e-3, (
        f"{branch}: this producer's kernel differs from transit_fwhm by "
        f"{d:.2%}. TRANSIT_KERNEL_FACTOR[{branch!r}] = "
        f"{TRANSIT_KERNEL_FACTOR[branch]}. The defect this file exists for was "
        "exactly a kernel that was not the record's own.")


@pytest.mark.parametrize("branch", BRANCHES)
def test_the_added_width_scales_as_T_and_not_as_its_square_root(branch):
    """The added width scales as T and not as its square root."""
    p = _val(_rows(), branch, "temperature_exponent")
    assert 0.9 < p < 1.1, (
        f"{branch}: the added width scales as T**{p:.3f}. Second order gives "
        "1; LINEAR ADDITIVITY GIVES 0.5, because the kernel's own FWHM goes as "
        "sqrt(T). A value near 0.5 means the retracted 'adds exactly' claim "
        "has returned in the arithmetic even if the prose says otherwise.")


@pytest.mark.parametrize("branch", BRANCHES)
def test_the_gap_shrinks_as_the_kernel_narrows(branch):
    """The gap is a first-order term, so it must fall with temperature."""
    rows = _rows()
    hot = abs(_val(rows, branch, "gaussian_curvature_gap_170uK"))
    cold = abs(_val(rows, branch, "gaussian_curvature_gap_10uK"))
    assert cold < hot, (
        f"{branch}: the two-route gap is {cold} at 10 uK and {hot} at 170 uK. "
        f"It should FALL as the kernel narrows, because it is the first-order "
        f"term in sigma_nu/gamma. If it does not, the disagreement is not a "
        f"first-order effect and one of the routes is wrong.")


def test_the_two_routes_agree_to_about_a_tenth():
    """Two routes sharing no code must land on one number, or neither is it."""
    rows = _rows()
    gaps = {b: _val(rows, b, "gaussian_curvature_gap_170uK")
            for b in ("single_velocity", "ensemble_flux", "ensemble_speed")}
    bad = {b: g for b, g in gaps.items() if abs(g) > 0.15}
    assert not bad, (
        f"two independent routes to the added width disagree by more than "
        f"15 per cent: {bad}. All three branches: {gaps}. They share no code, "
        f"so this is a defect in one of them and not a property of the "
        f"kernel.")


def test_the_curvature_matched_gaussian_overshoots_on_every_branch():
    """The sign is part of the answer, so it is asserted rather than absorbed."""
    rows = _rows()
    for b in ("single_velocity", "ensemble_flux", "ensemble_speed"):
        g = _val(rows, b, "gaussian_curvature_gap_170uK")
        assert g < 0, (
            f"{b}: the curvature-matched Gaussian should overshoot the full "
            f"convolution, so the signed gap should be negative and it is "
            f"{g}. If this flips, check the velocity weight in "
            f"`_second_order_prediction` before believing it.")
