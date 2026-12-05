"""Closure tests for the M2 ruler core (rb5s6s/ruler.py)."""

from __future__ import annotations

import numpy as np

import pytest

from rb5s6s import config as C
from rb5s6s import ruler as RU
from rb5s6s.ruler import (EXCLUSION_REASONS, combine_block, estimate_delta_acf,
                          fit_comb, fit_comb_free_centers, top_three_verdict,
                          validated_comb_fit)

T_MS = np.arange(2000) * 0.5 - 500.0
TRUE_DELTA = 147.3


def synth_comb(delta=147.3, t0=150.0, w=55.0,
               heights=(0.02, 0.09, 0.06, 0.09, 0.02),
               base=0.005, noise=0.004, seed=C.RNG_SEED):
    rng = np.random.default_rng(seed)
    v = np.full_like(T_MS, base)
    for n, h in zip(range(-2, 3), heights):
        x = 2.0 * (T_MS - (t0 + n * delta)) / w
        v = v + h / (1.0 + x * x)
    return v + rng.normal(0.0, noise, len(T_MS))


def synth_folded_comb(delta=147.3, t0_frac=-0.6, apex_frac=0.8, w=55.0,
                      heights=(0.004, 0.02, 0.09, 0.06, 0.09, 0.02, 0.004),
                      base=0.005, noise=0.004, seed=C.RNG_SEED, fold=True):
    """A seven-slot comb plus the retrace mirror the triangular sweep makes."""
    t0 = t0_frac * delta
    centres = [t0 + n * delta for n in range(-3, 4)]
    rng = np.random.default_rng(seed)
    v = np.full_like(T_MS, base)
    for c, h in zip(centres, heights):
        v = v + h / (1.0 + (2.0 * (T_MS - c) / w) ** 2)
    if fold:
        apex = t0 + apex_frac * delta
        for c, h in zip(centres, heights):
            if c >= apex:                       # not crossed before the turn
                continue
            m = 2.0 * apex - c
            if not (T_MS[0] <= m <= T_MS[-1]):  # mirror falls outside the window
                continue
            v = v + h / (1.0 + (2.0 * (T_MS - m) / w) ** 2)
    return v + rng.normal(0.0, noise, len(T_MS))


SEEDS = (C.RNG_SEED, 1, 2, 3, 4, 5, 6, 7)


def test_acf_init_finds_spacing():
    got = estimate_delta_acf(T_MS, synth_comb())
    assert not got["fallback"]
    assert abs(got["delta_ms"] - 147.3) < 4.0


def test_warm_comb_recovery_and_pull():
    # Across seeds: |delta_fit - truth| must stay within ~3 reported sigmas
    # and the reported error itself must be sub-ms for bright combs.
    pulls = []
    for seed in range(1, 9):
        f = fit_comb(T_MS, synth_comb(seed=seed))
        assert f["delta_err_ms"] < 1.5
        pulls.append((f["delta_ms"] - 147.3) / f["delta_err_ms"])
    pulls = np.abs(pulls)
    assert pulls.max() < 3.5, pulls
    assert pulls.mean() < 1.5, pulls  # errors not wildly over/under-stated


def test_suppressed_carrier_no_bias():
    # HWP trick: carrier much weaker than sidebands must not bias delta.
    f = fit_comb(T_MS, synth_comb(heights=(0.02, 0.09, 0.015, 0.09, 0.02)))
    assert abs(f["delta_ms"] - 147.3) < 1.0


def test_missing_outer_teeth_no_bias():
    f = fit_comb(T_MS, synth_comb(heights=(0.0, 0.09, 0.06, 0.09, 0.0)))
    assert abs(f["delta_ms"] - 147.3) < 1.0


def test_cold_comb_fallback_path_converges():
    # Cold-block regime: teeth ~3x noise; ACF init may fall back — the fit
    # must still land within a few ms of truth.
    f = fit_comb(T_MS, synth_comb(heights=(0.004, 0.0085, 0.006, 0.008, 0.004),
                                  noise=0.0016, seed=3))
    assert abs(f["delta_ms"] - 147.3) < 4.0


def test_free_centers_recover_linear_comb():
    # On a perfectly linear comb the freed centers must sit at t0 + n*Δ, so
    # their departures (the nonlinearity-map input) are consistent with zero.
    v = synth_comb(delta=147.3, t0=150.0)
    base = fit_comb(T_MS, v)
    fc = fit_comb_free_centers(T_MS, v, base)
    assert len(fc["n"]) >= 3
    for n, c, e in zip(fc["n"], fc["centers_ms"], fc["center_err_ms"]):
        predicted = base["t0_ms"] + n * base["delta_ms"]
        assert abs(c - predicted) < max(3.0, 3.5 * e), (n, c, predicted, e)


def test_free_centers_detect_injected_nonlinearity():
    # Warp the axis quadratically: teeth placed at physical positions that
    # curve away from a straight ruler. The freed centers must reproduce the
    # curvature (departure grows toward the window edges), not flatten it.
    rng = np.random.default_rng(C.RNG_SEED)
    t0, d, curv = 150.0, 147.3, 4e-4  # ms per (n^2)
    centers = [t0 + n * d + curv * (n * d) ** 2 for n in range(-2, 3)]
    v = np.full_like(T_MS, 0.005)
    for c, h in zip(centers, (0.02, 0.09, 0.06, 0.09, 0.02)):
        v = v + h / (1.0 + (2.0 * (T_MS - c) / 55.0) ** 2)
    v = v + rng.normal(0.0, 0.004, len(T_MS))
    base = fit_comb(T_MS, v)
    fc = fit_comb_free_centers(T_MS, v, base)
    # the outermost freed tooth must show a clearly nonzero departure
    departs = [c - (base["t0_ms"] + n * base["delta_ms"])
               for n, c in zip(fc["n"], fc["centers_ms"])]
    assert max(abs(min(departs)), abs(max(departs))) > 2.0


def test_block_combination_scatter_inflation():
    fits = [fit_comb(T_MS, synth_comb(t0=150.0 + drift, seed=seed))
            for seed, drift in zip((1, 2, 3, 4, 5), (-15, -5, 0, 5, 15))]
    blk = combine_block(fits)
    assert abs(blk["delta_ms"] - 147.3) < 0.6
    assert blk["delta_err_ms"] <= min(f["delta_err_ms"] for f in fits)
    # inject one inconsistent trace: the combined error must GROW
    bad = dict(fits[0]); bad["delta_ms"] += 5.0
    blk2 = combine_block(fits[1:] + [bad])
    assert blk2["delta_err_ms"] > blk["delta_err_ms"]
    assert blk2["block_chi2_red"] > 3.0


def test_folded_comb_fails_top_three():
    """THE mandatory test: the injected fold must be caught."""
    for seed in SEEDS:
        f = fit_comb(T_MS, synth_folded_comb(seed=seed), fold_rule="proximity")
        v = top_three_verdict(f["heights"], f["fit_rms"])
        assert v["verdict"] == "FAIL", (
            f"seed {seed}: a folded comb passed the top-three rule with ranks "
            f"{v['rank_m1']}/{v['rank_p1']} and heights "
            f"{[round(x, 4) for x in f['heights']]}")


def test_folded_comb_bias():
    """The bias direction is set by the APEX PHASE, and both signs occur."""
    for apex_frac, sign in ((1.3, -1), (1.7, +1)):
        for seed in SEEDS:
            folded = fit_comb(T_MS, synth_folded_comb(t0_frac=0.0,
                                                      apex_frac=apex_frac, seed=seed))
            clean = fit_comb(T_MS, synth_folded_comb(t0_frac=0.0,
                                                     apex_frac=apex_frac, seed=seed,
                                                     fold=False))
            shift = folded["delta_ms"] - clean["delta_ms"]
            assert np.sign(shift) == sign and abs(shift) > 1.0, (
                f"apex {apex_frac} seed {seed}: fold moved the spacing by "
                f"{shift:+.2f} ms, expected sign {sign:+d}")
            # and the rate moves the other way, which is the sign that reaches
            # every MHz-denominated number in the repository
            assert np.sign(6.25 / folded["delta_ms"] - 6.25 / clean["delta_ms"]) == -sign


def test_reindex_recovers_delta_on_a_folded_comb():
    """The ladder must return the TRUE spacing, not merely a passing verdict."""
    for seed in SEEDS:
        out = validated_comb_fit(T_MS, synth_folded_comb(seed=seed), gated=True,
                                 fold_rule="proximity")
        assert not out["excluded"], f"seed {seed}: {out['excluded_reason']}"
        assert out["top3_ok"]
        assert abs(out["delta_ms"] - TRUE_DELTA) < 1.0, (
            f"seed {seed}: ladder returned {out['delta_ms']:.2f} ms against a "
            f"true {TRUE_DELTA} ms (action {out['reindex_action']})")
        assert out["reindex_action"] != "none"
        assert out["n_refits"] <= C.RULER_REINDEX_MAX_TRIALS


def synth_bessel_comb(t0_frac, seed=0, two_beta=1.62, carrier=1.57, peak=0.09,
                      w=55.0, base=0.005, noise=0.004, delta=TRUE_DELTA):
    """A seven-tooth comb under the repository's own amplitude law, placed `t0_frac` tooth
    spacings from the window centre.
    """
    from scipy.special import jv
    ks = np.arange(-3, 4)
    h = np.array([jv(k, two_beta) ** 2 for k in ks], dtype=float)
    h[ks == 0] *= carrier
    h = peak * h / h.max()
    t0 = t0_frac * delta + 0.5 * (T_MS[0] + T_MS[-1])
    rng = np.random.default_rng(seed)
    v = np.full_like(T_MS, base)
    for c, hh in zip(t0 + ks * delta, h):
        v = v + hh / (1.0 + (2.0 * (T_MS - c) / w) ** 2)
    return v + rng.normal(0.0, noise, len(T_MS))


_OLD_TOLERANCE_CASUALTIES = [(7, -1.00), (11, -0.75), (13, -1.25),
                             (5, 1.05), (15, 0.85), (22, 0.75)]


def test_acceptance_ceiling_accepts_a_clean_seven_tooth_relabel():
    """A clean one-slot mislabel with all seven slots populated must be rescued by the comb-phase
    rung and must keep its spacing.
    """
    for seed, frac in _OLD_TOLERANCE_CASUALTIES:
        out = validated_comb_fit(T_MS, synth_bessel_comb(frac, seed=seed), gated=True,
                                 fold_rule="proximity")
        assert not out["excluded"], (seed, frac, out["excluded_reason"])
        assert out["reindex_action"] == "phase_shift", (
            f"seed {seed} frac {frac}: clean mislabel took "
            f"{out['reindex_action']!r} instead of a comb-phase relabel")
        assert abs(out["delta_ms"] - TRUE_DELTA) < 1.0, (seed, frac, out["delta_ms"])


def test_excision_rung_is_held_to_the_acceptance_ceiling():
    """The destructive rung must not be the loosest one."""
    npar = 3 + 7 + 2
    for seed, frac in _OLD_TOLERANCE_CASUALTIES:
        v = synth_bessel_comb(frac, seed=seed)
        first = fit_comb(T_MS, v, fold_rule="proximity")
        ceiling = first["chi2_red"] + max(
            C.RULER_REINDEX_CHI2_TOL * first["chi2_red"],
            RU.REINDEX_CHI2_NSIGMA * np.sqrt(2.0 / (first["n_fitted"] - npar)))
        out = validated_comb_fit(T_MS, v, gated=True, fold_rule="proximity")
        assert out["excised_k"] == "", (seed, frac)
        assert out["chi2_red"] <= ceiling, (seed, frac, out["chi2_red"], ceiling)
    for seed in SEEDS:
        out = validated_comb_fit(T_MS, synth_folded_comb(seed=seed), gated=True,
                                 fold_rule="proximity")
        assert out["reindex_action"] == "excision", (seed, out["reindex_action"])


def test_acceptance_ceiling_can_only_widen_the_original_tolerance():
    """The amendment is a widening, never a narrowing."""
    assert RU.REINDEX_CHI2_NSIGMA > 0.0
    for chi2, dof in ((0.5, 1988), (1.0, 1988), (3.0, 1988), (1.0, 500)):
        old = chi2 * C.RULER_REINDEX_CHI2_TOL
        new = max(chi2 * C.RULER_REINDEX_CHI2_TOL,
                  RU.REINDEX_CHI2_NSIGMA * np.sqrt(2.0 / dof))
        assert new >= old, (chi2, dof)


def test_clean_combs_all_pass_top_three():
    """Zero false positives."""
    cases = {
        "bright": dict(),
        "suppressed carrier": dict(heights=(0.02, 0.09, 0.015, 0.09, 0.02)),
        "missing outer teeth": dict(heights=(0.0, 0.09, 0.06, 0.09, 0.0)),
        "cold": dict(heights=(0.004, 0.0085, 0.006, 0.008, 0.004),
                     noise=0.0016, seed=3),
    }
    for seed in SEEDS:
        cases[f"seed {seed}"] = dict(seed=seed)
    for drift in (-15, -5, 0, 5, 15):
        cases[f"drift {drift}"] = dict(t0=150.0 + drift, seed=1)
    for name, kw in cases.items():
        out = validated_comb_fit(T_MS, synth_comb(**kw), gated=True)
        assert out["top3_ok"] and not out["excluded"], (
            f"clean synthetic {name!r} was rejected: verdict {out['verdict']}, "
            f"reason {out['excluded_reason']!r}")
        assert abs(out["delta_ms"] - TRUE_DELTA) < 1.0, (name, out["delta_ms"])


def _bessel_comb_heights(two_beta, peak=0.09):
    """Tooth heights under the repository's own comb amplitude law: pure phase modulation gives
    A_k proportional to J_k(2 beta)^2, symmetric in k (rb5s6s/constants.py,
    TOOTH_SPACING_LASER_HZ).
    """
    from scipy.special import jv
    h = np.array([jv(k, two_beta) ** 2 for k in range(-3, 4)])
    return (peak * h / h.max()).tolist()


@pytest.mark.xfail(strict=True, reason=(
    "KNOWN LIMITATION of the top-three rule, and the reason it lands NOT "
    "gating. Above a modulation index 2*beta of about 2.7 the SECOND-order "
    "sidebands legitimately outrank the first, so a comb obeying the "
    "repository's own amplitude law fails a rule written to detect a defect. "
    "The rule is contradicting known physics here, not finding a fault. See "
    "the open question in docs/notes/ruler_validity_and_trim_prereg.md."))
def test_clean_bessel_comb_above_modulation_index_passes_top_three():
    for two_beta in (2.7, 3.0, 3.5, 4.0):
        v = top_three_verdict(_bessel_comb_heights(two_beta), fit_rms=0.004)
        assert v["verdict"] == "PASS", (two_beta, v)


def test_bessel_comb_below_modulation_index_passes_top_three():
    """The other side of the same boundary, so the limitation above is pinned as a boundary and
    not as a blanket failure: below 2*beta of about 2.7 the first-order sidebands are the
    tallest and the rule agrees with the law.
    """
    for two_beta in (1.0, 1.5, 2.0, 2.5):
        v = top_three_verdict(_bessel_comb_heights(two_beta), fit_rms=0.004)
        assert v["verdict"] == "PASS", (two_beta, v)


def test_verdict_lands_advisory_and_changes_no_number():
    """The switch that makes this landing safe."""
    assert C.RULER_TOP3_GATED is False, (
        "the top-three verdict is now gating; that is the author's decision and it "
        "changes the campaign rate. See docs/notes/ruler_validity_and_trim_prereg.md")
    v = synth_folded_comb()
    # on the PROXIMITY numbering, which is the one that leaves the ladder
    # something to do now that the amplitude seed has landed. The property under
    # test is the switch, not the seed.
    plain = fit_comb(T_MS, v, fold_rule="proximity")
    out = validated_comb_fit(T_MS, v, fold_rule="proximity")
    assert out["delta_ms"] == plain["delta_ms"]
    assert out["heights"] == plain["heights"]
    assert out["excluded"] is False and out["top3_gated"] is False
    # the ladder's own answer is still on the record
    assert out["excluded_advised"] or out["reindex_action"] != "none"
    gated = validated_comb_fit(T_MS, v, gated=True, fold_rule="proximity")
    assert gated["delta_ms"] != plain["delta_ms"]
    assert out["delta_advised_ms"] == gated["delta_ms"]


def test_suppressed_carrier_passes_top_three():
    """The rule must NOT require k=0 to be tallest."""
    heights = [0.004, 0.02, 0.09, 0.002, 0.09, 0.02, 0.004]   # k=0 near zero
    v = top_three_verdict(heights, fit_rms=0.004)
    assert v["verdict"] == "PASS", v
    out = validated_comb_fit(T_MS, synth_folded_comb(
        t0_frac=0.0, heights=tuple(heights), fold=False))
    assert out["top3_ok"] and out["reindex_action"] == "none", out["verdict"]


def test_unfixable_fold_excludes_with_a_reason():
    """A fold the ladder cannot re-index is excluded, and the reason comes from the closed
    vocabulary rather than free text.
    """
    for seed in SEEDS:
        out = validated_comb_fit(T_MS, synth_folded_comb(apex_frac=0.9, seed=seed),
                                 gated=True, fold_rule="proximity")
        assert out["excluded"], f"seed {seed}: verdict {out['verdict']}"
        assert out["excluded_reason"] in EXCLUSION_REASONS, out["excluded_reason"]
        assert out["n_refits"] <= C.RULER_REINDEX_MAX_TRIALS


def test_railed_height_is_reported():
    """A slot the fit parks on its zero bound is COUNTED, not hidden."""
    out = validated_comb_fit(T_MS, synth_comb(heights=(0.0, 0.09, 0.06, 0.09, 0.0)))
    assert out["n_railed"] >= 1, out["heights"]
    assert sum(1 for h in out["heights"] if h <= 1e-9) == out["n_railed"]
    bright = validated_comb_fit(T_MS, synth_comb())
    assert bright["n_railed"] == 0, bright["heights"]


def test_apex_on_a_tooth_is_not_flagged():
    """The bounded-claim case."""
    for apex_frac in (-1.0, 1.0, 2.0):
        for seed in SEEDS:
            v = synth_folded_comb(t0_frac=0.0, apex_frac=apex_frac, seed=seed)
            f = fit_comb(T_MS, v)
            verdict = top_three_verdict(f["heights"], f["fit_rms"])
            assert verdict["top3_ok"], (
                f"apex on tooth {apex_frac:+.0f}, seed {seed}: flagged "
                f"{verdict['verdict']} with ranks "
                f"{verdict['rank_m1']}/{verdict['rank_p1']}")
            out = validated_comb_fit(T_MS, v, gated=True)
            assert out["reindex_action"] == "none" and not out["excluded"]
            assert abs(out["delta_ms"] - TRUE_DELTA) < 1.0, out["delta_ms"]


def test_top_three_tie_tolerance_is_marginal_not_pass():
    """The one tolerance behaves as pre-registered: fourth place within one fit_rms of third is
    MARGINAL (a pass for the pipeline, a failure for figure eligibility), and further away
    than that is a FAIL.
    """
    #                k: -3    -2    -1     0     1     2     3
    near = [0.010, 0.030, 0.0295, 0.040, 0.050, 0.020, 0.005]
    assert top_three_verdict(near, fit_rms=0.004)["verdict"] == "MARGINAL"
    far = list(near)
    far[2] = 0.0295 - 10 * 0.004
    assert top_three_verdict(far, fit_rms=0.004)["verdict"] == "FAIL"
    assert top_three_verdict(near, fit_rms=1e-9)["verdict"] == "FAIL"


# t0 offsets, in tooth spacings, at which the window-centre rule numbers a comb
# one slot out. Anything past half a spacing does it, which on the campaign
# geometry is most of the population.
_DISPLACING_OFFSETS = ((-1.25, 13), (-1.00, 7), (-0.75, 11), (-0.60, 2),
                       (0.60, 3), (0.75, 22), (0.85, 15), (1.05, 5))


def _true_t0(frac, delta=TRUE_DELTA):
    return frac * delta + 0.5 * (T_MS[0] + T_MS[-1])


def test_amplitude_seed_lands_a_displaced_comb_on_the_undisplaced_numbering():
    """THE construction."""
    for frac, seed in _DISPLACING_OFFSETS:
        v = synth_bessel_comb(frac, seed=seed)
        out = validated_comb_fit(T_MS, v, gated=True, fold_rule="amplitude")
        off = (out["t0_ms"] - _true_t0(frac)) / TRUE_DELTA
        assert abs(off) < 0.5, (
            f"frac {frac} seed {seed}: the fit called tooth {off:+.2f} slots "
            f"from the true carrier the carrier")
        assert out["reindex_action"] == "none", (frac, seed, out["reindex_action"])
        assert out["n_refits"] == 0, (frac, seed, out["n_refits"])
        assert not out["excluded_advised"], (frac, seed, out["excluded_reason"])
        assert out["top3_ok"] and not out["marginal"], (frac, seed, out["verdict"])
        assert abs(out["delta_ms"] - TRUE_DELTA) < 1.0, (frac, seed, out["delta_ms"])


def test_the_plant_proximity_seeding_displaces_the_same_combs():
    """The control for the test above."""
    displaced = acted = 0
    for frac, seed in _DISPLACING_OFFSETS:
        v = synth_bessel_comb(frac, seed=seed)
        first = fit_comb(T_MS, v, fold_rule="proximity")
        displaced += int(abs((first["t0_ms"] - _true_t0(frac)) / TRUE_DELTA) >= 0.5)
        out = validated_comb_fit(T_MS, v, gated=True, fold_rule="proximity")
        acted += int(out["reindex_action"] != "none" or out["n_refits"] > 0)
    n = len(_DISPLACING_OFFSETS)
    assert displaced == n, (
        f"only {displaced} of {n} combs are displaced by proximity seeding, so "
        f"the test above proves less than it claims")
    assert acted == n, (
        f"only {acted} of {n} combs needed the ladder under proximity seeding")


def test_clean_synthetics_are_untouched_by_the_amplitude_seed():
    """No clean comb is made worse."""
    cases = {
        "bright": dict(),
        "suppressed carrier": dict(heights=(0.02, 0.09, 0.015, 0.09, 0.02)),
        "missing outer teeth": dict(heights=(0.0, 0.09, 0.06, 0.09, 0.0)),
        "cold": dict(heights=(0.004, 0.0085, 0.006, 0.008, 0.004),
                     noise=0.0016, seed=3),
    }
    for seed in SEEDS:
        cases[f"seed {seed}"] = dict(seed=seed)
    for drift in (-15, -5, 0, 5, 15):
        cases[f"drift {drift}"] = dict(t0=150.0 + drift, seed=1)
    for name, kw in cases.items():
        v = synth_comb(**kw)
        new = validated_comb_fit(T_MS, v, gated=True, fold_rule="amplitude")
        old = validated_comb_fit(T_MS, v, gated=True, fold_rule="proximity")
        assert new["top3_ok"] and not new["excluded"], (
            f"clean synthetic {name!r} was rejected: verdict {new['verdict']}, "
            f"reason {new['excluded_reason']!r}")
        assert abs(new["delta_ms"] - TRUE_DELTA) < 1.0, (name, new["delta_ms"])
        assert new["reindex_action"] == "none", (name, new["reindex_action"])
        # and no worse than the fit the record used to carry
        assert (abs(new["delta_ms"] - TRUE_DELTA)
                <= abs(old["delta_ms"] - TRUE_DELTA) + 0.05), (
            f"{name}: the seed moved the spacing from {old['delta_ms']:.3f} to "
            f"{new['delta_ms']:.3f} against a true {TRUE_DELTA}")


def test_the_amplitude_seed_is_not_a_fold_detector():
    """What the seed costs, pinned rather than left to be discovered."""
    for seed in SEEDS:
        v = synth_folded_comb(seed=seed)
        out = validated_comb_fit(T_MS, v, gated=True, fold_rule="amplitude")
        assert out["top3_ok"], (
            f"seed {seed}: the fold is caught again, which is better than this "
            f"test claims. Re-measure and rewrite it")
        assert out["reindex_action"] == "none"
        assert abs(out["delta_ms"] - TRUE_DELTA) > 5.0, (seed, out["delta_ms"])
        # the two numbers that do see it, kept loose because they are calibrated
        # on nothing yet
        clean = fit_comb(T_MS, synth_comb(seed=seed), fold_rule="amplitude")
        assert out["fold_misfit"] > 5.0 * clean["fold_misfit"], (
            seed, out["fold_misfit"], clean["fold_misfit"])


def test_the_fold_seed_does_not_read_the_depth_it_is_given():
    """The seed takes the measured drive depth, so it has to be shown that the answer is not the
    depth's.
    """
    from rb5s6s.noise import signal_level
    from rb5s6s.qc import boxcar
    for frac, seed in _DISPLACING_OFFSETS[:4]:
        v = synth_bessel_comb(frac, seed=seed)
        d = RU.estimate_delta_acf(T_MS, v)["delta_ms"]
        prox = RU.comb_phase_seed(T_MS, v, d, fold_rule="proximity")["t0_ms"]
        lev, _ = signal_level(v)
        sm = boxcar(lev, C.QC_SMOOTH_W)
        ks = {RU.fold_from_amplitudes(T_MS, sm, prox, d, two_beta=tb)["k"]
              for tb in (1.0, 1.449, 1.569, 1.730, 2.5)}
        assert len(ks) == 1, (frac, seed, ks)


def test_the_carrier_is_not_evidence_in_the_fold_seed():
    """Amendment 6 section F3: the carrier height carries residual amplitude modulation, runs
    from 0.360 to 1.188 of the first order across the campaign against a predicted 0.696, and
    identifies nothing.
    """
    assert 0 not in RU.FOLD_EVIDENCE_SLOTS
    for carrier in (0.3, 0.7, 1.0, 1.6, 2.4):
        v = synth_bessel_comb(1.05, seed=5, carrier=carrier)
        d = RU.estimate_delta_acf(T_MS, v)["delta_ms"]
        seed = RU.comb_phase_seed(T_MS, v, d, fold_rule="amplitude")
        off = (seed["t0_ms"] - _true_t0(1.05)) / TRUE_DELTA
        assert abs(off) < 0.5, (carrier, off)


def test_committed_combs_carry_no_displaced_numbering_and_no_reindex():
    """The record-facing acceptance criterion, read off the committed table: every fitted comb is
    numbered so that neither second-order tooth stands above a first-order one, and no comb
    needed the ladder to get there.
    """
    import csv
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "results" / "ruler_traces.csv"
    if not p.exists():
        pytest.skip("results/ruler_traces.csv not present")
    rows = list(csv.DictReader(open(p)))
    if "fold_k" not in rows[0]:
        pytest.skip("results/ruler_traces.csv predates the amplitude fold seed. "
                    "Re-run scripts/run_ruler.py and stage the CSV")
    bad = [r["file"] for r in rows
           if max(float(r["h_m2"]), float(r["h_p2"]))
           > min(float(r["h_m1"]), float(r["h_p1"]))]
    assert not bad, (
        f"{len(bad)} of {len(rows)} committed combs carry a second-order tooth "
        f"above a first-order one, which no depth below the crossing produces: "
        f"{bad[:5]}")
    acted = [r["file"] for r in rows if r["reindex_action"] != "none"]
    assert not acted, (
        f"{len(acted)} committed combs still needed the re-index ladder: {acted[:5]}")
    moved = sum(1 for r in rows if int(r["fold_k"]))
    assert moved > 0, (
        "no committed comb was renumbered by the amplitude seed, so either the "
        "table predates the seed or the seed is not running")


def _run_ruler_module():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "run_ruler", Path(__file__).resolve().parents[1] / "scripts" / "run_ruler.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


NEW_TRACE_COLUMNS = [
    "h_m3", "h_m2", "h_m1", "h_0", "h_p1", "h_p2", "h_p3",
    "fit_rms", "resid_norm", "n_fitted", "t0_ms",
    "top3_ok", "top3_marginal", "rank_m1", "rank_p1", "n_railed", "verdict",
    # fold_k / fold_misfit / fold_chi2_nsigma are emitted only under the
    # opt-in amplitude seed, which addendum 27 declined to adopt, so the
    # committed schema does not carry them.
    "top3_gated",
    "reindex_action", "reindex_j", "excised_k", "n_refits", "delta_advised_ms",
    "excluded_advised", "excluded", "excluded_reason",
    "trimmed", "trim_start_ms", "trim_end_ms", "trim_reason",
    "outlier", "outlier_reason",
]


def test_ruler_traces_schema_covers_the_validity_record():
    """Schema guard."""
    mod = _run_ruler_module()
    missing = [c for c in NEW_TRACE_COLUMNS if c not in mod.TRACE_HEADER]
    assert not missing, f"run_ruler.TRACE_HEADER lost columns: {missing}"

    out = validated_comb_fit(T_MS, synth_comb())
    row = mod.trace_row({"file": "x.csv", "repeat_idx": "1"},
                        "T", "4192", "110", "", out, 0.0425)
    assert sorted(row) == sorted(mod.TRACE_HEADER), (
        set(mod.TRACE_HEADER) ^ set(row))


def test_committed_ruler_traces_carry_the_validity_columns():
    """The fold columns are OPT-IN and unadopted, so they are absent by decision."""
    import csv as _csv
    from pathlib import Path
    results_csv = Path(__file__).resolve().parents[1] / "results" / "ruler_traces.csv"
    if not results_csv.exists():
        pytest.skip("results/ruler_traces.csv not present")
    with open(results_csv) as fh:
        cols = _csv.DictReader(fh).fieldnames
    fold_cols = [c for c in ("fold_k", "fold_misfit", "fold_chi2_nsigma") if c in cols]
    if not fold_cols:
        pytest.skip("fold columns absent by the addendum 27 non-adoption decision")
    assert set(fold_cols) == {"fold_k", "fold_misfit", "fold_chi2_nsigma"}


def _make_figures():
    import importlib.util
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "scripts"))
    spec = importlib.util.spec_from_file_location(
        "make_figures", root / "scripts" / "make_figures.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _candidate_row(mf, heights, **over):
    """One results/ruler_traces.csv row, as strings, eligible unless overridden."""
    row = {c: repr(h) for c, h in zip(mf.RULER_HEIGHT_COLS, heights)}
    row.update(file="rulers_t/synthetic.csv", fit_rms="0.004", top3_ok="True",
               top3_marginal="False", reindex_action="none", excluded="False",
               n_railed="0", chi2_red="1.0", trimmed="False")
    row.update(over)
    return row


