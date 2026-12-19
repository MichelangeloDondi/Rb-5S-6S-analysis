"""Consistency check between a simulated trace and the fit: a synthetic trace carries the
simulation settings it was drawn from, the fit function rejects settings that it does not
describe, and no script calls the fitter without this check.
"""
import ast
import pickle
from pathlib import Path

import numpy as np
import pytest

from rb5s6s import forecast as F
from rb5s6s.forecast import (MIN_MISMATCH_REASON_WORDS, SimulationFitterMismatch, SimulatedTrace, build_simulated_trace,
                             check_simulation_fit, fit_simulated, synthetic_traces, settings_disagreements)

ROOT = Path(__file__).resolve().parents[1]
FIT_DEFAULTS = F._defaults(F.fit_condition)

#: the generators whose traces carry their simulation settings, and the fitters that a script
#: reaches only through the consistency check
GENERATORS = {"synthetic_traces", "build_simulated_trace"}
BARE_FITTERS = {"fit_condition", "fit_beta_self"}
#: where the check and the fitters are defined, so that their own calls are not counted as a
#: script's
CHECK_MODULES = {"rb5s6s/forecast.py", "rb5s6s/linefit.py", "rb5s6s/beta.py"}
#: a simulation with layers switched off is registered as a study, and this test is one: a check
#: of the tag on a reduced model
_TWIN_STUDY = "a test of the settings check on a reduced simulation"


def _joint(T=130.0, s0=0.0, **over):
    w = {"form": "joint", "T_C": T, "s0": s0, "w0_m": FIT_DEFAULTS["w0_m"], "m2": FIT_DEFAULTS["m2"],
         "z_ratio": FIT_DEFAULTS["z_ratio"], "transit_fwhm": None, "laser_kind": "gaussian", "gamma_l": 0.0,
         "beam": F.FITTER_BEAM_KIND}
    w.update(over)
    return w


def _fit(**over):
    kw = dict(model=FIT_DEFAULTS["model"], T_C=130.0, s0=FIT_DEFAULTS["s0"], w0_m=FIT_DEFAULTS["w0_m"],
              m2=FIT_DEFAULTS["m2"], z_ratio=FIT_DEFAULTS["z_ratio"], transit_fwhm=FIT_DEFAULTS["transit_fwhm"],
              fit_transit=FIT_DEFAULTS["fit_transit"], transit_default=FIT_DEFAULTS["transit_fwhm"],
              laser_kind=FIT_DEFAULTS["laser_kind"], gamma_l=FIT_DEFAULTS["gamma_l"],
              fit_gamma_l=FIT_DEFAULTS["fit_gamma_l"])
    kw.update(over)
    return kw


def _trace(settings, n=64):
    return SimulatedTrace(np.linspace(0.0, 1.0, n), settings)


def test_matching_settings_pass():
    """Simulation settings that the fit describes give no disagreement."""
    assert settings_disagreements(_joint(), **_fit()) == []
    assert check_simulation_fit([_trace(_joint())] * 3, where="t", reason=None, **_fit()) == []


def test_a_simulation_at_110_c_fitted_at_130_c_is_rejected():
    msgs = settings_disagreements(_joint(T=110.0), **_fit(T_C=130.0))
    assert len(msgs) == 1 and "temperature" in msgs[0], msgs
    with pytest.raises(SimulationFitterMismatch, match="110"):
        check_simulation_fit([_trace(_joint(T=110.0))], where="t", reason=None, **_fit(T_C=130.0))


def test_a_separable_simulation_is_rejected_by_the_trajectory_resolved_fitter():
    sep = {"form": "separable", "T_C": 130.0, "s0": 0.3, "w0_m": None, "m2": 1.0, "z_ratio": None,
           "transit_fwhm": 0.96}
    msgs = settings_disagreements(sep, **_fit(s0=0.3))
    assert len(msgs) == 1 and "form" in msgs[0], msgs
    assert settings_disagreements(sep, **_fit(model="separable", s0=0.3, transit_fwhm=0.96)) == []
    # The keys of the separable model are still checked under its own form.
    assert any("transit" in m for m in settings_disagreements(sep, **_fit(model="separable", s0=0.3,
                                                                       transit_fwhm=0.48)))


def test_the_beam_window_and_shift_of_the_trajectory_resolved_simulation_are_checked():
    for key, other in (("w0_m", FIT_DEFAULTS["w0_m"] * 1.1), ("m2", 1.3), ("z_ratio", 0.3)):
        msgs = settings_disagreements(_joint(**{key: other}), **_fit())
        assert len(msgs) == 1 and key in msgs[0], (key, msgs)
    msgs = settings_disagreements(_joint(s0=0.6), **_fit())
    assert len(msgs) == 1 and "shift" in msgs[0], msgs


def test_the_laser_kernel_and_a_fixed_gas_width_bind_and_a_free_one_does_not():
    """The laser kernel and a fixed gas width must agree, and a free gas width need not."""
    msgs = settings_disagreements(_joint(laser_kind="lorentzian"), **_fit())
    assert len(msgs) == 1 and "laser kernel" in msgs[0], msgs
    msgs = settings_disagreements(_joint(gamma_l=0.3), **_fit())
    assert len(msgs) == 1 and "gas width" in msgs[0], msgs
    assert settings_disagreements(_joint(gamma_l=0.3), **_fit(fit_gamma_l=True)) == []


def test_a_simulation_in_the_ideal_beam_is_rejected_by_a_fitter_with_the_clipped_beam():
    msgs = settings_disagreements(_joint(beam="gaussian"), **_fit())
    assert len(msgs) == 1 and "beam" in msgs[0], msgs


def test_a_transit_width_passed_to_the_trajectory_resolved_fitter_is_rejected():
    """A transit width given to the joint fit is not read by it, so an injected change of the
    transit would have no effect; the check reports this.
    """
    msgs = settings_disagreements(_joint(), **_fit(transit_fwhm=FIT_DEFAULTS["transit_fwhm"] / 2.0))
    assert len(msgs) == 1 and "never reads" in msgs[0], msgs


def test_a_declared_reason_covers_only_its_own_kind_and_needs_the_minimum_length():
    """A declared reason excuses only the disagreement of its own kind and only if it has at
    least the minimum number of words.
    """
    settings, fit = _joint(s0=0.6), _fit()
    ok = " ".join(["word"] * MIN_MISMATCH_REASON_WORDS)
    assert check_simulation_fit([_trace(settings)], where="t", reason={"shift": ok}, **fit)
    short = " ".join(["word"] * (MIN_MISMATCH_REASON_WORDS - 1))
    with pytest.raises(SimulationFitterMismatch, match="naming each kind"):
        check_simulation_fit([_trace(settings)], where="t", reason={"shift": short}, **fit)
    with pytest.raises(SimulationFitterMismatch, match="temperature"):
        check_simulation_fit([_trace(_joint(T=110.0, s0=0.6))], where="t", reason={"shift": ok}, **_fit(T_C=130.0))
    with pytest.raises(SimulationFitterMismatch, match="keyed by the disagreement"):
        check_simulation_fit([_trace(settings)], where="t", reason=ok, **fit)
    # Across forms, the disagreements that do not depend on the form are still reported.
    sep = {"form": "separable", "T_C": 110.0, "s0": 0.0, "transit_fwhm": 0.96}
    msgs = settings_disagreements(sep, **_fit(T_C=130.0))
    assert [m.split(":")[0] for m in msgs] == ["form", "temperature"], msgs


def test_a_trace_without_simulation_settings_is_rejected_whatever_the_reason():
    """A trace without simulation settings raises an error whatever the declared reason."""
    ok = {"shift": " ".join(["word"] * MIN_MISMATCH_REASON_WORDS)}
    with pytest.raises(SimulationFitterMismatch, match="carry no simulation settings"):
        check_simulation_fit([np.linspace(0.0, 1.0, 8)], where="t", reason=ok, **_fit())
    with pytest.raises(SimulationFitterMismatch, match="carry no simulation settings"):
        check_simulation_fit([np.asarray(_trace(_joint()))], where="t", reason=None, **_fit())


def test_an_array_added_after_the_draw_is_rejected_and_a_scalar_is_accepted():
    """An array operation on a trace marks its settings, a scalar operation does not, and a
    declared reason still excuses a marked trace.
    """
    v = _trace(_joint())
    tilted = v + 2.0e-5 * np.linspace(-1.0, 1.0, v.size) ** 2
    assert tilted.simulation.get("post_draw") is True and v.simulation.get("post_draw") is None
    with pytest.raises(SimulationFitterMismatch, match="post-draw"):
        check_simulation_fit([tilted], where="t", reason=None, **_fit())
    ok = {"post-draw": " ".join(["word"] * MIN_MISMATCH_REASON_WORDS)}
    assert check_simulation_fit([tilted], where="t", reason=ok, **_fit())
    scaled = np.round(1.07 * v + 0.01, 6)
    assert "post_draw" not in scaled.simulation and check_simulation_fit([scaled], where="t", reason=None, **_fit()) == []
    acc = v.copy()
    acc += np.linspace(0.0, 1e-3, v.size)
    assert acc.simulation.get("post_draw") is True, "an in-place array operation marks the settings too"


def test_fit_simulated_raises_before_it_fits():
    """fit_simulated checks the settings and raises an error before it fits."""
    freqs = [np.linspace(-5.0, 5.0, 64)]
    with pytest.raises(SimulationFitterMismatch, match="differ from the simulation settings"):
        fit_simulated(freqs, [_trace(_joint(T=110.0))], T_C=130.0)


def test_the_tag_survives_the_usual_operations_on_a_trace():
    """The tag remains after masking, slicing, arithmetic, rounding and pickling."""
    v = _trace(_joint(T=90.0))
    m = np.abs(np.linspace(-1.0, 1.0, v.size)) < 0.5
    for label, got in (("mask", v[m]), ("slice", v[3:]), ("arith", 2.0 * v - 0.01), ("round", np.round(v * 4096)),
                       ("pickle", pickle.loads(pickle.dumps(v)))):
        assert isinstance(got, SimulatedTrace) and got.simulation["T_C"] == 90.0, label
    assert type(v.max()) is np.float64 and type(v.sum()) is np.float64
    assert not isinstance(np.asarray(v), SimulatedTrace)


def test_both_generators_tag_what_they_draw():
    """Both generators attach their simulation settings to each trace."""
    rng = np.random.default_rng(0)
    _, conv = synthetic_traces(0.2, 0.5, 0.96, n_traces=2, n_points=200, model="separable", rng=rng,
                               registry=_TWIN_STUDY)
    assert all(isinstance(v, SimulatedTrace) for v in conv)
    assert conv[0].simulation["form"] == "separable" and conv[0].simulation["transit_fwhm"] == 0.96
    _, joint = synthetic_traces(0.2, 0.5, 0.96, n_traces=1, n_points=200, span_mhz=20.0, model="joint",
                                T_C=90.0, n_path=400, rng=rng, registry=_TWIN_STUDY)
    assert joint[0].simulation["form"] == "joint" and joint[0].simulation["T_C"] == 90.0
    assert joint[0].simulation["beam"] == F.FITTER_BEAM_KIND
    layers = {"cascade": False, "saturation": False, "stark": False, "bbr": False, "drift": False, "quantize": False}
    nu, v, _ = build_simulated_trace(0.1, 0.0, 130.0, 0, 1, rng, layers, positions={"4121": 0.0},
                                 shares={"4121": 1.0}, gamma_coll=0.2, sigma_laser_fwhm=0.5, transit_fwhm=0.96,
                                 power_max_w=0.1, cycles_at_max=0.0, drift_mhz_total=0.0, noise_frac_bright=0.004,
                                 adc_levels=4096, registry=_TWIN_STUDY)
    assert isinstance(v, SimulatedTrace) and v.simulation["form"] == "separable" and v.simulation["T_C"] == 130.0
    assert v.simulation["transit_fwhm"] == 0.96 and v.simulation["s0"] == 0.0


def _calls(tree) -> set:
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)
            if name:
                out.add(name)
    return out


def scripts_that_fit_without_the_check(sources: dict) -> list:
    """List every source that calls both a trace generator and a bare fitter, which means that a
    script fits simulated traces without the consistency check.
    """
    bad = []
    for rel, text in sorted(sources.items()):
        if rel in CHECK_MODULES:
            continue
        try:
            calls = _calls(ast.parse(text))
        except SyntaxError:
            continue
        if calls & GENERATORS and calls & BARE_FITTERS:
            bad.append(f"{rel}: {sorted(calls & GENERATORS)} fitted by {sorted(calls & BARE_FITTERS)}")
    return bad


def test_the_scan_detects_a_direct_fit_and_passes_a_checked_one():
    """The scan reports a script that fits around the check and accepts the others."""
    around = ("from rb5s6s.forecast import synthetic_traces\nfrom rb5s6s.linefit import fit_condition\n"
              "f, v = synthetic_traces(0.2, 0.5, 1.0, T_C=130.0)\nfit_condition(f, v, T_C=130.0)\n")
    through = around.replace("fit_condition(f", "fit_simulated(f")
    mention = '"""synthetic_traces( then fit_condition( in words"""\nx = 1\n'
    got = scripts_that_fit_without_the_check({"scripts/a.py": around, "scripts/b.py": through, "scripts/c.py": mention,
                                     "rb5s6s/forecast.py": around})
    assert got == ["scripts/a.py: ['synthetic_traces'] fitted by ['fit_condition']"], got


def test_no_script_fits_synthetic_traces_without_the_check():
    """No script fits simulated traces without the consistency check."""
    sources = {}
    for folder in ("scripts", "examples", "rb5s6s"):
        for p in sorted((ROOT / folder).glob("*.py")):
            sources[f"{folder}/{p.name}"] = p.read_text(encoding="utf-8", errors="ignore")
    assert len(sources) > 50, len(sources)
    bad = scripts_that_fit_without_the_check(sources)
    assert not bad, ("a script calls the fitter on simulated traces without the settings check; fit through forecast.fit_simulated or "
                     "forecast.fit_simulated_beta:\n  " + "\n  ".join(bad))
