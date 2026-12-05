"""The saturated shift density: the weak limit is the triangle, and the band's node agrees with
its Monte Carlo through the axial mixture.
"""
from __future__ import annotations

import csv
import pathlib

import numpy as np
import pytest

from rb5s6s import lineshape as L
from rb5s6s._compat import trapezoid

ROOT = pathlib.Path(__file__).resolve().parents[1]
X = np.linspace(0.0, 1.0, 4001)
NODE = "w41.0_m1.00_r0.940_T130_P225"

MC_SAT_OVER_WEAK = 0.8562
FACTORISATION_ERR = 0.04          # the stated error of the transverse factorisation at the deepest node


def _moments(x, p):
    a = trapezoid(p, x)
    m = trapezoid(x * p, x) / a
    mu2 = trapezoid((x - m) ** 2 * p, x) / a
    mu3 = trapezoid((x - m) ** 3 * p, x) / a
    return m, mu2, mu3


def test_the_weak_drive_limit_is_the_triangle_to_1e_6_with_its_sign():
    weak = L.local_ramp_density(X)
    sat = L.saturated_ramp_density(X, 1e-6, 40e-6, 130.0, 0.94)
    assert float(np.max(np.abs(sat - weak))) < 1e-6
    m, _mu2, mu3 = _moments(X, sat)
    assert abs(m - 2.0 / 3.0) < 1e-6
    assert mu3 < 0.0, "the blue-sided triangle's third moment is negative (RAMP_SIDE)"
    assert abs(mu3 - L.ramp_mu3(1.0)) < 1e-6


def test_the_mixture_moments_reproduce_the_axial_closed_form():
    weak = L.local_ramp_density(X)
    for zr in (0.26, 0.667):
        mm = L.ramp_mixture_moments(1.0, zr, X, weak)
        ma = L.stark_ramp_axial_moments(1.0, zr, n_photon=2)
        assert abs(mm["mean"] - ma["mean"]) < 1e-5
        assert abs(mm["var"] - ma["var"]) < 1e-5
        assert abs(mm["mu3"] - ma["skew_standardized"] * ma["var"] ** 1.5) < 1e-5
    mm0 = L.ramp_mixture_moments(1.0, 0.0, X, weak)
    assert abs(mm0["mean"] - 2.0 / 3.0) < 1e-4 and abs(abs(mm0["mu3"]) - 1.0 / 135.0) < 1e-5


def test_the_band_node_agrees_with_its_monte_carlo_through_the_mixture():
    """The claim the model actually rests on: at 40 um and 225 mW the recorded Monte Carlo and
    the recorded model agree inside the kernel gate's own `ramp_mu3_rel` tolerance.
    """
    from rb5s6s.kernel_gate import READINGS

    row = None
    with (ROOT / "results" / "kernel_mc.csv").open() as fh:
        for r in csv.DictReader(fh):
            if r["node"] == NODE and r["quantity"] == "ramp_mu3_rel":
                row = r
    assert row is not None, f"{NODE}'s ramp_mu3_rel row is absent from results/kernel_mc.csv"
    mc, model = float(row["mc"]), float(row["model"])
    assert mc < 0.0 and model < 0.0, "both are blue-sided third moments and negative"
    dev = abs(mc - model) / abs(model)
    assert dev < READINGS["ramp_mu3_rel"], (
        f"the node's Monte Carlo and model differ by {dev:.4f}, over the gate's "
        f"{READINGS['ramp_mu3_rel']}: the weak-field reference read 0.153 here before the term")


def test_the_transverse_factorisation_stays_inside_its_stated_error():
    """This pins it there, and pins that a unit slip in the power does NOT land inside it."""
    weak = L.local_ramp_density(X)
    sat = L.saturated_ramp_density(X, 0.225, 40e-6, 130.0, 0.94)
    _m, _mu2, mu3w = _moments(X, weak)
    _m, _mu2, mu3s = _moments(X, sat)
    ratio = mu3s / mu3w
    dev = abs(ratio - MC_SAT_OVER_WEAK) / MC_SAT_OVER_WEAK
    assert dev < FACTORISATION_ERR, (
        f"the transverse density's saturated-over-weak ratio is {ratio:.4f} against the Monte Carlo's "
        f"{MC_SAT_OVER_WEAK}, {dev:.4f} apart, over the stated {FACTORISATION_ERR}")
    slipped = L.saturated_ramp_density(X, 225.0 * 1e-3 * 1e-3, 40e-6, 130.0, 0.94)   # a milliwatt-for-watt slip
    _m, _mu2, mu3x = _moments(X, slipped)
    assert abs(mu3x / mu3w - MC_SAT_OVER_WEAK) / MC_SAT_OVER_WEAK > FACTORISATION_ERR, (
        "a power five decades from saturation returns the triangle, and the triangle must NOT pass this test")


@pytest.mark.parametrize("power_w", [0.225, 0.125])
def test_saturation_lowers_the_mean_shift_and_the_density_stays_normalised(power_w):
    sat = L.saturated_ramp_density(X, power_w, 40e-6, 130.0, 0.94)
    assert abs(trapezoid(sat, X) - 1.0) < 1e-9
    assert sat[0] == 0.0 and np.all(sat >= 0.0)
    m, _, _ = _moments(X, sat)
    assert m < 2.0 / 3.0
