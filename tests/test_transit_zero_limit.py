"""The limit of zero transit width of composite_profile is reachable and correct."""
import numpy as np

from rb5s6s.lineshape import composite_profile


def test_absent_transit_is_finite():
    g, p = composite_profile(0.02, 0.30, 0.0, gamma_l=0.40)
    assert np.isfinite(p).all(), "the model without transit returned nan"
    assert p.max() > 0.0


def test_absent_transit_is_the_limit_of_a_vanishing_one():
    """A shrinking transit width converges on the profile without transit."""
    ref_g, ref_p = composite_profile(0.02, 0.30, 0.0, gamma_l=0.40)

    def departure(w):
        g, p = composite_profile(0.02, 0.30, w, gamma_l=0.40)
        return np.max(np.abs(np.interp(ref_g, g, p) - ref_p)) / ref_p.max()

    wide, resolved = departure(0.05), departure(0.01)
    assert resolved < wide, (
        f"shrinking a resolved transit width did not approach the limit without "
        f"transit: {resolved:.3e} at 0.01 against {wide:.3e} at 0.05")
    for w in (0.05, 0.01, 0.002):
        assert departure(w) < 5e-3, (
            f"transit {w} departs from the absent-transit limit by "
            f"{departure(w):.3e}, which is too far for a delta-function limit")


def test_a_present_transit_still_broadens():
    """A transit that is present still broadens the line."""
    _, without = composite_profile(0.02, 0.30, 0.0, gamma_l=0.40)
    _, with_t = composite_profile(0.02, 0.30, 0.45, gamma_l=0.40)
    assert np.isfinite(with_t).all()
    assert with_t.max() < without.max(), (
        "a present transit must broaden the line, lowering its normalized peak")


def test_both_transit_kinds_reach_the_limit():
    for kind in ("exp", "gaussian"):
        _, p = composite_profile(0.02, 0.30, 0.0, transit_kind=kind,
                                 gamma_l=0.40)
        assert np.isfinite(p).all(), f"transit_kind={kind} returned nan at zero"
