"""Peak areas and the degeneracy law."""

from __future__ import annotations

from typing import Dict

import numpy as np

from .constants import PEAKS, ABUNDANCE_RB85, ABUNDANCE_RB87
from .linefit import adaptive_halfwidth
from .qc import boxcar
from . import config as C


def predicted_shares() -> Dict[str, float]:
    """Return the predicted relative peak areas, normalized to sum 1.

    The areas follow the scalar-operator population law: abundance x (2F+1)/G_iso.
    """
    G = {87: 8.0, 85: 12.0}
    ab = {87: ABUNDANCE_RB87, 85: ABUNDANCE_RB85}
    raw = {}
    for label, info in PEAKS.items():
        iso, F = info["isotope"], info["F"]
        raw[label] = ab[iso] * (2 * F + 1) / G[iso]
    total = sum(raw.values())
    return {k: v / total for k, v in raw.items()}


def peak_area(freqs: np.ndarray, volts: np.ndarray) -> float:
    """Return the model-independent truncated line area (V*MHz).

    The baseline-subtracted trace is integrated over the adaptive window around the peak.
    """
    sm = boxcar(volts, C.QC_SMOOTH_W)
    c0 = float(freqs[int(np.argmax(sm))])
    hw = adaptive_halfwidth(freqs, volts)
    m = np.abs(freqs - c0) <= hw
    f, v = freqs[m], volts[m]
    edge = np.abs(f - c0) >= 0.85 * hw
    if edge.sum() >= 10:
        p = np.polyfit(f[edge], v[edge], 1)
        v = v - np.polyval(p, f)
    from ._compat import trapezoid
    return float(trapezoid(v, f))
