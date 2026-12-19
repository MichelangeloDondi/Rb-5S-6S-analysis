"""The transit_kind option of linefit._shared_profile_grid: default and alternative kernel."""
import numpy as np

from rb5s6s._compat import trapezoid
from rb5s6s.linefit import _shared_profile_grid


ARGS = dict(gamma_coll=0.58, sigma_laser=1.56, transit_fwhm=0.96, s0=0.0,
            laser_kind="gaussian")


def test_default_is_byte_identical_to_exp():
    """The default transit_kind gives the same profile as "exp"."""
    g0, p0 = _shared_profile_grid(**ARGS)
    g1, p1 = _shared_profile_grid(**ARGS, transit_kind="exp")
    assert np.array_equal(g0, g1)
    assert np.array_equal(p0, p1), (
        "the default differs from 'exp', so committed numbers can change")


def test_gaussian_branch_is_live_and_lowers_the_tails():
    """The Gaussian kernel changes the profile, lowers the tails and raises the peak."""
    g, pe = _shared_profile_grid(**ARGS, transit_kind="exp")
    g2, pg = _shared_profile_grid(**ARGS, transit_kind="gaussian")
    assert np.array_equal(g, g2)
    assert not np.array_equal(pe, pg), "the transit_kind option has no effect"
    assert pg.max() > pe.max()
    # The redistribution is a few percent of the peak and is not a rescaling.
    assert 0.03 < (pg.max() - pe.max())/pe.max() < 0.20
    # Both profiles remain normalized to unit area.
    for p_ in (pe, pg):
        assert abs(trapezoid(p_, g) - 1.0) < 1e-6


def test_shoulders_carry_the_difference():
    """The kernels differ in their tails, so the composite profiles differ most in the shoulder
    region a few MHz from the center. In the Lorentzian-dominated wing, away from the grid
    boundary where the same-length sum is affected by the edge, they agree to a few
    percent.
    """
    g, pe = _shared_profile_grid(**ARGS, transit_kind="exp")
    _, pg = _shared_profile_grid(**ARGS, transit_kind="gaussian")
    shoulder = (np.abs(g) > 2.0) & (np.abs(g) < 6.0)
    mid_wing = (np.abs(g) > 15.0) & (np.abs(g) < 25.0)
    d_sh = np.max(np.abs(pe[shoulder] - pg[shoulder]))/pe.max()
    d_mw = np.max(np.abs(pe[mid_wing] - pg[mid_wing]))/pe.max()
    assert d_sh > 3*d_mw, (pe.max(), d_sh, d_mw)
