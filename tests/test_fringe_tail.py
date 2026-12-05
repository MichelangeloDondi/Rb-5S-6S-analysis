"""The single-block estimator at the reference draw reproduces the earlier direct Monte-Carlo to
the digit; pooling blocks tames the third-moment noise into a stable, byte-reproducible fact.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pytest

from _fileset import skip_if_left_out

from rb5s6s.constants import TAU_6S_S
from rb5s6s.fringe_tail import fringe_tail_mc

ROOT = Path(__file__).resolve().parents[1]

_RECORD = dict(w0_m=50e-6, s0_mhz=0.6)
_SMALL = dict(w0_m=16e-6, s0_mhz=5.7)

G1_TRIANGLE = 18 ** 1.5 / 135


def test_reproduces_reference_direct_mc_at_the_anchor_draw():
    a = fringe_tail_mc(**_RECORD, rho=1.0, seed=7, n_atoms=300_000)
    o = fringe_tail_mc(**_SMALL, rho=1.0, seed=7, n_atoms=300_000)
    assert a["d_skew"] == pytest.approx(+0.0382, abs=1e-3), a
    assert o["d_skew"] == pytest.approx(+0.1429, abs=1e-3), o


def test_mean_pull_preserved_by_the_symmetric_fringe():
    r = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=300_000, n_blocks=4, seed=1)
    assert r["mean_over_s0"] == pytest.approx(r["mean_nofringe_over_s0"],
                                              abs=2e-3), r
    assert r["kappa_path"] == pytest.approx(np.sqrt(2.0 / 3.0), abs=2e-3), r
    assert r["mean_over_s0"] == pytest.approx(+(2.0 / 3.0) * np.sqrt(2.0 / 3.0),
                                              abs=3e-3), r


@pytest.mark.slow
def test_skew_suppressed_and_scales_with_waist():
    a = fringe_tail_mc(**_RECORD, rho=1.0, n_atoms=10 ** 6, n_blocks=8, seed=1)
    o = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=10 ** 6, n_blocks=8, seed=1)
    assert a["d_skew"] > 0.0 and o["d_skew"] > 0.0, (a, o)
    assert o["d_skew"] > a["d_skew"], (a["d_skew"], o["d_skew"])
    # seed-robust magnitudes: ~0.05 archival, ~0.16 config S
    assert a["d_skew"] == pytest.approx(+0.052, abs=0.012), a
    assert o["d_skew"] == pytest.approx(+0.156, abs=0.018), o
    # config-S suppression is a material fraction of the triangle skew's 0.566 magnitude
    assert abs(o["d_skew"]) > 0.20 * 0.5657, o


@pytest.mark.slow
def test_third_moment_and_variance_coefficients():
    # the memory's leverages, in the convention f_res = 2 Var(x): the variance
    # inflation (as a fraction of the un-inflated wedge variance) is +4.5 f_res,
    # and the third-moment identity is exact.
    o = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=10 ** 6, n_blocks=8, seed=1)
    f_res = 2.0 * o["f_res_var"]
    exc_over_var0 = (o["var"] - o["var_nofringe"]) / o["var_nofringe"]
    assert exc_over_var0 / f_res == pytest.approx(4.5, abs=0.3), o
    assert 8.0 < o["d_skew"] / f_res < 14.0, o


def test_shorter_coherence_window_resolves_more_fringe():
    # capping the window at tau_6S (< the config-S transit) leaves more fringe
    # unaveraged -> larger resolved fraction and larger third-moment change
    trans = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=300_000, n_blocks=4, seed=1)
    tau6s = fringe_tail_mc(**_SMALL, rho=1.0, coherence_s=TAU_6S_S,
                           n_atoms=300_000, n_blocks=4, seed=1)
    assert tau6s["window_frac"] > trans["window_frac"], (trans, tau6s)
    assert tau6s["frac_resolved"] > trans["frac_resolved"], (trans, tau6s)
    assert abs(tau6s["d_mu3"]) > abs(trans["d_mu3"]), (trans, tau6s)


def test_byte_reproducible_at_fixed_seed():
    a = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=50_000, n_blocks=3, seed=7)
    b = fringe_tail_mc(**_SMALL, rho=1.0, n_atoms=50_000, n_blocks=3, seed=7)
    assert a["d_skew"] == b["d_skew"] and a["mu3"] == b["mu3"]


def _suppression_pct(prefix: str) -> str:
    """The rounded |d_skew|/g1 range for one regime, read from the CSV."""
    with open(ROOT / "results" / "fringe_tail.csv", encoding="utf-8") as fh:
        v = [abs(float(r["value"])) / G1_TRIANGLE * 100.0
             for r in csv.DictReader(fh)
             if r["quantity"] == "d_skew" and r["key"].startswith(prefix)]
    assert v, f"no d_skew rows for regime {prefix!r} in results/fringe_tail.csv"
    return f"{min(v):.0f}-{max(v):.0f}%"


# (document, regime key prefixes it quotes: "2025_" = the measured w0, "S_" = 16 um)
SUPPRESSION_SITES = [
    ("docs/record/RESULTS_ledger.md", ("S_",)),
    ("docs/plan/04_intensity-and-light-shift.md", ("S_",)),
    ("docs/record/RESULTS_INDEX_full.md", ("S_",)),
    ("docs/THEORY_NOTE.md", ("2025_", "S_")),
    ("docs/record/LITERATURE_full.md", ("2025_", "S_")),
    ("docs/lit/stalnaker2006.md", ("2025_", "S_")),
]


@pytest.mark.parametrize("relpath,prefixes", SUPPRESSION_SITES)
def test_quoted_skew_suppression_matches_the_committed_csv(relpath, prefixes):
    skip_if_left_out(relpath)
    txt = (ROOT / relpath).read_text(encoding="utf-8")
    for prefix in prefixes:
        want = _suppression_pct(prefix)
        # both dash conventions: the generated ledger writes ASCII, the prose
        # documents write an en-dash
        if not any(w in txt for w in (want, want.replace("-", "–"))):
            raise AssertionError(
                f"{relpath} does not carry the computed {prefix.rstrip('_')} "
                f"suppression {want}. results/fringe_tail.csv is the source; "
                f"docs/record/RESULTS_ledger.md is generated, so fix "
                f"scripts/make_results_ledger.py and regenerate it.")


