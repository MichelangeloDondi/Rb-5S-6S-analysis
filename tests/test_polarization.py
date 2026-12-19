"""Tests of the effects of an imperfect polarization (vector shift, Zeeman satellites,
rank-one leak and hyperfine mixing).
"""

import math

import pytest

from rb5s6s.constants import W0_REFERENCE_LAMBDA_NM

from rb5s6s.polarization import (GF_S_HALF, doppler_photon_split_hz,
                                 rank_one_leak_rate, vector_ratio,
                                 vector_spread_mhz, zeeman_satellite_mhz)


def test_the_vector_ratio_is_small_and_comes_from_the_line_lists():
    """The vector ratio is 2.2 percent at the drive wavelength."""
    assert vector_ratio(W0_REFERENCE_LAMBDA_NM) == pytest.approx(0.021978, rel=1e-3)
    assert 0.0 < vector_ratio(993.4) < 0.05


def test_the_vector_ratio_keeps_the_lines_below_the_state():
    """The sum includes the lines below the state; omitting every line with wn <= 0 gives 0.0183."""
    from rb5s6s.polarizability import CM_PER_HARTREE, E_6S_CM, LINES_5S, LINES_6S, alpha_5s, alpha_6s
    lam = W0_REFERENCE_LAMBDA_NM
    w = 1.0 / (lam * 1e-7) / CM_PER_HARTREE

    def vec(lines, e0, keep_below=True):
        v = 0.0
        for i, (e_cm, d, _) in enumerate(lines):
            wn = (e_cm - e0) / CM_PER_HARTREE
            if wn <= 0.0 and not keep_below:
                continue
            v += -(1.0 / 3.0) * (-1.0 if i % 2 == 0 else 0.5) * d * d * w / (wn * wn - w * w)
        return v

    d_sca = alpha_6s(lam) - alpha_5s(lam)
    full = abs((vec(LINES_6S, E_6S_CM) - vec(LINES_5S, 0.0)) / d_sca)
    skipped = abs((vec(LINES_6S, E_6S_CM, False) - vec(LINES_5S, 0.0, False)) / d_sca)
    assert vector_ratio(lam) == pytest.approx(full, rel=1e-12)
    assert abs(full - skipped) / full > 0.1, "the lines below 6S no longer matter, so this comparison is not meaningful"


def test_the_vector_spread_is_linear_in_both_of_its_inputs():
    assert vector_spread_mhz(0.348, 1.0) == pytest.approx(0.007648, rel=1e-3)
    assert vector_spread_mhz(0.348, 0.0) == 0.0
    assert vector_spread_mhz(0.696, 1.0) == pytest.approx(
        2.0 * vector_spread_mhz(0.348, 1.0))


def test_the_single_atom_satellite_positions():
    """The Delta m_F = +-1 position; the pair channel is at twice this value."""
    assert zeeman_satellite_mhz("87Rb", 50.0) == pytest.approx(0.3499, abs=1e-3)
    assert zeeman_satellite_mhz("85Rb", 50.0) == pytest.approx(0.2333, abs=1e-3)
    assert GF_S_HALF["87Rb"] / GF_S_HALF["85Rb"] == pytest.approx(1.5)


def test_the_doppler_geometry_makes_the_two_photons_non_degenerate():
    """The Doppler geometry makes the two photons non-degenerate, which rank 1 requires."""
    split = doppler_photon_split_hz(130.0, "87Rb")
    assert split / 1e6 == pytest.approx(395.0, abs=5.0)
    # the lighter isotope moves faster, so its split is the larger
    assert doppler_photon_split_hz(130.0, "85Rb") > split
    assert (doppler_photon_split_hz(130.0) / doppler_photon_split_hz(70.0)
            == pytest.approx(math.sqrt(403.15 / 343.15), rel=1e-9))


def test_rank_one_needs_both_factors_and_an_ideal_retro_closes_it():
    """The channel needs both a polarization mismatch and a photon energy difference; an ideal
    retroreflector closes it.
    """
    assert rank_one_leak_rate(0.0) == 0.0
    assert rank_one_leak_rate(5.0) == pytest.approx(2.1e-13, rel=0.1)
    r1, r5 = rank_one_leak_rate(1.0), rank_one_leak_rate(5.0)
    ratio = (math.sin(math.radians(5.0)) / math.sin(math.radians(1.0))) ** 2
    assert r5 / r1 == pytest.approx(ratio, rel=1e-9)


def test_the_rank_one_leak_stays_below_the_channels_already_dismissed():
    """The rank-one leak at a mismatch of 10 degrees stays below the channels already considered
    negligible. If a change of the line list or of the thermal model raises it above the
    hyperfine route, it needs a separate analysis.
    """
    assert rank_one_leak_rate(10.0) < 1.2e-10


def test_the_doppler_split_beats_the_eom_sideband_split():
    """The Doppler geometry already supplies a larger split than the EOM sideband split."""
    assert doppler_photon_split_hz(130.0) > 25e6 * 10


def test_the_hyperfine_mixing_amplitudes_are_computed_not_asserted():
    """The hyperfine mixing amplitudes are computed from the line list and match reference values."""
    from rb5s6s.polarization import hyperfine_mixing_rate
    r = hyperfine_mixing_rate()
    assert r["amplitudes"]["5P1/2"] == pytest.approx(1.08e-5, rel=0.03)
    assert r["amplitudes"]["5P3/2"] == pytest.approx(6.02e-6, rel=0.03)
    assert r["rate_dominant_leg"] == pytest.approx(1.17e-10, rel=0.05)
    assert r["rate"] == pytest.approx(1.53e-10, rel=0.05)


def test_the_mixing_rate_is_the_square_of_the_amplitude():
    from rb5s6s.polarization import hyperfine_mixing_rate
    r = hyperfine_mixing_rate()
    assert r["rate_dominant_leg"] == pytest.approx(r["amplitudes"]["5P1/2"] ** 2)
    assert r["rate"] == pytest.approx(
        sum(a * a for a in r["amplitudes"].values()))
    assert r["rate"] > r["rate_dominant_leg"]


def test_the_mixing_follows_the_committed_detunings():
    """The amplitudes follow the detunings of the line list; if the line list changes, the
    amplitudes change with it.
    """
    from rb5s6s.polarization import hyperfine_mixing_rate, HFS_SPLIT_5P_HZ
    from rb5s6s.polarizability import LINES_5S, E_6S_CM
    hw = E_6S_CM / 2.0
    expect = HFS_SPLIT_5P_HZ["5P1/2"] / ((LINES_5S[0][0] - hw) * 2.99792458e10)
    assert hyperfine_mixing_rate()["amplitudes"]["5P1/2"] == pytest.approx(expect)
