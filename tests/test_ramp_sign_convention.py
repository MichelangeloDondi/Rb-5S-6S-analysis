"""The distribution of light shifts lies on one side of the line, and every construction of it in the package
agrees with `lineshape.RAMP_SIDE`.
"""
from __future__ import annotations

import numpy as np
import pytest

from rb5s6s import lineshape as L
from rb5s6s.constants import RHO_RETRO, W0_CENTRAL_M


def test_every_construction_of_the_ramp_agrees_with_the_one_stated_side():
    side = L.RAMP_SIDE
    assert side in (+1.0, -1.0)
    # the kernel itself
    nu = np.linspace(-2.0, 2.0, 40001)
    f = L.stark_ramp(nu, 1.0)
    assert np.sign(float(np.sum(nu * f) / np.sum(f))) == side, "stark_ramp's mean"
    # the closed forms and the moment predictions the fit calls
    assert L.ramp_mean_over_s0() == pytest.approx(side * 2.0 / 3.0)
    m = L.ramp_moment_contributions(0.5, z_ratio=1e-6)
    assert np.sign(m["pull"]) == side, "ramp_moment_contributions' pull"
    assert np.sign(m["mu3"]) == -side == np.sign(L.ramp_mu3(0.5)), "the third moment opposes the side"
    a = L.stark_ramp_axial_moments(0.5, 0.05, n_grid=20001)
    mean_key = next(k for k in a if "mean" in k or "pull" in k)
    assert np.sign(a[mean_key]) == side, f"stark_ramp_axial_moments' {mean_key}"
    # the centroid of the composed profile moves toward the side as the shift grows
    grid = np.linspace(-30.0, 30.0, 12001)
    c = []
    for s0 in (0.0, 1.0):
        y = L.model_profile(grid, gamma_coll=0.55, sigma_laser_fwhm=1.6, transit_fwhm=0.9575, s0=s0,
                            resolve_shift=True)
        c.append(float(np.sum(grid * y) / np.sum(y)))
    assert np.sign(c[1] - c[0]) == side, "model_profile's centroid"
    # the transverse crossing and the fringe Monte Carlo, at their cheap settings
    from rb5s6s import fringe_tail as F, ramp_transit as R
    assert np.sign(R.TRIANGLE_MEAN_OVER_S0) == side
    mv = R.moving_atom_moments(0.5, n_b=101, n_t=8001)
    assert np.sign(mv["mean_over_s0"]) == side, "ramp_transit.moving_atom_moments"
    ft = F.fringe_tail_mc(w0_m=W0_CENTRAL_M, s0_mhz=0.6, rho=RHO_RETRO, n_atoms=20000, seed=3)
    assert np.sign(ft["mean_over_s0"]) == side, "fringe_tail_mc"
    d = F.fringe_shift_density(w0_m=W0_CENTRAL_M, rho=RHO_RETRO, coherence_s=F.COHERENCE_TRANSIT, n_atoms=20000, seed=3)
    x, y = np.asarray(d["x_grid"]), np.asarray(d["density"])
    assert float(y[np.sign(x) == side].sum()) / float(y.sum()) > 0.999, "fringe_shift_density's support"
