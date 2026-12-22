import numpy as np
import pytest

from rb5s6s.campaign import fit_campaign
from rb5s6s.twin import Setting, Truth, simulate

STRONG = Setting(("4192", 130, 225), ("a",), 4.2, (2e-4, 8.8e-4))
OTHERS = [
    Setting(("4192", t, 225), (t,), h, (a2, 8.8e-4))
    for t, h, a2 in ((70, 0.06, 2e-6), (90, 0.38, 8e-6), (110, 1.8, 1e-4))
]


def test_exact_data_return_the_exact_parameters(lines):
    truth = Truth(beta=0.006, offset=0.05, laser=0.7, lines=lines)
    campaign = simulate([STRONG, *OTHERS], truth, None)
    fit = fit_campaign(campaign, lines, density_law=True)
    assert fit["beta"] == pytest.approx(0.006, abs=1e-6)
    assert fit["offset"] == pytest.approx(0.05, abs=1e-5)
    assert fit["laser2", STRONG.key] == pytest.approx(0.49, abs=1e-4)
    assert fit.chi2 == pytest.approx(0.0, abs=1e-3)


def test_reported_error_matches_the_scatter_of_repeated_simulations(lines):
    truth = Truth(beta=0.006, lines=lines)
    rng = np.random.default_rng(4)
    found = []
    for _ in range(40):
        fit = fit_campaign(simulate([STRONG], truth, rng), lines)
        found.append((fit["collisional", STRONG.key], fit.error(("collisional", STRONG.key)), fit.chi2 / fit.dof))
    value, error, chi2 = np.array(found).T
    assert value.std(ddof=1) == pytest.approx(
        np.median(error), rel=0.35
    )  # 40 simulations give the scatter to 11 percent
    assert abs(value.mean() - 0.006 * 35.585) < 4.0 * value.std(ddof=1) / np.sqrt(40)
    assert chi2.mean() == pytest.approx(1.0, abs=0.03)


def test_frequency_axis_error_enters_the_uncertainty(lines):
    campaign = simulate([STRONG], Truth(lines=lines), None)
    name = ("collisional", STRONG.key)
    exact, free = (fit_campaign(campaign, lines, exact_axis=e).error(name) for e in (True, False))
    assert free > 1.5 * exact


def test_wrong_waist_moves_the_offset_and_not_the_coefficient(lines):
    from rb5s6s.line import Lines

    campaign = simulate([STRONG, *OTHERS], Truth(beta=0.006, lines=lines), None)
    wrong = Lines(45e-6)
    with_offset = fit_campaign(campaign, wrong, density_law=True)
    without = fit_campaign(campaign, wrong, density_law=True, offset=False)
    assert abs(with_offset["beta"] - 0.006) < 0.0008 < abs(without["beta"] - 0.006)
    assert with_offset["offset"] > 0.03
