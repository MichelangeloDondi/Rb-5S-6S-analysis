"""Cross-check of beta_self over a grid of model forms, waists and leave-one-out fits.

The result is limited by the density range of the temperature series. It is a check of the
primary fit and does not replace its value.
"""

from __future__ import annotations

import math
from typing import Callable, Dict, List, Optional

from .global_fit import fit_global
from .constants import W0_BAND_M, W0_CENTRAL_M, transit_fwhm_from_w0
from .config import TRANSIT_FWHM_ASSUMED_MHZ

# axes of the 2x2 model-form matrix
TRANSIT_KINDS = ("exp", "gaussian")       # Lehmann cusp | Voigt (no cusp)
SIGMA_SHARINGS = ("per_T", "per_block")   # Model A | Model B
PRIMARY = ("exp", "per_T")                # the primary model
# L-shaped model-form grid of three cells: the primary corner plus one step along each axis.
# It spans the transit kind (exp->gaussian) and the sigma sharing (per_T->per_block) at the cost
# of a single expensive per_block fit; the cell (gaussian, per_block) is omitted.
GRID_CELLS = (("exp", "per_T"), ("gaussian", "per_T"), ("exp", "per_block"))


def _gamma_l_weighted_mean_mhz() -> float:
    """Inverse-variance mean over the four peaks of the additional Lorentzian width in lorentzian_component.csv."""
    import csv
    from . import config as _C
    vals, errs, chain = {}, {}, None
    with (_C.RESULTS_DIR / "lorentzian_component.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            q, v = row.get("quantity"), row.get("value")
            if not v:
                continue
            if q in ("gamma_l_equiv", "gamma_l_equiv_err"):
                (vals if q == "gamma_l_equiv" else errs)[row["scope"]] = float(v)
            elif q == "gamma_l_weighted_mean" and row.get("scope") == "all":
                chain = float(v)
    if chain is None:
        raise ValueError("lorentzian_component.csv carries no all,gamma_l_weighted_mean row")
    w = {k: 1.0 / errs[k] ** 2 for k in vals if errs.get(k, 0.0) > 0.0}
    if len(w) < 4:
        raise ValueError(f"lorentzian_component.csv carries {len(w)} weighted components, not one per peak")
    members = sum(vals[k] * w[k] for k in w) / sum(w.values())
    if abs(members - chain) > 1e-4:
        raise ValueError(f"the mean row of lorentzian_component.csv gives {chain} MHz and its per-peak rows give "
                         f"{members:.6f}: the table is inconsistent")
    return round(chain, 3)


GAMMA_L_MEASURED_MHZ = _gamma_l_weighted_mean_mhz()
KERNEL_CELL = ("exp", "per_T", GAMMA_L_MEASURED_MHZ)
W0_BAND_UM = (W0_BAND_M[1] * 1e6, W0_CENTRAL_M * 1e6, W0_BAND_M[0] * 1e6)
W0_BAND_MHZ = tuple(round(transit_fwhm_from_w0(w * 1e-6, 110.0), 3) for w in W0_BAND_UM)


def fitter_band_m(m2: float = 1.0) -> tuple:
    """Waist band (low, high) in meters for the fit, with the lower edge raised to the focus floor
    that the beam clipping sets for the beam quality factor `m2`."""
    from .beam_field import ClippedBeam
    floor = ClippedBeam.focus_floor_m(m2=float(m2))
    lo = max(W0_BAND_M[0], math.floor(floor * 1e8) / 1e8 + 1e-8)
    return (lo, W0_BAND_M[1])


def _fit(blocks, transit_kind, sigma_sharing, transit_ref, T_ref_C,
         gamma_l: float = 0.0, *, model: str = "joint", w0_m: Optional[float] = None,
         m2: float = 1.0, beam_factory: Optional[Callable[[float], object]] = None):
    """Fit one cell of the model-form grid with `fit_global` and return its result."""
    kw = {} if w0_m is None else {"w0_m": w0_m}
    if beam_factory is not None:
        kw["beam_factory"] = beam_factory
    return fit_global(blocks, transit_ref_mhz=transit_ref, T_ref_C=T_ref_C,
                      transit_kind=transit_kind, sigma_sharing=sigma_sharing,
                      gamma_l=gamma_l, model=model, m2=m2, **kw)


def lever_crosscheck_beta(blocks: List[Dict], *,
                    transit_ref_mhz: float = TRANSIT_FWHM_ASSUMED_MHZ,
                    T_ref_C: float = 110.0, do_w0_band: bool = True,
                    do_loo: bool = True, model: str = "joint",
                    w0_m: Optional[float] = None, m2: float = 1.0,
                    beam_factory: Optional[Callable[[float], object]] = None) -> Dict:
    """Run the lever cross-check for beta_self over `blocks`."""
    isos = sorted({b["isotope"] for b in blocks})

    grid = {cell: _fit(blocks, cell[0], cell[1], transit_ref_mhz, T_ref_C, model=model,
                       w0_m=w0_m, m2=m2)
            for cell in GRID_CELLS}
    prim = grid[PRIMARY]
    primary = {iso: prim["beta_by_isotope"][iso] for iso in isos}
    err_stat = {iso: prim["beta_err_by_isotope"][iso] for iso in isos}

    # Model-form spread over the evaluated cells, and each axis alone, to show which modeling
    # choice dominates (in practice the transit).
    modelform, transit_axis, sharing_axis = {}, {}, {}
    for iso in isos:
        allv = [grid[cell]["beta_by_isotope"][iso] for cell in GRID_CELLS]
        modelform[iso] = max(allv) - min(allv)
        transit_axis[iso] = abs(grid[("exp", "per_T")]["beta_by_isotope"][iso]
                                - grid[("gaussian", "per_T")]["beta_by_isotope"][iso])
        sharing_axis[iso] = abs(grid[("exp", "per_T")]["beta_by_isotope"][iso]
                                - grid[("exp", "per_block")]["beta_by_isotope"][iso])

    kern = _fit(blocks, KERNEL_CELL[0], KERNEL_CELL[1], transit_ref_mhz,
                T_ref_C, KERNEL_CELL[2], model=model, w0_m=w0_m, m2=m2)
    kernel_axis = {iso: abs(prim["beta_by_isotope"][iso]
                            - kern["beta_by_isotope"][iso]) for iso in isos}

    # Beam-clipping axis. It is optional: zero without a beam factory or under
    # model="separable", where the beam is not part of the fitted line.
    err_beam_clip = {iso: 0.0 for iso in isos}
    beam_clip_beta: Optional[Dict] = None
    if model == "joint" and beam_factory is not None:
        clip = _fit(blocks, *PRIMARY, transit_ref_mhz, T_ref_C, model=model, w0_m=w0_m, m2=m2,
                    beam_factory=beam_factory)
        err_beam_clip = {iso: abs(prim["beta_by_isotope"][iso] - clip["beta_by_isotope"][iso])
                         for iso in isos}
        beam_clip_beta = {iso: (clip["beta_by_isotope"][iso], clip["beta_err_by_isotope"][iso])
                          for iso in isos}

    w0_range = {}
    w0_points_um = None
    if do_w0_band:
        band = {iso: [] for iso in isos}
        if model == "joint":
            center_w0 = W0_CENTRAL_M if w0_m is None else float(w0_m)
            band_lo, band_hi = fitter_band_m(m2)
            w0_points_um = (band_lo * 1e6, center_w0 * 1e6, band_hi * 1e6)
            for w0_pt in (band_lo, center_w0, band_hi):
                f = _fit(blocks, *PRIMARY, transit_ref_mhz, T_ref_C, model=model, w0_m=w0_pt,
                        m2=m2)
                for iso in isos:
                    band[iso].append(f["beta_by_isotope"][iso])
        else:
            for tr in W0_BAND_MHZ:
                f = _fit(blocks, *PRIMARY, tr, T_ref_C, model=model, w0_m=w0_m, m2=m2)
                for iso in isos:
                    band[iso].append(f["beta_by_isotope"][iso])
        w0_range = {iso: (min(band[iso]), max(band[iso])) for iso in isos}

    def _loo(field, fmt, detail=None):
        out = {iso: (0.0, "") for iso in isos}
        for val in sorted({b[field] for b in blocks}):
            sub = [b for b in blocks if b[field] != val]
            if len({b["isotope"] for b in sub}) < len(isos):
                continue
            try:
                f = _fit(sub, *PRIMARY, transit_ref_mhz, T_ref_C, model=model, w0_m=w0_m, m2=m2)
            except (RuntimeError, ValueError):
                continue
            if detail is not None:
                detail[fmt(val)] = {
                    "beta": {iso: f["beta_by_isotope"].get(iso) for iso in isos},
                    "sigma_laser_by_T": dict(f.get("sigma_laser_by_T", {})),
                }
            for iso in isos:
                if iso not in f["beta_by_isotope"]:
                    continue
                dd = abs(f["beta_by_isotope"][iso] - primary[iso])
                if dd > out[iso][0]:
                    out[iso] = (dd, fmt(val))
        return out

    loo_peak_detail: Dict = {}
    loo_peak = (_loo("peak", lambda v: f"peak {v}", detail=loo_peak_detail)
                if do_loo else {iso: (0.0, "") for iso in isos})
    loo_temp = _loo("T_C", lambda v: f"{v:.0f} C") if do_loo else {iso: (0.0, "") for iso in isos}

    return {
        "isotopes": isos,
        "primary": PRIMARY,
        "beta_primary": primary,
        "err_statistical": err_stat,
        "err_modelform": modelform,       # grid max-min
        "err_transit": transit_axis,      # transit axis alone, exactly 0.0 under model="joint"
                                          # (there the transit is the width of the joint table, not
                                          # a kernel choice); large only for model="separable"
        "err_sharing": sharing_axis,      # sigma-sharing axis alone
        "err_kernel": kernel_axis,        # the extra homogeneous component, alone
        "err_beam_clip": err_beam_clip,   # axis of the joint line: default beam vs
                                          # `beam_factory`'s (e.g. a ClippedBeam), 0.0 unless the
                                          # caller supplies one under model="joint"
        "beam_clip_beta": beam_clip_beta,  # (beta, err) per isotope under beam_factory, or None
        "kernel_cell": KERNEL_CELL,
        "kernel_beta": {iso: (kern["beta_by_isotope"][iso],
                              kern["beta_err_by_isotope"][iso]) for iso in isos},
        "kernel_params_at_bound": kern["params_at_bound"],
        "kernel_chi2_red": kern["chi2_red"],
        "kernel_chi2_whitened": kern["chi2_whitened"],
        "primary_chi2_whitened": prim["chi2_whitened"],
        "w0_band": w0_range,              # (lo, hi) beta over w0_m (model="joint") or transit_ref
                                          # (model="separable"); the waist axis of the joint
                                          # line, constants.W0_BAND_M
        "w0_band_points_um": w0_points_um,  # waists of the joint scan (lowest at the bore floor),
                                          # None under model="separable"
        "loo_peak": loo_peak,             # (largest |dbeta|, which peak): robustness
        "loo_peak_detail": loo_peak_detail,  # per-drop {beta, sigma_laser_by_T}
        "loo_temp": loo_temp,             # (largest |dbeta|, which T): lever arm
        "grid": {f"{tk}|{sh}":
                 {iso: (grid[(tk, sh)]["beta_by_isotope"][iso],
                        grid[(tk, sh)]["beta_err_by_isotope"][iso]) for iso in isos}
                 for (tk, sh) in GRID_CELLS},
        "chi2_red": {f"{tk}|{sh}": grid[(tk, sh)]["chi2_red"]
                     for (tk, sh) in GRID_CELLS},
        "n_traces": prim["n_traces"], "model": model,
    }
