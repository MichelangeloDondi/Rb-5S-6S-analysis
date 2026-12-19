"""The guided transit kernel enters the width at second order."""
from __future__ import annotations

import csv

import pytest

from rb5s6s import config as C
from rb5s6s.fiber import TRANSIT_KERNEL_FACTOR

CSV = C.RESULTS_DIR / "transit_additivity.csv"
BRANCHES = ("single_velocity", "ensemble_flux", "ensemble_speed")


def _rows():
    with CSV.open(newline="") as fh:
        return list(csv.DictReader(fh))


def _val(rows, branch, quantity):
    for r in rows:
        if r["branch"] == branch and r["quantity"] == quantity:
            return float(r["value"])
    raise AssertionError(f"no row {branch}/{quantity} in {CSV.name}")


@pytest.mark.parametrize("branch", BRANCHES)
def test_the_kernel_of_the_script_is_the_kernel_of_the_package(branch):
    """The kernel used by the script is the kernel of the package."""
    d = _val(_rows(), branch, "kernel_fwhm_vs_package")
    assert d < 1e-3, (
        f"{branch}: the kernel of the script differs from transit_fwhm by "
        f"{d:.2%}. TRANSIT_KERNEL_FACTOR[{branch!r}] = "
        f"{TRANSIT_KERNEL_FACTOR[branch]}. The kernel must be the one of the package.")


@pytest.mark.parametrize("branch", BRANCHES)
def test_the_added_width_scales_as_T_and_not_as_its_square_root(branch):
    """The added width scales as T and not as its square root."""
    p = _val(_rows(), branch, "temperature_exponent")
    assert 0.9 < p < 1.1, (
        f"{branch}: the added width scales as T**{p:.3f}. Second order gives "
        "1 and linear additivity gives 0.5, because the FWHM of the kernel goes as "
        "sqrt(T). A value near 0.5 means that the widths were added linearly.")


@pytest.mark.parametrize("branch", BRANCHES)
def test_the_gap_shrinks_as_the_kernel_narrows(branch):
    """The gap is a first-order term, so it falls with temperature."""
    rows = _rows()
    hot = abs(_val(rows, branch, "gaussian_curvature_gap_170uK"))
    cold = abs(_val(rows, branch, "gaussian_curvature_gap_10uK"))
    assert cold < hot, (
        f"{branch}: the two-route gap is {cold} at 10 uK and {hot} at 170 uK. "
        f"It should fall as the kernel narrows, because it is the first-order "
        f"term in sigma_nu/gamma. If it does not, the disagreement is not a "
        f"first-order effect and one of the two routes is wrong.")


def test_the_two_routes_agree_to_about_a_tenth():
    """Two routes that share no code give the same number within about 15 percent."""
    rows = _rows()
    gaps = {b: _val(rows, b, "gaussian_curvature_gap_170uK")
            for b in ("single_velocity", "ensemble_flux", "ensemble_speed")}
    bad = {b: g for b, g in gaps.items() if abs(g) > 0.15}
    assert not bad, (
        f"two independent routes to the added width disagree by more than "
        f"15 percent: {bad}. All three branches: {gaps}. The routes share no code, "
        f"so the difference indicates an error in one of them and not a property of the "
        f"kernel.")


def test_the_curvature_matched_gaussian_overshoots_on_every_branch():
    """The signed gap is negative on every branch."""
    rows = _rows()
    for b in ("single_velocity", "ensemble_flux", "ensemble_speed"):
        g = _val(rows, b, "gaussian_curvature_gap_170uK")
        assert g < 0, (
            f"{b}: the curvature-matched Gaussian should overshoot the full "
            f"combined line, so the signed gap should be negative and it is "
            f"{g}. If the sign changes, check the velocity weight in "
            f"`_second_order_prediction`.")
