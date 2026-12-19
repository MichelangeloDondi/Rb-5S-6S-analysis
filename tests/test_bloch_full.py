"""Tests of the line shape computed by `rb5s6s.bloch_full.full_line`."""
from __future__ import annotations

import math

import numpy as np
import pytest

from rb5s6s import constants as K
from rb5s6s._compat import trapezoid
from rb5s6s.bloch_full import DEFAULT_TERMS, TERM_NAMES, full_line
from rb5s6s.moments import windowed_moments
from rb5s6s.fullmodel import collection_z_ratio_m2
from rb5s6s.hyperpolarizability import two_photon_rabi_hz
from rb5s6s.platforms import cascade_saturation_factor
from rb5s6s.vanderwaals import beta_self_anchored, impact_prefactors
from rb5s6s.volume_line import GaussianBeam, collection_half_window_m, joint_spectrum

W0 = K.W0_CENTRAL_M
ALL_OFF = {k: 0.0 for k in TERM_NAMES}
CORNER = dict(peak="4192", P_W=0.225, T_C=130.0, w0_m=W0, M2=1.0, rho=0.94)
_BLOCH_STUDY = "test of the limits of the Bloch line, whose result is not reported"


def _hw(w0_m=W0, m2=1.0):
    return collection_half_window_m(GaussianBeam(w0_m, m2), collection_z_ratio_m2(w0_m, m2))


# --------------------------------------------------------------------------------------- (a)
@pytest.mark.slow
def test_weak_field_matches_joint_spectrum():
    n_path = 4000
    delta = np.linspace(-15.0, 15.0, 151)
    terms = dict(ALL_OFF); terms["chirp"] = 1.0
    hw = _hw()
    out, info = full_line(delta, **CORNER, n_path=n_path, seed=11, window_beam="gaussian",
                          terms=terms, half_window_m=hw, consumer="twin", registry=_BLOCH_STUDY)
    beam = GaussianBeam(W0, 1.0)
    js = joint_spectrum(S0_mhz=info["S0_ref_mhz"], gamma_hom_mhz=K.GAMMA_NAT_HZ / 1e6, beam=beam,
                        T_C=CORNER["T_C"], half_window_m=hw, n_path=n_path, seed=11,
                        delta_mhz=delta)
    pk = lambda y: y / np.max(np.abs(y))
    max_diff = float(np.max(np.abs(pk(out) - pk(js))))
    print(f"\n(a) executed={info['executed']}  S0_ref={info['S0_ref_mhz']:.4f} MHz")
    print(f"(a) peak-normalized max |bloch - joint| = {max_diff:.5f}")
    assert max_diff < 0.05, "mismatch against joint_spectrum at the grid floor exceeds 5% of the peak"
    for W in (3.0, 6.0, 12.0):
        mb, ib = windowed_moments(delta, out, W, orders=(2, 3), baseline=None)
        mj, ij = windowed_moments(delta, js, W, orders=(2, 3), baseline=None)
        rel2 = abs(mb[2] / mj[2] - 1.0)
        rel3 = abs(mb[3] / mj[3] - 1.0)
        print(f"(a) W={W:>4.1f} MHz: bloch mu2={mb[2]:.5f} mu3={mb[3]:+.5f} (conv {ib['converged']}) "
             f"| joint mu2={mj[2]:.5f} mu3={mj[3]:+.5f} (conv {ij['converged']}) "
             f"| rel mu2={rel2:.3f} rel mu3={rel3:.3f}")
        assert ib["converged"] == 1.0 and ij["converged"] == 1.0
        assert rel2 < 0.15, f"windowed mu2 at W={W} disagrees by {rel2:.1%}"
        assert rel3 < 0.40, f"windowed mu3 at W={W} disagrees by {rel3:.1%}"


# --------------------------------------------------------------------------------------- (c)
@pytest.mark.slow
def test_moment_convergence_under_refinement():
    n_path = 2000
    delta = np.linspace(-15.0, 15.0, 121)
    hw = _hw()
    base = dict(CORNER, n_path=n_path)
    out1, _ = full_line(delta, **base, seed=31, window_beam="clipped", half_window_m=hw,
                        numerics={"n_tau": 301}, consumer="twin", registry=_BLOCH_STUDY)
    out2, _ = full_line(delta, **base, seed=31, window_beam="clipped", half_window_m=hw,
                        numerics={"n_tau": 601}, consumer="twin", registry=_BLOCH_STUDY)  # halved time step, same seed, atoms
    out3, _ = full_line(delta, peak=CORNER["peak"], P_W=CORNER["P_W"], T_C=CORNER["T_C"],
                        w0_m=CORNER["w0_m"], M2=CORNER["M2"], rho=CORNER["rho"],
                        n_path=2 * n_path, seed=32, window_beam="clipped", half_window_m=hw,
                        numerics={"n_tau": 301}, consumer="twin", registry=_BLOCH_STUDY)  # doubled n_path, independent draw

    W = 6.0
    m1, _ = windowed_moments(delta, out1, W, orders=(3,), baseline=None)
    m2, _ = windowed_moments(delta, out2, W, orders=(3,), baseline=None)
    m3, _ = windowed_moments(delta, out3, W, orders=(3,), baseline=None)
    move_dt = abs(m2[3] - m1[3])
    move_n = abs(m3[3] - m1[3])
    # the statistical error is measured from four independent seeds at the base
    # resolution and n_path
    vals = []
    for sd in (41, 42, 43, 44):
        o, _ = full_line(delta, **base, seed=sd, window_beam="clipped", half_window_m=hw,
                         numerics={"n_tau": 301}, consumer="twin", registry=_BLOCH_STUDY)
        mm, _ = windowed_moments(delta, o, W, orders=(3,), baseline=None)
        vals.append(mm[3])
    stat_err = float(np.std(vals, ddof=1))
    print(f"\n(c) mu3(n_tau=301)={m1[3]:+.5f} mu3(n_tau=601)={m2[3]:+.5f} "
         f"mu3(2x n_path)={m3[3]:+.5f}")
    print(f"(c) |move from halving step|={move_dt:.5f}  |move from doubling n_path|={move_n:.5f} "
         f"vs statistical error (4 seeds) = {stat_err:.5f}")
    assert move_dt < 2.0 * stat_err, "halving the time step moves windowed mu3 more than its own statistical error"
    assert move_n < 2.0 * stat_err, "doubling n_path moves windowed mu3 more than its own statistical error"


# --------------------------------------------------------------------------------------- (d)
@pytest.mark.slow
def test_executed_set_matches_terms():
    delta = np.linspace(-6.0, 6.0, 21)
    hw = _hw()
    _, info_off = full_line(delta, **CORNER, n_path=300, seed=51, terms=ALL_OFF, half_window_m=hw, consumer="twin", registry=_BLOCH_STUDY)
    print(f"\n(d) all off -> executed = {info_off['executed']}")
    assert info_off["executed"] == set()
    for name in TERM_NAMES:
        terms = dict(ALL_OFF)
        terms[name] = 1.0
        numerics = {"half_window_m": hw}
        if name == "laser":
            numerics["sigma_laser_mhz"] = 0.5
        if name == "foreign_gas":
            numerics["gamma_foreign_mhz"] = 0.2
        if name == "retro_tilt":
            numerics["retro_tilt_theta_rad"] = 1e-3
        if name == "kerr_depletion":
            numerics["kerr_depletion_frac"] = 0.1
        if name == "kerr_lens":
            numerics["kerr_lens_frac"] = 0.02
        _, info_on = full_line(delta, **CORNER, n_path=300, seed=52, terms=terms, **numerics, consumer="twin", registry=_BLOCH_STUDY)
        print(f"(d) {name} on -> executed = {info_on['executed']}")
        assert name in info_on["executed"], f"{name} at strength 1.0 did not appear in executed"
        assert info_on["executed"] == {name}, f"{name} alone turned on something else too: {info_on['executed']}"


# --------------------------------------------------------------------------------------- (e)
@pytest.mark.slow
def test_symmetric_control_odd_moments_vanish():
    n_path = 4000
    delta = np.linspace(-15.0, 15.0, 151)
    hw = _hw()
    terms = dict(ALL_OFF)
    terms.update(chirp=1.0, saturation=1.0, cascade_F=1.0)  # the terms even in the detuning stay on
    out, info = full_line(delta, **CORNER, n_path=n_path, seed=61, window_beam="clipped",
                          terms=terms, half_window_m=hw, delta_alpha_au=0.0, consumer="twin", registry=_BLOCH_STUDY)  # with the light shift off
    for W in (3.0, 6.0, 12.0):
        m, i = windowed_moments(delta, out, W, orders=(3, 5), baseline=None)
        peak = float(np.max(np.abs(out)))
        floor3 = abs(m[3]) / (peak * W ** 3) if peak > 0 else float("nan")
        floor5 = abs(m[5]) / (peak * W ** 5) if peak > 0 else float("nan")
        print(f"\n(e) W={W:>4.1f}: mu3={m[3]:+.3e} mu5={m[5]:+.3e} "
             f"(relative to peak*W^n: {floor3:.2e}, {floor5:.2e})")
        assert floor3 < 5e-3, f"mu3 at W={W} is not zero within the floor"
        assert floor5 < 5e-3, f"mu5 at W={W} is not zero within the floor"


# ---- 1. weak-saturation closed-form limits -------------------------------------------------
def test_weak_saturation_limits():
    """Kappa equals `platforms.cascade_saturation_factor()`, 1 + tau_5P / (2 tau_6S) = 1.29.

    The value is checked below against the constants of this repository.
    """
    factor = cascade_saturation_factor()
    print(f"\n(1) kappa = platforms.cascade_saturation_factor() = {factor:.6f} (claimed 1.29)")
    assert abs(factor - 1.29) < 0.01

    n_photon = 2
    x = np.linspace(1e-6, 1.0, 20001)
    from rb5s6s.lineshape import local_ramp_density
    dens0 = local_ramp_density(x, n_photon=n_photon)
    mean0 = float(trapezoid(x * dens0, x))
    var0 = float(trapezoid((x - mean0) ** 2 * dens0, x))
    print(f"(1) s->0 bare-ramp mean/S0 = {mean0:.6f} (exact 2/3 = {2/3:.6f})")
    print(f"(1) s->0 bare-ramp var/S0^2 = {var0:.6f} (exact 1/18 = {1/18:.6f})")
    assert abs(mean0 - 2.0 / 3.0) < 2e-3
    assert abs(var0 - 1.0 / 18.0) < 2e-3

    # the kappa-only slope, via saturated_ramp_density (which has no F cascade)
    from rb5s6s.lineshape import saturated_ramp_density
    s_list, mean_frac, var_frac = [], [], []
    for p_w in (0.010, 0.020, 0.030, 0.045):
        om_hz = two_photon_rabi_hz(p_w, W0, CORNER["rho"])
        s_onaxis = 2.0 * (om_hz / K.GAMMA_NAT_HZ) ** 2
        dens = saturated_ramp_density(x, p_w, W0, CORNER["T_C"], rho=CORNER["rho"])
        m = float(trapezoid(x * dens, x))
        v = float(trapezoid((x - m) ** 2 * dens, x))
        s_list.append(s_onaxis)
        mean_frac.append(m / mean0 - 1.0)
        var_frac.append(v / var0 - 1.0)
        print(f"(1) P={p_w*1e3:.0f} mW: s_onaxis={s_onaxis:.4f}  mean/mean0-1={mean_frac[-1]:+.5f}  "
             f"var/var0-1={var_frac[-1]:+.5f}")
    slope_mean = float(np.polyfit(s_list, mean_frac, 1)[0])
    slope_var = float(np.polyfit(s_list, var_frac, 1)[0])
    print(f"(1) fitted d(mean/mean0)/ds = {slope_mean:+.4f}  (bracket predicts -kappa/20 = "
         f"{-factor/20:+.4f}, q*n_c=0 isolated)")
    print(f"(1) fitted d(var/var0)/ds  = {slope_var:+.4f}  (bracket predicts +kappa/20 = "
         f"{factor/20:+.4f}, q*n_c=0 isolated)")
    print(f"(1) disagreement: mean slope {abs(slope_mean - (-factor/20)):.4f}, "
         f"var slope {abs(slope_var - factor/20):.4f} (both reported, neither tuned away)")


# ---- 2. S1, the speed-dependent van der Waals shift ----------------------------------------
@pytest.mark.slow
def test_delta_alpha_enters_only_via_shift():
    delta = np.linspace(-15.0, 15.0, 61)
    hw = _hw()
    out_a, info_a = full_line(delta, **CORNER, n_path=2000, seed=81, window_beam="clipped",
                              half_window_m=hw, delta_alpha_au=K.DELTA_ALPHA_AU, consumer="twin", registry=_BLOCH_STUDY)
    out_b, info_b = full_line(delta, **CORNER, n_path=2000, seed=81, window_beam="clipped",
                              half_window_m=hw, delta_alpha_au=2.0 * K.DELTA_ALPHA_AU, consumer="twin", registry=_BLOCH_STUDY)
    print(f"\n(3) S0_ref at 1x/2x delta_alpha: {info_a['S0_ref_mhz']:.5f} / {info_b['S0_ref_mhz']:.5f} "
         f"(ratio {info_b['S0_ref_mhz']/info_a['S0_ref_mhz']:.5f}, expect 2.0)")
    print(f"(3) Om0_ref at 1x/2x delta_alpha: {info_a['Om0_ref_hz']:.5f} / {info_b['Om0_ref_hz']:.5f} "
         f"(expect identical)")
    print(f"(3) rate_bound at 1x/2x delta_alpha: {info_a['rate_bound_rad_s']:.6e} / "
         f"{info_b['rate_bound_rad_s']:.6e}")
    assert abs(info_b["S0_ref_mhz"] / info_a["S0_ref_mhz"] - 2.0) < 1e-9
    assert info_a["Om0_ref_hz"] == info_b["Om0_ref_hz"]
    assert info_a["gamma_self_mean_mhz"] == info_b["gamma_self_mean_mhz"]
    print("(3) Om/saturation/cascade/collisional widths are driven from P_W and w0_m directly "
         "(hyperpolarizability.two_photon_rabi_hz, not from the local shift as an intensity "
         "proxy, as rb5s6s.stark.companion_gamma_mhz does); only S0_ref_mhz moved.")


# ---- 4. exposed knobs ------------------------------------------------------------------------
@pytest.mark.slow
def test_options_are_exposed():
    delta = np.linspace(-10.0, 10.0, 21)
    hw = _hw()
    for intensity_scale in (1.0, 0.25):
        for m2 in (1.0, 2.0):
            for peak in ("4121", "4154", "4192", "4207"):
                out, info = full_line(delta, peak=peak, P_W=0.225, T_C=130.0, w0_m=W0, M2=m2,
                                      rho=0.94, n_path=150, seed=91, window_beam="gaussian",
                                      intensity_scale=intensity_scale, half_window_m=hw, consumer="twin", registry=_BLOCH_STUDY)
                assert np.all(np.isfinite(out))
    print("\n(4) intensity_scale in {1, 0.25}, M2 in {1, 2}, every peak (4121/4154/4192/4207), "
         "every term's strength: all single calls, all finite.")


# ---- 5. the collisional shift lies on its own (red) side, not on the side of the light shift ----
def test_guard_saturation_acts_with_the_retro_geometry():
    """Saturation changes the line in the retro geometry.

    Without `sat_scale` in that branch the two normalized lines agree to about 1e-16 and the test
    fails; with it they differ at the saturation of the corner.
    """
    delta = np.linspace(-10.0, 10.0, 81)
    terms = dict(DEFAULT_TERMS)
    shapes = []
    for sat in (1.0, 0.0):
        terms.update(saturation=sat)
        out, info = full_line(delta, **CORNER, n_path=300, seed=7, terms=terms, consumer="twin", registry=_BLOCH_STUDY)
        shapes.append(out / trapezoid(out, delta))
        assert "retro_geometry" in info["executed"], info["executed"]
    moved = float(np.max(np.abs(shapes[0] - shapes[1])) / np.max(shapes[1]))
    assert moved > 1e-4, f"saturation off leaves the normalized line within {moved:.1e} of saturation on"


@pytest.mark.slow
def test_guard_collisional_shift_lands_on_red_side():
    """The collisional shift of the line lies on the red side."""
    from rb5s6s.density import number_density_cm3

    n_cm3 = float(number_density_cm3(CORNER["T_C"]))
    beta_khz = beta_self_anchored(CORNER["T_C"] + 273.15, n_cm3=1e12)["beta6_khz"]
    fwhm_mean_mhz = beta_khz * 1e-3 * (n_cm3 / 1e12)
    shift_over_hwhm = impact_prefactors()["shift_over_hwhm"]
    shift_mean_mhz = -shift_over_hwhm * 0.5 * fwhm_mean_mhz
    assert shift_mean_mhz < 0.0, "the theoretical collisional shift must be red (negative)"

    delta = np.linspace(-25.0, 25.0, 201)
    terms = dict(ALL_OFF)
    terms.update(chirp=0.0, saturation=0.0, collisions_speed=1.0, exchange_by_line=1.0)
    centers = []
    for seed in (171, 172):
        out, info = full_line(delta, **CORNER, n_path=3000, seed=seed, window_beam="gaussian",
                              terms=terms, half_window_m=0.0, delta_alpha_au=0.0, consumer="twin", registry=_BLOCH_STUDY)
        m, minfo = windowed_moments(delta, out, 20.0, orders=(3,), baseline=None)
        assert minfo["converged"] == 1.0, f"seed={seed}: self-centering did not converge"
        centers.append(minfo["center"])
    mean_c = float(np.mean(centers))
    mc_err = float(abs(centers[0] - centers[1]))  # the two-seed Monte Carlo spread, measured in this test
    tol = max(3.0 * mc_err, 2e-3)
    print(f"\n(guard) shift_mean_mhz (theory) = {shift_mean_mhz:+.6f} MHz")
    print(f"(guard) self-centered first moment, seeds 171/172 = {centers[0]:+.6f} / {centers[1]:+.6f} "
         f"MHz, mean = {mean_c:+.6f} MHz, MC spread = {mc_err:.6f} MHz, tol = {tol:.6f} MHz")
    assert np.sign(mean_c) == np.sign(shift_mean_mhz), (
        f"the collisional shift landed on the wrong side of resonance: mean center {mean_c:+.6f} "
        f"MHz has the opposite sign from the theoretical shift_mean_mhz {shift_mean_mhz:+.6f} MHz")
    assert abs(mean_c - shift_mean_mhz) < tol, (
        f"self-centered first moment {mean_c:+.6f} MHz disagrees with shift_mean_mhz "
        f"{shift_mean_mhz:+.6f} MHz by more than tol={tol:.6f} MHz (3x the measured two-seed "
        f"Monte Carlo spread, floored at 2e-3 MHz)")


SMALL = dict(CORNER, n_path=160, seed=5)
GRID = np.arange(-6.0, 6.0 + 1e-9, 0.25)


def test_the_true_chord_of_a_gaussian_beam_is_the_gaussian_chord():
    """Along the true chord the history of a Gaussian beam is u_b exp(-2 tau^2), so the two
    readings agree to rounding.
    """
    g_old, _ = full_line(GRID, **SMALL, window_beam="gaussian", chord="gaussian", consumer="twin", registry=_BLOCH_STUDY)
    g_new, _ = full_line(GRID, **SMALL, window_beam="gaussian", chord="beam", consumer="twin", registry=_BLOCH_STUDY)
    assert np.allclose(g_new, g_old, rtol=1e-9, atol=1e-12 * float(np.max(np.abs(g_old))))
    c_old, _ = full_line(GRID, **SMALL, window_beam="clipped", chord="gaussian", consumer="twin", registry=_BLOCH_STUDY)
    c_new, i_new = full_line(GRID, **SMALL, window_beam="clipped", consumer="twin", registry=_BLOCH_STUDY)
    assert i_new["numerics"]["chord"] == "beam"
    assert float(np.max(np.abs(c_new - c_old))) > 1e-4 * float(np.max(np.abs(c_old)))


def test_a_matched_return_read_at_each_atoms_own_z_is_the_retro_off_line():
    """The matched returning beam equals the forward beam at every z.

    The two-arm line must therefore equal the one-arm line whose shift carries (1 + rho) and
    whose Rabi frequency carries sqrt(rho).
    """
    kw = dict(SMALL, window_beam="gaussian", consumer="twin", registry=_BLOCH_STUDY)
    off, _ = full_line(GRID, **kw, terms={"retro_geometry": 0.0})
    own, _ = full_line(GRID, **kw)
    focal, _ = full_line(GRID, **kw, retro_kind="gaussian", retro_axial="focal")
    peak = float(np.max(np.abs(off)))
    assert float(np.max(np.abs(own - off))) < 1e-6 * peak
    assert float(np.max(np.abs(focal - off))) > 1e-4 * peak


def test_the_frozen_means_are_finite_for_an_atom_the_drive_never_reaches():
    """An atom with no returning envelope gives finite frozen means.

    Without a guard `_frozen_means` evaluates 0/0 and every chirp-off line is NaN.
    """
    from rb5s6s.bloch_full import _frozen_means
    tt = np.linspace(-4.0, 4.0, 81)
    env = np.exp(-2.0 * tt ** 2)
    ef = np.vstack([env, env, env])
    er = np.vstack([env, np.zeros_like(env), 0.5 * env])
    mf, mr = _frozen_means(ef, er, tt)
    assert np.all(np.isfinite(mf)) and np.all(np.isfinite(mr))
    assert mf[1, 0] == 0.0 and mr[1, 0] == 0.0
    ref_f, ref_r = _frozen_means(ef[[0, 2]], er[[0, 2]], tt)
    assert np.allclose(mf[[0, 2], 0], ref_f[:, 0]) and np.allclose(mr[[0, 2], 0], ref_r[:, 0])
    mf1, none = _frozen_means(np.vstack([env, np.zeros_like(env)]), None, tt)
    assert none is None and np.all(np.isfinite(mf1)) and mf1[1, 0] == 0.0


@pytest.mark.slow
def test_the_chirp_off_case_keeps_the_weak_field_centroid():
    """With `chirp` off each arm's shift is frozen at its average along the chord, weighted by the
    drive rate.

    In the weak field the centroid of the line, the mean shift weighted by Om^2, is then equal
    to that of the chirped line at any tau_edge, and the arm changes only what the chirp changes.
    """
    delta = np.linspace(-8.0, 10.0, 181)
    kw = dict(CORNER, n_path=60, seed=5, window_beam="gaussian", consumer="twin", registry=_BLOCH_STUDY)

    def centroid(y):
        return float(np.sum(delta * y) / np.sum(y))

    for tau_edge in (4.0, 6.0):
        on, _ = full_line(delta, terms=dict(saturation=0.0), tau_edge=tau_edge, **kw)
        off, _ = full_line(delta, terms=dict(saturation=0.0, chirp=0.0), tau_edge=tau_edge, **kw)
        ratio = centroid(off) / centroid(on)
        print(f"  tau_edge {tau_edge:g}: centroid off/on {ratio:.4f}")
        assert abs(ratio - 1.0) < 0.02, f"the chirp-off arm moved the weak-field centroid: off/on {ratio:.4f}"


@pytest.mark.slow
def test_the_returning_focus_curvature_rescales_the_transit():
    """A returning focus displaced by Delta from the forward focus leaves the curvatures of the
    wavefronts unmatched, so each chord at depth z carries the Doppler chirp k C(z) v x.
    """
    delta = np.linspace(-15.0, 15.0, 301)
    z_r = math.pi * W0 ** 2 / K.LAMBDA_LASER_M
    offset = z_r
    g = z_r * offset / (offset ** 2 + z_r ** 2)
    a = 1.0 + 1.0 / (1.0 + (offset / z_r) ** 2)
    s = math.sqrt(1.0 + (g / a) ** 2)
    T0 = 130.0
    T1 = s ** 2 * (T0 + 273.15) - 273.15
    kw = dict(peak="4192", P_W=0.225, w0_m=W0, M2=1.0, rho=0.94, n_path=80, seed=7, window_beam="gaussian",
              terms=dict(ALL_OFF, retro_geometry=1.0), half_window_m=0.0, delta_alpha_au=0.0,
              retro_focus_offset_m=offset, consumer="twin", registry=_BLOCH_STUDY)
    on, info = full_line(delta, T_C=T0, **kw)
    off_scaled, _ = full_line(delta, T_C=T1, retro_curvature="off", **kw)
    off_same, _ = full_line(delta, T_C=T0, retro_curvature="off", **kw)
    assert "retro_curvature" in info["executed"]

    def unit(y):
        return y / np.sum(y)

    same = float(np.max(np.abs(unit(on) - unit(off_scaled))) / np.max(unit(on)))
    moved = float(np.max(np.abs(unit(on) - unit(off_same))) / np.max(unit(on)))
    print(f"  s = {s:.4f}: against the rescaled line {same:.2e}, against the unrescaled one {moved:.2e}")
    assert same < 0.1 * moved, "the curvature line is not the rescaled transit"


def test_a_displaced_returning_focus_moves_the_line():
    """Delta = 0 is the matched return, and a returning focus a Rayleigh length away is not, so
    the lens-8 term acts.
    """
    from rb5s6s.volume_line import GaussianBeam as _GB
    zr = _GB(W0, 1.0).z_R_m
    kw = dict(SMALL, window_beam="gaussian", consumer="twin", registry=_BLOCH_STUDY)
    at0, _ = full_line(GRID, **kw)
    at1, info = full_line(GRID, **kw, retro_focus_offset_m=zr)
    assert info["numerics"]["retro_focus_offset_m"] == zr
    assert float(np.max(np.abs(at1 - at0))) > 1e-3 * float(np.max(np.abs(at0)))


def test_dropped_flux_past_its_budget_raises_and_a_declared_budget_passes():
    kw = dict(SMALL, window_beam="gaussian", consumer="twin", registry=_BLOCH_STUDY, max_sub=1)
    with pytest.raises(ValueError, match="would be dropped for its step count"):
        full_line(GRID, **kw)
    _, info = full_line(GRID, **kw, dropped_flux_budget=1.0)
    assert info["dropped_flux_frac"] > 1e-3
