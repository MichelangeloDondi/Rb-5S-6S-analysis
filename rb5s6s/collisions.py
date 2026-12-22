"""Self-broadening of the 5S -> 6S line from the theory of impact broadening.

Two atoms at the distance R attract each other with the van der Waals energy -C6 / R^6. The collisions broaden the
line in proportion to the density and to the 2/5 power of the difference of C6 between the pairs 5S+6S and 5S+5S. The
rate of 5S -> 7S has been measured (Zameroski et al. 2014), so the theory is needed only for the ratio of the two
rates, in which the absolute scale of the impact formula cancels.
"""

from __future__ import annotations

import itertools
import math

import numpy as np

from .constants import A0, CM_PER_HARTREE, E_6S_CM, HARTREE, HBAR, KB, MASS, TORR
from .density import ALCOCK
from .polarizability import ELEMENTS, P_LEVELS

E_7S_CM = 26_311.437
#: <7S||d||nP1/2> and <7S||d||nP3/2> in atomic units (Safronova et al. 2004)
ELEMENTS_7S = {5: (0.954, 1.352), 6: (9.189, 13.353), 7: (16.844, 23.587), 8: (1.865, 2.833)}

MEASURED_7S = (129.0, 13.0)  # kHz per mTorr, 5S -> 7S, with the total uncertainty
MEASURED_7S_RANGE_K = (353.0, 438.0)  # temperatures of that measurement
C6_GROUND_LITERATURE = 4691.0  # a.u. (Derevianko et al. 1999), for the check of the sum over states


def _lines(state: str) -> list[tuple[float, float]]:
    """(energy above the ground state in a.u., reduced dipole element) of the transitions of a state up to 8P or 12P."""
    elements = ELEMENTS_7S if state == "7S" else {n: tuple(d for d, _ in pair) for n, pair in ELEMENTS[state].items()}
    return [(e / CM_PER_HARTREE, d) for n, pair in elements.items() for e, d in zip(P_LEVELS[n], pair)]


LEVEL = {"5S": 0.0, "6S": E_6S_CM / CM_PER_HARTREE, "7S": E_7S_CM / CM_PER_HARTREE}


def c6(state: str) -> float:
    """Van der Waals coefficient of an atom in 5S and an atom in `state`, in atomic units."""
    return sum((da * db) ** 2 / (ea + eb - LEVEL[state]) for ea, da in _lines("5S") for eb, db in _lines(state)) / 6.0


def c6_exchange(state: str) -> float:
    """The part of C6 in which the two atoms exchange the excitation.

    The products of dipole elements enter with their signs. The signs are those for which the sum rule
    sum_n (2 E_n - E_state) d_n(5S) d_n(state) = 0 holds best.
    """
    ground, excited = dict(_lines("5S")), dict(_lines(state))
    pairs = [
        [e / CM_PER_HARTREE for e in P_LEVELS[n]] for n in sorted(ELEMENTS_7S if state == "7S" else ELEMENTS[state])
    ]

    def rule(signs):
        return abs(
            sum(s * (2.0 * e - LEVEL[state]) * ground[e] * excited[e] for s, pair in zip(signs, pairs) for e in pair)
        )

    signs = min(((1, *rest) for rest in itertools.product((1, -1), repeat=len(pairs) - 1)), key=rule)
    products = [(e, s * ground[e] * excited[e]) for s, pair in zip(signs, pairs) for e in pair]
    return sum(pa * pb / (ea + eb - LEVEL[state]) for ea, pa in products for eb, pb in products) / 6.0


def exchange_factor(state: str) -> float:
    """Change of the impact width by the exchange, which splits C6 into two branches of equal weight."""
    f = abs(c6_exchange(state) / (c6(state) - c6("5S")))
    return 0.5 * ((1.0 + f) ** 0.4 + (1.0 - f) ** 0.4)


def impact_width(delta_c6: float, temperature_K: float) -> float:
    """FWHM in kHz per 1e12 atoms per cm^3 for the difference of C6 between the two states (Lindholm, Foley)."""
    prefactor = 4.0 * math.pi * -math.gamma(-0.4) * math.cos(0.2 * math.pi) / 5.0 * (3.0 * math.pi / 8.0) ** 0.4
    speed = math.sqrt(8.0 * KB * temperature_K / (math.pi * 0.5 * MASS[87]))
    average = 2.0 * math.gamma(1.8) / math.sqrt(math.pi) / (4.0 / math.pi) ** 0.3  # <v^(3/5)> / <v>^(3/5)
    return prefactor * (delta_c6 * HARTREE * A0**6 / HBAR) ** 0.4 * average * speed**0.6 * 1e18 / (2.0 * math.pi) * 1e-3


def _measurement_temperature(weighting: int) -> float:
    """Temperature that represents the slope of width against pressure measured by Zameroski et al.

    The rate was measured per pressure. Its conversion to a rate per density needs a temperature, which depends on how
    the points of the fit are weighted: equally, or by the inverse square of the pressure.
    """
    t = np.linspace(*MEASURED_7S_RANGE_K, 601)
    pressure = 10.0 ** (ALCOCK[0] - ALCOCK[1] / t)
    weight = np.ones_like(t) if weighting == 0 else pressure**-2.0
    leverage = np.abs(weight * (pressure - np.average(pressure, weights=weight)))
    return float(np.average(t, weights=leverage * pressure))


def self_broadening(temperature_C: float = 130.0) -> dict:
    """Self-broadening coefficient of 5S -> 6S in kHz per 1e12 atoms per cm^3, with the contributions to its error."""
    temperature = temperature_C + 273.15
    c55, c56, c57 = c6("5S"), c6("6S"), c6("7S")
    exchange = exchange_factor("6S") / exchange_factor("7S")

    def value(rate=MEASURED_7S[0], t=_measurement_temperature(0), ground=c55, excited=c56, branches=exchange):
        per_mtorr = 1e-3 * TORR / (KB * t) * 1e-18  # 1e12 per cm^3
        width_7s = rate / per_mtorr * (temperature / t) ** 0.3  # an impact width grows as T^(3/10)
        return width_7s * ((excited - ground) / (c57 - ground)) ** 0.4 * branches

    center = value()
    errors = {
        "measured rate of 5S-7S": value(rate=sum(MEASURED_7S)) - center,
        "temperature of that measurement": (value(t=_measurement_temperature(1)) - center) / math.sqrt(3.0),
        "dipole elements": value(excited=1.04 * c56) - center,
        "exchange": value(branches=1.0) - center,
        "C6 of the ground state": value(ground=C6_GROUND_LITERATURE) - center,
    }
    return {
        "value": center,
        "error": math.sqrt(sum(e**2 for e in errors.values())),
        "errors": errors,
        "from the impact formula alone": impact_width(c56 - c55, temperature) * exchange_factor("6S"),
        "C6": {"5S+5S": c55, "5S+6S": c56, "5S+7S": c57},
    }
