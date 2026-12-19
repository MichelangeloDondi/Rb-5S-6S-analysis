"""Blackbody radiation as a limit on the campaign: how hot the cell may run."""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import constants as C

__all__ = [
    "Transition",
    "occupation",
    "einstein_a",
    "stimulated_rate",
    "RB_5S6S_SHIFT_HZ",
    "shift_hz",
    "t_max",
]

_H = C.H_PLANCK_JS
_C = C.C_M_PER_S
_KB = C.K_B_J_PER_K
_HBAR = C.HBAR_JS
_EPS0 = C.EPS0_F_PER_M
_E_C = C.E_CHARGE_C
_A0 = C.A0_M


@dataclass(frozen=True)
class Transition:
    """One radiative channel, defined by a label, a wavelength and a dipole."""

    label: str
    wavelength_m: float
    d_au: float

    def occupation(self, t_k: float) -> float:
        return occupation(self.wavelength_m, t_k)

    def einstein_a(self) -> float:
        return einstein_a(self.wavelength_m, self.d_au)

    def stimulated_rate(self, t_k: float) -> float:
        return stimulated_rate(self.wavelength_m, self.d_au, t_k)


def occupation(lam_m: float, t_k: float) -> float:
    """Return the Planck occupation number of one mode."""
    if t_k <= 0.0:
        raise ValueError(f"temperature must be positive: {t_k}")
    x = _H * _C / (lam_m * _KB * t_k)
    return 1.0 / math.expm1(x) if x < 700.0 else 0.0


def einstein_a(lam_m: float, d_au: float) -> float:
    """Return the spontaneous rate from a reduced dipole, per second."""
    omega = 2.0 * math.pi * _C / lam_m
    d = d_au * _E_C * _A0
    return omega ** 3 * d ** 2 / (3.0 * math.pi * _EPS0 * _HBAR * _C ** 3 * 2)


def stimulated_rate(lam_m: float, d_au: float, t_k: float) -> float:
    """Return the blackbody-driven rate on this channel: the spontaneous rate times nbar."""
    return einstein_a(lam_m, d_au) * occupation(lam_m, t_k)


RB_5S6S_SHIFT_HZ: dict[float, tuple[float, float]] = {
    343.15: (-79.9349, 0.3396),
    363.15: (-101.983, 0.4332),
    383.15: (-128.738, 0.5469),
    403.15: (-160.963, 0.6838),
}

_SHIFT_EXPONENT = 4.35
_SHIFT_ANCHOR_T = 403.15
_SHIFT_ANCHOR_HZ = 160.963
_SHIFT_ANCHOR_ERR = 0.6838
# The tabulated points span 343 to 403 K. Extrapolation is flagged because the
# exponent itself drifts across that span.
_FITTED_RANGE = (343.15, 403.15)


def shift_hz(t_k: float, with_error: bool = False):
    """Return the magnitude of the differential blackbody shift at ``t_k``, in Hz."""
    if t_k <= 0.0:
        raise ValueError(f"temperature must be positive: {t_k}")
    ts = sorted(RB_5S6S_SHIFT_HZ)
    if ts[0] <= t_k <= ts[-1]:
        hi = next(i for i, tt in enumerate(ts) if tt >= t_k)
        if ts[hi] == t_k:
            v, e = RB_5S6S_SHIFT_HZ[t_k]
            return (abs(v), e) if with_error else abs(v)
        t0, t1 = ts[hi - 1], ts[hi]
        (v0, e0), (v1, e1) = RB_5S6S_SHIFT_HZ[t0], RB_5S6S_SHIFT_HZ[t1]
        w = math.log(t_k / t0) / math.log(t1 / t0)
        value = abs(v0) * (abs(v1) / abs(v0)) ** w
        err = e0 * (e1 / e0) ** w
    else:
        scale = (t_k / _SHIFT_ANCHOR_T) ** _SHIFT_EXPONENT
        value, err = _SHIFT_ANCHOR_HZ * scale, _SHIFT_ANCHOR_ERR * scale
    return (value, err) if with_error else value


def is_extrapolated(t_k: float) -> bool:
    """Return True where ``shift_hz`` leaves the range its exponent was fitted on."""
    return not (_FITTED_RANGE[0] <= t_k <= _FITTED_RANGE[1])


_SHIFT_EXPONENT_LOW_T = 4.0


def shift_envelope_hz(t_k: float) -> tuple[float, float]:
    """Return (low, high) in Hz bracketing the differential blackbody shift at ``t_k``."""
    if t_k <= 0.0:
        raise ValueError(f"temperature must be positive: {t_k}")
    if not is_extrapolated(t_k):
        v, e = shift_hz(t_k, with_error=True)
        return (v - e, v + e)
    ends = sorted(_SHIFT_ANCHOR_HZ * (t_k / _SHIFT_ANCHOR_T) ** n
                  for n in (_SHIFT_EXPONENT, _SHIFT_EXPONENT_LOW_T))
    return (ends[0], ends[1])


def t_max(target_hz: float, corrected: bool = False) -> float:
    """Return the temperature in kelvin at which blackbody radiation enters the error budget."""
    if target_hz <= 0.0:
        raise ValueError(f"target precision must be positive: {target_hz}")
    anchor = _SHIFT_ANCHOR_ERR if corrected else _SHIFT_ANCHOR_HZ
    return _SHIFT_ANCHOR_T * (target_hz / anchor) ** (1.0 / _SHIFT_EXPONENT)
