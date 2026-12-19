"""Two-atom (cooperative) two-photon channels and the sublevel satellites they open.

A single atom cannot produce these satellites.
"""

from __future__ import annotations

import itertools
import math

from . import constants as _C

__all__ = ["pair_final_states", "TRANSFER_DEFECT_CM", "suppression_volume_m3",
           "amplitude_ratio", "rate_ratio", "satellite_mhz",
           "perturbative_floor_nm", "weisskopf_radius_nm", "GF_5S",
           "aligned_drive_weight", "four_photon_note", "IONIZATION_LIMIT_CM",
           "POWER_EXPONENT_TWO_PHOTON", "POWER_EXPONENT_FOUR_PHOTON",
           "satellite_width_contribution_mhz", "resolving_field_ut",
           "knob_table"]

# Rb I first ionization limit, NIST ASD. It is used only to show that four photons
# on one atom exceed it, so the four-photon question has no single-atom answer.
IONIZATION_LIMIT_CM = 33690.81

# CODATA values and the atomic unit of electric dipole moment.
_EA0 = _C.E_CHARGE_C * _C.A0_M   # C m, defined in constants.py
_EPS0 = _C.EPS0_F_PER_M          # F/m, defined in constants.py
_H = _C.H_PLANCK_JS              # J s
_HBAR = _C.HBAR_JS
_C_CM = _C.C_M_PER_S * 100.0     # cm/s, defined in constants.py
_MU_B_MHZ_PER_UT = _C.MU_B_J_PER_T / _H * 1e-6 / 1e6   # defined in constants.py

GF_5S = {("87Rb", 2): 0.5, ("87Rb", 1): -0.5,
         ("85Rb", 3): 1.0 / 3.0, ("85Rb", 2): -1.0 / 3.0}


def pair_final_states(limit: int = 8):
    """Return two-atom configurations ranked by their defect from the two-photon energy.

    Each row is (label, total_cm, defect_cm, defect_thz).
    """
    from .hyperpolarizability import LEVELS
    from .polarizability import E_6S_CM

    rows = []
    for a, b in itertools.combinations_with_replacement(sorted(LEVELS), 2):
        total = LEVELS[a][2] + LEVELS[b][2]
        if total == 0.0:
            continue
        defect = total - E_6S_CM
        rows.append((f"{a} + {b}", total, defect, defect * _C_CM * 1e-12))
    rows.sort(key=lambda r: abs(r[2]))
    return rows[:limit]


def _legs():
    """Return the two 5P fine-structure legs.

    Each leg holds the term energy and the two reduced matrix elements that the pair sum needs.
    """
    from .polarizability import LINES_5S, LINES_6S
    return ((LINES_5S[0][0], LINES_5S[0][1], LINES_6S[0][1]),
            (LINES_5S[1][0], LINES_5S[1][1], LINES_6S[1][1]))


def _transfer_defect_cm() -> float:
    """Return the energy of the lowest pair virtual state, |5P1/2, 5P1/2>, above the two-photon
    energy.
    """
    from .polarizability import LINES_5S, E_6S_CM
    return 2.0 * LINES_5S[0][0] - E_6S_CM


TRANSFER_DEFECT_CM = _transfer_defect_cm()


def _sum_ratio_au_per_cm() -> float:
    """S_pair / S_single, in atomic units of dipole squared per reciprocal centimeter."""
    from .polarizability import E_6S_CM
    hw = E_6S_CM / 2.0
    legs = _legs()
    s_single = sum(d5 * d6 / (e - hw) for e, d5, d6 in legs)
    s_pair = 0.0
    for e, d5, d6 in legs:
        for e2, d52, _ in legs:
            s_pair += (d5 * d6 / (e - hw)) * (d52 * d52 / (e + e2 - E_6S_CM))
    return s_pair / s_single


def suppression_volume_m3() -> float:
    """Return K, the volume with V_dd / Delta = K / R^3."""
    return (_sum_ratio_au_per_cm() * _EA0 * _EA0
            / (4.0 * math.pi * _EPS0 * _H * _C_CM))


def perturbative_floor_nm(ceiling: float = 0.1) -> float:
    """Return the separation at which V_dd / Delta reaches `ceiling`."""
    return (suppression_volume_m3() / ceiling) ** (1.0 / 3.0) * 1e9


def amplitude_ratio(sep_nm: float) -> float:
    """Return the cooperative amplitude relative to the single-atom one at separation `sep_nm`."""
    if sep_nm <= 0.0:
        raise ValueError("separation must be positive")
    return suppression_volume_m3() / (sep_nm * 1e-9) ** 3


def weisskopf_radius_nm(T_C: float = 130.0) -> float:
    """Return the radius at which the van der Waals phase shift over a thermal collision reaches
    one radian, (Delta_C6 / (hbar v))^(1/5).
    """
    from .vanderwaals import c6_5s5s, c6_5s6s, mean_relative_speed
    hartree_j = _C.HARTREE_J
    a0 = _C.A0_M
    delta_c6 = abs(c6_5s6s() - c6_5s5s()) * hartree_j * a0 ** 6
    v = mean_relative_speed(T_C + 273.15)
    return (delta_c6 / (_HBAR * v)) ** 0.2 * 1e9


def rate_ratio(T_C: float = 130.0, cutoff_nm: float | None = None) -> float:
    """Return the cooperative rate as a fraction of the single-atom two-photon rate.

    The rate is integrated over a uniform pair distribution outside `cutoff_nm`.
    """
    import numpy as np
    from .density import number_density_cm3

    if cutoff_nm is None:
        cutoff_nm = weisskopf_radius_nm(T_C)
    floor = perturbative_floor_nm()
    if cutoff_nm < floor:
        raise ValueError(
            f"cutoff {cutoff_nm:.2f} nm is inside the perturbative floor "
            f"{floor:.2f} nm, where V_dd/Delta exceeds 0.1 and this third-order "
            f"expression is an extrapolation")

    n_m3 = float(number_density_cm3(np.array([T_C]))[0]) * 1e6
    k = suppression_volume_m3()
    return 4.0 * math.pi * n_m3 * k * k / (3.0 * (cutoff_nm * 1e-9) ** 3)


def satellite_mhz(b_field_ut: float, pair_a: tuple, pair_b: tuple,
                  topology: str = "aligned", q: int = 1) -> float:
    """Return the position of the two-atom sublevel satellite, in MHz from the main line."""
    try:
        g_a, g_b = GF_5S[pair_a], GF_5S[pair_b]
    except KeyError as exc:
        raise KeyError(f"unknown (isotope, F) key {exc.args[0]!r}, "
                       f"known keys are {sorted(GF_5S)}") from None
    if topology == "aligned":
        net = g_a + g_b
    elif topology == "exchange":
        net = g_a - g_b
    else:
        raise ValueError("topology must be 'aligned' or 'exchange'")
    return q * net * _MU_B_MHZ_PER_UT * abs(b_field_ut)


def aligned_drive_weight(theta_deg: float) -> float:
    """Return the amplitude that linearly polarized light offers the aligned pair channel."""
    return math.sin(math.radians(theta_deg)) ** 2 / 2.0


POWER_EXPONENT_TWO_PHOTON = 0.0
"""Power exponent of the ratio of the two-photon pair channel to the line.

The pair channel absorbs the same two photons as the line, so both rates go as the square of
the intensity and the ratio is independent of power.
"""

POWER_EXPONENT_FOUR_PHOTON = 2.0
"""Power exponent of the ratio of the four-photon pair channel to the line.

The pair channel goes as the fourth power of the intensity, so its ratio to the line goes as
the square of the intensity.
"""


def satellite_width_contribution_mhz(b_field_ut: float, t_c: float = 130.0,
                                     pair_a: tuple = ("87Rb", 2),
                                     pair_b: tuple = ("87Rb", 2),
                                     topology: str = "aligned",
                                     fwhm_mhz: float = 5.37) -> float:
    """Return the contribution of the pair satellite to the measured width, in MHz."""
    s = satellite_mhz(b_field_ut, pair_a, pair_b, topology)
    f = rate_ratio(t_c)
    var = (fwhm_mhz / 2.3548) ** 2
    return fwhm_mhz * 0.5 * f * s * s / var


def resolving_field_ut(pair_a: tuple = ("87Rb", 2),
                       pair_b: tuple = ("87Rb", 2),
                       topology: str = "aligned",
                       fwhm_mhz: float = 5.37) -> float:
    """Return the field at which the satellite offset equals the line width.

    Above this field the satellite no longer adds to the width and appears as a separate
    feature.
    """
    per_ut = abs(satellite_mhz(1.0, pair_a, pair_b, topology))
    if per_ut == 0.0:
        raise ValueError("this pair and topology have no satellite to resolve")
    return fwhm_mhz / per_ut


def knob_table(t_c: float = 130.0, b_field_ut: float = 50.0) -> dict:
    """Return the pair channel as a function of the three experimental parameters."""
    import numpy as np
    from .density import number_density_cm3
    return {
        "rate_ratio": rate_ratio(t_c),
        "density_cm3": float(number_density_cm3(np.array([t_c]))[0]),
        "power_exponent_two_photon": POWER_EXPONENT_TWO_PHOTON,
        "power_exponent_four_photon": POWER_EXPONENT_FOUR_PHOTON,
        "satellite_mhz_per_ut": abs(satellite_mhz(1.0, ("87Rb", 2),
                                                  ("87Rb", 2), "aligned")),
        "satellite_mhz": satellite_mhz(b_field_ut, ("87Rb", 2),
                                       ("87Rb", 2), "aligned"),
        "width_contribution_mhz": satellite_width_contribution_mhz(
            b_field_ut, t_c),
        "resolving_field_ut": resolving_field_ut(),
    }


def four_photon_note() -> dict:
    """Return the properties of the four-photon pair channel to 6S + 6S."""
    from .polarizability import E_6S_CM
    photon_cm = E_6S_CM / 2.0
    return {
        "final_state": "6S + 6S",
        "resonant": True,
        "total_cm": 2.0 * E_6S_CM,
        "photons": 4,
        "single_atom_four_photon_cm": 4.0 * photon_cm,
        "ionization_limit_cm": IONIZATION_LIMIT_CM,
        "single_atom_excess_above_limit_cm": 4.0 * photon_cm - IONIZATION_LIMIT_CM,
        "single_atom_outcome": (
            "photoionized and not excited, so four photons on one atom "
            "cannot make a line and the question has only a pair answer"),
        "six_s_plus_one_photon_cm": E_6S_CM + photon_cm,
        "six_s_needs_two_photons_to_ionize": True,
        "correlated_rate_upper_bound": rate_ratio(),
        "correlated_bound_is_a_bound_not_a_rate": True,
        "why_not_new": (
            "the uncorrelated part is two independent single-atom events at "
            "the unshifted frequency, and the correlated part carries the same "
            "dipole-dipole suppression as the two-photon pair channel times "
            "the square of an already small excitation probability"),
    }
