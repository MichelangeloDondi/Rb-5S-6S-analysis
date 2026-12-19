"""Simulated traces with modulation sidebands: each sideband takes the line shape and the depletion of its hyperfine component."""
from __future__ import annotations

import numpy as np
import pytest

from rb5s6s import constants as K
from rb5s6s.stark import kappa_pred_per_watt

_TWIN_STUDY = "unit test of the trace generator, whose result is not reported"

KAPPA_PRED = kappa_pred_per_watt(K.W0_CENTRAL_M, K.RHO_RETRO)
S0_PRED_MHZ = KAPPA_PRED * 0.225


def _kw():
    return dict(positions={"4192": 0.0}, shares={"4192": 1.0}, gamma_coll=0.55, sigma_laser_fwhm=1.6,
                transit_fwhm=0.9575, power_max_w=1.0, cycles_at_max=1.0, drift_mhz_total=0.0,
                noise_frac_bright=0.004, adc_levels=4096)


def test_tooth_of_default_is_byte_identical_and_a_comb_changes_the_trace():
    """The default of tooth_of leaves the trace unchanged and a comb changes it."""
    from rb5s6s.forecast import build_simulated_trace
    L = {"cascade": True, "saturation": True, "stark": True, "bbr": True, "drift": False, "quantize": True, "randomize": False}
    a = build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), L, **_kw(), registry=_TWIN_STUDY)[1]
    b = build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), L, tooth_of=None, **_kw(), registry=_TWIN_STUDY)[1]
    assert np.array_equal(a, b)
    kw = _kw(); kw["positions"] = {"4192": 0.0, "4192@+1": 12.5}; kw["shares"] = {"4192": 0.6, "4192@+1": 0.2}
    c = build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), L, tooth_of={"4192@+1": "4192"}, **kw, registry=_TWIN_STUDY)[1]
    assert not np.array_equal(a, c)


def test_a_tooth_without_a_physical_peak_refuses_rather_than_guessing():
    from rb5s6s.forecast import build_simulated_trace
    L = {"cascade": True, "saturation": False, "stark": True, "bbr": False, "drift": False, "quantize": False, "randomize": False}
    kw = _kw(); kw["positions"] = {"4192": 0.0, "4192@+1": 12.5}; kw["shares"] = {"4192": 0.6, "4192@+1": 0.2}
    with pytest.raises((KeyError, ValueError, RuntimeError)):
        build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), L, **kw, registry=_TWIN_STUDY)


def test_the_pull_channel_reads_the_ramps_mean_from_the_fitted_center():
    """The mean of the ramp is +2 S0/3 on the blue side: a center fitted with s0 = 0 shifts by
    that amount, so kappa = (d center / dP) / (the signed 2/3).
    """
    from rb5s6s.lineshape import model_profile
    nu = np.linspace(-30, 30, 12001)
    cs = []
    for s0 in (0.0, 1.0, 2.0):
        y = model_profile(nu, gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575, s0=s0, resolve_shift=True)
        y = y / y.sum()
        cs.append(float(np.sum(nu * y)))
    slope = (cs[2] - cs[0]) / 2.0
    assert slope == pytest.approx(+2.0 / 3.0, rel=0.05)


def test_the_grid_span_is_opt_in_and_symmetric_under_a_comb():
    """The test fails if the default grid of the trace builder changes (which would change
    every committed simulation file), or if the grid of a comb cell ends at +60 MHz with a
    tooth in the wing from which the baseline is read.
    """
    from rb5s6s.forecast import build_simulated_trace
    L = {"cascade": True, "saturation": True, "stark": True, "bbr": True, "drift": False, "quantize": True, "randomize": False}
    args = (1.0, S0_PRED_MHZ, 130.0, 0, 1)
    kw = _kw()
    nu0, y0, _ = build_simulated_trace(*args, np.random.default_rng(7), L, **kw, registry=_TWIN_STUDY)
    nu1, y1, _ = build_simulated_trace(*args, np.random.default_rng(7), L, grid_span=None, **kw, registry=_TWIN_STUDY)
    assert np.array_equal(nu0, nu1) and np.array_equal(y0, y1)
    assert nu0[0] == pytest.approx(-60.0) and nu0[-1] == pytest.approx(60.0) and nu0.size == 6000
    kw2 = {**kw, "positions": {"4192": 0.0, "4192@+1": 40.0, "4192@-1": -40.0},
           "shares": {"4192": 0.4, "4192@+1": 0.3, "4192@-1": 0.3}}
    nu2, y2, _ = build_simulated_trace(*args, np.random.default_rng(7), L, tooth_of={"4192@+1": "4192", "4192@-1": "4192"},
                                   grid_span=(-180.0, 180.0), **kw2, registry=_TWIN_STUDY)
    assert nu2[0] == pytest.approx(-180.0) and nu2[-1] == pytest.approx(180.0)
    assert nu2[1] - nu2[0] == pytest.approx(120.0 / 5999, rel=1e-3)


def test_a_tooth_is_depleted_at_its_own_rate_and_the_identity_map_stays_a_no_op():
    """A tooth is depleted at its own rate and the identity map changes nothing."""
    from rb5s6s.forecast import build_simulated_trace
    from rb5s6s import cascade
    L = {"cascade": True, "saturation": False, "stark": True, "bbr": False, "drift": False,
         "quantize": False, "randomize": False}
    kw = _kw(); kw["cycles_at_max"] = 4.0
    kw["positions"] = {"4192": 0.0, "4192@+1": 25.0}
    kw["shares"] = {"4192": 0.44, "4192@+1": 0.11}
    tmap = {"4192@+1": "4192"}
    _, _, truth = build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), L,
                                    tooth_of=tmap, **kw, registry=_TWIN_STUDY)
    own = 0.44 + 0.11
    for key, share in kw["shares"].items():
        want = share * cascade.amplitude_factor("4192", 4.0 * share / own)
        assert truth[key] == pytest.approx(want, rel=1e-12)
    assert truth["4192@+1"] / 0.11 > truth["4192"] / 0.44

    # An identity map over a scaled share changes nothing.
    kw1 = _kw(); kw1["cycles_at_max"] = 4.0; kw1["shares"] = {"4192": 0.31}
    a = build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), L, **kw1, registry=_TWIN_STUDY)[1]
    b = build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), L,
                          tooth_of={"4192": "4192"}, **kw1, registry=_TWIN_STUDY)[1]
    assert np.array_equal(a, b)

    # With depletion off, the teeth carry exactly the signal of the line.
    Loff = {**L, "cascade": False}
    _, _, one = build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), Loff,
                                  **{**_kw(), "shares": {"4192": 0.55}, "cycles_at_max": 4.0}, registry=_TWIN_STUDY)
    _, _, many = build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), Loff,
                                   tooth_of=tmap, **kw, registry=_TWIN_STUDY)
    assert sum(many.values()) == pytest.approx(one["4192"], rel=1e-12)


def test_the_light_shift_does_not_move_with_the_modulation_depth():
    """The light shift is independent of the modulation depth, as tested on the trace builder."""
    from rb5s6s.forecast import build_simulated_trace
    L = {"cascade": False, "saturation": True, "stark": True, "bbr": True, "drift": False,
         "quantize": False, "randomize": False}
    quiet = dict(noise_frac_bright=0.0, offset=0.0)

    def trace(shares, positions, tooth_of=None):
        kw = {**_kw(), **quiet, "positions": positions, "shares": shares}
        return build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), L,
                                 tooth_of=tooth_of, grid_span=(-60.0, 60.0), **kw, registry=_TWIN_STUDY)[1]

    a = trace({"4192": 0.22}, {"4192": 0.0})
    b = trace({"4192": 0.05}, {"4192": 0.0})
    assert np.allclose(b, a * (0.05 / 0.22), rtol=0, atol=1e-12 + 1e-9 * np.max(a))

    Lw = {**L, "saturation": False}

    def trace_w(shares, positions, tooth_of=None):
        kw = {**_kw(), **quiet, "positions": positions, "shares": shares}
        return build_simulated_trace(1.0, S0_PRED_MHZ, 130.0, 0, 1, np.random.default_rng(7), Lw,
                                 tooth_of=tooth_of, grid_span=(-60.0, 60.0), **kw, registry=_TWIN_STUDY)[1]

    carrier = trace_w({"4192": 0.22}, {"4192": 0.0})
    side = trace_w({"4192@+1": 0.05}, {"4192@+1": 25.0}, {"4192@+1": "4192"})
    both = trace_w({"4192": 0.22, "4192@+1": 0.05}, {"4192": 0.0, "4192@+1": 25.0},
                   {"4192@+1": "4192"})
    assert np.allclose(both, carrier + side, rtol=0, atol=1e-9 * np.max(both))


def test_a_dim_tooth_is_broadened_less_because_its_rabi_frequency_is_smaller(monkeypatch):
    """The companion width is power broadening and follows the tooth."""
    from rb5s6s.forecast import build_simulated_trace
    from rb5s6s import stark

    def fwhm(nu, y, center, half=18.0):
        m = (nu > center - half) & (nu < center + half)
        x, v = nu[m], y[m] - np.min(y[m])
        above = x[v >= 0.5 * v.max()]
        return float(above.max() - above.min())

    L = {"cascade": False, "saturation": True, "stark": True, "bbr": False,
         "drift": False, "quantize": False, "randomize": False}
    kw = {**_kw(), "noise_frac_bright": 0.0, "offset": 0.0, "power_max_w": 0.225,
          "positions": {"4192": 0.0, "4192@+1": 60.0},
          "shares": {"4192": 0.40, "4192@+1": 0.02}}
    w = {}
    for label, comp in (("on", {"ratio": 1.2511, "scale": 1.0, "cycles": 1.0}), ("off", None)):
        monkeypatch.setattr(stark, "COMPANIONS", comp)
        nu, y, _ = build_simulated_trace(0.225, 8.0, 130.0, 0, 1, np.random.default_rng(3), L,
                                     tooth_of={"4192@+1": "4192"}, grid_span=(-90.0, 150.0), **kw, registry=_TWIN_STUDY)
        w[label] = (fwhm(nu, y, 0.0), fwhm(nu, y, 60.0))
    carrier = w["on"][0] - w["off"][0]
    dim = w["on"][1] - w["off"][1]
    assert carrier > 0.5, w                      # the model has an effect
    assert dim < carrier / 3.0, (carrier, dim)   # and it has a much smaller effect on the dim tooth


