"""The archive point: the widths of the 2025 line at its reference condition, DERIVED, never
typed.
"""
from __future__ import annotations

import csv
from typing import Dict, Optional

from . import config as C
from . import constants as K

#: the reference condition, as `results/linefit_conditions.csv` keys it (role, peak, T in C, P in mW)
REFERENCE_CONDITION = ("p_sweep", "4154", "130", "225")


def _rabi_225mw_mhz() -> float:
    from .hyperpolarizability import two_photon_rabi_hz
    from .lineshape import aperture_onaxis_factor_actual
    return two_photon_rabi_hz(0.225, C.W0_CENTRAL_M, K.RHO_RETRO) * aperture_onaxis_factor_actual(C.W0_CENTRAL_M) / 1e6


def reference_point(results_dir: Optional[str] = None) -> Dict[str, float]:
    """The archive's line at its reference condition, in MHz FWHM on the transition axis."""
    from pathlib import Path
    path = Path(results_dir) / "linefit_conditions.csv" if results_dir else C.RESULTS_DIR / "linefit_conditions.csv"
    role, peak, T, P = REFERENCE_CONDITION
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if (r["role"], r["peak"], r["T"], r["P"]) == (role, peak, T, P):
                from .stark import kappa_pred_per_watt
                return {"gamma_coll": float(r["gamma_coll"]), "sigma_laser": float(r["sigma_laser"]),
                        "transit_fwhm": float(K.transit_fwhm_from_w0(C.W0_CENTRAL_M, float(T))),
                        "s0_225mW": float(kappa_pred_per_watt(C.W0_CENTRAL_M, K.RHO_RETRO) * 0.225),
                        "rabi_225mW": float(_rabi_225mw_mhz()),
                        "T_C": float(T)}
    raise KeyError(f"{path} has no row for the archive condition {REFERENCE_CONDITION}; the archive point is "
                   f"read from the committed fit and has no typed fallback")
