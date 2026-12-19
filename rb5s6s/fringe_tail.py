"""Monte Carlo of the fringe tail of the AC-Stark ramp in a standing wave."""

from __future__ import annotations

from math import erf, pi, sqrt
from typing import Dict, Optional

import numpy as np

from . import config as C
from .constants import K_B_J_PER_K, LAMBDA_LASER_M, M_RB87_KG
from .lineshape import RAMP_SIDE

if RAMP_SIDE != +1.0:
    raise ImportError("fringe_tail mirrors its red-side sampling to the blue support; "
                      "lineshape.RAMP_SIDE is no longer +1, so the mirror must be rewritten")

_K_WAVE = 2.0 * pi / LAMBDA_LASER_M          # laser wavenumber (rad/m)

COHERENCE_TRANSIT = "transit"
"""Transit-limited end of the coherence bracket, tau_c -> inf.

The atom stays coherent for the whole crossing and the fringe survives as far as the axial
speed allows.
"""


def _inv_two_tau_squared(coherence_s) -> float:
    """Return the 1/(2 tau_c^2) contribution of a named end of the coherence bracket."""
    if isinstance(coherence_s, str):
        if coherence_s == COHERENCE_TRANSIT:
            return 0.0
        raise ValueError(f"coherence_s: unknown end {coherence_s!r}; "
                         f"{COHERENCE_TRANSIT!r} or a coherence window in seconds")
    if coherence_s is None:
        raise ValueError("coherence_s is required and names the end of the "
                         "coherence bracket: COHERENCE_TRANSIT for the "
                         "transit-limited cap, or a window in seconds such as "
                         "constants.TAU_6S_S. None is not accepted, so that the "
                         "value passed on states which end was taken")
    tau = float(coherence_s)
    if not np.isfinite(tau) or tau <= 0.0:
        raise ValueError(f"coherence_s must be positive and finite, got {tau!r}")
    return 1.0 / (2.0 * tau ** 2)


def _sigma_v1d(T_C: float, mass_kg: float = M_RB87_KG) -> float:
    """Return the one-dimensional Maxwell-Boltzmann speed scale sqrt(k T / m) in m/s."""
    return float(sqrt(K_B_J_PER_K * (T_C + 273.15) / mass_kg))


def _power_sums(s: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Return the weighted power sums [sum w, sum w s, sum w s^2, sum w s^3] for pooling."""
    return np.array([w.sum(), (w * s).sum(), (w * s * s).sum(),
                     (w * s ** 3).sum()])


def _moments_from_sums(p: np.ndarray) -> tuple:
    """Return the mean, variance, third central moment and standardized skew.

    They are computed from pooled weighted power sums; pooling is exact and equivalent to one
    large draw.
    """
    m1 = p[1] / p[0]
    m2 = p[2] / p[0]
    m3 = p[3] / p[0]
    var = m2 - m1 ** 2
    mu3 = m3 - 3.0 * m1 * m2 + 2.0 * m1 ** 3
    skew = mu3 / var ** 1.5 if var > 0 else 0.0
    return float(m1), float(var), float(mu3), float(skew)


def _one_block(w0_m: float, s0_mhz: float, rho: float, T_C: float,
               inv2tau: float, contrast: float, n_atoms: int,
               b_cut: float, rng: np.random.Generator,
               x_edges: Optional[np.ndarray] = None) -> Dict:
    """Sample one independent block.

    Returns its pooled power sums (with and without the fringe), the fringe-resolved weight,
    the fringe-variance weight and the total weight, plus the change of skew within the block
    for the Monte Carlo error estimate.
    """
    sv = _sigma_v1d(T_C)
    vx = rng.normal(0.0, sv, n_atoms)
    vy = rng.normal(0.0, sv, n_atoms)
    vz = rng.normal(0.0, sv, n_atoms)
    v_perp = np.maximum(np.hypot(vx, vy), 1e-6)

    b = b_cut * w0_m * np.sqrt(rng.uniform(0.0, 1.0, n_atoms))
    u0 = np.exp(-2.0 * b ** 2 / w0_m ** 2)
    theta0 = rng.uniform(0.0, 2.0 * pi, n_atoms)

    a_num = 6.0 * v_perp ** 2 / w0_m ** 2 + inv2tau
    a_den = 4.0 * v_perp ** 2 / w0_m ** 2 + inv2tau
    kappa_path = np.sqrt(a_den / a_num)
    F = np.exp(-_K_WAVE ** 2 * vz ** 2 / a_num)

    s_env = -s0_mhz * u0 * kappa_path                   # the wedge sampled red-side, mirrored at output
    s_signed = s_env * (1.0 + contrast * np.cos(theta0) * F)
    W = u0 ** 2                                         # flux x integrated rate

    p_f = _power_sums(s_signed, W)
    p_n = _power_sums(s_env, W)
    _, var_f, mu3_f, skew_f = _moments_from_sums(p_f)
    _, var_n, mu3_n, skew_n = _moments_from_sums(p_n)
    w_tot_blk = float(W.sum())
    w_res_blk = float(W[F > 0.5].sum())
    return {
        "p_f": p_f, "p_n": p_n,
        "w_tot": w_tot_blk,
        "w_resolved": w_res_blk,
        "w_fvar": float((W * 0.5 * (contrast * F) ** 2).sum()),
        "w_kappa": float((W * kappa_path).sum()),
        "block_d_skew": skew_f - skew_n,
        "block_d_mu3": mu3_f - mu3_n,
        "block_excess_var_frac": (var_f - var_n) / var_f if var_f > 0 else 0.0,
        "block_frac_resolved": w_res_blk / w_tot_blk if w_tot_blk > 0 else 0.0,
        "sigma_v": sv,
        "hist": (np.histogram(s_signed / s0_mhz, bins=x_edges, weights=W)[0]
                 if x_edges is not None else None),
    }


def fringe_tail_mc(*, w0_m: float, s0_mhz: float, rho: float = 1.0,
                   T_C: float = 130.0, coherence_s: Optional[float] = None,
                   n_atoms: int = 300_000, n_blocks: int = 1, b_cut: float = 3.0,
                   seed: int = None) -> Dict:
    """Sample the 3D Maxwell-Boltzmann and fringe-phase ensemble.

    Returns the imprint of the fringe tail on the signal-weighted distribution of the
    effective shift.
    """
    rng = np.random.default_rng(C.RNG_SEED if seed is None else seed)
    inv2tau = 0.0 if coherence_s is None else 1.0 / (2.0 * coherence_s ** 2)
    contrast = 2.0 * sqrt(rho) / (1.0 + rho)

    p_f = np.zeros(4)
    p_n = np.zeros(4)
    w_tot = w_res = w_fvar = w_kappa = 0.0
    block_dskew, block_dmu3, block_evf, block_fres = [], [], [], []
    sv = _sigma_v1d(T_C)
    for _ in range(n_blocks):
        blk = _one_block(w0_m, s0_mhz, rho, T_C, inv2tau, contrast,
                         n_atoms, b_cut, rng)
        p_f += blk["p_f"]
        p_n += blk["p_n"]
        w_tot += blk["w_tot"]
        w_res += blk["w_resolved"]
        w_fvar += blk["w_fvar"]
        w_kappa += blk["w_kappa"]
        block_dskew.append(blk["block_d_skew"])
        block_dmu3.append(blk["block_d_mu3"])
        block_evf.append(blk["block_excess_var_frac"])
        block_fres.append(blk["block_frac_resolved"])

    mean, var, mu3, skew = _moments_from_sums(p_f)
    mean_n, var_n, mu3_n, skew_n = _moments_from_sums(p_n)

    def _mc_err(vals):
        v = np.array(vals)
        return float(v.std(ddof=1) / sqrt(n_blocks)) if n_blocks > 1 else 0.0

    d_skew_mc_err = _mc_err(block_dskew)
    d_mu3_mc_err = _mc_err(block_dmu3)
    excess_var_frac_mc_err = _mc_err(block_evf)
    frac_resolved_mc_err = _mc_err(block_fres)

    vbar = sqrt(pi / 2.0) * sv
    t_window = w0_m / vbar if coherence_s is None else coherence_s
    vz_thr = (LAMBDA_LASER_M / 2.0) / t_window
    window_frac = float(erf(vz_thr / (sqrt(2.0) * sv)))

    return {
        "w0_um": w0_m * 1e6, "s0_mhz": s0_mhz, "rho": rho, "T_C": T_C,
        "coherence_ns": (np.inf if coherence_s is None else coherence_s * 1e9),
        "sigma_v": sv, "t_window_ns": t_window * 1e9, "vz_thr": vz_thr,
        "n_atoms": n_atoms, "n_blocks": n_blocks,
        "mean_over_s0": -mean / s0_mhz, "mean_nofringe_over_s0": -mean_n / s0_mhz,
        "kappa_path": w_kappa / w_tot,
        "var": var, "var_nofringe": var_n,
        "excess_var_frac": (var - var_n) / var if var > 0 else 0.0,
        "f_res_var": w_fvar / w_tot,
        "mu3": -mu3, "mu3_nofringe": -mu3_n, "d_mu3": -(mu3 - mu3_n),
        "d_mu3_mc_err": d_mu3_mc_err,
        "skew": -skew, "skew_nofringe": -skew_n, "d_skew": -(skew - skew_n),
        "d_skew_mc_err": d_skew_mc_err,
        "excess_var_frac_mc_err": excess_var_frac_mc_err,
        "frac_resolved": w_res / w_tot,
        "frac_resolved_mc_err": frac_resolved_mc_err,
        "window_frac": window_frac,
    }


def fringe_shift_density(*, w0_m: float, coherence_s, rho: float = 1.0,
                         T_C: float = 130.0,
                         n_atoms: int = 300_000, n_blocks: int = 1,
                         b_cut: float = 3.0, seed: int = None,
                         n_bins: int = 800) -> Dict:
    """Return the signal-weighted density of the effective shift with the fringe, and its raw
    moments.
    """
    rng = np.random.default_rng(C.RNG_SEED if seed is None else seed)
    inv2tau = _inv_two_tau_squared(coherence_s)
    contrast = 2.0 * sqrt(rho) / (1.0 + rho)
    edges = np.linspace(-2.0, 0.0, n_bins + 1)
    hist = np.zeros(n_bins)
    p_f = np.zeros(4)
    w_tot = w_kappa = 0.0
    for _ in range(n_blocks):
        blk = _one_block(w0_m, 1.0, rho, T_C, inv2tau, contrast, n_atoms,
                         b_cut, rng, x_edges=edges)
        hist += blk["hist"]
        p_f += blk["p_f"]
        w_tot += blk["w_tot"]
        w_kappa += blk["w_kappa"]
    kappa_bar = w_kappa / w_tot
    mean_raw, var_raw, mu3_raw, _ = _moments_from_sums(p_f)
    centers = 0.5 * (edges[:-1] + edges[1:]) / kappa_bar
    dx = (edges[1] - edges[0]) / kappa_bar
    density = hist / hist.sum() / dx
    centers = -centers[::-1]
    density = density[::-1]
    return {
        "x_grid": centers, "density": density, "kappa_bar": float(kappa_bar),
        "mean_raw": float(-mean_raw), "var_raw": float(var_raw),
        "mu3_raw": float(-mu3_raw),
        "w0_um": w0_m * 1e6, "rho": rho, "T_C": T_C, "contrast": contrast,
        "n_atoms": n_atoms, "n_blocks": n_blocks, "n_bins": n_bins,
    }
