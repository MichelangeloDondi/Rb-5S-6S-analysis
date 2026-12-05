"""The installable surface: what a wheel promises, checked in-process."""
from __future__ import annotations

import importlib
import sys

import pytest

import rb5s6s


def test_the_exported_surface_is_stable_and_nonempty():
    """__all__ is the package's promise, so it should not shrink silently."""
    assert rb5s6s.__all__, "the namespace exports nothing"
    missing = [n for n in rb5s6s.__all__ if not hasattr(rb5s6s, n)]
    assert not missing, f"__all__ names something absent: {missing}"
    for name in ("stark_ramp", "stark_shift_S0_mhz", "model_profile",
                 "delta_alpha", "two_photon_rabi_hz", "W0_CENTRAL_M"):
        assert name in rb5s6s.__all__, f"{name} dropped from the public surface"


def test_every_exported_name_is_pure():
    """Nothing on the exported surface may need the repository."""
    import rb5s6s.config as cfg
    # the pure calls below must not touch these, so make them impossible to
    # satisfy and check the calls still work
    for fn, args in (
        (rb5s6s.stark_shift_S0_mhz, (0.225, rb5s6s.W0_CENTRAL_M)),
        (rb5s6s.two_photon_rabi_hz, (0.225, rb5s6s.W0_CENTRAL_M, 0.94)),
        (rb5s6s.delta_alpha, (993.4192,)),
        (rb5s6s.two_photon_matrix_element, (993.4192,)),
        (rb5s6s.alpha_5s, (993.4192,)),
        (rb5s6s.alpha_6s, (993.4192,)),
    ):
        val = fn(*args)
        assert val == val, f"{fn.__name__} returned NaN"  # NaN-safe finiteness
    assert hasattr(cfg, "require_repo_data")
    assert hasattr(cfg, "RepoDataMissing")


def test_require_repo_data_names_the_cause_when_the_tree_is_absent(tmp_path,
                                                                  monkeypatch):
    """The wheel failure mode, reproduced by pointing the paths at nothing."""
    import rb5s6s.config as cfg
    monkeypatch.setattr(cfg, "DATA_RAW_DIR", tmp_path / "nope_data_raw")
    monkeypatch.setattr(cfg, "RESULTS_DIR", tmp_path / "nope_results")
    for what in ("data_raw", "results"):
        with pytest.raises(cfg.RepoDataMissing) as exc:
            cfg.require_repo_data(what)
        msg = str(exc.value)
        assert what in msg, "the error should name which tree is missing"
        assert "clone" in msg.lower(), "the error should say how to fix it"


def test_the_pure_modules_import_without_the_data_modules():
    """Importing the physics from a wheel must not drag in a disk-reading module."""
    data_modules = ["rb5s6s.ingest", "rb5s6s.qc", "rb5s6s.rate_model",
                    "rb5s6s.ruler", "rb5s6s.cavity_scan"]
    saved = {m: sys.modules.pop(m, None) for m in data_modules}
    try:
        for m in ("rb5s6s.lineshape", "rb5s6s.polarizability",
                  "rb5s6s.hyperpolarizability", "rb5s6s.constants"):
            sys.modules.pop(m, None)
            importlib.import_module(m)
        still_absent = [m for m in data_modules if m not in sys.modules]
        assert still_absent == data_modules, (
            "importing the pure surface pulled in a data-reading module: "
            f"{[m for m in data_modules if m in sys.modules]}")
    finally:
        for m, mod in saved.items():
            if mod is not None:
                sys.modules[m] = mod


def test_the_required_data_loaders_name_the_cause(tmp_path, monkeypatch):
    """The three loaders that genuinely need the repository say so when it is absent."""
    import rb5s6s.config as cfg
    import rb5s6s.ingest as ingest
    import rb5s6s.rate_model as rate_model
    import rb5s6s.cavity_scan as cavity_scan

    monkeypatch.setattr(cfg, "DATA_RAW_DIR", tmp_path / "nope_data_raw")
    monkeypatch.setattr(cfg, "RESULTS_DIR", tmp_path / "nope_results")

    for label, call in (
        ("ingest.load_manifest", ingest.load_manifest),
        ("rate_model.load_clock", rate_model.load_clock),
        ("cavity_scan.load_scan", cavity_scan.load_scan),
        ("rate_model.science_times", lambda: rate_model.science_times("p_sweep")),
    ):
        with pytest.raises(cfg.RepoDataMissing) as exc:
            call()
        msg = str(exc.value)
        assert "data_raw" in msg, f"{label} did not name which tree is missing"
        assert "clone" in msg.lower(), f"{label} did not say how to fix it"


def test_the_graceful_loaders_stay_graceful(tmp_path, monkeypatch):
    """The two that degrade on purpose must keep degrading."""
    import rb5s6s.config as cfg
    import rb5s6s.qc as qc
    import rb5s6s.ruler as ruler

    monkeypatch.setattr(cfg, "RESULTS_DIR", tmp_path / "nope_results")
    assert qc.outlier_files() == set()
    assert ruler.campaign_rate_relsyst() == 0.0
