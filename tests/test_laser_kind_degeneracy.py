"""The laser_kind knob's DEGENERACY STRUCTURE, pinned at both assembly sites."""
import numpy as np
import pytest

from rb5s6s.lineshape import composite_profile, model_profile, GAMMA_NAT_HZ
from rb5s6s.linefit import _shared_profile_grid

GC, SL, TR = 0.5848, 1.5334, 0.35
D = 0.25                                    # a large sum-preserving move, not a nudge


def _resample(builder, gc, sl):
    """Both builders self-size their grid, so compare on a common axis."""
    nu = np.linspace(-8.0, 8.0, 801)
    g, p = builder(gc, sl)
    return np.interp(nu, g, p)


BUILDERS = {
    "composite_profile":
        lambda kind: (lambda gc, sl: composite_profile(gc, sl, TR, kind)),
    "shared_profile_grid":
        lambda kind: (lambda gc, sl: _shared_profile_grid(gc, sl, TR, 0.0, kind)),
}


@pytest.mark.parametrize("site", sorted(BUILDERS))
def test_lorentzian_branch_is_exactly_sum_degenerate(site):
    build = BUILDERS[site]("lorentzian")
    base = _resample(build, GC, SL)
    moved = _resample(build, GC + D, SL - D)
    assert np.array_equal(base, moved), (
        f"{site}: moving gamma_coll and sigma_laser in opposite directions by "
        f"{D} MHz changed the profile, but the sum is unchanged and two "
        f"Lorentzians convolve to their summed width exactly. The laser width "
        f"is being convolved rather than added again, which manufactures a "
        f"split-dependence out of grid truncation.")


@pytest.mark.parametrize("site", sorted(BUILDERS))
def test_gaussian_branch_is_not_sum_degenerate(site):
    """The should-fail control: without it the test above could pass on a function that returns a
    constant.
    """
    build = BUILDERS[site]("gaussian")
    base = _resample(build, GC, SL)
    moved = _resample(build, GC + D, SL - D)
    rel = float(np.max(np.abs(moved - base)) / np.max(np.abs(base)))
    assert rel > 1e-3, (
        f"{site}: the SAME move left the Gaussian profile unchanged too "
        f"(rel {rel:.2e}), so the degeneracy test above is measuring a dead "
        f"function rather than the model.")


def test_lorentzian_branch_has_the_summed_width():
    """The identity itself, stated as the quantity it is about: the WIDTH."""
    nu = np.linspace(-12.0, 12.0, 4801)
    prof = model_profile(nu, gamma_coll=GC, sigma_laser_fwhm=SL,
                         transit_fwhm=0.0, laser_kind="lorentzian")
    half = prof / prof.max() - 0.5
    left = nu[:len(nu) // 2][np.argmin(np.abs(half[:len(nu) // 2]))]
    right = nu[len(nu) // 2:][np.argmin(np.abs(half[len(nu) // 2:]))]
    got = right - left
    want = GAMMA_NAT_HZ / 1e6 + GC + SL
    assert abs(got - want) / want < 5e-3, (
        f"lorentzian branch FWHM {got:.4f} MHz, expected the summed width "
        f"{want:.4f} MHz: the laser width is not being added")


def test_the_split_is_unidentified_but_the_sum_is_not():
    """State the consequence the way a reader of the results needs it."""
    build = BUILDERS["composite_profile"]("lorentzian")
    base = _resample(build, GC, SL)
    same_sum = _resample(build, GC + D, SL - D)
    bigger_sum = _resample(build, GC + D, SL)
    assert np.array_equal(base, same_sum)
    rel = float(np.max(np.abs(bigger_sum - base)) / np.max(np.abs(base)))
    assert rel > 1e-3, "changing the SUM did not move the line either"
