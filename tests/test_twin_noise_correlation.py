"""The digital twin injects the measured noise correlation."""
import math

import numpy as np
import pytest

from rb5s6s.forecast import _correlate, synthetic_traces
from rb5s6s.noise import load_noise_model

_TWIN_STUDY = "unit test of the trace generator, whose result is not reported"


def _integrated_time(x, lags=30):
    ac = [float(np.corrcoef(x[:-k], x[k:])[0, 1]) for k in range(1, lags + 1)]
    return 1.0 + 2.0 * sum(ac)


def test_the_default_is_white_and_byte_identical():
    """The default is white noise and leaves the samples unchanged."""
    w = np.random.default_rng(0).standard_normal(50_000)
    assert np.array_equal(_correlate(w, 1.0), w)


def test_a_correlation_time_below_one_sample_is_refused():
    """A correlation time below one sample raises an error, as in `n_eff`."""
    w = np.random.default_rng(0).standard_normal(100)
    with pytest.raises(ValueError, match="not a correlation time"):
        _correlate(w, 0.5)


def test_the_marginal_sigma_survives_and_the_integrated_time_is_hit():
    """The amplitude law is unchanged: only the correlation between samples changes and the
    spread does not, so the noise is not counted twice.
    """
    w = np.random.default_rng(1).standard_normal(200_000)
    for tau in (1.5, 2.515, 5.0):
        x = _correlate(w, tau)
        assert x.std() == pytest.approx(1.0, abs=0.01)
        assert _integrated_time(x) == pytest.approx(tau, rel=0.08)


def test_the_variance_of_a_mean_rises_by_the_correlation_time():
    """A statistic over correlated samples carries less information, by a factor of about
    tau_int, so the variance of a mean rises by that factor.
    """
    rng = np.random.default_rng(3)
    n = 4000
    for tau in (1.0, 2.515):
        means = [_correlate(rng.standard_normal(n), tau).mean() for _ in range(300)]
        assert np.var(means, ddof=1) * n == pytest.approx(tau, rel=0.35)


def test_the_committed_law_drives_the_twin_without_being_asked():
    """A caller who passes the measured noise law obtains the measured correlation."""
    law = load_noise_model("results/noise_model.csv", role="p_sweep",
                           pool="median")
    assert law["tau_int"] > 1.0, "the committed noise law must contain a correlation"
    # The same random generator is used on both sides, so the draws are equal and one set
    # is filtered.
    _, v_law = synthetic_traces(0.55, 1.6, 0.9575, n_traces=1, noise=law,
                                n_points=4000,
                                rng=np.random.default_rng(11), model="separable", registry=_TWIN_STUDY)
    _, v_white = synthetic_traces(0.55, 1.6, 0.9575, n_traces=1,
                                  noise=dict(law, tau_int=1.0), n_points=4000,
                                  rng=np.random.default_rng(11), model="separable", registry=_TWIN_STUDY)
    assert not np.array_equal(v_law[0], v_white[0])


def test_the_committed_law_is_not_self_consistent_and_the_twin_takes_the_safe_branch():
    """`tau_int` and `rho1` in the same committed row disagree under an AR(1) model, and the
    twin uses the integrated time, which is the conservative choice.
    """
    law = load_noise_model("results/noise_model.csv", role="p_sweep",
                           pool="median")
    implied = (1.0 + law["rho1"]) / (1.0 - law["rho1"])
    assert implied < law["tau_int"], (
        "the first lag of the law now implies an integrated time at or above the "
        "measured one, so the choice made in this module must be re-examined")
    a = (law["tau_int"] - 1.0) / (law["tau_int"] + 1.0)
    assert a > law["rho1"], "the synthesized first lag should exceed the measured one"
    assert math.isclose((1 + a) / (1 - a), law["tau_int"], rel_tol=1e-9)
