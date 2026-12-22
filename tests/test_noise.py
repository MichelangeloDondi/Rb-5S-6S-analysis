import numpy as np
import pytest

from rb5s6s.noise import correlation_time, noise, noise_model, running_mean


def test_running_mean_equals_the_direct_mean():
    v = np.random.default_rng(1).normal(size=300)
    padded = np.pad(v, 10, mode="edge")
    assert running_mean(v) == pytest.approx([padded[i : i + 21].mean() for i in range(300)], abs=1e-9)


def test_noise_model_returns_the_simulated_coefficients():
    rng = np.random.default_rng(2)
    x = np.linspace(-42, 42, 2000)
    signal = 2.0 / (1.0 + (2.0 * x / 5.3) ** 2)
    truth = np.array([2e-5, 8.8e-4])
    found = np.array(
        [noise_model([signal + noise(signal, truth) * rng.normal(size=x.size) for _ in range(5)]) for _ in range(20)]
    )
    assert found[:, 1].mean() == pytest.approx(truth[1], rel=0.03)
    # The wings of the line reach the ends of the sweep, so a^2 also holds their shot noise.
    assert found[:, 0].mean() == pytest.approx(truth[0] + truth[1] * signal[:200].mean(), rel=0.15)


def test_correlation_time_of_white_and_of_averaged_noise():
    white = np.random.default_rng(3).normal(size=20000)
    assert correlation_time(white) == 1.0
    assert correlation_time(running_mean(white, 5)) == pytest.approx(5.0, rel=0.1)
