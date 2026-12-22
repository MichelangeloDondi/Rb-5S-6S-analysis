import numpy as np
import pytest

from rb5s6s.campaign import fit_campaign
from rb5s6s.tables import read_table
from rb5s6s.twin import Truth, settings_2025, simulate


def test_settings_are_the_campaign_of_2025():
    settings = settings_2025()
    assert len(settings) == 32 and sum(s.sweeps for s in settings) == 159
    assert {s.key[1] for s in settings} == {70, 90, 110, 130}
    assert {s.key[2] for s in settings} == {25, 75, 125, 175, 225}


def test_simulated_traces_have_the_format_and_noise_of_the_data(lines):
    settings = [s for s in settings_2025() if s.key == ("4192", 130, 225)]
    (r,) = simulate(settings, Truth(lines=lines), np.random.default_rng(1))
    assert len(r.traces) == 5 and all(x.size == 2000 for x, _, _ in r.traces)
    assert r.noise[1] == pytest.approx(settings[0].noise[1], rel=0.3)


def test_simulated_campaign_returns_its_coefficient(lines):
    records = simulate(settings_2025(), Truth(beta=0.0035, lines=lines), np.random.default_rng(5))
    fit = fit_campaign(records, lines, density_law=True)
    assert abs(fit["beta"] - 0.0035) < 3.0 * fit.error("beta")
    assert fit.chi2 / fit.dof == pytest.approx(1.0, abs=0.02)


def test_recovery_table_shows_no_bias_above_half_a_standard_error():
    rows = [r for r in read_table("twin_recovery") if r["assumed_waist_um"] == 43]
    deviation = np.array([r["beta_khz"] - r["injected_khz"] for r in rows])
    error = np.median([r["beta_err_khz"] for r in rows])
    assert abs(deviation.mean()) < 0.5 * error
    assert deviation.std(ddof=1) == pytest.approx(error, rel=0.25)
