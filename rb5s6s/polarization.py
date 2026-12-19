"""Effect of an imperfect polarization on this line: leakage into Delta m_F = +-1 components,
vector light shift spread and Zeeman satellites."""

from __future__ import annotations

import math

from . import constants as _K

__all__ = ["doppler_photon_split_hz", "rank_one_leak_rate",
           "hyperfine_mixing_rate", "HFS_SPLIT_5P_HZ",
           "vector_ratio", "vector_spread_mhz", "zeeman_satellite_mhz",
           "mismatch_intensity", "extra_width_mhz", "GF_S_HALF"]

# g_F for an S1/2 state is +-g_J/(2I+1) to the accuracy that matters here.
GF_S_HALF = {"87Rb": 0.5, "85Rb": 1.0 / 3.0}

MU_B_MHZ_PER_UT = _K.MU_B_J_PER_T / _K.H_PLANCK_JS * 1e-6 / 1e6   # defined in constants.py


HFS_SPLIT_5P_HZ = {"5P1/2": 814.5e6, "5P3/2": 496.6e6}


def hyperfine_mixing_rate() -> dict:
    """Single-atom Delta m_F = +-1 leakage amplitudes and rates, computed from the 5P hyperfine
    splittings and the one-photon detunings."""
    from .polarizability import LINES_5S, E_6S_CM
    hw = E_6S_CM / 2.0
    out = {}
    for name, (term, _, _) in zip(("5P1/2", "5P3/2"), LINES_5S[:2]):
        detuning_hz = (term - hw) * 2.99792458e10
        out[name] = HFS_SPLIT_5P_HZ[name] / detuning_hz
    dominant = out["5P1/2"] ** 2
    return {"amplitudes": out,
            "rate_dominant_leg": dominant,
            "rate": sum(a * a for a in out.values())}


def doppler_photon_split_hz(t_c: float = 130.0, isotope: str = "87Rb") -> float:
    """Atom-frame energy difference between the two absorbed photons, in Hz."""
    kb, c = _K.K_B_J_PER_K, _K.C_M_PER_S
    mass = {"87Rb": _K.M_RB87_KG, "85Rb": _K.M_RB85_KG}[isotope]
    from .polarizability import E_6S_CM
    nu = c / (1e7 / (E_6S_CM / 2.0) * 1e-9)
    return 2.0 * nu * math.sqrt(kb * (t_c + 273.15) / mass) / c


def rank_one_leak_rate(mismatch_deg: float, t_c: float = 130.0,
                       isotope: str = "87Rb") -> float:
    """Delta m_F = +-1 rate, as a fraction of the line.

    The rate is the square of the product of the two factors that a rank-one leak requires: the
    sine of the polarization mismatch angle and the Doppler photon energy split over the detuning.
    """
    from .polarizability import LINES_5S, E_6S_CM
    detuning_hz = (LINES_5S[0][0] - E_6S_CM / 2.0) * 2.99792458e10
    energy = doppler_photon_split_hz(t_c, isotope) / detuning_hz
    return (math.sin(math.radians(abs(mismatch_deg))) * energy) ** 2


def vector_ratio(lam_nm: float = _K.W0_REFERENCE_LAMBDA_NM) -> float:
    """|d alpha_vector / d alpha_scalar| between 5S and 6S at this wavelength."""
    from .polarizability import (LINES_5S, LINES_6S, CM_PER_HARTREE, E_6S_CM,
                                 alpha_5s, alpha_6s)
    w = 1.0 / (lam_nm * 1e-7) / CM_PER_HARTREE

    def vec(lines, e0):
        v = 0.0
        for i, (e_cm, d, _) in enumerate(lines):
            wn = (e_cm - e0) / CM_PER_HARTREE
            c = -1.0 if i % 2 == 0 else +0.5
            v += -(1.0 / 3.0) * c * d * d * w / (wn * wn - w * w)
        return v

    d_vec = vec(LINES_6S, E_6S_CM) - vec(LINES_5S, 0.0)
    d_sca = alpha_6s(lam_nm) - alpha_5s(lam_nm)
    return abs(d_vec / d_sca)


def vector_spread_mhz(s0_mhz: float, circular_degree: float,
                      lam_nm: float = _K.W0_REFERENCE_LAMBDA_NM) -> float:
    """Route 1: the m_F spread the vector light shift opens, in MHz."""
    return vector_ratio(lam_nm) * abs(circular_degree) * abs(s0_mhz)


def zeeman_satellite_mhz(isotope: str, b_field_ut: float) -> float:
    """Route 2: where a Delta m_F = +-1 component sits, in MHz from the line."""
    return GF_S_HALF[isotope] * MU_B_MHZ_PER_UT * abs(b_field_ut)


def mismatch_intensity(mismatch_deg: float) -> float:
    """Delta m_F = +-1 intensity produced by a polarization mismatch, relative to the scalar line.

    The antisymmetric part goes as the sine of the angle and the scalar part as its cosine, so
    the ratio is the tangent squared.
    """
    return math.tan(math.radians(abs(mismatch_deg))) ** 2


def extra_width_mhz(isotope: str, b_field_ut: float, mismatch_deg: float,
                    fwhm_mhz: float = 5.37) -> float:
    """Extra line width from route 2 (the Zeeman satellite), in MHz."""
    s = zeeman_satellite_mhz(isotope, b_field_ut)
    f = mismatch_intensity(mismatch_deg)
    var = (fwhm_mhz / 2.3548) ** 2
    return fwhm_mhz * 0.5 * f * s * s / var
