"""Tests of the registry of model terms (rb5s6s/model_registry.py)."""
from __future__ import annotations

import csv
import dataclasses
import re
from pathlib import Path

import pytest

from rb5s6s import model_registry as MR


def _make_model_terms():
    """Import the script when a test runs and not when pytest collects the tests."""
    from scripts import make_model_terms
    return make_model_terms

ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# The table equals the registry
# ---------------------------------------------------------------------------

def _committed_rows() -> list:
    return list(csv.DictReader((ROOT / "results" / "model_terms.csv").read_text().splitlines()))


def test_the_table_holds_every_term():
    assert len(_committed_rows()) == len(MR.REGISTRY) == 38


def test_the_table_equals_what_the_registry_produces():
    assert (ROOT / "results" / "model_terms.csv").read_text() == _make_model_terms().csv_text()


def test_csv_columns_are_the_dataclass_fields_the_digest_and_the_status():
    header = next(csv.reader((ROOT / "results" / "model_terms.csv").read_text().splitlines()))
    assert tuple(header[:-1]) == MR.CSV_COLUMNS
    assert header[-2] == "registry_digest"
    assert header[-1] == "status"


def test_no_duplicate_term_ids():
    assert len(MR.TERM_IDS) == len(set(MR.TERM_IDS))


def test_registry_holds_the_expected_term_ids():
    expected = {
        "natural_width", "transit", "transit_chirp", "laser_kernel", "self_broadening_vdw",
        "self_broadening_T03", "foreign_gas", "ac_stark_ramp", "doppler_pedestal", "saturation",
        "hyperfine_pumping", "companion_pull_reduction", "axial_collection_window",
        "bore_clipping", "retro_mismatch", "retro_offset", "fringe_tail", "collisional_shift",
        "retro_tilt", "second_order_doppler", "blackbody", "two_photon_absorption", "kerr_lens",
        "radiation_trapping", "photoionization", "beam_quality_m2", "depletion_cascade",
        "hyperfine_shares", "quench_4D", "speed_dependent_collisional_shift",
        "speed_dependent_collisional_width", "resonant_exchange_by_line_share", "pump_depletion",
        "population_lens",
    }
    later = {"retro_focus_offset", "sweep_axis_curvature", "amplitude_slope", "quadratic_zeeman"}
    assert set(MR.TERM_IDS) == expected | later
    assert len(expected) == 34 and len(later) == 4
    tags = {"retro_focus_offset": "retro-waist", "sweep_axis_curvature": "axis-curvature",
            "amplitude_slope": "axis-curvature", "quadratic_zeeman": "quadratic-zeeman",
            "radiation_trapping": "trapping-window"}
    for term, tag in tags.items():
        assert MR._BY_ID[term].status_twin_2025 == f"not_implemented:{tag}", term


# ---------------------------------------------------------------------------
# Validation by the dataclass: each rule is tested with a valid and an invalid row
# ---------------------------------------------------------------------------

def _row(**overrides) -> MR.ModelTerm:
    """A minimal valid ModelTerm, so that a test overrides only the field it probes."""
    base = dict(
        term_id="probe_term", status_fitter_2025="not_implemented:probe-tag", status_twin_2025="not_implemented:probe-tag",
        status_mc_2025="n/a", status_fitter_campaign="not_implemented:probe-tag",
        status_twin_campaign="not_implemented:probe-tag", status_mc_campaign="n/a",
        physics="a probe row for the validator, not a member of REGISTRY",
        impl_fitter="-", impl_twin="-", impl_mc="-", param_keys="-", evidence="-",
    )
    base.update(overrides)
    return MR.ModelTerm(**base)


def test_an_unknown_kind_is_rejected():
    with pytest.raises(ValueError, match="unknown status kind"):
        _row(status_fitter_2025="maybe")


def test_a_known_kind_is_accepted():
    _row(status_fitter_2025="n/a")  # does not raise


def test_kind_of_splits_only_on_the_first_colon():
    assert MR.kind_of("not_implemented:some-tag:with-colon") == "not_implemented"


@pytest.mark.parametrize("kind", MR.VALID_KINDS)
def test_every_valid_kind_is_individually_accepted_by_kind_of(kind):
    assert MR.kind_of(kind) == kind
    assert MR.kind_of(f"{kind}:detail") == kind


def test_carried_status_requires_a_named_impl_site():
    with pytest.raises(ValueError, match="carried but"):
        _row(status_fitter_2025="carried", impl_fitter="-")


def test_carried_status_with_an_impl_site_is_accepted():
    _row(status_fitter_2025="carried", impl_fitter="rb5s6s.lineshape:model_profile")  # no raise


def test_neglected_without_a_size_is_rejected():
    with pytest.raises(ValueError, match="neglected without a stated size"):
        _row(status_fitter_2025="neglected", evidence="results/fringe_tail.csv")


def test_neglected_without_tracked_evidence_is_rejected():
    with pytest.raises(ValueError, match="does not start with a path of this repository"):
        _row(status_fitter_2025="neglected:0.4 kHz", evidence="a note without a number")


def test_not_implemented_without_a_tag_is_rejected():
    with pytest.raises(ValueError, match="has no tag"):
        _row(status_fitter_2025="not_implemented")


@pytest.mark.parametrize("bad_tag", ["Bad-Tag", "bad_tag", "-bad-tag", "bad-tag-", "bad--tag"])
def test_not_implemented_with_a_non_kebab_tag_is_rejected(bad_tag):
    with pytest.raises(ValueError, match="not kebab-case"):
        _row(status_fitter_2025=f"not_implemented:{bad_tag}")


def test_not_implemented_with_a_kebab_tag_is_accepted():
    _row(status_fitter_2025="not_implemented:a-good-tag")  # no raise


def test_impl_field_must_be_dash_or_module_colon_function():
    with pytest.raises(ValueError, match="neither '-' nor"):
        _row(impl_fitter="rb5s6s.lineshape")


def test_every_not_implemented_status_in_the_registry_has_a_kebab_tag():
    for row in MR.REGISTRY:
        for attr in MR.STATUS_FIELDS:
            status = getattr(row, attr)
            if MR.kind_of(status) == "not_implemented":
                tag = status.split(":", 1)[1]
                assert MR._KEBAB_TAG_RE.match(tag), f"{row.term_id}.{attr}={status!r}"


def test_a_row_whose_six_statuses_are_all_carried_or_na_never_needs_a_tag():
    # check of the helper itself: n/a and carried never require a detail
    _row(status_fitter_2025="n/a", status_twin_2025="carried",
         impl_twin="rb5s6s.volume_line:joint_spectrum")


# ---------------------------------------------------------------------------
# Digests
# ---------------------------------------------------------------------------

def test_executed_digest_is_deterministic_regardless_of_input_order():
    a = MR.executed_digest(["transit", "natural_width", "laser_kernel"])
    b = MR.executed_digest(["laser_kernel", "transit", "natural_width"])
    assert a == b
    assert len(a) == 16
    int(a, 16)  # the digest is valid hexadecimal


def test_executed_digest_differs_when_one_term_is_dropped():
    full = MR.executed_digest(["transit", "natural_width", "laser_kernel"])
    dropped = MR.executed_digest(["transit", "natural_width"])
    assert full != dropped


def test_registry_digest_is_the_twins_2025_carried_set():
    assert MR.registry_digest() == MR.executed_digest(MR.carried_term_ids("twin", "2025"))


def test_consumer_digest_matches_registry_digest_for_twin_2025():
    assert MR.consumer_digest("twin", "2025") == MR.registry_digest()


def test_consumer_digest_differs_across_paths():
    # the fitter and the twin carry different term sets at 2025, so their digests differ
    assert MR.consumer_digest("fitter", "2025") != MR.consumer_digest("twin", "2025")


def test_carried_term_ids_rejects_unknown_consumer_or_regime():
    with pytest.raises(ValueError):
        MR.carried_term_ids("estimator", "2025")
    with pytest.raises(ValueError):
        MR.carried_term_ids("fitter", "2030")


# ---------------------------------------------------------------------------
# The rows have the structure that CSV_COLUMNS declares
# ---------------------------------------------------------------------------

def test_to_csv_rows_keys_match_csv_columns():
    rows = MR.to_csv_rows()
    assert len(rows) == len(MR.REGISTRY)
    for r in rows:
        assert set(r) == set(MR.CSV_COLUMNS)


def test_status_fields_are_the_six_in_a_stable_order():
    assert MR.STATUS_FIELDS == (
        "status_fitter_2025", "status_fitter_campaign",
        "status_twin_2025", "status_twin_campaign",
        "status_mc_2025", "status_mc_campaign",
    )


def test_modelterm_is_frozen():
    row = MR.REGISTRY[0]
    with pytest.raises(dataclasses.FrozenInstanceError):
        row.term_id = "changed"


REASON = "a declared study of this term's size on the moments"


def test_the_baselines_equal_the_present_differences_between_twin_and_monte_carlo():
    for regime in MR.REGIMES:
        assert set(MR.pairing_gaps(regime)) == MR.PAIRING_BASELINE[regime], regime
        assert set(MR.impl_gaps(regime)) == MR.IMPL_BASELINE[regime], regime


def _with_rows(monkeypatch, **rows):
    """Replace some rows of the registry for a test; the lookups of the module follow the change."""
    reg = tuple(rows.get(r.term_id, r) for r in MR.REGISTRY)
    monkeypatch.setattr(MR, "REGISTRY", reg)
    monkeypatch.setattr(MR, "_BY_ID", {r.term_id: r for r in reg})


def test_the_bore_is_one_code_site_on_both_paths_at_both_regimes():
    """The twin and the Monte Carlo carry the bore through the same class, so the term is not
    among the pairing gaps at either regime. A later edit that gives the twin a different
    implementation site would create a gap and is rejected.
    """
    b = MR._BY_ID["bore_clipping"]
    assert b.impl_twin == b.impl_mc == "rb5s6s.beam_field:ClippedBeam"
    for regime in MR.REGIMES:
        assert "bore_clipping" not in MR.PAIRING_BASELINE[regime]
        assert "bore_clipping" not in MR.pairing_gaps(regime)


# ---------------------------------------------------------------------------
# preflight: the terms that a run executes against the registry
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("consumer", MR.CONSUMERS)
@pytest.mark.parametrize("regime", MR.REGIMES)
def test_preflight_accepts_the_carried_set_of_each_path(consumer, regime):
    block = MR.preflight(consumer, regime, MR.carried_term_ids(consumer, regime))
    assert block["executed_digest"] == block["consumer_digest"] == MR.consumer_digest(consumer, regime)
    assert block["registry_digest"] == MR.registry_digest()


def test_preflight_rejects_a_run_that_drops_a_carried_term_without_declaring_it():
    full = set(MR.carried_term_ids("mc", "2025"))
    with pytest.raises(MR.ModelReduced, match="does not execute and does not declare: saturation"):
        MR.preflight("mc", "2025", full - {"saturation"})


def test_preflight_rejects_an_unknown_term_and_an_undeclared_addition():
    full = set(MR.carried_term_ids("twin", "2025"))
    with pytest.raises(MR.ModelReduced, match="unknown term id"):
        MR.preflight("twin", "2025", full | {"no_such_term"})
    with pytest.raises(MR.ModelReduced, match="does not declare: retro_focus_offset"):
        MR.preflight("twin", "2025", full | {"retro_focus_offset"})


def test_a_result_declares_nothing_and_a_study_declares_every_difference():
    full = set(MR.carried_term_ids("twin", "2025"))
    with pytest.raises(MR.ModelReduced, match="declares no gaps and no extras"):
        MR.preflight("twin", "2025", full - {"transit_chirp"}, gaps={"transit_chirp": REASON})
    block = MR.preflight("twin", "2025", full - {"transit_chirp"}, scope="study",
                         gaps={"transit_chirp": REASON})
    assert block["gaps"] == {"transit_chirp": REASON} and block["scope"] == "study"
    with pytest.raises(MR.ModelReduced, match="fewer than six words"):
        MR.preflight("twin", "2025", full - {"transit_chirp"}, scope="study",
                     gaps={"transit_chirp": "chirp off"})
    MR.preflight("twin", "2025", full | {"retro_focus_offset"}, scope="study",
                 extras={"retro_focus_offset": REASON})
    # the laser kernel is n/a on the Monte Carlo, so a study cannot add it there
    with pytest.raises(MR.ModelReduced, match="outside the scope of the path"):
        MR.preflight("mc", "2025", set(MR.carried_term_ids("mc", "2025")) | {"laser_kernel"},
                     scope="study", extras={"laser_kernel": REASON})
    with pytest.raises(MR.ModelReduced, match="is not carried by mc/2025"):
        MR.preflight("mc", "2025", MR.carried_term_ids("mc", "2025"), scope="study",
                     gaps={"retro_focus_offset": REASON})


def test_preflight_rejects_an_unknown_consumer_regime_or_scope():
    for args, kw in ((("wiki", "2025", ()), {}), (("twin", "2030", ()), {}),
                     (("twin", "2025", ()), {"scope": "ablation"})):
        with pytest.raises(ValueError):
            MR.preflight(*args, **kw)


def test_a_new_difference_between_the_twin_and_the_monte_carlo_is_rejected(monkeypatch):
    q = MR._BY_ID["quench_4D"]
    _with_rows(monkeypatch, quench_4D=dataclasses.replace(
        q, status_twin_2025="carried", impl_twin="rb5s6s.volume_line:joint_spectrum"))
    for consumer in MR.CONSUMERS:
        with pytest.raises(MR.ModelReduced, match="pairing: quench_4D"):
            MR.preflight(consumer, "2025", MR.carried_term_ids(consumer, "2025"))


def test_a_term_carried_by_one_path_must_be_not_implemented_or_not_applicable_on_the_other(monkeypatch):
    s = MR._BY_ID["saturation"]
    assert MR.kind_of(s.status_mc_2025) == "carried"
    _with_rows(monkeypatch, saturation=dataclasses.replace(s, status_twin_2025="neglected:1e-3"))
    with pytest.raises(MR.ModelReduced, match="neither not_implemented nor n/a"):
        MR.preflight("mc", "2025", MR.carried_term_ids("mc", "2025"))


def test_a_term_newly_carried_by_both_paths_must_use_one_code_site(monkeypatch):
    b = MR._BY_ID["saturation"]
    assert "saturation" in MR.PAIRING_BASELINE["2025"]
    _with_rows(monkeypatch, saturation=dataclasses.replace(b, status_twin_2025="carried", impl_twin=b.impl_mc))
    MR.preflight("mc", "2025", MR.carried_term_ids("mc", "2025"))
    assert "saturation" not in MR.pairing_gaps("2025")
    _with_rows(monkeypatch, saturation=dataclasses.replace(
        b, status_twin_2025="carried", impl_twin="rb5s6s.volume_line:joint_spectrum"))
    with pytest.raises(MR.ModelReduced, match="code sites: saturation"):
        MR.preflight("mc", "2025", MR.carried_term_ids("mc", "2025"))


def test_every_implementation_site_and_every_path_in_the_evidence_exists():
    import importlib
    for term in MR.REGISTRY:
        for site in (term.impl_fitter, term.impl_twin, term.impl_mc):
            if site == "-":
                continue
            module, _, attr = site.partition(":")
            if module.startswith("scripts."):
                text = (ROOT / (module.replace(".", "/") + ".py")).read_text()
                assert re.search(rf"^(?:def|class) {re.escape(attr)}\b", text, re.M), site
            else:
                obj = importlib.import_module(module)
                for name in attr.split("."):
                    obj = getattr(obj, name)
        for path in re.findall(r"(?:results|rb5s6s|scripts|docs|tests|examples)/[\w./-]+", term.evidence):
            assert (ROOT / path.rstrip(".")).exists(), (term.term_id, path)
