"""Tests of the physical constants and of the peak-identification cross-check."""

import math

import pytest

from rb5s6s import constants as K


def _label_gap_laser_hz(label_a: str, label_b: str) -> float:
    """Laser-frequency gap implied by two file-label wavelengths (vacuum nm)."""
    la = K.PEAKS[label_a]["lambda_nm"] * 1e-9
    lb = K.PEAKS[label_b]["lambda_nm"] * 1e-9
    lmid = 0.5 * (la + lb)
    return abs(la - lb) * K.C_M_PER_S / lmid**2


def test_natural_width_value():
    assert math.isclose(K.GAMMA_NAT_HZ, 3.4925e6, rel_tol=2e-5)


def test_tooth_spacing_axis_convention():
    assert K.OMEGA_EOM_HZ == 12.5e6
    # Adjacent two-photon comb teeth: Omega/2 on the laser axis, Omega on the
    # transition axis. The factor-2 bookkeeping must not change.
    assert K.TOOTH_SPACING_LASER_HZ == K.OMEGA_EOM_HZ / 2.0
    assert K.TOOTH_SPACING_TRANSITION_HZ == 2.0 * K.TOOTH_SPACING_LASER_HZ


def test_peak_identification_87rb():
    # 87Rb F=2->2 (4207) vs F=1->1 (4121):
    # transition gap = HFS_ground(87) - 2*A_6S(87); laser gap = half of that.
    predicted = (K.HFS_GROUND_RB87_HZ - 2.0 * K.A_6S_RB87_HZ) / 2.0
    measured = _label_gap_laser_hz("4207", "4121")
    assert abs(measured / predicted - 1.0) < 0.01  # agreement at about 0.1%


def test_peak_identification_85rb():
    # 85Rb F=3->3 (4192) vs F=2->2 (4154): 6S splitting is 3*A (I=5/2).
    predicted = (K.HFS_GROUND_RB85_HZ - 3.0 * K.A_6S_RB85_HZ) / 2.0
    measured = _label_gap_laser_hz("4192", "4154")
    assert abs(measured / predicted - 1.0) < 0.01  # agreement at about 0.4%


def test_peak_label_full_form():
    from rb5s6s.constants import peak_label
    assert peak_label("4192") == "993.4192 nm"
    assert peak_label("4192", isotope=True) == "993.4192 nm (85Rb)"
    assert peak_label("4207", isotope=True, line=True) == "993.4207 nm (87Rb F=2->2)"


def test_no_direct_trapezoid_outside_compat():
    import re
    from pathlib import Path
    call = re.compile(r"np\.(trapezoid|trapz)\s*\(")  # a call, not a mention in a docstring
    root = Path(__file__).resolve().parents[1]
    offenders = []
    for sub in ("rb5s6s", "scripts", "tests"):
        for py in (root / sub).glob("*.py"):
            if py.name in ("_compat.py", "test_constants.py"):  # the compatibility module, this test
                continue
            text = py.read_text()
            if call.search(text):
                rel = f"{sub}/{py.name}"
                offenders.append(rel)
    assert not offenders, f"direct call of the numpy trapezoid outside _compat: {offenders}"


INTRA_BLOCK_SCATTER_MHZ = 0.08
SPACING_FACTOR = 0.35355339      # std of [0, .25, .5, .75, 1]


def test_drift_envelope_is_in_tension_with_intra_block_scatter():
    import statistics
    assert statistics.pstdev([0, .25, .5, .75, 1.0]) == \
        pytest.approx(SPACING_FACTOR, abs=1e-6)
    rate_mhz_per_s = K.DRIFT_RATE_LASER_HZ_PER_MIN / 1e6 / 60.0
    implied_block_s = INTRA_BLOCK_SCATTER_MHZ / (rate_mhz_per_s * SPACING_FACTOR)
    assert implied_block_s == pytest.approx(3.4, abs=0.15)
    # the block must contain 5 acquisitions of TRACE_DT_S x N points
    floor_s = 5 * K.TRACE_N_POINTS * K.TRACE_DT_S
    assert floor_s == pytest.approx(5.0, abs=1e-9)
    assert implied_block_s < floor_s, (
        "the scatter within a block no longer implies a block shorter than five acquisitions "
        "at the envelope drift rate")


@pytest.mark.parametrize("block_s,lo,hi", [(10, 1.2, 1.5), (60, 0.20, 0.25)])
def test_drift_rate_band_for_blocks_of_10_to_60_s(block_s, lo, hi):
    """The scatter within a block corresponds to a drift rate between 0.2 and 1.4 MHz/min for blocks of 10 to 60 s."""
    rate = INTRA_BLOCK_SCATTER_MHZ / (block_s * SPACING_FACTOR) * 60
    assert lo <= rate <= hi
    assert rate < K.DRIFT_RATE_LASER_HZ_PER_MIN / 1e6


def test_the_unshifted_term_energy_really_is_the_hyperfine_centroid():
    """The (2F+1)-weighted hyperfine shifts must sum to zero."""
    from rb5s6s.constants import (A_6S_RB85_HZ, A_6S_RB87_HZ,
                                  HFS_GROUND_RB85_HZ, HFS_GROUND_RB87_HZ,
                                  hyperfine_shift_hz)
    for I2, A6, split in ((3, A_6S_RB87_HZ, HFS_GROUND_RB87_HZ),
                          (5, A_6S_RB85_HZ, HFS_GROUND_RB85_HZ)):
        A5 = split / (I2 / 2.0 + 0.5)
        for A in (A5, A6):
            lo, hi = (I2 - 1) // 2, (I2 + 1) // 2
            s = sum((2 * F + 1) * hyperfine_shift_hz(A, I2, F) for F in (lo, hi))
            assert abs(s) < 1.0, f"I2={I2} A={A}: weighted shifts sum to {s} Hz"


def test_the_label_offsets_are_one_common_mode_wavemeter_error():
    """Each label is compared with the component that it names and not with the centroid."""
    from rb5s6s.constants import PEAKS, C_M_PER_S, label_offset_mhz
    offs = [label_offset_mhz(k) for k in sorted(PEAKS)]
    mean = sum(offs) / len(offs)
    spread = max(offs) - min(offs)
    # the labels carry four decimal places in nm; that step is ~61 MHz here
    lam = 993.4192e-9
    quantum_mhz = 2.0 * C_M_PER_S * 1e-13 / lam**2 / 1e6
    assert spread < quantum_mhz, (
        f"spread {spread:.1f} MHz exceeds the label quantization "
        f"{quantum_mhz:.1f} MHz, so the offsets are not common-mode")
    assert 250.0 < mean < 340.0, f"mean label offset {mean:.1f} MHz moved"
    # the choice of the isotope centroid must be a pure common-mode shift
    alt = [label_offset_mhz(k, centroid_isotope=87) for k in sorted(PEAKS)]
    assert abs((max(alt) - min(alt)) - spread) < 0.1
    assert abs((sum(alt) / len(alt) - mean) - 99.189) < 0.01
