"""Degeneracy of the laser_kind option, checked at both places where the profile is built."""
import numpy as np
import pytest

from rb5s6s.lineshape import composite_profile, model_profile, GAMMA_NAT_HZ
from rb5s6s.linefit import _shared_profile_grid

GC, SL, TR = 0.5848, 1.5334, 0.35
D = 0.25                                    # a large move that preserves the sum


def _resample(builder, gc, sl):
    """Interpolate the profile on a common axis, because each builder sizes its own grid."""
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
        f"Lorentzian broadenings add their widths exactly. The laser width "
        f"is being applied a second time instead of added, which produces a "
        f"dependence on the split through grid truncation.")


@pytest.mark.parametrize("site", sorted(BUILDERS))
def test_gaussian_branch_is_not_sum_degenerate(site):
    """Control case: the Gaussian branch must change under the same move. Otherwise the test
    above would also pass for a function that returns a constant.
    """
    build = BUILDERS[site]("gaussian")
    base = _resample(build, GC, SL)
    moved = _resample(build, GC + D, SL - D)
    rel = float(np.max(np.abs(moved - base)) / np.max(np.abs(base)))
    assert rel > 1e-3, (
        f"{site}: the same move left the Gaussian profile unchanged too "
        f"(rel {rel:.2e}), so the degeneracy test above is run on a constant "
        f"function and does not test the model.")


def test_lorentzian_branch_has_the_summed_width():
    """The full width at half maximum of the Lorentzian branch is the sum of the widths."""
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
        f"{want:.4f} MHz: the laser width is not added")


def test_the_split_is_unidentified_but_the_sum_is_not():
    """For a Lorentzian laser the split of the width is unidentified but the sum is identified."""
    build = BUILDERS["composite_profile"]("lorentzian")
    base = _resample(build, GC, SL)
    same_sum = _resample(build, GC + D, SL - D)
    bigger_sum = _resample(build, GC + D, SL)
    assert np.array_equal(base, same_sum)
    rel = float(np.max(np.abs(bigger_sum - base)) / np.max(np.abs(base)))
    assert rel > 1e-3, "changing the sum did not move the line either"
