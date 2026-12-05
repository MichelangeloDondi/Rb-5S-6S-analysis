"""Transit-broadening lineshape by Monte-Carlo."""

from __future__ import annotations

import numpy as np

from . import config as C
from .constants import (K_B_J_PER_K, M_RB87_KG, M_RB85_KG, LAMBDA_LASER_M,
                        W0_CENTRAL_M)


def _sigma_v(T_C: float, isotope: int, mass_kg: float | None = None) -> float:
    """1D Maxwell-Boltzmann speed scale sqrt(kT/m) (m/s)."""
    m = mass_kg if mass_kg is not None else (M_RB87_KG if isotope == 87 else M_RB85_KG)
    return float(np.sqrt(K_B_J_PER_K * (T_C + 273.15) / m))


def transit_lineshape_mc(nu_mhz: np.ndarray, *, w0_m: float = W0_CENTRAL_M,
                         T_C: float = 110.0, isotope: int = 87,
                         mass_kg: float | None = None,
                         z_half_range_m: float = 6e-3,
                         collection_sigma_z_m: float | None = None,
                         b_cut: float = 3.0, n_atoms: int = 200_000,
                         seed: int = None) -> np.ndarray:
    """Area-normalized transit lineshape on the TRANSITION axis (nu in MHz)."""
    rng = np.random.default_rng(C.RNG_SEED if seed is None else seed)
    sv = _sigma_v(T_C, isotope, mass_kg)
    zR = np.pi * w0_m ** 2 / LAMBDA_LASER_M

    z0 = rng.uniform(-z_half_range_m, z_half_range_m, n_atoms)
    w = w0_m * np.sqrt(1.0 + (z0 / zR) ** 2)
    # impact parameter uniform in AREA within b_cut*w (uniform gas density)
    b = b_cut * w * np.sqrt(rng.uniform(0.0, 1.0, n_atoms))
    # transverse speed: 2D Maxwell-Boltzmann -> Rayleigh(sigma_v)
    v_perp = sv * np.sqrt(-2.0 * np.log(rng.uniform(1e-12, 1.0, n_atoms)))

    I_pk = (w0_m / w) ** 2 * np.exp(-2.0 * b ** 2 / w ** 2)
    amp = I_pk ** 2 * (np.pi * w ** 2 / (2.0 * v_perp ** 2)) * v_perp * (w ** 2)
    if collection_sigma_z_m is not None:
        amp = amp * np.exp(-0.5 * (z0 / collection_sigma_z_m) ** 2)
    kcoef = (w ** 2) / (4.0 * v_perp ** 2)      # exponent = (2 pi nu_Hz)^2 * kcoef

    nu_hz = np.asarray(nu_mhz, float) * 1e6
    L = np.empty_like(nu_hz)
    two_pi2 = (2.0 * np.pi) ** 2
    for i, f in enumerate(nu_hz):
        L[i] = np.sum(amp * np.exp(-two_pi2 * f * f * kcoef))
    from ._compat import trapezoid
    area = trapezoid(L, nu_mhz)
    return L / area if area > 0 else L


def transit_added_fwhm_mc(gamma_nat_mhz: float = None, **kw) -> float:
    """The PHYSICAL transit metric: how much the transit kernel broadens the observable line,
    i.e. FWHM(natural (X) transit) - FWHM(natural).
    """
    from .lineshape import lorentzian
    from .constants import GAMMA_NAT_HZ
    gnat = GAMMA_NAT_HZ / 1e6 if gamma_nat_mhz is None else gamma_nat_mhz
    nu = np.arange(-30.0, 30.0, 0.01)
    dnu = nu[1] - nu[0]
    Lt = transit_lineshape_mc(nu, **kw)
    tot = np.convolve(Lt, lorentzian(nu, gnat), "same") * dnu
    ypk = float(tot.max())
    above = np.where(tot >= 0.5 * ypk)[0]
    lo, hi = int(above[0]), int(above[-1])

    def cross(i, j):
        y1, y2 = float(tot[i]), float(tot[j])
        if y2 == y1:
            return float(nu[i])
        return float(nu[i]) + (0.5 * ypk - y1) * (float(nu[j]) - float(nu[i])) / (y2 - y1)

    left = cross(lo - 1, lo) if lo > 0 else float(nu[lo])
    right = cross(hi, hi + 1) if hi + 1 < len(nu) else float(nu[hi])
    return (right - left) - gnat
