"""Validation readings of the atom Monte Carlo and the depletion factor taken from its table.

A node is one set of conditions: beam waist, beam quality factor m2, retro-reflection ratio rho,
temperature and power. `scripts/run_kernel_mc.py` samples the atoms that cross the excitation
beam at a node and computes nine readings, each comparing the Monte Carlo with what the line
model of the package uses at that node: the transit width and shape, the second and third moments
of the light shift, the power law of the amplitude, the shares of the four hyperfine lines, the
depleted line, and the joint line of shift and transit with its windowed moments. `READINGS`
gives the tolerance of each reading and `judge` returns PASS or FAIL for a set of readings.

The readings of every node are tabulated in `results/kernel_mc.csv`. `depletion_factor` reads
that table and interpolates the width factor of the depleted transit kernel between the waists
whose nodes pass.
"""
from __future__ import annotations

import csv
import pathlib
from typing import Any, Dict, Optional

from rb5s6s.config import RESULTS_DIR

#: Tolerance of each reading, relative unless the name ends in `_abs`.
READINGS = {
    "transit_fwhm_rel": 0.01,          # FWHM of the Monte Carlo kernel against transit_fwhm_from_w0
    "transit_shape_rel": 0.02,         # cusp shape: largest difference to the two-sided exponential
    "ramp_mu2_rel": 0.02,              # second moment of the light shifts against the ramp
    "ramp_mu3_rel": 0.05,              # third moment, with the grid movement stated
    "amplitude_power_law_abs": 0.02,   # departure of the amplitude from P^2 (absolute, exponent)
    "shares_abs": 0.01,                # shares of the four lines, absolute per line
    "depleted_line_abs": 2e-3,         # composed depleted line against the fit form
    "joint_shape_abs": 0.02,           # largest absolute difference of the two normalized lines
    "joint_moment_sigma_abs": 7.0,     # worst of mu2, mu3, mu4, in standard deviations of the noise
}

MU3_GRID_TOL = 0.01
"""Largest change of the third moment, as a fraction of the reference mu3, when the chord grid
is halved."""

MAX_SPAN_UM = 8.0
"""Widest gap between two passing waists across which the depletion factor is interpolated."""

CURVATURE_TOL = 2e-3
"""Bound on the linear interpolation error of the depletion factor, from the second difference
across three neighboring nodes."""

TABLE_NAME = "kernel_mc.csv"


class KernelUnvalidated(RuntimeError):
    """Raised when a node or waist has no passing Monte Carlo reading in the table."""


def node_key(w0_um: float, m2: float = 1.0, rho: float = 0.94, T_C: float = 130.0,
             P_mW: float = 225.0) -> str:
    """Name of a node: the geometry and conditions, rounded to what the model resolves."""
    return f"w{w0_um:.1f}_m{m2:.2f}_r{rho:.3f}_T{T_C:.0f}_P{P_mW:.0f}"


def _names(readings_wanted) -> tuple:
    """Reading names requested by a caller: None selects every reading, otherwise known names."""
    if readings_wanted is None:
        return tuple(READINGS)
    names = tuple(readings_wanted)
    unknown = [n for n in names if n not in READINGS]
    if unknown:
        raise ValueError(f"unknown readings {unknown}. The readings are {list(READINGS)}")
    if not names:
        raise ValueError("the list of readings is empty. Give names, or None for all readings")
    return names


def judge(readings: Dict[str, Any], names=None) -> tuple:
    """Return (verdict, reasons).

    The verdict is PASS if every requested reading is present and within its tolerance,
    otherwise FAIL with one reason for each failing reading.
    """
    why = []
    for name, tol in READINGS.items():
        if name not in _names(names):
            continue
        if name not in readings:
            why.append(f"{name} absent")
            continue
        r = readings[name]
        try:
            dev = abs(float(r["mc"] - r["model"])) / (abs(float(r["model"])) if name.endswith("_rel") else 1.0)
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            why.append(f"{name} malformed")
            continue
        if dev > tol:
            why.append(f"{name} off by {dev:.3g} against {tol}")
        if name == "ramp_mu3_rel":
            gm = r.get("grid_movement")
            if gm is None:
                why.append("ramp_mu3_rel has no grid movement")
            elif not (float(gm) <= MU3_GRID_TOL):
                why.append(f"ramp_mu3_rel grid movement {float(gm):.3g} over {MU3_GRID_TOL}")
    return ("PASS" if not why else "FAIL"), why


def load_table(path: Optional[pathlib.Path] = None) -> Dict[str, Dict[str, Dict[str, str]]]:
    """Read the table of Monte Carlo readings as {node: {quantity: row}}."""
    path = pathlib.Path(path) if path is not None else pathlib.Path(RESULTS_DIR) / TABLE_NAME
    out: Dict[str, Dict[str, Dict[str, str]]] = {}
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            out.setdefault(row["node"], {})[row["quantity"]] = row
    return out


def _passing_waists(table, m2: float, rho: float, T_C: float, P_mW: float) -> list:
    """Sorted waists of the nodes with verdict PASS at these conditions."""
    suffix = node_key(0.0, m2, rho, T_C, P_mW).split("_", 1)[1]
    out = []
    for key, rows in table.items():
        head, _, tail = key.partition("_")
        if tail != suffix or not head.startswith("w"):
            continue
        if all(r["verdict"] == "PASS" for r in rows.values()):
            out.append(float(head[1:]))
    return sorted(out)


def depletion_factor(w0_um: float, line: str, m2: float = 1.0, rho: float = 0.94, T_C: float = 130.0,
                     P_mW: float = 225.0, table=None) -> float:
    """Width of the transit kernel of the atoms that survive depletion, relative to the kernel
    of the collected atoms, at this node. A fit that includes the depletion multiplies its transit
    width by this factor.

    The factor is one plus `depletion_widening_rel_<line>` of the table. Between two passing nodes
    it is interpolated linearly. A waist outside the span of passing nodes, a gap wider than
    MAX_SPAN_UM, or a curvature above CURVATURE_TOL raises KernelUnvalidated.
    """
    if table is None:
        table = load_table()
    w = float(w0_um)
    ws = _passing_waists(table, m2, rho, T_C, P_mW)
    if not ws:
        raise KernelUnvalidated(f"no passing node at m2 {m2}, rho {rho}, T {T_C}, P {P_mW} "
                                f"in the table of the Monte Carlo (scripts/run_kernel_mc.py)")

    def _f(x):
        return 1.0 + float(table[node_key(x, m2, rho, T_C, P_mW)][f"depletion_widening_rel_{line}"]["mc"])

    for x in ws:
        if abs(w - x) < 1e-9:
            return _f(x)
    lo = [x for x in ws if x < w]
    hi = [x for x in ws if x > w]
    if not lo or not hi:
        raise KernelUnvalidated(f"waist {w} um is outside the span {ws[0]}-{ws[-1]} um of passing nodes "
                                f"at these conditions")
    a, b = lo[-1], hi[0]
    if b - a > MAX_SPAN_UM + 1e-9:
        raise KernelUnvalidated(f"the passing nodes about {w} um are {a} and {b}, a gap over "
                                f"{MAX_SPAN_UM} um: a node between them is needed")
    fa, fb = _f(a), _f(b)
    third = (lo[-2] if len(lo) > 1 else (hi[1] if len(hi) > 1 else None))
    if third is not None:
        xs = sorted([a, b, third])
        ys = [_f(x) for x in xs]
        h1, h2 = xs[1] - xs[0], xs[2] - xs[1]
        # bound on the linear interpolation error over the gap
        curv = abs((ys[2] - ys[1]) / h2 - (ys[1] - ys[0]) / h1) * (b - a) / 2.0
        if curv > CURVATURE_TOL:
            raise KernelUnvalidated(f"the depletion factor bends by {curv:.2g} across {xs} um, over "
                                    f"{CURVATURE_TOL}: a node between {a} and {b} is needed")
    return fa + (w - a) / (b - a) * (fb - fa)
