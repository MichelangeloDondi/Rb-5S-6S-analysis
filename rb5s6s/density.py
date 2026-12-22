"""Number density of a saturated rubidium vapor."""

from __future__ import annotations

import math

from .constants import KB, TORR

#: log10(P / torr) of the liquid phase, from Alcock et al. (1984) as given by Steck, with its stated accuracy
ALCOCK = (2.881 + 4.312, 4040.0)
ALCOCK_ERROR = 0.05
#: log10(P / torr) = a - b / T + c T - d log10(T), from Nesmeyanov (1963)
NESMEYANOV = (15.88253, 4529.635, 0.00058663, 2.99138)


def vapor_pressure(temperature_C: float, law: str = "alcock") -> float:
    """Saturated vapor pressure in torr above liquid rubidium."""
    if temperature_C < 39.3:
        raise ValueError("the vapor-pressure laws used here hold above the melting point, 39.3 °C")
    T = temperature_C + 273.15
    if law == "alcock":
        a, b = ALCOCK
        return 10.0 ** (a - b / T)
    if law == "nesmeyanov":
        a, b, c, d = NESMEYANOV
        return 10.0 ** (a - b / T + c * T - d * math.log10(T))
    raise ValueError(f"unknown vapor-pressure law {law!r}")


def density(temperature_C: float, law: str = "alcock") -> float:
    """Atoms of both isotopes in units of 1e12 per cm^3."""
    pressure = vapor_pressure(temperature_C, law) * TORR
    return pressure / (KB * (temperature_C + 273.15)) * 1e-18


def relative_error(temperature_C: float = 130.0, thermometer_C: float = 2.0) -> float:
    """Relative error of the density, from the thermocouples and from the accuracy of the vapor-pressure law."""
    return math.hypot(density(temperature_C + thermometer_C) / density(temperature_C) - 1.0, ALCOCK_ERROR)
