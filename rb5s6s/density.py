"""Rb vapor number density vs temperature."""

from __future__ import annotations

import numpy as np

from .constants import K_B_J_PER_K
from .constants import TORR_PA as TORR_TO_PA   # defined in constants.py as 101325/760

RB_MELT_C = 39.30  # C; below this the solid-phase correlation would be needed

# Vapor-pressure laws for the liquid phase. ESTABLISHED, each taken from its source as
# named in the docstring.
_ALCOCK = (2.881 + 4.312, 4040.0)                            # log10(P/torr) = a - b/T
_NESMEYANOV = (15.88253, 4529.635, 0.00058663, 2.99138)      # a - b/T + c*T - d*log10(T), torr
_STULL_SINKE = (9.545, 4132.0)                              # log10(P/Pa) = a - b/T

LAWS = ("alcock", "nesmeyanov", "stull_sinke")
DENSITY_LAW = "alcock"          # the central law; the other two are alternative model forms
ALCOCK_STATED_FRAC = 0.05       # Steck's stated uncertainty of the central law over 298-550 K. ESTABLISHED
RECORD_CELL_TEMPS_C = (70.0, 90.0, 110.0, 130.0)   # the temperatures of the temperature arm


def _law(law):
    law = DENSITY_LAW if law is None else str(law).lower()
    if law not in LAWS:
        raise ValueError(f"density law {law!r} is not one of {LAWS}")
    return law


def vapor_pressure_torr(T_C: np.ndarray, law: str | None = None) -> np.ndarray:
    """Return the saturated Rb vapor pressure (torr) at temperature T_C (deg C), liquid phase.

    `law` selects the correlation; the default is the central law, DENSITY_LAW.
    """
    T = np.asarray(T_C, float) + 273.15
    law = _law(law)
    if law == "alcock":
        a, b = _ALCOCK
        return 10.0 ** (a - b / T)
    if law == "nesmeyanov":
        a, b, c, d = _NESMEYANOV
        return 10.0 ** (a - b / T + c * T - d * np.log10(T))
    a, b = _STULL_SINKE
    return 10.0 ** (a - b / T) / TORR_TO_PA


def number_density_cm3(T_C: np.ndarray, law: str | None = None) -> np.ndarray:
    """Return the Rb vapor number density (cm^-3) at temperature T_C (deg C) for `law`."""
    T_C = np.asarray(T_C, float)
    if np.any(T_C < RB_MELT_C):
        raise ValueError(f"T below Rb melting point ({RB_MELT_C} C); "
                         "liquid vapor-pressure correlation invalid")
    T_K = T_C + 273.15
    P_pa = vapor_pressure_torr(T_C, law) * TORR_TO_PA
    N_m3 = P_pa / (K_B_J_PER_K * T_K)
    return N_m3 * 1e-6  # m^-3 -> cm^-3


def law_ratio(T_C, arm: str, central: str | None = None):
    """Return N_arm / N_central at T_C, the shift of the density scale between model forms."""
    return number_density_cm3(T_C, arm) / number_density_cm3(T_C, central)


def _arm_spread() -> float:
    """Return the largest |N_arm / N_central - 1| over the alternative laws at the cell
    temperatures of the temperature arm.
    """
    arms = [a for a in LAWS if a != DENSITY_LAW]
    return float(max(abs(float(law_ratio(t, a)) - 1.0) for a in arms for t in RECORD_CELL_TEMPS_C))


N_SCALE_FRAC_SYST = _arm_spread()


def dlnN_dT_per_K(T_C, law: str | None = None):
    """Return d ln N / dT (per kelvin) for `law`, analytically."""
    T = np.asarray(T_C, float) + 273.15
    law = _law(law)
    if law == "nesmeyanov":
        _a, b, c, d = _NESMEYANOV
        return np.log(10.0) * (b / T ** 2 + c) - d / T - 1.0 / T
    b = _ALCOCK[1] if law == "alcock" else _STULL_SINKE[1]
    return np.log(10.0) * b / T ** 2 - 1.0 / T


# Convenience scale for beta_self fits: density in units of 1e12 cm^-3, so
# beta_self comes out as MHz per 1e12 cm^-3 (a human-sized number).
N_UNIT_CM3 = 1e12


def density_units(T_C, law: str | None = None):
    """Return N(T) in units of 1e12 cm^-3, the density variable of the fit, for `law`."""
    return number_density_cm3(T_C, law) / N_UNIT_CM3


def d1_optical_depth_per_cm(T_C, isotope, f_hf=0.5):
    """Return the D1 (795 nm) resonant optical depth per cm for the detected cascade photon.

    tau/L = f_hf * abundance(isotope) * N(T) * sigma_D1.
    """
    from .constants import SIGMA_D1_CM2, ABUNDANCE_RB85, ABUNDANCE_RB87
    if isotope not in (85, 87):
        raise ValueError(
            f"isotope={isotope} is neither 85 nor 87; the natural "
            f"abundances used here are those of rubidium.")
    ab = ABUNDANCE_RB85 if isotope == 85 else ABUNDANCE_RB87
    return f_hf * ab * number_density_cm3(T_C) * SIGMA_D1_CM2
