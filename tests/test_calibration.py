import numpy as np
import pytest

from rb5s6s.calibration import comb, fit_centers, fit_comb, sweep_rates, to_rate
from rb5s6s.noise import noise, noise_model

TIME = np.arange(2000) * 0.5 - 500.0
HEIGHTS = np.array([0.01, 0.06, 0.32, 0.21, 0.33, 0.07, 0.01, 0.03, 0.0])


def sweeps(rng, spacing=147.3, center=-20.0, n=5):
    signal = comb(TIME, center, spacing, 57.0) @ HEIGHTS
    return [signal + noise(signal, (3e-6, 8.8e-4)) * rng.normal(size=TIME.size) for _ in range(n)]


def test_spacing_of_a_simulated_comb_is_recovered():
    traces = sweeps(np.random.default_rng(1))
    model = noise_model(traces)
    fits = [fit_comb(TIME, v, model) for v in traces]
    pulls = [(f["spacing_ms"] - 147.3) / f["spacing_err_ms"] for f in fits]
    assert np.sqrt(np.mean(np.square(pulls))) < 2.0
    assert np.mean([f["spacing_err_ms"] for f in fits]) < 0.3  # 0.2 percent of the rate
    assert np.mean([f["chi2_red"] for f in fits]) == pytest.approx(1.0, abs=0.1)


def test_single_centers_lie_on_the_comb():
    traces = sweeps(np.random.default_rng(2), n=1)
    model = noise_model(traces)
    order, center, error = fit_centers(TIME, traces[0], model, fit_comb(TIME, traces[0], model))
    assert set(order) >= {-1, 0, 1}
    assert np.all(np.abs(center - (-20.0 + 147.3 * order)) < 4.0 * error)


def test_rates_of_2025():
    rates = sweep_rates()
    assert len(rates) == 16
    for rate, error, scatter in rates.values():
        assert 0.083 < rate < 0.087  # MHz per ms on the transition axis
        assert 0.004 < error < 0.008 and scatter == pytest.approx(0.0035, abs=2e-4)
    assert to_rate(147.0) == pytest.approx(0.085, abs=1e-3)
