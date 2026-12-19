"""Test of whether one sigma_laser per temperature (shared across blocks) is statistically
warranted, by the BIC difference."""

from __future__ import annotations

from typing import Dict, List

import numpy as np

from .global_fit import fit_global
from .constants import W0_CENTRAL_M


def _verdict(dbic: float) -> str:
    """Strength of evidence for a BIC difference: negligible, positive, strong or decisive."""
    a = abs(dbic)
    return ("negligible" if a < 2 else "positive" if a < 6
            else "strong" if a < 10 else "decisive")


def sharing_bic(blocks: List[Dict], *, transit_ref_mhz: float,
                transit_kind: str = "exp", T_ref_C: float = 110.0,
                model: str = "joint", w0_m: float = W0_CENTRAL_M,
                m2: float = 1.0) -> Dict:
    """Compare Model A (sigma_laser per_T) with Model B (per_block) by BIC.

    Both are fitted with global_fit. The correlation-corrected effective sample size is the
    primary count and the raw-sample count is a diagnostic.
    """
    models = {}
    for sharing in ("per_T", "per_block"):
        r = fit_global(blocks, sigma_sharing=sharing, transit_ref_mhz=transit_ref_mhz,
                       transit_kind=transit_kind, T_ref_C=T_ref_C, model=model, w0_m=w0_m,
                       m2=m2)
        k = int(r["nparams"])
        n_raw, n_eff = int(r["ndata"]), float(r["ndata_eff"])
        chi2_raw = float(r["chi2_red"]) * max(n_raw - k, 1)
        chi2_eff = float(r["chi2_whitened"])
        models[sharing] = {
            "k": k, "n_raw": n_raw, "n_eff": n_eff,
            "chi2_raw": chi2_raw, "chi2_eff": chi2_eff,
            "bic_raw": chi2_raw + k * np.log(n_raw),
            "bic_eff": chi2_eff + k * np.log(n_eff),
            "chi2_red": float(r["chi2_red"]), "n_sigma_params": len(r["sig_keys"]),
        }
    dbic_eff = models["per_block"]["bic_eff"] - models["per_T"]["bic_eff"]
    dbic_raw = models["per_block"]["bic_raw"] - models["per_T"]["bic_raw"]
    return {
        "models": models,
        "dBIC": float(dbic_eff), "dBIC_raw": float(dbic_raw),
        "verdict": _verdict(dbic_eff),
        "favors": "per_T (shared)" if dbic_eff > 0 else "per_block (independent)",
        "tau_mean": float(models["per_T"]["n_raw"] / models["per_T"]["n_eff"]),
        "delta_k": models["per_block"]["k"] - models["per_T"]["k"],
        "robust": bool((dbic_eff > 0) == (dbic_raw > 0)),
        "model": model,
    }
