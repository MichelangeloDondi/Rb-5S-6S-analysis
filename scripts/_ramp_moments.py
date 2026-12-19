"""Moments of the light-shift distribution over the collected volume, with a saturated excitation weight.

Shared by `run_zeeman_depletion.py` and `run_trapping_channels.py`.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C  # noqa: E402
from rb5s6s._compat import trapezoid  # noqa: E402
from rb5s6s.constants import GAMMA_NAT_HZ, LAMBDA_LASER_M  # noqa: E402
from rb5s6s.hyperpolarizability import two_photon_rabi_hz  # noqa: E402
from rb5s6s.lineshape import RAMP_SIDE, stark_shift_S0_mhz  # noqa: E402

G_MHZ = GAMMA_NAT_HZ / 1e6


def rayleigh_range_m(w0_m: float) -> float:
    """Rayleigh range of a Gaussian beam of waist `w0_m` at the laser wavelength."""
    return math.pi * w0_m ** 2 / LAMBDA_LASER_M


def ramp_moments(w0_m: float, power_w: float, zc_m: float,
                 saturate: bool = True, n_u: int = 600, n_z: int = 601) -> dict:
    """Signal-weighted moments of the light shift over the collection region of half-length `zc_m`.

    The weight is the steady-state excited fraction s/2/(1+s) when `saturate` is True, and the
    weak-field value s/2 (proportional to the intensity squared) when it is False. The weak-field
    branch reproduces `lineshape.stark_ramp_axial_moments`.
    """
    z_r = rayleigh_range_m(w0_m)
    s0 = stark_shift_S0_mhz(power_w, w0_m, rho=C.RHO_RETRO)
    sat00 = 2.0 * (two_photon_rabi_hz(power_w, w0_m, C.RHO_RETRO) / 1e6 / G_MHZ) ** 2
    z = np.linspace(-zc_m, zc_m, n_z)
    u = np.linspace(0.0, 30.0, n_u)          # u = 2 r^2 / w(z)^2
    uu, zz = np.meshgrid(u, z / z_r, indexing="ij")
    frac = np.exp(-uu) / (1.0 + zz ** 2)     # I / I(0,0)
    shift = RAMP_SIDE * s0 * frac
    sat = sat00 * frac ** 2
    weight = (sat / 2.0) / (1.0 + sat) if saturate else sat / 2.0
    # dV = w0^2 (1 + zeta^2) du dz / 4; the factor w0^2 is kept so that signals at different waists compare
    dv = weight * w0_m ** 2 * (1.0 + zz ** 2)

    def integrate(field):
        return trapezoid(trapezoid(field, u, axis=0), z)

    norm = integrate(dv)
    m = [integrate(dv * shift ** k) / norm for k in (1, 2, 3)]
    var = m[1] - m[0] ** 2
    mu3 = m[2] - 3.0 * m[0] * m[1] + 2.0 * m[0] ** 3
    return {"s0": s0, "sat00": sat00, "sat_w": integrate(dv * sat) / norm,
            "mean": m[0], "var": var, "mu3": mu3,
            "g1": mu3 / var ** 1.5, "signal": norm,
            "zc_over_zr": zc_m / z_r}
