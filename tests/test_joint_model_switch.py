"""Tests of the option model="joint" of the fitters: the joint (paired) line against the
separable model, closure fits on joint-line data, and the pass-through of the option.
"""
from __future__ import annotations

import platform

import numpy as np
import pytest

from scipy import stats

from rb5s6s._compat import trapezoid
from rb5s6s.constants import GAMMA_NAT_HZ, W0_BAND_M, W0_CENTRAL_M, transit_fwhm_from_w0
from rb5s6s.moments import windowed_moments
from rb5s6s.density import density_units
from rb5s6s.volume_line import collection_half_window_m, joint_spectrum
from rb5s6s import beam_field
from rb5s6s import twin_volume as tv
from rb5s6s.linefit import _shared_profile_grid, fit_condition, joint_condition_profile, fitter_beam
from rb5s6s.global_fit import fit_global
from rb5s6s.beta import fit_beta_self
from rb5s6s.forecast import synthetic_traces, _traces_from_shape
from rb5s6s.noise import load_noise_model

_TWIN_STUDY = "unit test of the trace generator, whose result is not reported"
# lever_crosscheck_beta and sharing_bic are called through the module aliases LC and SB in
# the tests below. The spy replaces an attribute of the module, so the call has to go
# through the module and not through a name bound at import time.

GNAT_MHZ = GAMMA_NAT_HZ / 1e6
T_RECORD_C = 130.0
POWER_RECORD_W = 0.225
Z_RATIO = 0.6
#: Number of atoms for the deterministic (noise-free) comparison of moments. It is large
#: enough that the Monte Carlo noise of the joint line itself is small compared with the
#: measured relative differences.
_N_PATH_MOMENTS = 24000


def _record_s0_mhz(power_w: float = POWER_RECORD_W, w0_m: float = W0_CENTRAL_M) -> float:
    return tv.stark_s0_mhz(power_w, w0_m)


def test_even_windowed_moments_agree_closely_odd_moments_carry_the_disagreement():
    """At the corner of 225 mW and 130 C, the joint line and the separable line agree closely on
    the even windowed moments and differ increasingly on the windowed skewness.
    """
    gamma_coll = 3.2   # MHz, collisional plus companion width as in the data
    sigma_laser = 0.475  # MHz, laser Gaussian width as in the data
    s0 = _record_s0_mhz()

    g_j, p_j = joint_condition_profile(gamma_coll, sigma_laser, "gaussian", s0=s0,
                                       T_C=T_RECORD_C, w0_m=W0_CENTRAL_M, z_ratio=Z_RATIO,
                                       n_path=_N_PATH_MOMENTS, seed=1)
    transit_fwhm = transit_fwhm_from_w0(W0_CENTRAL_M, T_RECORD_C)
    g_c, p_c = _shared_profile_grid(gamma_coll, sigma_laser, transit_fwhm, s0, "gaussian",
                                    model="separable")

    # Put both profiles on the grid of the joint line and normalize both there, for a fair
    # comparison of windowed moments. This follows the convention of _shared_profile_grid and
    # JointTable.profile: an area-normalized profile on the grid the moments are read from.
    nu = g_j
    p_c_on_j = np.interp(nu, g_c, p_c, left=0.0, right=0.0)
    p_c_on_j = p_c_on_j / trapezoid(p_c_on_j, nu)
    p_j_norm = p_j / trapezoid(p_j, nu)

    windows_mhz = (2.0, 5.0, 13.0, 21.0)
    # measured: even orders differ by 0.14-0.68 percent (relative) across these four windows;
    # the bound is a factor of three above the worst measured value
    even_rel_bound = 0.02
    skew_ratio_floor = 5.0   # the |skew| of the joint line is at least this many times the
    max_even_rel = 0.0
    skew_j_wide, skew_c_wide = [], []
    for wdw in windows_mhz:
        mu_j, _ = windowed_moments(nu, p_j_norm, wdw, orders=(2, 3, 4), baseline=None)
        mu_c, _ = windowed_moments(nu, p_c_on_j, wdw, orders=(2, 3, 4), baseline=None)
        for order in (2, 4):
            rel = abs(mu_j[order] - mu_c[order]) / abs(mu_c[order])
            max_even_rel = max(max_even_rel, rel)
            assert rel < even_rel_bound, (
                f"order {order} at {wdw} MHz: joint {mu_j[order]:.6g} vs separable "
                f"{mu_c[order]:.6g}, relative difference {rel:.4f} exceeds "
                f"{even_rel_bound} (the separable line is adequate for the even "
                f"moments)")
        if wdw >= 13.0:
            skew_j_wide.append(mu_j[3] / mu_j[2] ** 1.5)
            skew_c_wide.append(mu_c[3] / mu_c[2] ** 1.5)
    for skew_j, skew_c in zip(skew_j_wide, skew_c_wide):
        assert abs(skew_j) > skew_ratio_floor * max(abs(skew_c), 1e-12), (
            f"the windowed skewness of the joint line, {skew_j:.3g}, should be well above the "
            f"value of the separable line, {skew_c:.3g}, at a wide window (the pairing of shift "
            f"and transit affects the odd moments and not the even ones)")
    assert max_even_rel < even_rel_bound   # the even moments stay inside the bound


TABLE_DRAW_SD_SIGMA_CONDITION = 0.066
TABLE_DRAW_SD_SIGMA_BETA = 0.099

def test_fit_condition_noiseless_closure_on_joint_line():
    """fit_condition(model="joint") recovers gamma_coll and sigma_laser injected through
    volume_line.joint_spectrum directly, with no added noise.
    """
    T_C = 130.0
    gamma_coll_true = 1.2
    sigma_laser_true = 0.6
    s0_true = 0.5
    gamma_hom = GNAT_MHZ + gamma_coll_true

    beam = fitter_beam(W0_CENTRAL_M, 1.0)      # the beam of the fitter: simulation and table use the same beam
    half_window_m = collection_half_window_m(beam, Z_RATIO)
    nu = np.linspace(-30.0, 30.0, 2000)
    line = joint_spectrum(S0_mhz=s0_true, gamma_hom_mhz=gamma_hom, beam=beam, T_C=T_C,
                           half_window_m=half_window_m, n_path=20000, seed=1, delta_mhz=nu,
                           sigma_laser_mhz=sigma_laser_true)
    shape = line / line.max()

    freqs, volts = [], []
    for i in range(5):
        a = 1.0 * (1.0 + 0.03 * i)
        freqs.append(nu.copy())
        volts.append(a * shape)

    fit = fit_condition(freqs, volts, T_C=T_C, s0=s0_true, model="joint", joint_n_path=3000)
    assert abs(fit["gamma_coll"] - gamma_coll_true) < 0.10 * gamma_coll_true, fit
    assert abs(fit["sigma_laser"] - sigma_laser_true) < 3.0 * TABLE_DRAW_SD_SIGMA_CONDITION, fit
    assert fit["chi2_red"] < 0.05, "a noise-free closure fits almost exactly"
    assert fit["model"] == "joint"
    assert fit["joint_table"] == {"n_path": 3000, "seed": 0, "beam": "clipped"}, fit["joint_table"]
    # the reported transit_fwhm is the value given by the table and is not fitted
    assert fit["transit_fitted"] is False
    assert fit["transit_fwhm"] == pytest.approx(transit_fwhm_from_w0(W0_CENTRAL_M, T_C))


def test_fit_condition_noisy_closure_on_joint_line():
    """The same closure with per-point noise: the true value lies within the error reported by
    the fit. This is the second step after the noise-free closure.
    """
    T_C = 130.0
    gamma_coll_true = 1.5
    sigma_laser_true = 0.7
    s0_true = 0.5
    gamma_hom = GNAT_MHZ + gamma_coll_true

    beam = fitter_beam(W0_CENTRAL_M, 1.0)      # the beam of the fitter: simulation and table use the same beam
    half_window_m = collection_half_window_m(beam, Z_RATIO)
    nu = np.linspace(-30.0, 30.0, 2000)
    line = joint_spectrum(S0_mhz=s0_true, gamma_hom_mhz=gamma_hom, beam=beam, T_C=T_C,
                           half_window_m=half_window_m, n_path=20000, seed=2, delta_mhz=nu,
                           sigma_laser_mhz=sigma_laser_true)
    shape = line / line.max()

    rng = np.random.default_rng(4)
    freqs, volts = [], []
    for i in range(5):
        a = 1.0 * (1.0 + 0.03 * i)
        clean = a * shape
        v = clean + 0.006 * rng.standard_normal(nu.size)
        freqs.append(nu.copy())
        volts.append(v)

    fit = fit_condition(freqs, volts, T_C=T_C, s0=s0_true, model="joint", joint_n_path=3000)
    assert abs(fit["gamma_coll"] - gamma_coll_true) < 3 * fit["gamma_coll_err"] + 0.1, fit
    assert abs(fit["sigma_laser"] - sigma_laser_true) < 3 * fit["sigma_laser_err"] + 0.15, fit


def test_fit_beta_self_noiseless_closure_on_joint_line():
    """beta.fit_beta_self(model="joint") recovers beta_self and sigma_laser across a series of
    temperatures, with data from volume_line.joint_spectrum at S0=0 (this fit has no shift
    parameter).
    """
    beta_true = 0.05
    sigma_laser_true = 0.8
    beam = fitter_beam(W0_CENTRAL_M, 1.0)      # the beam of the fitter: simulation and table use the same beam
    half_window_m = collection_half_window_m(beam, Z_RATIO)
    nu = np.linspace(-25.0, 25.0, 1600)

    conds = []
    for T in (70.0, 90.0, 110.0):
        N = density_units(T)
        gamma_hom = GNAT_MHZ + beta_true * N
        line = joint_spectrum(S0_mhz=0.0, gamma_hom_mhz=gamma_hom, beam=beam, T_C=T,
                               half_window_m=half_window_m, n_path=15000, seed=3,
                               delta_mhz=nu, sigma_laser_mhz=sigma_laser_true)
        shape = line / line.max()
        freqs = [nu.copy() for _ in range(4)]
        volts = [shape.copy() for _ in range(4)]
        conds.append({"T_C": T, "N_units": N, "freqs": freqs, "volts": volts, "law": None})

    fit = fit_beta_self(conds, model="joint", joint_n_path=3000)
    assert abs(fit["beta_self"] - beta_true) < 0.10 * beta_true + 0.003, fit
    assert abs(fit["sigma_laser"] - sigma_laser_true) < 3.0 * TABLE_DRAW_SD_SIGMA_BETA, fit
    assert fit["model"] == "joint"
    assert fit["joint_table"] == {"n_path": 3000, "seed": 0, "beam": "clipped"}, fit["joint_table"]


def test_fit_global_noiseless_closure_on_joint_line():
    """global_fit.fit_global(model="joint") recovers per-isotope beta and per-T sigma_laser
    across peaks and temperatures, injected from volume_line.joint_spectrum at S0=0.
    """
    beta_true = {85: 0.06, 87: 0.03}
    sigma_by_T = {70.0: 0.9, 90.0: 1.1, 110.0: 0.8}
    beam = fitter_beam(W0_CENTRAL_M, 1.0)      # the beam of the fitter: simulation and table use the same beam
    half_window_m = collection_half_window_m(beam, Z_RATIO)
    nu = np.linspace(-25.0, 25.0, 1400)

    blocks = []
    for peak, iso in (("4207", 87), ("4192", 85)):
        for T in (70.0, 90.0, 110.0):
            N = density_units(T)
            gc = beta_true[iso] * N
            sl = sigma_by_T[T]
            gamma_hom = GNAT_MHZ + gc
            line = joint_spectrum(S0_mhz=0.0, gamma_hom_mhz=gamma_hom, beam=beam, T_C=T,
                                   half_window_m=half_window_m, n_path=12000, seed=5,
                                   delta_mhz=nu, sigma_laser_mhz=sl)
            shape = line / line.max()
            freqs = [nu.copy() for _ in range(3)]
            volts = [shape.copy() for _ in range(3)]
            blocks.append({"peak": peak, "isotope": iso, "T_C": T, "N_units": N,
                           "freqs": freqs, "volts": volts, "law": None})

    fit = fit_global(blocks, model="joint", joint_n_path=3000)
    for iso in (85, 87):
        assert abs(fit["beta_by_isotope"][iso] - beta_true[iso]) < 0.10 * beta_true[iso] + 0.004, \
            fit["beta_by_isotope"]
    assert fit["beta_by_isotope"][85] > fit["beta_by_isotope"][87]
    assert fit["model"] == "joint"


def test_forecast_synthetic_traces_round_trips_with_fit_condition():
    """Traces from forecast.synthetic_traces(model="joint") are fitted with
    fit_condition(model="joint"). This pairs the simulation with the fitter and uses the public
    forecast interface instead of volume_line directly.
    """
    T_C = 120.0
    gamma_coll_true = 1.0
    sigma_laser_true = 0.5
    s0_true = 0.4
    f, v = synthetic_traces(gamma_coll_true, sigma_laser_true, transit_fwhm=float("nan"),
                            n_traces=5, n_points=1800, noise=0.006, s0=s0_true, model="joint",
                            T_C=T_C, n_path=16000, seed=9,
                            rng=np.random.default_rng(9), registry=_TWIN_STUDY)
    fit = fit_condition(f, v, T_C=T_C, s0=s0_true, model="joint", joint_n_path=4000)
    assert abs(fit["gamma_coll"] - gamma_coll_true) < 3 * fit["gamma_coll_err"] + 0.1, fit
    assert abs(fit["sigma_laser"] - sigma_laser_true) < 3 * fit["sigma_laser_err"] + 0.1, fit
    assert fit["corr_laser_coll"] < -0.3, (
        "the anticorrelation between laser width and collisional width should be visible", fit)


def test_lever_crosscheck_beta_threads_model_to_every_fit_global_call(monkeypatch):
    from rb5s6s import lever_crosscheck as LC

    seen = []

    def _spy(blocks, **kw):
        seen.append(kw.get("model"))
        return {"beta_by_isotope": {85: 0.0, 87: 0.0}, "beta_err_by_isotope": {85: 1.0, 87: 1.0},
               "chi2_red": 1.0, "chi2_whitened": 1.0, "sig_keys": [], "beta_keys": [85, 87],
               "sigma_laser_by_T": {}, "params_at_bound": [], "n_traces": 0}

    monkeypatch.setattr(LC, "fit_global", _spy)
    LC.lever_crosscheck_beta([{"isotope": 85, "peak": "P", "T_C": 90.0}], model="separable",
                             do_w0_band=True, do_loo=False)
    assert seen, "lever_crosscheck_beta made no fit_global calls"
    assert all(m == "separable" for m in seen), (
        f"lever_crosscheck_beta did not thread model='separable' to every fit_global "
        f"call: saw {seen}")


def test_sharing_bic_threads_model_to_both_fit_global_calls(monkeypatch):
    from rb5s6s import sharing_bic as SB

    seen = []

    def _spy(blocks, **kw):
        seen.append(kw.get("model"))
        return {"nparams": 1, "ndata": 10, "ndata_eff": 10.0, "chi2_red": 1.0,
               "chi2_whitened": 1.0, "sig_keys": []}

    monkeypatch.setattr(SB, "fit_global", _spy)
    SB.sharing_bic([], transit_ref_mhz=0.9, model="separable")
    assert seen == ["separable", "separable"], (
        f"sharing_bic did not thread model='separable' to both fit_global calls: {seen}")


def _lever_blocks_joint(T_values=(70.0, 110.0), n_path=1500, n_points=900, span_mhz=30.0):
    """Synthetic blocks of joint-line data at several temperatures for the lever cross-check."""
    beta_true = 0.05
    sigma_laser_true = 0.7
    beam = fitter_beam(W0_CENTRAL_M, 1.0)      # the beam of the fitter: simulation and table use the same beam
    half_window_m = collection_half_window_m(beam, Z_RATIO)
    nu = np.linspace(-span_mhz, span_mhz, n_points)
    blocks = []
    for T in T_values:
        N = density_units(T)
        gamma_hom = GNAT_MHZ + beta_true * N
        line = joint_spectrum(S0_mhz=0.0, gamma_hom_mhz=gamma_hom, beam=beam, T_C=T,
                               half_window_m=half_window_m, n_path=n_path, seed=71,
                               delta_mhz=nu, sigma_laser_mhz=sigma_laser_true)
        shape = line / line.max()
        freqs = [nu.copy() for _ in range(2)]
        volts = [shape.copy() for _ in range(2)]
        blocks.append({"peak": "P", "isotope": 85, "T_C": T, "N_units": N,
                       "freqs": freqs, "volts": volts, "law": None})
    return blocks


@pytest.mark.slow
def test_lever_crosscheck_w0_band_axis_scans_the_waist_under_joint():
    """The w0_band of `lever_crosscheck_beta(model="joint")` scans `w0_m` over
    `constants.W0_BAND_M`. The parameter `transit_ref_mhz` is not read by the joint branch of
    `fit_global`, so scanning it would give a band of zero width.
    """
    from rb5s6s.lever_crosscheck import lever_crosscheck_beta
    blocks = _lever_blocks_joint()
    out = lever_crosscheck_beta(blocks, model="joint", do_w0_band=True, do_loo=False)
    assert out["err_transit"][85] == 0.0, (
        "the transit-kind axis is exactly zero under model='joint'")
    lo, hi = out["w0_band"][85]
    spread = hi - lo
    assert spread > 1e-6, (
        f"the waist band, which scans w0_m, should have a nonzero width: "
        f"lo={lo}, hi={hi}, spread={spread:.3e}")
    print(f"\n  w0-band axis (85Rb), w0_m spanning {W0_BAND_M}: "
         f"beta lo={lo:.6f}, hi={hi:.6f}, spread={spread:.6f}")


@pytest.mark.slow
def test_lever_crosscheck_beam_clip_axis_under_joint():
    """Beam-clipping axis: `_fit` (and hence `lever_crosscheck_beta`) with a
    `beam_field.ClippedBeam`-based `beam_factory` is compared with the default (the clipped
    beam of the fitter at the actual focus), at the same w0_m, T and blocks.
    """
    from rb5s6s.config import TRANSIT_FWHM_ASSUMED_MHZ
    from rb5s6s.lever_crosscheck import PRIMARY, _fit, lever_crosscheck_beta
    blocks = _lever_blocks_joint()

    out_default = lever_crosscheck_beta(blocks, model="joint", do_w0_band=False, do_loo=False)
    assert out_default["err_beam_clip"][85] == 0.0, (
        "without a beam_factory the beam-clipping axis is exactly zero")
    assert out_default["beam_clip_beta"] is None

    clipped = beam_field.ClippedBeam(w_in_m=2.46e-3, n_z=21, n_xi=140, n_rho=500, z_span_zr=3.0)

    def clipped_factory(w0v, _b=clipped):
        return _b

    base = _fit(blocks, *PRIMARY, TRANSIT_FWHM_ASSUMED_MHZ, 110.0, model="joint",
               w0_m=W0_CENTRAL_M)
    clip = _fit(blocks, *PRIMARY, TRANSIT_FWHM_ASSUMED_MHZ, 110.0, model="joint",
               w0_m=W0_CENTRAL_M, beam_factory=clipped_factory)
    size = abs(base["beta_by_isotope"][85] - clip["beta_by_isotope"][85])
    assert np.isfinite(size) and size >= 0.0
    print(f"\n  beam-clip axis (85Rb) at w0_m={W0_CENTRAL_M}: "
         f"default beta={base['beta_by_isotope'][85]:.6f}, ClippedBeam beta="
         f"{clip['beta_by_isotope'][85]:.6f}, size={size:.6f}")


def _integrated_time(x, lags=30):
    """Integrated autocorrelation time, computed as in
    `tests/test_twin_noise_correlation.py::_integrated_time`.
    """
    ac = [float(np.corrcoef(x[:-k], x[k:])[0, 1]) for k in range(1, lags + 1)]
    return 1.0 + 2.0 * sum(ac)


def _block_resample(pool, n, rng, block=16):
    """The moving-block bootstrap of `scripts/run_residual_resampling.py::block_resample`, with block size 16.

    It keeps the marginal distribution of the pool and the correlation within one block.
    """
    nb = int(np.ceil(n / block))
    starts = rng.integers(0, len(pool) - block, size=nb)
    out = np.concatenate([pool[s:s + block] for s in starts])[:n]
    return out / max(float(np.std(pool)), 1e-300)


def test_noise_off_gives_identical_deterministic_lines_on_both_branches():
    """With noise off, the term `0.0 * a * _w` of the shared helper contributes nothing whatever
    the random numbers: two calls with different random generator states agree exactly for
    either model. Any randomness that leaked into a noise-free trace would fail here.
    """
    common = dict(n_traces=3, n_points=600, span_mhz=40.0, noise=0.0, amp=1.0,
                 amp_spread=0.05, offset=0.01, offset_spread=0.002)
    for model in ("joint", "separable"):
        kw = dict(common, model=model)
        if model == "joint":
            kw.update(s0=0.3, T_C=115.0, n_path=1500, seed=7)
        f1, v1 = synthetic_traces(1.1, 0.6, 0.9575, rng=np.random.default_rng(1), **kw, registry=_TWIN_STUDY)
        f2, v2 = synthetic_traces(1.1, 0.6, 0.9575, rng=np.random.default_rng(999), **kw, registry=_TWIN_STUDY)
        for a1, a2 in zip(v1, v2):
            assert np.array_equal(a1, a2), (
                f"model={model!r}: with noise=0.0 the trace does not depend on the random generator")

    beam = fitter_beam(W0_CENTRAL_M, 1.0)      # the beam of the fitter: simulation and table use the same beam
    f_direct, v_direct = tv.synthetic_traces(
        beam=beam, T_C=115.0, S0_mhz=0.3, gamma_hom_mhz=GNAT_MHZ + 1.1, sigma_laser_mhz=0.6,
        span_mhz=40.0, n_points=600, n_traces=3, noise=0.0, amp=1.0, amp_spread=0.05,
        offset=0.01, offset_spread=0.002, n_path=1500, seed=7, rng=np.random.default_rng(1), registry=_TWIN_STUDY)
    f_forecast, v_forecast = synthetic_traces(
        1.1, 0.6, 0.9575, s0=0.3, T_C=115.0, n_path=1500, seed=7, model="joint",
        n_traces=3, n_points=600, span_mhz=40.0, noise=0.0, amp=1.0, amp_spread=0.05,
        offset=0.01, offset_spread=0.002, rng=np.random.default_rng(1), registry=_TWIN_STUDY)
    for a, b in zip(v_direct, v_forecast):
        assert np.array_equal(a, b), (
            "forecast.synthetic_traces(model='joint', noise=0.0) should match "
            "twin_volume.synthetic_traces exactly: both use simulated_shape")


def test_shared_noise_layer_reproduces_the_laws_integrated_time_directly():
    """The shared noise layer reproduces the integrated correlation time of the noise law."""
    n = 20000
    nu = np.linspace(-1.0, 1.0, n)
    shape = np.zeros(n)
    for tau in (1.0, 2.515, 5.0):
        f, v = _traces_from_shape(nu, shape, n_traces=1, noise=1.0, amp=1.0, amp_spread=0.0,
                                  offset=0.0, offset_spread=0.0, halo_fraction=0.0,
                                  tau_int=tau, residual_source=None,
                                  rng=np.random.default_rng(31))
        tau_meas = _integrated_time(v[0])
        assert tau_meas == pytest.approx(tau, rel=0.10), (
            f"tau_int={tau}: measured integrated time {tau_meas:.3f}")


def test_correlated_noise_under_the_joint_branch_reproduces_the_laws_integrated_time():
    """Correlated noise under the joint branch uses the integrated correlation time of the law."""
    law = load_noise_model("results/noise_model.csv", role="p_sweep", pool="median")
    assert law["tau_int"] > 1.0, "the committed law has a correlation"
    kw = dict(s0=0.0, T_C=115.0, n_path=1500, seed=13, n_traces=1, n_points=4000, model="joint")
    _, v_law = synthetic_traces(0.55, 1.6, 0.9575, noise=law, rng=np.random.default_rng(11), **kw, registry=_TWIN_STUDY)
    _, v_white = synthetic_traces(0.55, 1.6, 0.9575, noise=dict(law, tau_int=1.0),
                                  rng=np.random.default_rng(11), **kw, registry=_TWIN_STUDY)
    assert not np.array_equal(v_law[0], v_white[0]), (
        "model='joint' uses the tau_int of the law, as model='separable' does")


def test_halo_fraction_under_the_joint_branch_raises_the_amplitude():
    """halo_fraction under the joint branch multiplies the amplitude by a constant factor. The
    line shape is unchanged, because the frequency of the trapped photon is unrelated to the
    two-photon detuning.
    """
    kw = dict(s0=0.0, T_C=115.0, n_path=1500, seed=5, n_traces=1, n_points=400, span_mhz=40.0,
             noise=0.0, amp_spread=0.0, offset_spread=0.0, offset=0.0, model="joint")
    f0, v0 = synthetic_traces(1.0, 0.5, float("nan"), halo_fraction=0.0,
                              rng=np.random.default_rng(0), **kw, registry=_TWIN_STUDY)
    f1, v1 = synthetic_traces(1.0, 0.5, float("nan"), halo_fraction=0.25,
                              rng=np.random.default_rng(0), **kw, registry=_TWIN_STUDY)
    ratio = float(np.max(v1[0]) / np.max(v0[0]))
    assert ratio == pytest.approx(1.25, rel=1e-9), f"halo_fraction=0.25 should scale the peak by a factor of 1.25, got {ratio}"


def test_residual_seam_under_the_joint_branch_reproduces_the_pools_statistics():
    """The residual draw from measured residuals (`residual_source`, the moving-block resamples
    of `scripts/run_residual_resampling.py`, block size 16) enters the noise of a
    `model='joint'` trace in the same way as that of a `model='separable'` trace.
    """
    rng_pool = np.random.default_rng(20260922)
    pool = rng_pool.standard_t(11.3, 40000) / np.sqrt(11.3 / (11.3 - 2.0))  # excess kurtosis 6/(nu - 4) = 0.82
    pool_kurt = float(stats.kurtosis(pool, fisher=True, bias=False))
    assert pool_kurt > 0.5, "the pool has the heavy tail that this test measures"

    def src(rng, n, _pool=pool):
        return _block_resample(_pool, n, rng, block=16)

    common = dict(n_traces=2, n_points=12000, span_mhz=40.0, noise=0.05, amp=1.0,
                 amp_spread=0.0, offset=0.01, offset_spread=0.0, residual_source=src)
    kurt_by_model = {}
    for model in ("joint", "separable"):
        kw = dict(common, model=model)
        if model == "joint":
            kw.update(s0=0.0, T_C=115.0, n_path=1500, seed=17)
        f, v = synthetic_traces(0.8, 0.5, 0.9575, rng=np.random.default_rng(41), **kw, registry=_TWIN_STUDY)
        diff = v[1] - v[0]
        kurt_by_model[model] = float(stats.kurtosis(diff, fisher=True, bias=False))

    kw_g = dict(common, model="joint", s0=0.0, T_C=115.0, n_path=1500, seed=17,
               residual_source=None)
    f, v = synthetic_traces(0.8, 0.5, 0.9575, rng=np.random.default_rng(41), **kw_g, registry=_TWIN_STUDY)
    kurt_gaussian = float(stats.kurtosis(v[1] - v[0], fisher=True, bias=False))

    assert kurt_by_model["joint"] > 3.0 * max(kurt_gaussian, 0.05), kurt_by_model
    assert kurt_by_model["separable"] > 3.0 * max(kurt_gaussian, 0.05), kurt_by_model
    exact = platform.system() == "Darwin" and platform.machine() == "arm64"
    expected = (kurt_by_model["separable"] if exact
                else pytest.approx(kurt_by_model["separable"], rel=1e-12, abs=0.0))
    assert kurt_by_model["joint"] == expected, (
        f"the kurtosis of the joint branch should equal that of the separable branch "
        f"exactly (one shared helper, the same random draw): {kurt_by_model}")
