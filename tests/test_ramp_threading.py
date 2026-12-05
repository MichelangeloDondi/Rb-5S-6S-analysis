"""The two axial terms reach the world builder through one mixture, and the default path is
untouched.
"""
import math
from pathlib import Path

import numpy as np
import pytest

from rb5s6s import constants as K

from rb5s6s.fringe_tail import (COHERENCE_TRANSIT, fringe_shift_density,
                               fringe_tail_mc)
from rb5s6s.forecast import build_world_trace
from rb5s6s.stark import kappa_pred_per_watt
from rb5s6s.lineshape import (local_ramp_density, ramp_mixture, stark_ramp,
                              stark_ramp_axial)

_TWIN_STUDY = "a unit test of the generator's own arithmetic, not a quoted number"

ROOT = Path(__file__).resolve().parents[1]
NU = np.arange(-40.0, 40.0, 0.01)
XG = np.linspace(0.0, 1.0, 4001)


@pytest.mark.parametrize("z_ratio", [0.2605, 0.667, 1.708, 4.169])
def test_the_mixture_of_the_transverse_law_is_the_axial_ramp(z_ratio):
    """The closed form zeta_m + zeta_m^3/3 is this integral done by hand."""
    f = ramp_mixture(NU, 2.0, z_ratio, XG, local_ramp_density(XG))
    ref = stark_ramp_axial(NU, 2.0, z_ratio)
    assert np.abs(f - ref).max() < 1e-3 * ref.max()
    assert abs(f.sum() * 0.01 - 1.0) < 1e-9


def test_the_mixture_at_zero_window_is_the_transverse_ramp():
    """Cell for cell the axial form's own limit; against stark_ramp it differs in the edge cell
    alone, by that function's first-moment transfer, and the mean is the exact +2/3 s0 either
    way (BLUE).
    """
    f = ramp_mixture(NU, 2.0, 0.0, XG, local_ramp_density(XG))
    assert np.abs(f - stark_ramp_axial(NU, 2.0, 1e-12)).max() < 1e-12
    ref = stark_ramp(NU, 2.0)
    diff = np.abs(f - ref)
    assert diff.max() < 0.05 * ref.max() and (diff > 1e-3 * ref.max()).sum() <= 2
    assert (NU * f).sum() * 0.01 == pytest.approx(+2.0 / 3.0 * 2.0, abs=2e-3)


def _moments(x, dens):
    dx = x[1] - x[0]
    m = (x * dens).sum() * dx
    c = x - m
    return m, (c ** 2 * dens).sum() * dx, (c ** 3 * dens).sum() * dx


def test_the_fringe_density_without_contrast_is_the_ramp():
    """Rho = 0 removes the fringe; dividing the path factor out leaves the record's own ramp:
    mean +2/3, variance 1/18, third moment -1/135 (BLUE).
    """
    d = fringe_shift_density(w0_m=K.W0_CENTRAL_M, rho=0.0, n_atoms=200_000, seed=7,
                             coherence_s=COHERENCE_TRANSIT)
    assert d["kappa_bar"] == pytest.approx(math.sqrt(2.0 / 3.0), abs=1e-9)
    m, v, mu3 = _moments(d["x_grid"], d["density"])
    assert m == pytest.approx(+2.0 / 3.0, abs=0.01)
    assert v == pytest.approx(1.0 / 18.0, rel=0.05)
    assert mu3 == pytest.approx(-1.0 / 135.0, rel=0.10)   # the odd moment mirrors


def test_the_binned_density_agrees_with_the_pooled_sums_and_with_fringe_tail_mc():
    """Same seed, same draws: the histogram's third moment in raw units is the power sums', and
    the power sums scale as S0 cubed against the MC.
    """
    d = fringe_shift_density(w0_m=16e-6, rho=0.94, n_atoms=200_000, seed=11,
                             coherence_s=COHERENCE_TRANSIT)
    x_raw = d["x_grid"] * d["kappa_bar"]
    _, _, mu3_hist = _moments(x_raw, d["density"] / d["kappa_bar"])
    assert mu3_hist == pytest.approx(d["mu3_raw"], rel=0.02)
    mc = fringe_tail_mc(w0_m=16e-6, s0_mhz=2.0, rho=0.94, n_atoms=200_000, seed=11)
    assert mc["mu3"] / 8.0 == pytest.approx(d["mu3_raw"], rel=1e-6)
    # and the fringe suppresses the skew at the tight waist, as the record says
    assert mc["mu3_nofringe"] != 0
    assert -0.45 < mc["d_mu3"] / mc["mu3_nofringe"] < -0.10


def _world(kappa_scale=1.0, **kw):
    layers = {"cascade": False, "saturation": False, "stark": True,
              "bbr": False, "drift": False, "quantise": False, "randomise": False}
    return build_world_trace(
        0.225, kappa_scale * kappa_pred_per_watt(K.W0_CENTRAL_M, K.RHO_RETRO), 130.0, 0, 1, np.random.default_rng(4), layers,
        positions={"4192": 0.0}, shares={"4192": 1.0},
        gamma_coll=0.4, sigma_laser_fwhm=2.0, transit_fwhm=0.93,
        power_max_w=0.225, cycles_at_max=1.0, drift_mhz_total=0.0,
        noise_frac_bright=1e-9, adc_levels=2 ** 16, offset=0.0, **kw, registry=_TWIN_STUDY)


def test_the_new_machinery_at_its_identity_setting_reproduces_the_untouched_path():
    """The new machinery at its identity setting reproduces the untouched path."""
    _, base, _ = _world()
    _, spelled_out, _ = _world(z_ratio=None, fringe_density=None)
    assert np.array_equal(base, spelled_out), "the two spellings must agree"


@pytest.mark.xfail(strict=True, reason=(
    ", 2026-09-17: ramp_mixture's eight-sub-sample cell quadrature and stark_ramp's exact "
    "cells with their first-moment transfer differ on a convolved trace by up to 7.5e-4 of the "
    "peak, set by where the ramp's edge falls in its cell. The 2.1e-5 this assertion was tuned "
    "on held at one alignment only, the coefficient then typed as the world's. It flips when "
    "the exact-cell quadrature lands (WAVE_QUEUE ramp-mixture-exact-cells)."))
def test_the_mixture_at_its_identity_setting_matches_the_default_path_at_every_alignment():
    """The identity comparison, made at five edge alignments about the record's coefficient."""
    worst = 0.0
    for f in (0.905, 0.94, 1.0, 1.046, 1.10):
        _, base, _ = _world(kappa_scale=f)
        _, identity, _ = _world(kappa_scale=f, z_ratio=0.0, fringe_density=(XG, local_ramp_density(XG)))
        worst = max(worst, float(np.abs(identity - base).max() / base.max()))
    assert worst < 1e-4, (
        f"the mixture at its identity setting departs from the default path by {worst:.2e} "
        f"of the peak at some edge alignment")


def test_neither_switch_is_a_no_op_by_a_margin_that_is_not_machine_noise():
    """Neither switch is a no op by a margin that is not machine noise."""
    _, base, _ = _world()

    def moved(y):
        return float(np.abs(y - base).max() / base.max())

    FLOOR = 1e-4
    _, axial, _ = _world(z_ratio=0.667)
    assert moved(axial) > FLOOR, moved(axial)
    d = fringe_shift_density(w0_m=16e-6, rho=0.94, n_atoms=50_000, seed=3,
                             coherence_s=COHERENCE_TRANSIT)
    _, fringed, _ = _world(fringe_density=(d["x_grid"], d["density"]))
    assert moved(fringed) > FLOOR, moved(fringed)
    _, both, _ = _world(z_ratio=0.667, fringe_density=(d["x_grid"], d["density"]))
    assert float(np.abs(both - axial).max() / base.max()) > FLOOR
    assert float(np.abs(both - fringed).max() / base.max()) > FLOOR


@pytest.mark.parametrize("label,x_grid,want", [
    ("descending", np.linspace(1.0, 0.0, 801), "refuse"),
    ("stops short of zero shift", np.linspace(0.2, 1.0, 801), "refuse"),
    ("wholly negative", np.linspace(-1.0, 0.0, 801), "refuse"),
    ("a genuinely narrower support", np.linspace(0.0, 0.5, 801), "accept"),
    ("the transverse law's own grid", np.linspace(0.0, 1.0, 801), "accept"),
])
def test_the_mixture_refuses_a_grid_it_would_silently_misread(label, x_grid, want):
    """`ramp_mixture` is exported and is in the ADAPTING import block, and it reads the support's
    upper edge as `x_grid[-1]` while interpolating with zero outside (BLUE since).
    """
    nu = np.linspace(-6.0, 6.0, 2001)
    g = local_ramp_density(x_grid)
    if want == "refuse":
        with pytest.raises(ValueError):
            ramp_mixture(nu, 1.0, 0.26, x_grid, g)
    else:
        assert np.isfinite(ramp_mixture(nu, 1.0, 0.26, x_grid, g)).all()


def test_the_mixture_refuses_a_malformed_density():
    """Length, finiteness and sign, each through the real call path."""
    nu = np.linspace(-6.0, 6.0, 2001)
    x = np.linspace(0.0, 1.0, 801)
    g = local_ramp_density(x)
    for bad in (g[:-1],
                np.where(np.arange(g.size) == 10, np.nan, g),
                np.where(np.arange(g.size) == 10, -1.0, g)):
        with pytest.raises(ValueError):
            ramp_mixture(nu, 1.0, 0.26, x, bad)


def test_the_coherence_end_is_named_and_the_old_silent_default_is_refused():
    """tau_c is the module's one open modelling choice, worth a factor of eleven in the
    frozen-fringe fraction, so a caller names the end it took.
    """
    for bad in (None, "cap", "", 0.0, -1e-9, float("inf")):
        with pytest.raises(ValueError):
            fringe_shift_density(w0_m=K.W0_CENTRAL_M, coherence_s=bad, n_atoms=200, seed=1)


def test_the_transit_sentinel_is_the_long_window_limit_and_a_short_one_moves_it():
    """Positive, tolerance and negative in one place: the sentinel agrees with a window far
    longer than the crossing, and the 6S lifetime does not.
    """
    kw = dict(w0_m=16e-6, rho=0.94, n_atoms=60_000, seed=5)
    cap = fringe_shift_density(coherence_s=COHERENCE_TRANSIT, **kw)
    long_window = fringe_shift_density(coherence_s=1.0, **kw)   # 1 s >> 65 ns
    short = fringe_shift_density(coherence_s=K.TAU_6S_S, **kw)
    assert long_window["mu3_raw"] == pytest.approx(cap["mu3_raw"], rel=1e-9)
    # and the short window is a real movement, not the same number twice
    assert abs(short["mu3_raw"] / cap["mu3_raw"] - 1.0) > 0.02


