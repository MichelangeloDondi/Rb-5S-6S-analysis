"""The sixteen widths behind the pooled slope, and the stress tests of that slope that rebuild from them.

results/beta_self_pooled_inputs.csv holds the widths that scripts/run_beta_self.py pools; the
slope, its error and its upper value must come out of them to the digit. Several rows of
results/beta_self_width_stress.csv (each temperature left out, the offset of the 130 C end,
the leverage, the density laws) are functions of that table alone and are rebuilt here without
the raw traces. The rows that move the estimator's smoothing or simulate noise need the traces
(scripts/run_beta_self_width_stress.py) and are checked only for their internal consistency.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

from rb5s6s import density

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_beta_self as RBS  # noqa: E402

INPUTS = ROOT / "results" / "beta_self_pooled_inputs.csv"
STRESS = ROOT / "results" / "beta_self_width_stress.csv"
PROBE = ROOT / "results" / "beta_self_probe.csv"
KHZ = 1e3


def _read(path):
    return list(csv.DictReader(open(path)))


def _table():
    rows = _read(INPUTS)
    peaks = list(RBS.PEAKS)
    temps = list(RBS.POOL_CONDITIONS_C)
    W, E = np.zeros((4, 4)), np.zeros((4, 4))
    for r in rows:
        i, j = peaks.index(r["peak"]), temps.index(float(r["temperature_C"]))
        W[i, j], E[i, j] = float(r["width_mhz"]), float(r["width_err_mhz"])
    N = np.array([density.density_units(T) for T in temps])
    return rows, N, W, E


def _stress():
    return {(r["case"], r["quantity"]): r for r in _read(STRESS)}


def _decimals(cell):
    return len(cell.split(".")[1]) if "." in cell else 0


def _agrees(cell, value):
    """A committed cell is the value rounded to its own decimals, or to four significant digits."""
    half = 0.5 * 10.0 ** (-_decimals(cell))
    return abs(float(cell) - value) <= max(half, 5e-4 * abs(value)) + 1e-12


def test_every_line_is_tabulated_at_every_temperature_once():
    rows, N, _, _ = _table()
    assert len(rows) == 16
    assert {(r["peak"], r["temperature_C"]) for r in rows} == {
        (p, f"{T:.0f}") for p in RBS.PEAKS for T in RBS.POOL_CONDITIONS_C}
    for r in rows:
        T = float(r["temperature_C"])
        assert r["session"] == ("T" if T < 130.0 else "P")
        assert int(r["n_traces"]) >= 3
        assert int(r["smoothing_samples"]) == 21
        assert abs(float(r["density_1e12_cm3"]) - density.density_units(T)) < 1e-9
        err = np.hypot(float(r["repeat_sem_mhz"]), float(r["width_mhz"]) * float(r["rate_relerr"]))
        assert abs(err - float(r["width_err_mhz"])) < 1e-12


def test_the_pooled_slope_rebuilds_from_the_table():
    _, N, W, E = _table()
    probe = {r["peak"]: r for r in _read(PROBE)}["pooled_slope"]
    q = RBS.pooled_width_slope(N, W, E)
    for key in ("beta_eff", "syst_err", "bound95", "bound95_nscale", "dof"):
        assert abs(q[key] - float(probe[key])) < 1e-9 * max(1.0, abs(q[key])), key


def test_the_reference_smoothing_row_equals_the_pooled_slope():
    probe = {r["peak"]: r for r in _read(PROBE)}["pooled_slope"]
    rows = _stress()
    slope = rows[("smoothing_window", "slope_21")]
    assert _agrees(slope["value"], float(probe["beta_eff"]) * KHZ)
    assert _agrees(slope["err"], float(probe["syst_err"]) * KHZ)
    assert _agrees(rows[("smoothing_window", "upper_21")]["value"],
                   float(probe["bound95_nscale"]) * KHZ)


def test_leave_one_out_leverage_and_hot_end_offset_rebuild_from_the_table():
    _, N, W, E = _table()
    rows = _stress()
    wbar = W.mean(axis=0)
    centered = N - N.mean()
    hat = 0.25 + centered ** 2 / np.sum(centered ** 2)
    for j, T in enumerate(RBS.POOL_CONDITIONS_C):
        keep = np.arange(4) != j
        loo = np.polyfit(N[keep], wbar[keep], 1)[0] * KHZ
        assert _agrees(rows[("leave_one_out", f"without_{T:.0f}C")]["value"], loo), T
        q_keep = RBS.pooled_width_slope(N[keep], W[:, keep], E[:, keep])
        assert _agrees(rows[("leave_one_out", f"without_{T:.0f}C")]["err"], q_keep["syst_err"] * KHZ), T
        assert _agrees(rows[("leverage", f"hat_{T:.0f}C")]["value"], hat[j]), T
    moved = []
    for sign, name in ((+1.0, "plus"), (-1.0, "minus")):
        shifted = W.copy()
        shifted[:, -1] += sign * 0.1
        moved.append(RBS.pooled_width_slope(N, shifted, E)["beta_eff"] * KHZ)
        assert _agrees(rows[("hot_end_offset", f"offset_{name}")]["value"], moved[-1]), name
    assert _agrees(rows[("hot_end_offset", "slope_change_per_0.1MHz")]["value"],
                   0.5 * (moved[0] - moved[1]))
    # one condition carries the fit: the hot end leaves a line through the other three far steeper
    assert hat[-1] > 0.9
    assert float(rows[("leave_one_out", "without_130C")]["value"]) > 1.5 * float(
        rows[("smoothing_window", "slope_21")]["value"])


def test_the_density_laws_rebuild_from_the_table():
    _, _, W, E = _table()
    rows = _stress()
    for law in density.LAWS:
        n_law = density.number_density_cm3(np.array(RBS.POOL_CONDITIONS_C), law) * 1e-12
        q = RBS.pooled_width_slope(n_law, W, E)
        assert _agrees(rows[("density_law", f"slope_{law}")]["value"], q["beta_eff"] * KHZ), law
        assert _agrees(rows[("density_law", f"slope_{law}")]["err"], q["syst_err"] * KHZ), law
        assert _agrees(rows[("density_law", f"upper_before_allowance_{law}")]["value"],
                       q["bound95"] * KHZ), law


def test_stress_rows_are_diagnostics_and_the_estimator_response_is_stated():
    rows = _stress()
    assert {r["status"] for r in rows.values()} == {"DIAGNOSTIC"}
    # the slope decreases as the smoothing window widens
    spans = (7, 11, 15, 21, 31, 41, 61, 81, 101)
    slopes = [float(rows[("smoothing_window", f"slope_{s}")]["value"]) for s in spans]
    assert all(a > b for a, b in zip(slopes, slopes[1:]))
    # for a line of constant shape the noise raises the slope, and the slope without noise is
    # smaller than the standard error of the simulation with noise
    for span in (15, 21, 31):
        noisy = rows[("constant_shape_simulation", f"slope_{span}")]
        noiseless = float(rows[("constant_shape_simulation", f"slope_noiseless_{span}")]["value"])
        assert float(noisy["value"]) > noiseless
        assert abs(noiseless) < float(noisy["err"])
    # the half-maximum width follows the collisional width with a response a little below one
    for sig in ("0.53", "0.98"):
        assert 0.8 < float(rows[("width_response", f"response_to_collisional_laser{sig}")]["value"]) < 1.0
        # the boxcar of the estimator lowers the response, the more the wider it is
        r21 = float(rows[("width_response", f"response_to_collisional_laser{sig}_boxcar21")]["value"])
        r101 = float(rows[("width_response", f"response_to_collisional_laser{sig}_boxcar101")]["value"])
        assert r101 < r21 < 1.0
