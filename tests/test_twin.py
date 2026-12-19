"""The digital twin records what the instrument would record."""
from __future__ import annotations

import numpy as np
import pytest

from rb5s6s import instruments as inst, twin
from rb5s6s.linefit import fit_condition

LAW = dict(a=0.004, b=1.0e-3, c=0.0, lev_max=1.0, tau_int=1.0)
TRUTH = dict(gamma_coll_mhz=0.58, sigma_laser_mhz=1.56, transit_fwhm_mhz=0.96)


def test_the_twin_round_trips_through_the_real_fitter():
    """Traces generated from known parameters are fitted with the analysis code and the
    parameters are recovered.
    """
    cell = twin.vapor_cell(130.0, **TRUTH)
    acq = twin.Acquisition(instrument="agilent_3054a", n_traces=5,
                           span_mhz=40.0, tau_int_samples=1.0)
    f, v, _ = twin.acquire(cell, acq, kind="one_peak", noise_law=LAW,
                           rng=np.random.default_rng(7))
    fit = fit_condition(f, v, T_C=130.0, law=LAW,
                        transit_fwhm=TRUTH["transit_fwhm_mhz"],
                        trim_tails=True, gamma_l=0.0, fit_gamma_l=False, model="separable")
    assert fit["gamma_coll"] == pytest.approx(TRUTH["gamma_coll_mhz"], rel=0.20)
    assert fit["sigma_laser"] == pytest.approx(TRUTH["sigma_laser_mhz"], rel=0.20)


@pytest.mark.parametrize("key,kind", [
    ("agilent_3054a", "one_peak"),
    ("lecroy_ws3104z", "four_peak"),
    ("rtm3004", "four_peak"),
])
def test_each_instrument_records_at_its_own_depth_and_length(key, kind):
    """Each simulated instrument records with its own default length and digitizer step."""
    cell = twin.vapor_cell(130.0, **TRUTH)
    acq = twin.Acquisition(instrument=key, n_traces=1, n_points=None)
    f, v, meta = twin.acquire(cell, acq, kind=kind, noise_law=LAW,
                              rng=np.random.default_rng(1))
    ins = inst.get(key)
    assert f[0].size == ins.default_points == meta["n_points"]
    assert meta["lsb_volts"] == pytest.approx(
        ins.lsb_volts(acq.full_scale_v), rel=1e-12)


def test_a_record_longer_than_the_instrument_allows_is_refused():
    """A record longer than the instrument memory raises an error."""
    acq = twin.Acquisition(instrument="agilent_3054a", n_points=10_000_000)
    with pytest.raises(ValueError, match="stores at most"):
        acq.resolved()


def test_four_peak_traces_carry_all_four_lines_on_one_range():
    """A four-peak trace contains all four lines within one frequency range."""
    cell = twin.vapor_cell(130.0, **TRUTH)
    acq = twin.Acquisition(instrument="lecroy_ws3104z", n_traces=1,
                           n_points=200_000)
    f, v, meta = twin.acquire(cell, acq, kind="four_peak", noise_law=LAW,
                              rng=np.random.default_rng(3))
    pos = twin.line_positions_mhz()
    assert f[0].min() <= min(pos.values()) and f[0].max() >= max(pos.values())
    # Each line is a local maximum well above the baseline.
    for center in pos.values():
        i = int(np.argmin(np.abs(f[0] - center)))
        window = v[0][max(0, i - 200): i + 200]
        assert window.max() > 0.5 * v[0].max()


def test_the_enhanced_mode_correlates_neighbors_and_the_boxcar_does_not():
    """The enhanced-resolution mode correlates neighboring samples and the boxcar mode does
    not, so the two mechanisms are different.
    """
    assert inst.get("lecroy_ws3104z").modes["eres_3.0"].correlates_neighbors
    assert not inst.get("agilent_3054a").modes["hires"].correlates_neighbors
    rng = np.random.default_rng(11)
    white = rng.standard_normal(4096)
    smoothed = inst.apply_resolution_mode(
        white, inst.get("lecroy_ws3104z").modes["eres_3.0"])
    boxcarred = inst.apply_resolution_mode(
        white, inst.get("agilent_3054a").modes["hires"])
    def lag1(x):
        x = x - x.mean()
        return float(np.corrcoef(x[:-1], x[1:])[0, 1])
    assert lag1(smoothed) > 0.5
    assert lag1(boxcarred) == pytest.approx(lag1(white), abs=1e-12)


def test_the_nanofiber_radiates_against_the_room_and_not_against_its_atoms():
    """The nanofiber radiates against the room temperature and not against the temperature of
    its atoms.
    """
    cold = twin.nanofiber(atom_temperature_uk=5.0)
    warm = twin.nanofiber(atom_temperature_uk=300.0)
    assert cold.radiation_temperature_k == twin.NANOFIBER_RADIATION_K == 300.0
    assert warm.radiation_temperature_k == 300.0
    assert cold.blackbody_shift_mhz() == warm.blackbody_shift_mhz()
    assert cold.atom_temperature_k != warm.atom_temperature_k
    # The radiation temperature of the cell follows its own temperature.
    assert (twin.vapor_cell(130.0).radiation_temperature_k
            > twin.vapor_cell(70.0).radiation_temperature_k)
    assert (twin.vapor_cell(130.0).blackbody_shift_mhz()
            > twin.nanofiber().blackbody_shift_mhz())


def test_sample_correlation_reduces_independent_information():
    """Sample correlation (tau_int) reduces the independent information, which white noise
    would overstate.
    """
    cell = twin.vapor_cell(130.0, **TRUTH)
    out = {}
    for tau in (1.0, 10.0):
        acq = twin.Acquisition(instrument="agilent_3054a", n_traces=1,
                               tau_int_samples=tau, quantize=False)
        _, v, _ = twin.acquire(cell, acq, kind="one_peak", noise_law=LAW,
                               rng=np.random.default_rng(5))
        resid = v[0] - np.convolve(v[0], np.ones(51) / 51, mode="same")
        r = resid - resid.mean()
        out[tau] = float(np.corrcoef(r[:-1], r[1:])[0, 1])
    assert out[10.0] > out[1.0] + 0.2


def test_eres_kernel_matches_the_manual_table():
    """The enhanced-resolution FIR filter has the length and bandwidth given in the manual."""
    for bits, (bw_nyq, length) in inst.ERES_TABLE.items():
        k = inst.eres_kernel(bits)
        assert k.size == length, f"{bits} bits: length {k.size} != {length}"
        assert k.sum() == pytest.approx(1.0, abs=1e-12)
        n_fft = 65536
        h = np.abs(np.fft.rfft(k, n_fft))
        f = np.fft.rfftfreq(n_fft)
        meas = 2.0 * f[int(np.argmin(np.abs(h - 2 ** -0.5)))]
        assert meas == pytest.approx(bw_nyq, rel=0.08), (
            f"{bits} bits: -3 dB at {meas:.3f} x Nyquist, manual gives {bw_nyq}")


def test_the_line_ruler_is_built_from_hyperfine_structure_and_not_from_the_labels():
    """The line ruler is built from hyperfine structure and not from the labels."""
    import rb5s6s.constants as K
    C_M_S = K.C_M_PER_S

    pos = twin.line_positions_mhz()

    hyper = {k: K.two_photon_frequency_hz(k) for k in K.PEAKS}
    ref_h = max(hyper.values())
    want = {k: (v - ref_h) / 1e6 for k, v in hyper.items()}
    for k in pos:
        assert abs(pos[k] - want[k]) < 1e-6, f"{k}: {pos[k]} is not the hyperfine position {want[k]}"

    ref_nm = min(p["lambda_nm"] for p in K.PEAKS.values())
    label = {k: 2.0 * (C_M_S / (v["lambda_nm"] * 1e-9) - C_M_S / (ref_nm * 1e-9)) / 1e6
             for k, v in K.PEAKS.items()}
    gap = max(abs(pos[k] - label[k]) for k in pos)
    assert gap > 5.0, (
        "the positions agree with the uncalibrated label positions to better than 5 MHz, so either "
        "the labels are used again or the two constructions have converged; the gap is about "
        "14 MHz on this axis")


def test_a_platform_carries_no_typed_transit_default():
    """A cell built without a transit width takes it from the central waist and the cell
    temperature, and a nanofiber without one raises an error.
    """
    from rb5s6s import constants as K
    for t_c in (70.0, 130.0):
        assert twin.vapor_cell(t_c).transit_fwhm_mhz == pytest.approx(
            K.transit_fwhm_from_w0(K.W0_CENTRAL_M, t_c), rel=1e-12)
    assert twin.vapor_cell(130.0, transit_fwhm_mhz=2.5).transit_fwhm_mhz == 2.5
    with pytest.raises(ValueError, match="no transit width"):
        twin._profile(np.linspace(-5.0, 5.0, 11), 0.0, twin.nanofiber())
