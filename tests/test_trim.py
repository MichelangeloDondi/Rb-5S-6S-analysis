"""Closure tests for the residual-tail trimmer (rb5s6s/trim.py) and for the group outlier rule
(rb5s6s/qc.py).
"""

from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from rb5s6s import config as C
from rb5s6s import trim as TR
from rb5s6s.lineshape import model_profile
from rb5s6s.linefit import fit_condition, to_frequency
from rb5s6s.qc import boxcar, group_outlier, outlier_threshold, trace_metrics
from rb5s6s.ruler import validated_comb_fit

ROOT = Path(__file__).resolve().parents[1]
RATE_T = 0.08514                       # sweep rate in MHz/ms, the campaign value
T_MS = np.arange(2000) * 0.5 - 500.0
NU = to_frequency(T_MS, RATE_T)


# --------------------------------------------------------------------------
# the detector
# --------------------------------------------------------------------------

def _noise(seed, n=2000, sd=1.0):
    return np.random.default_rng(seed).normal(0.0, sd, n)


@pytest.mark.parametrize("height", [10.0, 100.0, 1000.0])
def test_a_single_spike_never_looks_like_a_tail(height):
    """A single spike is not detected as a tail."""
    for seed in range(6):
        r = _noise(seed)
        r[1200] += height
        assert TR.cusum_onset(r) is None, (seed, height)


def test_a_sustained_rise_is_found_near_where_it_starts():
    """A real step is detected, and close to its onset and not at the far end of the
    excursion.
    """
    onsets = []
    for seed in range(6):
        r = _noise(seed)
        r[1200:] += 1.5
        i = TR.cusum_onset(r)
        assert i is not None, seed
        onsets.append(i)
    onsets = np.array(onsets)
    # The tolerance is the half width of the smoother plus the samples needed to accumulate
    # the signal. It is two-sided, so a detector that fires early on noise fails the test.
    assert np.all(np.abs(onsets - 1200) <= 60), onsets


def test_the_detector_is_one_sided():
    """A retrace mirror adds signal, so a negative step is not detected."""
    for seed in range(6):
        r = _noise(seed)
        r[1200:] -= 3.0
        assert TR.cusum_onset(r) is None, seed


@pytest.mark.slow
def test_the_cusum_threshold_clears_the_null():
    """The false-trim rate on pure noise is at most 1 in 297, the calibrated value."""
    rng = np.random.default_rng(C.RNG_SEED)
    n, lo, hi, ntr = 2000, 890, 1110, 10000
    t = np.arange(n) * 0.5
    fired = 0
    for _ in range(ntr):
        if TR.tail_trim(t, rng.standard_normal(n), lo, hi)["trimmed"]:
            fired += 1
    assert fired / ntr <= 1.0 / 297.0, (
        f"{fired} false trims in {ntr} traces, above the calibrated rate of "
        f"1 in 297. Re-calibrate TRIM_CUSUM_H.")


# --------------------------------------------------------------------------
# the core guard, and rejecting a trim that would remove core data
# --------------------------------------------------------------------------

def test_the_core_guard_is_inviolable():
    """Data inside the guarded core are never cut, whatever their amplitude."""
    t = np.arange(2000) * 0.5
    r = _noise(1)
    r[900:1100] += 20.0                  # a mountain, entirely inside the core
    out = TR.tail_trim(t, r, 890, 1110)
    assert not out["trimmed"], out["trim_reason"]
    assert out["mask"].all()


def test_a_tail_reaching_into_the_guarded_half_is_refused():
    """A tail that reaches into the guarded half is not trimmed."""
    t = np.arange(2000) * 0.5
    r = _noise(2)
    r[1150:] += 3.0                      # begins just outside the core
    out = TR.tail_trim(t, r, 890, 1110)
    assert not out["trimmed"]
    assert out["trim_reason"] == "refused, trim would reach into the guarded half"
    assert out["mask"].all()


def test_a_far_tail_is_cut_and_the_record_bounds_what_was_kept():
    """A far tail is cut and the output records the interval that was kept."""
    t = np.arange(2000) * 0.5
    r = _noise(3)
    r[1700:] += 3.0
    out = TR.tail_trim(t, r, 890, 1110)
    assert out["trimmed"] and out["n_trimmed"] > 0
    assert out["trim_reason"] == "sustained positive residual, upper tail"
    assert out["mask"][:1111].all()      # nothing at or below the core went
    assert not out["mask"][1750:].any()  # the tail itself did
    kept = np.flatnonzero(out["mask"])
    assert out["trim_start_ms"] == t[kept[0]]
    assert out["trim_end_ms"] == t[kept[-1]]


# --------------------------------------------------------------------------
# the model-free envelope used by the quality control
# --------------------------------------------------------------------------

def _line(mirror=None, mirror_amp=0.6, gamma=1.5, seed=C.RNG_SEED, noise=3e-3):
    rng = np.random.default_rng(seed)
    p = model_profile(NU, gamma_coll=gamma, sigma_laser_fwhm=1.2, transit_fwhm=0.9)
    v = p / p.max()
    if mirror is not None:
        m = model_profile(NU - mirror, gamma_coll=gamma, sigma_laser_fwhm=1.2,
                          transit_fwhm=0.9)
        v = v + mirror_amp * m / m.max()
    return v + rng.normal(0.0, noise, len(v))


def test_the_envelope_residual_is_flat_on_a_single_line():
    """The far tail of a Lorentzian is a smooth signal well above the noise, and a residual
    against a baseline would be read as a tail to be cut.
    """
    for seed in (1, 2, 3):
        r = TR.envelope_residual(T_MS, _line(seed=seed))
        sm = boxcar(_line(seed=seed), C.TRIM_SMOOTH_W)
        assert np.max(np.abs(r)) < 0.05 * sm.max(), seed


def test_the_envelope_residual_carries_ordinary_sample_noise():
    """The envelope residual has the scale of the sample noise, in which the detector threshold
    is expressed.
    """
    v = _line(seed=5)
    r = TR.envelope_residual(T_MS, v)
    sample_sd = float(np.std(np.diff(v)) / np.sqrt(2.0))
    assert 0.5 * sample_sd < TR._robust_sigma(r) < 1.5 * sample_sd


def test_the_envelope_residual_finds_a_second_structure():
    """The envelope residual has its maximum at a second structure."""
    r = TR.envelope_residual(T_MS, _line(mirror=25.0))
    i = int(np.argmax(boxcar(r, C.TRIM_SMOOTH_W)))
    assert abs(NU[i] - 25.0) < 6.0, NU[i]


# --------------------------------------------------------------------------
# integration 1: the ruler fit
# --------------------------------------------------------------------------

def _comb(delta=147.3, t0=0.0, w=55.0, heights=(0.004, 0.02, 0.09, 0.06, 0.09, 0.02, 0.004),
          base=0.005, noise=0.004, seed=C.RNG_SEED):
    rng = np.random.default_rng(seed)
    v = np.full_like(T_MS, base)
    for n, h in zip(range(-3, 4), heights):
        v = v + h / (1.0 + (2.0 * (T_MS - (t0 + n * delta)) / w) ** 2)
    return v + rng.normal(0.0, noise, len(T_MS))


def test_a_centered_ruler_has_no_room_to_trim():
    """A centered ruler leaves no room for a trim without reaching the guarded half."""
    for seed in range(4):
        v = _comb(seed=seed)
        out = validated_comb_fit(T_MS, v)
        assert not out["trimmed"], out["trim_reason"]


def test_clean_combs_are_never_trimmed():
    """No clean comb is trimmed, for every comb shape of the closure tests."""
    cases = {"bright": dict(),
             "suppressed carrier": dict(heights=(0.004, 0.02, 0.09, 0.006, 0.09, 0.02, 0.004)),
             "missing outer teeth": dict(heights=(0.0, 0.02, 0.09, 0.06, 0.09, 0.02, 0.0)),
             "cold": dict(heights=(0.002, 0.004, 0.0085, 0.006, 0.008, 0.004, 0.002),
                          noise=0.0016, seed=3)}
    for drift in (-40.0, 0.0, 40.0):
        cases[f"drift {drift:+.0f}"] = dict(t0=drift, seed=2)
    for name, kw in cases.items():
        out = validated_comb_fit(T_MS, _comb(**kw))
        assert not out["trimmed"], (name, out["trim_reason"])
        assert abs(out["delta_ms"] - 147.3) < 1.0, (name, out["delta_ms"])


# --------------------------------------------------------------------------
# integration 2: the condition fit
# --------------------------------------------------------------------------

def _condition(mirror=None, mirror_amp=0.6, gamma=1.5, ntr=5, seed=C.RNG_SEED):
    rng = np.random.default_rng(seed)
    freqs, volts = [], []
    for _ in range(ntr):
        c = rng.normal(0.0, 0.5)
        g = 1.0 + rng.normal(0.0, 0.03)
        p = model_profile(NU - c, gamma_coll=gamma, sigma_laser_fwhm=1.2, transit_fwhm=0.9)
        v = g * p / p.max()
        if mirror is not None:
            m = model_profile(NU - c - mirror, gamma_coll=gamma,
                              sigma_laser_fwhm=1.2, transit_fwhm=0.9)
            v = v + mirror_amp * g * m / m.max()
        sig = np.sqrt(3e-3 ** 2 + 2e-5 * np.maximum(v, 0.0))
        volts.append(v + rng.normal(0.0, 1.0, len(v)) * sig)
        freqs.append(NU.copy())
    return freqs, volts


def test_a_known_mirror_is_trimmed_and_the_width_comes_back():
    """A mirror at plus 28 MHz lies inside the adaptive fit window, which cannot exclude it, and
    it lowers the collisional width by 0.6 MHz below the true value.
    """
    truth = 1.5
    f, v = _condition(mirror=28.0)
    plain = fit_condition([x.copy() for x in f], [x.copy() for x in v],
                          T_C=110.0, transit_fwhm=0.9, model="separable")
    trimmed = fit_condition([x.copy() for x in f], [x.copy() for x in v],
                            T_C=110.0, transit_fwhm=0.9, trim_tails=True, model="separable")
    assert abs(plain["gamma_coll"] - truth) > 0.5, plain["gamma_coll"]
    assert abs(trimmed["gamma_coll"] - truth) < 0.4, trimmed["gamma_coll"]
    assert trimmed["chi2_red"] < 0.5 * plain["chi2_red"]
    n = sum(r["trimmed"] for r in trimmed["trim_records"])
    assert n == len(f), [r["trim_reason"] for r in trimmed["trim_records"]]
    for r in trimmed["trim_records"]:
        assert r["trim_end_ms"] < 28.0        # the mirror is outside the kept data
        assert r["trim_end_ms"] > 6.0         # and the wings of the line are inside it


def test_a_clean_condition_is_untouched_by_the_trimmer():
    """The trimmer leaves a condition without a tail unchanged."""
    f, v = _condition()
    plain = fit_condition([x.copy() for x in f], [x.copy() for x in v],
                          T_C=110.0, transit_fwhm=0.9, model="separable")
    trimmed = fit_condition([x.copy() for x in f], [x.copy() for x in v],
                            T_C=110.0, transit_fwhm=0.9, trim_tails=True, model="separable")
    assert not any(r["trimmed"] for r in trimmed["trim_records"])
    assert trimmed["gamma_coll"] == plain["gamma_coll"]


def test_the_adaptive_window_still_excludes_the_far_mirror():
    """A mirror 40 MHz away is excluded by the fit window before the trimmer is used, and the
    trimmer does not change this.
    """
    f, v = _condition(mirror=40.0)
    fit = fit_condition(f, v, T_C=110.0, transit_fwhm=0.9, trim_tails=True, model="separable")
    assert abs(fit["gamma_coll"] - 1.5) < 0.4, fit["gamma_coll"]


# --------------------------------------------------------------------------
# integration 3: the quality control
# --------------------------------------------------------------------------

def test_a_ruler_reports_the_trim_as_not_applicable():
    """A ruler (multi-peak trace) records that trimming is not applicable."""
    m = trace_metrics(T_MS, _comb(), rf_on=True)
    assert m["trim_reason"] == "not applicable, multi-peak trace"
    assert m["trimmed"] == 0.0
    assert np.isnan(m["trim_start_ms"]) and np.isnan(m["trim_end_ms"])


def test_a_clean_line_is_not_trimmed_by_the_quality_pass():
    """The quality control does not trim a clean line."""
    for seed in range(12):
        m = trace_metrics(T_MS, _line(seed=seed))
        assert m["trimmed"] == 0.0, (seed, m["trim_reason"])


def test_the_quality_pass_finds_a_retrace_crossing():
    """In the 2025 dataset the down ramp crosses the same line again about 40 MHz away, in the
    far tail of the window, and the quality control detects this crossing.
    """
    for seed in range(6):
        m = trace_metrics(T_MS, _line(mirror=38.0, seed=seed))
        assert m["trimmed"] == 1.0, (seed, m["trim_reason"])
        assert m["trim_reason"] == "sustained positive residual, upper tail"
        # The kept data end before the crossing and include the wings of the line.
        assert 100.0 < m["trim_end_ms"] < 38.0 / RATE_T, m["trim_end_ms"]


def test_a_close_crossing_is_refused_rather_than_eaten():
    """A close crossing is not trimmed because the trim would reach into the guarded half."""
    m = trace_metrics(T_MS, _line(mirror=25.0))
    assert m["trimmed"] == 0.0
    assert m["trim_reason"] == "refused, trim would reach into the guarded half"


def test_the_quality_pass_trim_never_enters_hard_flags():
    """The trim result is not used in the hard flags of the quality control."""
    from rb5s6s.qc import hard_flags
    m = trace_metrics(T_MS, _line(mirror=25.0))
    for f in hard_flags(m, rf_on=False):
        assert "trim" not in f.lower(), f


def test_qc_metrics_table_carries_the_trim_and_outlier_record():
    """The committed table has the columns of the trim and outlier results."""
    p = ROOT / "results" / "qc_metrics.csv"
    header = next(csv.reader(open(p)))
    missing = [c for c in ("trimmed", "trim_start_ms", "trim_end_ms",
                           "trim_reason", "outlier", "outlier_reason")
               if c not in header]
    assert not missing, (
        f"results/qc_metrics.csv lacks the columns {missing}. Re-run scripts/run_qc.py "
        f"and redraw the figures")


# --------------------------------------------------------------------------
# the group outlier rule
# --------------------------------------------------------------------------

def _null_dev_group(x):
    """Largest deviation in each group, scaled by the whole group."""
    med = np.median(x, axis=1, keepdims=True)
    mad = 1.4826 * np.median(np.abs(x - med), axis=1, keepdims=True)
    return (np.abs(x - med) / np.maximum(mad, 1e-12)).max(axis=(1, 2))


def _null_dev_sibling(x):
    """The same, with each member centered and scaled by the other n-1 members, as in
    qc.sibling_zscores.
    """
    out = np.empty_like(x)
    for i in range(x.shape[1]):
        sib = np.delete(x, i, axis=1)
        med = np.median(sib, axis=1)
        mad = 1.4826 * np.median(np.abs(sib - med[:, None, :]), axis=1)
        out[:, i, :] = np.abs(x[:, i, :] - med) / np.maximum(mad, 1e-12)
    return out.max(axis=(1, 2))


_T_QUANTILE_THRESHOLDS = {
    (4, 1): 5.392, (5, 1): 4.604, (6, 1): 4.219, (7, 1): 3.997, (8, 1): 3.855,
    (4, 2): 6.895, (5, 2): 5.598, (6, 2): 4.983, (7, 2): 4.632, (8, 2): 4.408,
}
"""Thresholds from Student t quantiles, kept for the comparison with the calibrated table."""


def test_the_threshold_table_holds_the_calibrated_values():
    """The thresholds in the table equal the calibrated values."""
    expected = {(4, 1): 6.909, (5, 1): 7.926, (6, 1): 5.530, (7, 1): 5.854,
                (8, 1): 4.915, (4, 2): 9.902, (5, 2): 11.411, (6, 2): 7.163,
                (7, 2): 7.611, (8, 2): 6.072}
    for (n, m), want in expected.items():
        got = outlier_threshold(n, m)
        assert abs(got - want) < 5e-4, (n, m, got)
    sibling = {(4, 1): 61.520, (5, 1): 13.847, (6, 1): 13.004, (7, 1): 8.252,
               (8, 1): 8.102, (4, 2): 122.507, (5, 2): 19.884, (6, 2): 18.771,
               (7, 2): 10.677, (8, 2): 10.506}
    for (n, m), want in sibling.items():
        got = outlier_threshold(n, m, scaling="sibling")
        assert abs(got - want) < 5e-4, (n, m, got)


def test_every_calibrated_threshold_is_stricter_than_the_student_t_threshold():
    """Every calibrated threshold is larger than the corresponding Student t threshold."""
    for (n, m), old in _T_QUANTILE_THRESHOLDS.items():
        for scaling in ("group", "sibling"):
            assert outlier_threshold(n, m, scaling=scaling) > old, (n, m, scaling)


def test_a_group_beyond_the_calibrated_range_refuses_to_extrapolate():
    """The table is measured and is not a formula, so it cannot be extrapolated."""
    with pytest.raises(ValueError, match="calibrated"):
        outlier_threshold(9, 1)
    with pytest.raises(ValueError, match="calibrated"):
        outlier_threshold(500, 1)


def test_the_sibling_scaling_is_never_the_easier_one():
    """Excluding a member from its own scale lengthens the tail of its deviation, so the
    sibling threshold is above the group threshold at every group size.
    """
    for m in (1, 2):
        for n in range(4, 9):
            assert (outlier_threshold(n, m, scaling="sibling")
                    > outlier_threshold(n, m, scaling="group")), (n, m)


@pytest.mark.slow
def test_the_calibrated_thresholds_return_five_percent_on_the_null():
    """The calibrated thresholds give a 5 percent false-outlier rate on pure noise, checked
    with a tenth of the calibration sample.
    """
    for scaling, stat in (("group", _null_dev_group),
                          ("sibling", _null_dev_sibling)):
        for m in (1, 2):
            for n in range(4, 9):
                rng = np.random.default_rng(C.RNG_SEED + 10 * n + m)
                s = stat(rng.standard_normal((200_000, n, m)))
                rate = float((s > outlier_threshold(n, m, scaling=scaling)).mean())
                assert abs(rate - C.OUTLIER_ALPHA) < 0.005, (
                    f"{scaling} n={n} m={m} fires at {100 * rate:.2f}% against "
                    f"the target {100 * C.OUTLIER_ALPHA:.0f}%")


def test_only_one_member_is_ever_removed():
    """At most one member is removed from a group."""
    x = [10.0, 10.1, 10.2, 10.05, 20.0, 21.0]
    i, dev, thr = group_outlier(x)
    assert i in (4, 5)                    # exactly one index and not a list
    assert dev > thr


def test_a_group_that_agrees_has_no_outlier():
    """A group of consistent values has no outlier."""
    for seed in range(8):
        x = np.random.default_rng(seed).normal(147.0, 0.3, 5)
        i, _, _ = group_outlier(x, floor_frac=C.OUTLIER_MAD_FLOOR_FRAC)
        assert i is None or abs(x[i] - np.median(x)) > 0.5, (seed, x)


def test_a_small_group_is_never_tested():
    """With three members the scaled median absolute deviation is determined by three points,
    so a rule based on it is not meaningful and a small group is not tested.
    """
    for n in range(1, C.OUTLIER_MIN_GROUP):
        i, _, _ = group_outlier([1.0, 1.0, 50.0][:n] or [1.0])
        assert i is None, n


def test_the_floor_stops_a_tight_group_manufacturing_an_outlier():
    """Three identical members give a scaled median absolute deviation of zero. Without a floor
    the division by zero makes the fourth member infinitely deviant.
    """
    x = [147.0, 147.0, 147.0, 147.02, 147.0]
    assert group_outlier(x)[0] is not None                        # no floor
    assert group_outlier(x, floor_frac=C.OUTLIER_MAD_FLOOR_FRAC)[0] is None


# --------------------------------------------------------------------------
# the collected trim report
# --------------------------------------------------------------------------

def _run_trim_report():
    spec = importlib.util.spec_from_file_location(
        "run_trim_report", ROOT / "scripts" / "run_trim_report.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_committed_trim_report_covers_every_stage():
    """The committed trim report has rows for the qc, ruler and linefit stages."""
    p = ROOT / "results" / "trim_report.csv"
    stages = {r["stage"] for r in csv.DictReader(open(p))}
    assert {"qc", "ruler", "linefit"} <= stages, stages
