"""Tests for `rb5s6s/twin_volume.py`, the simulation of the digital twin on the joint per-path
line.
"""
from __future__ import annotations

import numpy as np
import pytest

from rb5s6s.constants import RHO_RETRO, W0_CENTRAL_M
from rb5s6s.moments import windowed_moments
from rb5s6s.lineshape import aperture_onaxis_factor_actual
from rb5s6s.volume_line import GaussianBeam, collection_half_window_m, joint_spectrum
from rb5s6s import twin_volume as tv

_TWIN_STUDY = "unit test of the trace generator, whose result is not reported"

M2 = 1.0
T_C = 130.0
Z_RATIO = 0.6
GAMMA_HOM_MHZ = 3.6


@pytest.fixture(scope="module")
def beam():
    return GaussianBeam(W0_CENTRAL_M, M2)


@pytest.fixture(scope="module")
def s0_mhz(beam):
    return tv.stark_s0_mhz(0.225, beam.w0_m, RHO_RETRO)


# =============================================================================================
# stark_s0_mhz: the conversion of (power, waist) to S0 through the on-axis factor
# =============================================================================================

def test_stark_s0_mhz_positive_and_linear_in_power(beam):
    """S0 > 0 and exactly linear in power (the I_eff of `stark_shift_S0_mhz` is linear in P and
    the on-axis factor does not depend on power).
    """
    s1 = tv.stark_s0_mhz(0.225, beam.w0_m, RHO_RETRO)
    s2 = tv.stark_s0_mhz(0.450, beam.w0_m, RHO_RETRO)
    assert s1 > 0.0
    assert s2 / s1 == pytest.approx(2.0, rel=1e-9)


def test_stark_s0_mhz_uses_the_actual_not_plain_aperture_factor(beam):
    """The actual on-axis factor at `W0_CENTRAL_M` is about 0.888 (the cited value
    0.8896-0.8897 is for a slightly different input radius), so the test uses a wide band
    and not that exact figure.
    """
    from rb5s6s.lineshape import aperture_onaxis_factor as plain_factor
    s0 = tv.stark_s0_mhz(0.225, beam.w0_m, RHO_RETRO)
    factor_actual = aperture_onaxis_factor_actual(beam.w0_m)
    factor_plain = plain_factor(beam.w0_m)
    assert 0.85 < factor_actual < 0.92
    assert factor_plain < 0.9 * factor_actual, (
        "the plain on-axis factor should be well below the actual one at this bore-limited "
        "waist; if it is not, the test no longer shows that the choice between the two "
        "matters in stark_s0_mhz")
    from rb5s6s.lineshape import stark_shift_S0_mhz
    expected = stark_shift_S0_mhz(0.225, beam.w0_m, rho=RHO_RETRO) * factor_actual
    assert s0 == pytest.approx(expected, rel=1e-9)


def test_stark_s0_mhz_clamp_floor_matches_aperture_onaxis_factor_actual():
    """`clamp_floor` is passed to `aperture_onaxis_factor_actual`: a waist below the floor of
    this bore raises an error without it and gives a clamped, finite value with it.
    """
    below_floor_m = 38e-6      # under the ~40.9 um bore floor
    with pytest.raises(ValueError):
        tv.stark_s0_mhz(0.225, below_floor_m, RHO_RETRO)
    s0 = tv.stark_s0_mhz(0.225, below_floor_m, RHO_RETRO, clamp_floor=True)
    assert s0 > 0.0 and np.isfinite(s0)


# =============================================================================================
# synthetic_traces: format, reproducibility and the noise modes
# =============================================================================================

def test_synthetic_traces_format_matches_forecast_convention(beam, s0_mhz):
    """The function returns (freqs, volts), each a list of `n_traces` arrays of `n_points`, as
    `rb5s6s.forecast.synthetic_traces` does (the input form of `fit_condition`).
    """
    n_traces, n_points = 4, 601
    freqs, volts = tv.synthetic_traces(beam=beam, T_C=T_C, S0_mhz=s0_mhz,
                                       gamma_hom_mhz=GAMMA_HOM_MHZ, z_ratio=Z_RATIO,
                                       span_mhz=24.0, n_points=n_points, n_traces=n_traces,
                                       noise=0.01, n_path=300, seed=0,
                                       rng=np.random.default_rng(1), registry=_TWIN_STUDY)
    assert len(freqs) == n_traces and len(volts) == n_traces
    for f, v in zip(freqs, volts):
        assert f.shape == (n_points,)
        assert v.shape == (n_points,)
        assert np.all(np.isfinite(v))
    for f in freqs[1:]:
        assert np.array_equal(f, freqs[0]), "every trace shares the same frequency axis"


def test_synthetic_traces_amp_and_offset_spread(beam, s0_mhz):
    """Successive traces carry the `amp_spread` and `offset_spread` pattern of
    `forecast.synthetic_traces`: with noise off, the peak level of trace i is exactly
    `amp*(1+amp_spread*i) + offset+offset_spread*i`.
    """
    n_traces = 3
    freqs, volts = tv.synthetic_traces(beam=beam, T_C=T_C, S0_mhz=s0_mhz,
                                       gamma_hom_mhz=GAMMA_HOM_MHZ, z_ratio=Z_RATIO,
                                       span_mhz=24.0, n_points=801, n_traces=n_traces,
                                       noise=0.0, amp=1.0, amp_spread=0.1, offset=0.02,
                                       offset_spread=0.005, n_path=300, seed=0,
                                       rng=np.random.default_rng(0), registry=_TWIN_STUDY)
    for i, v in enumerate(volts):
        expected_peak = 1.0 * (1.0 + 0.1 * i) + 0.02 + 0.005 * i
        assert v.max() == pytest.approx(expected_peak, rel=1e-9)


def test_synthetic_traces_determinism(beam, s0_mhz):
    """The Monte Carlo of the line is controlled by `seed` (the same line at the same seed);
    the noise of each point is controlled by `rng` (the same noise with an identically seeded
    generator, different noise otherwise, with the line held fixed).
    """
    kwargs = dict(beam=beam, T_C=T_C, S0_mhz=s0_mhz, gamma_hom_mhz=GAMMA_HOM_MHZ, z_ratio=Z_RATIO,
                 span_mhz=24.0, n_points=401, n_traces=2, noise=0.01, n_path=300, seed=7)
    _, v_a = tv.synthetic_traces(rng=np.random.default_rng(100), **kwargs, registry=_TWIN_STUDY)
    _, v_b = tv.synthetic_traces(rng=np.random.default_rng(100), **kwargs, registry=_TWIN_STUDY)
    _, v_c = tv.synthetic_traces(rng=np.random.default_rng(101), **kwargs, registry=_TWIN_STUDY)
    assert all(np.array_equal(a, b) for a, b in zip(v_a, v_b))
    assert not all(np.array_equal(a, c) for a, c in zip(v_a, v_c))


def test_synthetic_traces_are_drawn_by_monte_carlo_and_not_from_the_table(beam, s0_mhz):
    """The simulated line comes from the Monte Carlo and not from the table of the fitter."""
    from rb5s6s import twin_volume as tv_mod
    assert not hasattr(tv_mod, "JointTable"), (
        "the simulated line must not be built from the table of the fitter")


def test_synthetic_traces_noise_law_dict_mode(beam, s0_mhz):
    """The second `noise` mode, a noise-law dictionary as returned by
    `rb5s6s.noise.condition_noise_model` and `load_noise_model` (keys a, b, c) and evaluated at
    each point through `sigma_of_v`, gives a finite trace with nonzero spread.
    """
    law = dict(a=0.002, b=0.01, c=0.05)
    freqs, volts = tv.synthetic_traces(beam=beam, T_C=T_C, S0_mhz=s0_mhz,
                                       gamma_hom_mhz=GAMMA_HOM_MHZ, z_ratio=Z_RATIO,
                                       span_mhz=24.0, n_points=601, n_traces=2, noise=law,
                                       n_path=300, seed=0, rng=np.random.default_rng(2), registry=_TWIN_STUDY)
    for v in volts:
        assert np.all(np.isfinite(v))
        assert v.std() > 0.0


def test_synthetic_traces_vanishing_line_raises(beam):
    """A window with no line (far from the center, tiny span) raises an error and does not
    return a trace that contains only the baseline.
    """
    with pytest.raises(ValueError):
        tv.synthetic_traces(beam=beam, T_C=T_C, S0_mhz=0.6, gamma_hom_mhz=0.0,
                            z_ratio=Z_RATIO, span_mhz=0.05, n_points=21, n_traces=1,
                            center_mhz=500.0, n_path=50, seed=0, rng=np.random.default_rng(0), registry=_TWIN_STUDY)


def test_windowed_moments_match_the_simulated_line_within_the_noise(beam, s0_mhz):
    """The windowed moments (`rb5s6s.moments.windowed_moments`) of a simulated trace match
    those of the simulated line within the noise of the traces.
    """
    n_path, seed, n_traces = 1000, 3, 10
    freqs, volts = tv.synthetic_traces(beam=beam, T_C=T_C, S0_mhz=s0_mhz,
                                       gamma_hom_mhz=GAMMA_HOM_MHZ, z_ratio=Z_RATIO,
                                       span_mhz=24.0, n_points=1201, n_traces=n_traces,
                                       noise=0.01, amp=1.0, amp_spread=0.0, offset=0.0,
                                       offset_spread=0.0, n_path=n_path, seed=seed,
                                       rng=np.random.default_rng(42), registry=_TWIN_STUDY)
    nu = freqs[0]
    half_window_m = collection_half_window_m(beam, Z_RATIO)
    line = joint_spectrum(S0_mhz=s0_mhz, gamma_hom_mhz=GAMMA_HOM_MHZ, beam=beam, T_C=T_C,
                           half_window_m=half_window_m, n_path=n_path, seed=seed, delta_mhz=nu,
                           n_tau=301, tau_edge=6.0)
    half_w = 8.0
    mu_simulated, _ = windowed_moments(nu, line, half_w, orders=(1, 2, 3), baseline=None)

    for order in (1, 2, 3):
        vals = np.array([windowed_moments(nu, v, half_w, orders=(order,), baseline=None)[0][order]
                         for v in volts])
        mean = float(vals.mean())
        sem = float(vals.std(ddof=1) / np.sqrt(len(vals)))
        diff = mean - mu_simulated[order]
        bound = max(5.0 * sem, 1e-6)
        assert abs(diff) < bound, (
            f"order {order}: trace mean {mean:.6g} vs line {mu_simulated[order]:.6g}, "
            f"diff {diff:.3g} exceeds max(5 sem, 1e-6) = {bound:.3g}")
