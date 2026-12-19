"""Closure and invariant tests of the lever cross-check for beta_self (lever_crosscheck.py)."""

from __future__ import annotations

import numpy as np
import pytest

from rb5s6s.lineshape import composite_profile
from rb5s6s.linefit import transit_fwhm_at_T
from rb5s6s.density import density_units
from rb5s6s.lever_crosscheck import lever_crosscheck_beta, PRIMARY, GRID_CELLS
from rb5s6s.config import TRANSIT_FWHM_ASSUMED_MHZ as TREF


def _synth_block(peak, iso, T, beta, sigma_laser, transit_ref, *,
                 n=3, noise=0.008, seed=0):
    """One (peak, T) block of n synthetic traces from the forward model used by the fit: A *
    composite_profile(beta*N(T), sigma_laser, transit(T)) shifted by a small per-trace drift,
    plus white noise. law=None makes the fit use its std(diff) fallback, which is correct
    for white noise.
    """
    rng = np.random.default_rng(seed)
    N = density_units(float(T))
    g, prof = composite_profile(beta * N, sigma_laser,
                                transit_fwhm_at_T(float(T), transit_ref))
    nu = np.arange(-25.0, 25.0, 0.25)
    freqs, volts = [], []
    for _ in range(n):
        A = 1.0 + 0.03 * rng.standard_normal()
        c = 0.25 * rng.standard_normal()            # small drift = per-trace center
        model = A * np.interp(nu - c, g, prof, left=0.0, right=0.0)
        volts.append(model + noise * rng.standard_normal(nu.size))
        freqs.append(nu.copy())
    return {"peak": peak, "isotope": iso, "T_C": float(T), "N_units": N,
            "freqs": freqs, "volts": volts, "law": None}


def _synth_dataset(beta85, beta87, *, temps=(70, 90, 110), peaks_per_iso=2,
                   sigma_laser=1.5, transit_ref=TREF, n=3, noise=0.008):
    blocks, seed = [], 0
    specs = []
    for k in range(peaks_per_iso):
        specs.append((f"P85_{k}", 85, beta85))
        specs.append((f"P87_{k}", 87, beta87))
    for peak, iso, beta in specs:
        for T in temps:
            blocks.append(_synth_block(peak, iso, T, beta, sigma_laser,
                                       transit_ref, n=n, noise=noise, seed=seed))
            seed += 1
    return blocks


def test_lever_crosscheck_structure_and_errorbar_invariants():
    # Small dataset without the w0 band and without leave-one-out. Check the structure of the
    # result and that the spread over the grid cells bounds each single model-form axis.
    blocks = _synth_dataset(0.10, 0.06, temps=(70, 110), peaks_per_iso=1,
                            n=2, noise=0.01)
    res = lever_crosscheck_beta(blocks, transit_ref_mhz=TREF,
                          do_w0_band=False, do_loo=False)
    assert res["primary"] == PRIMARY
    assert set(res["isotopes"]) == {85, 87}
    assert len(res["grid"]) == len(GRID_CELLS) == 3
    for iso in (85, 87):
        mf = res["err_modelform"][iso]
        assert mf >= 0.0
        # max-min over the grid cells is at least any pairwise (single-axis) difference
        assert mf >= res["err_transit"][iso] - 1e-9
        assert mf >= res["err_sharing"][iso] - 1e-9
        assert res["err_statistical"][iso] > 0.0


@pytest.mark.slow
def test_lever_crosscheck_beta_recovers_injected_beta():
    # Closure: inject a different beta for each isotope and recover both over the full grid.
    # A second run with the w0-band and leave-one-out (LOO) paths enabled checks that they
    # run and stay finite (the LOO shift is small because the data are clean).
    beta85, beta87 = 0.10, 0.06
    blocks = _synth_dataset(beta85, beta87)
    res = lever_crosscheck_beta(blocks, transit_ref_mhz=TREF,
                          do_w0_band=False, do_loo=False, model="separable")
    b85, e85 = res["beta_primary"][85], res["err_statistical"][85]
    b87, e87 = res["beta_primary"][87], res["err_statistical"][87]
    assert abs(b85 - beta85) < max(5 * e85, 0.02), (b85, e85)
    assert abs(b87 - beta87) < max(5 * e87, 0.02), (b87, e87)
    assert b85 > b87                       # the isotopes are distinguished
    # the transit axis is the dominant model-form term (cusp against Voigt)
    assert res["err_transit"][85] >= res["err_sharing"][85] - 1e-6

    # cover the w0-band and LOO branches on a small dataset (LOO refits once per block, so
    # few blocks keep the run short)
    small = _synth_dataset(0.10, 0.06, temps=(70, 110), peaks_per_iso=1,
                           n=2, noise=0.01)
    res2 = lever_crosscheck_beta(small, transit_ref_mhz=TREF,
                           do_w0_band=True, do_loo=True, model="separable")
    lo, hi = res2["w0_band"][85]
    assert lo <= res2["beta_primary"][85] <= hi + 1e-9   # the primary value lies inside its band
    dp, _ = res2["loo_peak"][85]
    dt, _ = res2["loo_temp"][85]
    assert np.isfinite(dp) and dp >= 0.0             # peak-LOO ran
    assert np.isfinite(dt) and dt >= 0.0             # temperature-LOO ran


def test_the_assumed_waist_range_lies_above_the_smallest_focus_of_the_clipped_beam():
    """The clipped beam of the fitter cannot focus below the floor set by the bore (about
    40.87 um at M2 = 1).
    """
    from rb5s6s.beam_field import ClippedBeam
    from rb5s6s.constants import W0_BAND_M
    from rb5s6s.lever_crosscheck import fitter_band_m
    from rb5s6s.linefit import fitter_beam
    floor = ClippedBeam.focus_floor_m(m2=1.0)
    assert floor < W0_BAND_M[0], "the assumed range of the waist lies above the smallest focus of the clipped beam"
    lo, hi = fitter_band_m(1.0)
    assert (lo, hi) == tuple(W0_BAND_M)
    fitter_beam(lo, 1.0)
    with pytest.raises(ValueError, match="outside what this bore and lens"):
        ClippedBeam.at_focus(floor - 2e-8)


def test_the_fitter_band_is_raised_to_the_floor_when_the_band_reaches_below_it(monkeypatch):
    """For the explored range (40 to 45 um), whose lower edge is below the floor, `fitter_band_m`
    raises it to the floor rounded up to the next 0.01 um. The fitter accepts that point and
    the beam raises an error 0.02 um below it.
    """
    from rb5s6s import lever_crosscheck as LC
    from rb5s6s.beam_field import ClippedBeam
    from rb5s6s.constants import W0_EXPLORE_BAND_M
    from rb5s6s.linefit import fitter_beam
    monkeypatch.setattr(LC, "W0_BAND_M", W0_EXPLORE_BAND_M)
    floor = ClippedBeam.focus_floor_m(m2=1.0)
    assert W0_EXPLORE_BAND_M[0] < floor, "the explored range reaches below the floor"
    lo, hi = LC.fitter_band_m(1.0)
    assert hi == W0_EXPLORE_BAND_M[1]
    assert floor < lo < floor + 2e-8
    fitter_beam(lo, 1.0)
    with pytest.raises(ValueError, match="outside what this bore and lens"):
        ClippedBeam.at_focus(lo - 2e-8)
