"""Plant for the chain-level checkpoints of `scripts/run_stark_joint.py`."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def sj():
    sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location("_sj_units", ROOT / "scripts" / "run_stark_joint.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _toy(sj):
    """A two-parameter least-squares problem whose optimum depends on kappa, so a chain is
    warm-started for real.
    """
    t = np.linspace(0.0, 1.0, 12)

    def resid(p_full, kappa=None):
        a, b = p_full[1], p_full[2]
        return a + b * t + 0.3 * kappa * t ** 2 - np.sin(3 * t) * (1 + 0.1 * kappa)

    lo, hi = np.array([-9.0, -9.0, -9.0]), np.array([9.0, 9.0, 9.0])
    return resid, lo, hi


def _chain(sj, kap, tag, q0):
    resid, lo, hi = _toy(sj)
    from scipy.sparse import csr_matrix  # noqa: F401  (the producer passes a sparsity; the toy needs none)
    return sj.chain(resid, None, lo, hi, q0, kap, 0, tag)


def _reset(sj, state, lo, hi):
    sj._UNIT.update(i=0, state=str(state) if state else None, end=hi, prog=None)
    sj._UNIT["from"] = lo


def test_waved_chains_equal_the_unwaved_run_bit_for_bit(sj, tmp_path):
    kap = (0.0, 0.5, 1.0, 1.5)
    q0 = np.zeros(2)
    _reset(sj, None, 0, 0)
    ref = [_chain(sj, kap, "T>", q0), _chain(sj, kap[::-1], "T<", q0 + 0.1)]
    # wave one: quota of ONE unit; the second chain must stop the wave, the first must be on disk
    _reset(sj, tmp_path, 0, 1)
    first = _chain(sj, kap, "T>", q0)
    with pytest.raises(sj.WaveEnd):
        _chain(sj, kap[::-1], "T<", q0 + 0.1)
    assert len(list(tmp_path.glob("unit_00_*.npz"))) == 1 and not list(tmp_path.glob("unit_01_*.npz"))
    # wave two: units 0..1; unit 0 is LOADED (its kappas are the keys) and unit 1 is computed
    _reset(sj, tmp_path, 1, 2)
    again = _chain(sj, kap, "T>", np.full(2, 99.0))      # a wrong q0 proves the saved unit, not the argument, is returned
    second = _chain(sj, kap[::-1], "T<", q0 + 0.1)
    for got, want in ((first, ref[0]), (again, ref[0]), (second, ref[1])):
        assert list(got) == list(want)
        for k in want:
            assert got[k][0] == want[k][0] and got[k][1] == want[k][1] and np.array_equal(got[k][2], want[k][2])
    _reset(sj, None, 0, 0)


def test_a_chain_killed_mid_way_resumes_after_its_last_kappa_and_equals_the_unbroken_chain(sj, tmp_path):
    kap = (0.0, 0.5, 1.0, 1.5, 2.0)
    q0 = np.zeros(2)
    _reset(sj, None, 0, 0)
    want = _chain(sj, kap, "T>", q0)
    resid, lo, hi = _toy(sj)

    class Killed(Exception):
        pass

    def dying(p_full, kappa=None):
        if kappa == 1.5:
            raise Killed()
        return resid(p_full, kappa=kappa)

    _reset(sj, tmp_path, 0, 1)
    with pytest.raises(Killed):
        sj.chain(dying, None, lo, hi, q0, kap, 0, "T>")
    parts = list(tmp_path.glob("unit_00_*.part.npz"))
    assert len(parts) == 1 and not [g for g in tmp_path.glob("unit_00_*.npz") if ".part." not in g.name]
    with np.load(parts[0]) as z:
        assert [float(k) for k in z["kappas"]] == [0.0, 0.5, 1.0]
    _reset(sj, tmp_path, 0, 1)
    got = _chain(sj, kap, "T>", np.full(2, 99.0))        # the argument is ignored: the partial state carries the chain on
    assert list(got) == list(want)
    for k in want:
        assert got[k][0] == want[k][0] and np.array_equal(got[k][2], want[k][2])
    assert not list(tmp_path.glob("unit_00_*.part.npz")), "a finished chain must not leave its partial file behind"
    _reset(sj, None, 0, 0)


def test_a_unit_before_the_wave_that_is_absent_refuses(sj, tmp_path):
    _reset(sj, tmp_path, 1, 2)
    with pytest.raises(RuntimeError, match="must run in order"):
        _chain(sj, (0.0, 1.0), "T>", np.zeros(2))
    _reset(sj, None, 0, 0)


def test_a_unit_written_for_another_grid_refuses(sj, tmp_path):
    _reset(sj, tmp_path, 0, 1)
    _chain(sj, (0.0, 1.0), "T>", np.zeros(2))
    _reset(sj, tmp_path, 0, 1)
    with pytest.raises(RuntimeError, match="another kappa grid"):
        _chain(sj, (0.0, 2.0), "T>", np.zeros(2))
    _reset(sj, None, 0, 0)


def test_the_declared_unit_counts_are_the_chains_a_family_makes(sj):
    assert sj.UNITS_IN == {"C-": 2, "A-": 3, "A+": 3, "C+": 3, "LOPO": len(sj.PEAKS)}
    assert len(sj._unit_sizes()) == sum(sj.UNITS_IN.values())
    # the two chains of a cold family, and the third of a seeded one, are the calls bidi_profile makes
    import inspect
    src = inspect.getsource(sj.bidi_profile)
    assert src.count("chain(") == 3 and "if seed is not None" in src


def test_the_family_ranges_tile_the_units_so_three_families_can_run_side_by_side(sj):
    r = sj._unit_ranges()
    assert list(r) == list(sj.FAMILIES) and r["C-"][0] == 0
    assert all(r[a][1] == r[b][0] for a, b in zip(sj.FAMILIES, sj.FAMILIES[1:]))
    assert r["LOPO"][1] == sum(sj.UNITS_IN.values()) == 15
    # A+, C+ and LOPO seed only from C- or A-, so none waits on another of the three
    assert all(set(sj._NEEDS[f]) <= {"C-", "A-"} for f in ("A+", "C+", "LOPO"))


def test_a_seed_is_read_only_by_the_chain_that_uses_it(sj, monkeypatch):
    """The cold forward and backward chains of a family need no seed, so they may run before the
    seeding family exists.
    """
    seen = {}

    def fake_bidi(traces, priors, direction, wing, tag, seed=None):
        seen[tag] = seed
        return "ran"

    monkeypatch.setattr(sj, "bidi_profile", fake_bidi)
    for fam, src in (("A-", "C-"), ("A+", "A-"), ("C+", "C-")):
        assert sj.run_family(fam, [], {}, {}) == "ran"                       # no seed family present: still no error
        assert callable(seen[fam])
        with pytest.raises(RuntimeError, match=f"seeds from {src}"):          # read too early: a named refusal
            seen[fam]()
    q = np.arange(5.0)
    sj.run_family("A+", [], {}, {"A-": (None, 0.0, q)})
    assert np.array_equal(seen["A+"](), q)                                    # read with the family present: its solution


def test_a_unit_leaves_at_a_step_boundary_when_the_next_step_would_pass_the_limit(sj, tmp_path):
    """The runner kills a unit at fifty minutes; a step in flight is lost, so the unit stops
    BETWEEN steps instead.
    """
    kap = (0.0, 0.5, 1.0, 1.5)
    q0 = np.zeros(2)
    _reset(sj, None, 0, 0)
    want = _chain(sj, kap, "T>", q0)
    _reset(sj, tmp_path, 0, 1)
    sj._UNIT["soft_s"] = -1.0                    # every step overruns, so the unit leaves after its first
    with pytest.raises(sj.SoftExit):
        _chain(sj, kap, "T>", q0)
    parts = list(tmp_path.glob("unit_00_*.part.npz"))
    assert len(parts) == 1
    with np.load(parts[0]) as z:
        assert [float(k) for k in z["kappas"]] == [0.0]          # one step done and kept, none in flight
    _reset(sj, tmp_path, 0, 1)
    sj._UNIT["soft_s"] = None                    # the relaunch with room finishes the unit and equals the unbroken chain
    got = _chain(sj, kap, "T>", q0)
    for k in want:
        assert got[k][0] == want[k][0] and np.array_equal(got[k][2], want[k][2])
    _reset(sj, None, 0, 0)
    sj._UNIT["soft_s"] = None


def test_a_window_that_stops_before_the_seeded_chain_never_asks_for_its_seed(sj, tmp_path):
    """Unit 3 of the fit completes and the seeded chain behind it is outside the window: the seed
    (C- not yet done) is not read.
    """
    kap = (0.0, 0.5)
    q0 = np.zeros(2)
    calls = []

    def seed():
        calls.append(1)
        raise RuntimeError("family A- seeds from C-, which is not in the state directory yet")

    _reset(sj, tmp_path, 0, 1)
    resid, lo, hi = _toy(sj)
    res = sj.chain(resid, None, lo, hi, q0, kap, 0, "T>")                # the unit inside the window
    assert list(res) == list(kap)
    with pytest.raises(sj.WaveEnd):                                       # the next chain, with a callable seed, ends the wave
        sj.chain(resid, None, lo, hi, seed, kap, 0, "Ts")
    assert not calls, "the seed was read before the window check"
    _reset(sj, tmp_path, 1, 2)                                            # inside its window the seed IS read, and its error is named
    sj.chain(resid, None, lo, hi, q0, kap, 0, "T>")                       # unit 0 is loaded from the state directory
    with pytest.raises(RuntimeError, match="seeds from C-"):
        sj.chain(resid, None, lo, hi, seed, kap, 0, "Ts")
    assert calls == [1]
    _reset(sj, None, 0, 0)


def test_the_source_skips_other_waves_leave_one_out_units_and_waits_for_the_family(sj):
    """The four leave-one-peak-out chains are independent: the code that runs one must skip the
    others and not save a partial family.
    """
    import inspect
    src = inspect.getsource(sj.lopo_fits)
    assert "another wave's units" in src and "_UNIT[\"i\"] += 1" in src and "continue" in src
    main_src = inspect.getsource(sj._run_unit_wave)
    assert "waits for the others" in main_src and "len(res[1]) < len(PEAKS)" in main_src
