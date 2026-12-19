"""Supported entry point: a measured trace in, a linewidth out.

Every width is on the transition axis, twice the laser axis.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Sequence

import numpy as np

from .constants import GAMMA_NAT_HZ
from .linefit import fit_condition
from .lineshape import total_fwhm_mhz

__all__ = ["LinewidthResult", "fit_linewidth"]


@dataclass
class LinewidthResult:
    """Fitted linewidth of one condition, with its components and the raw fit output."""

    fwhm_mhz: float
    fwhm_err_mhz: float
    components: Dict[str, float] = field(default_factory=dict)
    n_traces: int = 0
    chi2_red: float = float("nan")
    raw: Dict = field(default_factory=dict, repr=False)

    def __repr__(self) -> str:  # pragma: no cover - display only
        return (f"LinewidthResult(fwhm_mhz={self.fwhm_mhz:.4f} "
                f"+/- {self.fwhm_err_mhz:.4f}, transition axis, "
                f"n_traces={self.n_traces}, chi2_red={self.chi2_red:.3f})")


def _as_trace_lists(freqs, volts):
    """Accept one trace or several, and raise an error when their shapes do not match."""
    if np.ndim(freqs[0]) == 0:                      # a bare 1-D trace
        freqs, volts = [np.asarray(freqs, float)], [np.asarray(volts, float)]
    else:
        freqs = [np.asarray(f, float) for f in freqs]
        volts = [np.asarray(v, float) for v in volts]
    if len(freqs) != len(volts):
        raise ValueError(
            f"{len(freqs)} frequency arrays against {len(volts)} voltage "
            f"arrays. Pass one array each for a single trace, or two lists of "
            f"equal length for repeats of one condition.")
    for i, (f, v) in enumerate(zip(freqs, volts)):
        if f.shape != v.shape:
            raise ValueError(
                f"trace {i}: frequency axis has {f.shape} samples and the "
                f"voltage {v.shape}. They must match.")
        if f.size < 8:
            raise ValueError(
                f"trace {i}: {f.size} samples is too few to fit a lineshape.")
    return freqs, volts


def fit_linewidth(freqs: Sequence, volts: Sequence, *, T_C: float,
                  s0: float = 0.0, law: Optional[Dict] = None,
                  transit_fwhm: Optional[float] = None,
                  **fit_kw) -> LinewidthResult:
    """Fit one condition and return its linewidth on the transition axis, in MHz.

    The default line is the separable one, which combines the natural, collisional, laser and transit
    profiles independently of the trajectory of each atom and is fast. The tables of the README use the
    trajectory-resolved line: pass `model="joint"`.
    """
    freqs, volts = _as_trace_lists(freqs, volts)
    kw = dict(fit_kw)
    kw.setdefault("model", "separable")
    if transit_fwhm is not None:
        kw["transit_fwhm"] = transit_fwhm
    raw = fit_condition(freqs, volts, T_C=T_C, law=law, s0=s0, **kw)

    gc = float(raw["gamma_coll"])
    sl = float(raw["sigma_laser"])
    tr = float(raw["transit_fwhm"])
    # A grid that clips the wings returns the grid width instead of the line width,
    # so the grid is sized from the fitted components.
    span = 12.0 * max(gc + sl + tr + s0, GAMMA_NAT_HZ / 1e6)
    nu = np.arange(-span, span, min(0.002, span / 20000.0))
    fwhm = total_fwhm_mhz(nu, gamma_coll=gc, sigma_laser_fwhm=sl,
                          transit_fwhm=tr, s0=s0)

    # Finite-difference propagation through the same construction, including
    # the fitted correlation. Analytic propagation is unavailable because the
    # width is read from the combined line and has no closed form.
    err = float("nan")
    gce, sle = raw.get("gamma_coll_err"), raw.get("sigma_laser_err")
    if gce is not None and sle is not None and np.isfinite(gce) and np.isfinite(sle):
        h_g, h_s = max(1e-4, 1e-3 * max(gc, 1e-3)), max(1e-4, 1e-3 * max(sl, 1e-3))
        d_g = (total_fwhm_mhz(nu, gamma_coll=gc + h_g, sigma_laser_fwhm=sl,
                              transit_fwhm=tr, s0=s0) - fwhm) / h_g
        d_s = (total_fwhm_mhz(nu, gamma_coll=gc, sigma_laser_fwhm=sl + h_s,
                              transit_fwhm=tr, s0=s0) - fwhm) / h_s
        rho = float(raw.get("corr_laser_coll") or 0.0)
        var = (d_g * gce) ** 2 + (d_s * sle) ** 2 + 2.0 * rho * d_g * gce * d_s * sle
        err = float(np.sqrt(var)) if var > 0 else float("nan")

    return LinewidthResult(
        fwhm_mhz=fwhm, fwhm_err_mhz=err,
        components={"gamma_coll_mhz": gc, "sigma_laser_fwhm_mhz": sl,
                    "transit_fwhm_mhz": tr, "gamma_nat_mhz": GAMMA_NAT_HZ / 1e6,
                    "s0_mhz": float(s0)},
        n_traces=int(raw.get("n_traces", len(freqs))),
        chi2_red=float(raw.get("chi2_red", float("nan"))),
        raw=raw)
