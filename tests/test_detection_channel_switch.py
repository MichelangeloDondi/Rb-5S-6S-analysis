"""Tests of the detection-channel option of the simulation, with the option switched on and off."""
import numpy as np
import pytest

from rb5s6s import twin
from rb5s6s.amplitudes import predicted_shares

from rb5s6s.reference_point import reference_point  # noqa: E402
_AP = reference_point()   # the true values of the simulation are read from the reference point
TRUTH = dict(gamma_coll_mhz=_AP["gamma_coll"], sigma_laser_mhz=_AP["sigma_laser"],
             transit_fwhm_mhz=_AP["transit_fwhm"])
SEED = 20260905


def _trace(**kw):
    cell = twin.vapor_cell(130.0, **TRUTH)
    acq = twin.Acquisition(instrument="lecroy_ws3104z", n_traces=1)
    f, v, meta = twin.acquire(cell, acq, kind="four_peak",
                              rng=np.random.default_rng(SEED), **kw)
    return f, v, meta


def test_the_default_path_is_untouched_by_the_channel():
    """Switching the option off explicitly gives the same trace as not passing it."""
    _, a, _ = _trace()
    _, b, _ = _trace(detection_channel=None, halo_fraction=0.0)
    assert np.array_equal(a, b)


def test_the_thrown_channel_puts_the_peaks_at_their_predicted_shares():
    """With the channel on, the tallest peak carries the largest share."""
    _, off, _ = _trace()
    _, on, _ = _trace(detection_channel=True, halo_fraction=0.0)
    strongest = max(predicted_shares().values())
    ratio = on[0].max() / off[0].max()
    # equal shares put every peak at 1.0; the channel scales the tallest to its
    # own share. The tolerance is the 8-bit quantization of the instrument.
    assert ratio == pytest.approx(strongest, abs=0.01), (
        f"tallest peak fell to {ratio:.4f} of the equal-share default, "
        f"expected the strongest predicted share {strongest:.4f}")


def test_the_halo_scales_the_collected_amplitude():
    """The trapped-light halo re-excites the atoms, so it raises the collected signal."""
    _, plain, _ = _trace(detection_channel=True, halo_fraction=0.0)
    _, haloed, _ = _trace(detection_channel=True, halo_fraction=0.0107)
    base = float(plain[0].sum())
    excess = float(haloed[0].sum()) / base - 1.0
    assert excess > 0, (
        "the halo must raise the collected signal; as an attenuation it "
        "would lower it, and exp(-tau) with tau reaching 319 would remove it")

    assert excess == pytest.approx(0.00106, rel=0.25), (
        f"excess of {excess:.5f} against the 0.00106 this configuration "
        "measures; a uniform error in the halo model shows only here")
    # the scaling with the halo fraction catches a model that is right at one
    # magnitude and wrong at another.
    _, strong, _ = _trace(detection_channel=True, halo_fraction=0.0107 * 1.7)
    strong_excess = float(strong[0].sum()) / base - 1.0
    assert strong_excess / excess == pytest.approx(1.7, rel=0.15), (
        f"excess scaled by {strong_excess / excess:.2f} for a halo scaled by "
        "1.7, so the channel does not follow the magnitude of the halo")
