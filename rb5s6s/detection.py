"""Decay branch that the experiment collects, and the optical depth that follows from it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

__all__ = ["DetectionChannel", "CHANNEL_795_D1", "CHANNEL_780_D2",
           "CHANNEL_1300_CASCADE", "default_channel",
           "einstein_a_per_s", "ir_branching_5p12", "mean_5p_lifetime_s"]


@dataclass(frozen=True)
class DetectionChannel:
    """Decay branch collected by an apparatus."""

    name: str
    wavelength_nm: float
    trapped: bool
    sigma_cm2: Optional[float] = None
    note: str = ""

    def optical_depth_per_cm(self, T_C: float, isotope: int,
                             f_hf: float = 0.5) -> float:
        """Return the resonant optical depth per cm of cell for this channel."""
        if not self.trapped:
            return 0.0
        if self.sigma_cm2 is None:
            raise ValueError(
                f"channel {self.name!r} is trapped but carries no "
                "sigma_cm2. Supply the resonant cross-section for this "
                "line; this module provides one only for D1.")
        from .constants import ABUNDANCE_RB85, ABUNDANCE_RB87
        from .density import number_density_cm3
        if isotope not in (85, 87):
            raise ValueError(
                f"isotope={isotope} is neither 85 nor 87; the abundances "
                f"used here are those of rubidium.")
        ab = ABUNDANCE_RB85 if isotope == 85 else ABUNDANCE_RB87
        return f_hf * ab * number_density_cm3(T_C) * self.sigma_cm2


def _d1_sigma() -> float:
    from .constants import SIGMA_D1_CM2
    return SIGMA_D1_CM2


def _nm_from_terms(upper_cm: float, lower_cm: float) -> float:
    """Return the wavelength in nm from two term energies in inverse centimeters."""
    return 1.0e7 / (upper_cm - lower_cm)


def _levels():
    from .polarizability import E_5P12_CM, E_5P32_CM, E_6S_CM
    return E_5P12_CM, E_5P32_CM, E_6S_CM


_E_5P12, _E_5P32, _E_6S = _levels()

CHANNEL_795_D1 = DetectionChannel(
    name="795 nm (D1 leg)", wavelength_nm=_nm_from_terms(_E_5P12, 0.0),
    trapped=True, sigma_cm2=_d1_sigma(),
    note="the 2025 configuration; sigma from constants.SIGMA_D1_CM2, ENVELOPE")

CHANNEL_780_D2 = DetectionChannel(
    name="780 nm (D2 leg)", wavelength_nm=_nm_from_terms(_E_5P32, 0.0),
    trapped=True, sigma_cm2=None,
    note="no D2 cross-section is provided; supply one to use this channel")

CHANNEL_1300_CASCADE = DetectionChannel(
    name="1.3 um (6S->5P leg)",
    wavelength_nm=0.5 * (_nm_from_terms(_E_6S, _E_5P12)
                         + _nm_from_terms(_E_6S, _E_5P32)),
    trapped=False,
    note="Not trapped by the ground state, which is the trapping mechanism of the "
         "D lines, so the ground-state optical depth is zero by construction. "
         "The channel is resonant with 5P at the same cross-section as D1. The "
         "cost is nothing inside the beam, where "
         "both legs are inverted 4.8 and 5.3 to 1, and about 1.07 percent of "
         "the primary rate at 130 C from the halo outside it "
         "(results/trapping_channels.csv). Needs InGaAs")


def default_channel() -> DetectionChannel:
    """Return the channel on which the 2025 dataset was taken."""
    return CHANNEL_795_D1


def einstein_a_per_s(upper_cm: float, lower_cm: float, d_au: float) -> float:
    """Return the Einstein A coefficient of one electric-dipole leg from its energies and
    matrix element.
    """
    import math

    from . import constants as _C
    lam = 1e7 / (upper_cm - lower_cm) * 1e-9
    omega = 2.0 * math.pi * _C.C_M_PER_S / lam
    d = d_au * _C.E_CHARGE_C * _C.A0_M
    return float(omega ** 3 * d ** 2
                 / (3.0 * math.pi * _C.EPS0 * _C.HBAR_JS * _C.C_M_PER_S ** 3 * 2))


def ir_branching_5p12() -> float:
    """Return the fraction of 6S decays that take the 5P1/2 leg, about 0.3409."""
    from .polarizability import E_6S_CM, LINES_6S
    a12 = einstein_a_per_s(E_6S_CM, LINES_6S[0][0], LINES_6S[0][1])
    a32 = einstein_a_per_s(E_6S_CM, LINES_6S[1][0], LINES_6S[1][1])
    return float(a12 / (a12 + a32))


def mean_5p_lifetime_s() -> float:
    """Return the mean 5P lifetime of a 6S atom, weighted by the branching."""
    from . import constants as _C
    b12 = ir_branching_5p12()
    return float(b12 * _C.TAU_5P12_S + (1.0 - b12) * _C.TAU_5P32_S)
