"""Coulomb-approximation radial integrals for Rb ns-n'p and ns-n'd channels.

The calibration uses the tabulated 6s-8p pair, with the step from the 6s-7p pair as its
spread. Every other tabulated element serves as a check on the method.
"""
from __future__ import annotations
from typing import Iterable, Tuple
import numpy as np
from scipy.special import hyperu
from scipy.integrate import quad

from .constants import RYD_RB_CM            # Rydberg constant for Rb (reduced mass), cm^-1
from .cooperative import IONIZATION_LIMIT_CM as E_ION_CM   # Rb I ionization limit above 5S (NIST ASD)
R_MIN = 0.02                    # a0; the Coulomb function is not the true function inside the core


def n_star(e_cm: float) -> float:
    """Effective quantum number of a level at term energy `e_cm` above 5S."""
    return float(np.sqrt(RYD_RB_CM / (E_ION_CM - e_cm)))


def _whittaker(k: float, m: float, z: np.ndarray) -> np.ndarray:
    """Return the Whittaker function W_{k,m}(z), using mpmath where scipy is not finite."""
    scalar = np.ndim(z) == 0
    z = np.atleast_1d(np.asarray(z, float))
    with np.errstate(all="ignore"):
        out = np.exp(-z / 2.0) * z ** (m + 0.5) * hyperu(m - k + 0.5, 1.0 + 2.0 * m, z)
    bad = ~np.isfinite(out)
    if np.any(bad):
        import mpmath
        mpmath.mp.dps = 30
        out = np.array(out, float)
        for i in np.flatnonzero(bad):
            out[i] = float(mpmath.whitw(k, m, z[i]))
    return out[0] if scalar else out


def radial_function(nstar: float, l: int, r: np.ndarray) -> np.ndarray:
    """P(r) = r R(r), Coulomb approximation, unnormalized."""
    return _whittaker(nstar, l + 0.5, 2.0 * np.asarray(r, float) / nstar)


def _norm(nstar: float, l: int) -> float:
    f = lambda r: radial_function(nstar, l, r) ** 2
    rmax = 8.0 * nstar * nstar + 60.0
    val, _ = quad(f, R_MIN, rmax, limit=400)
    return 1.0 / np.sqrt(val)


class CoreCutUnvalidated(ValueError):
    """Raised for an angular momentum for which the core cut of this module is not calibrated."""


def radial_integral(e_a_cm: float, l_a: int, e_b_cm: float, l_b: int, power: int = 1) -> float:
    """Return the radial integral of r**power between two Coulomb-approximation functions."""
    if max(int(l_a), int(l_b)) >= 2:
        raise CoreCutUnvalidated(
            f"radial_integral was asked for l_a={l_a}, l_b={l_b}: this module's core cut R_MIN="
            f"{R_MIN} a0 is calibrated for s and p only. At l >= 2 the result moves by a factor of "
            f"three hundred across cuts from 0.02 to 3 a0, so the number would be meaningless. "
            f"Calibrate the cut against a tabulated element at that l before removing this check.")
    na, nb = n_star(e_a_cm), n_star(e_b_cm)
    Na, Nb = _norm(na, l_a), _norm(nb, l_b)
    f = lambda r: Na * radial_function(na, l_a, r) * r ** power * Nb * radial_function(nb, l_b, r)
    rmax = 8.0 * max(na, nb) ** 2 + 60.0
    val, _ = quad(f, R_MIN, rmax, limit=600)
    return float(val)


def reduced_e1_s_to_p(e_s_cm: float, e_p_cm: float, j_p: float) -> float:
    """Return |<ns||d||n'p_J>| in a.u.: sqrt((2J+1)/3) times the radial integral."""
    return float(np.sqrt((2.0 * j_p + 1.0) / 3.0) * abs(radial_integral(e_s_cm, 0, e_p_cm, 1)))


HELD: Tuple[Tuple, ...] = (
    ("5s-5p1/2", 0.0, 12578.950, 0.5, 4.231, 0.003, "Volz&Schmoranzer 1996"),
    ("5s-5p3/2", 0.0, 12816.545, 1.5, 5.978, 0.005, "Volz&Schmoranzer 1996"),
    ("5s-6p1/2", 0.0, 23715.081, 0.5, 0.3235, 0.0009, "Herold 2012"),
    ("5s-6p3/2", 0.0, 23792.591, 1.5, 0.5230, 0.0008, "Herold 2012"),
    ("5s-7p1/2", 0.0, 27835.02, 0.5, 0.1154, 0.0081, "S&S portal"),
    ("5s-7p3/2", 0.0, 27870.11, 1.5, 0.202, 0.011, "S&S portal"),
    ("5s-8p1/2", 0.0, 29834.94, 0.5, 0.0598, 0.0057, "S&S portal"),
    ("5s-8p3/2", 0.0, 29853.79, 1.5, 0.1110, 0.0074, "S&S portal"),
    ("5s-9p1/2", 0.0, 30958.91, 0.5, 0.037, 0.003, "Leonard 2015"),
    ("5s-9p3/2", 0.0, 30970.19, 1.5, 0.073, 0.005, "Leonard 2015"),
    ("5s-10p1/2", 0.0, 31653.85, 0.5, 0.026, 0.002, "Leonard 2015"),
    ("5s-10p3/2", 0.0, 31661.16, 1.5, 0.053, 0.004, "Leonard 2015"),
    ("5s-11p1/2", 0.0, 32113.55, 0.5, 0.020, 0.001, "Leonard 2015"),
    ("5s-11p3/2", 0.0, 32118.52, 1.5, 0.040, 0.003, "Leonard 2015"),
    ("5s-12p1/2", 0.0, 32433.50, 0.5, 0.016, 0.001, "Leonard 2015"),
    ("5s-12p3/2", 0.0, 32437.04, 1.5, 0.033, 0.002, "Leonard 2015"),
    ("6s-5p1/2", 20132.510, 12578.950, 0.5, 4.145, 0.010, "S&S 2011 Table II"),
    ("6s-5p3/2", 20132.510, 12816.545, 1.5, 6.047, 0.013, "S&S 2011 Table II"),
    ("6s-6p1/2", 20132.510, 23715.081, 0.5, 9.721, 0.024, "S&S 2011 Table II"),
    ("6s-6p3/2", 20132.510, 23792.591, 1.5, 13.647, 0.034, "S&S 2011 Table II"),
    ("6s-7p1/2", 20132.510, 27835.02, 0.5, 0.992, 0.018, "S&S portal"),
    ("6s-7p3/2", 20132.510, 27870.11, 1.5, 1.540, 0.025, "S&S portal"),
    ("6s-8p1/2", 20132.510, 29834.94, 0.5, 0.3936, 0.0054, "S&S portal"),
    ("6s-8p3/2", 20132.510, 29853.79, 1.5, 0.6285, 0.0096, "S&S portal"),
    ("7s-5p1/2", 26311.437, 12578.950, 0.5, 0.953, 0.005, "S&S 2011 Table II"),
    ("7s-5p3/2", 26311.437, 12816.545, 1.5, 1.350, 0.008, "S&S 2011 Table II"),
    ("7s-6p1/2", 26311.437, 23715.081, 0.5, 9.226, 0.017, "S&S 2011 Table II"),
    ("7s-6p3/2", 26311.437, 23792.591, 1.5, 13.396, 0.021, "S&S 2011 Table II"),
    ("7s-7p1/2", 26311.437, 27835.02, 0.5, 16.888, 0.040, "S&S 2011 Table II"),
    ("7s-7p3/2", 26311.437, 27870.11, 1.5, 23.625, 0.056, "S&S 2011 Table II"),
    ("7s-8p1/2", 26311.437, 29834.94, 0.5, 1.858, 0.018, "S&S 2011 Table II"),
    ("7s-8p3/2", 26311.437, 29853.79, 1.5, 2.819, 0.025, "S&S 2011 Table II"),
    ("8s-5p1/2", 29046.816, 12578.950, 0.5, 0.502, 0.003, "S&S 2011 Table II"),
    ("8s-5p3/2", 29046.816, 12816.545, 1.5, 0.708, 0.005, "S&S 2011 Table II"),
    ("8s-6p1/2", 29046.816, 23715.081, 0.5, 1.851, 0.011, "S&S 2011 Table II"),
    ("8s-6p3/2", 29046.816, 23792.591, 1.5, 2.597, 0.016, "S&S 2011 Table II"),
)


def calibrate(rows: Iterable[Tuple] = HELD):
    """Return the ratio of the tabulated to the computed element for every tabulated element."""
    out = []
    for label, es, ep, jp, val, sig, src in rows:
        comp = reduced_e1_s_to_p(es, ep, jp)
        out.append((label, val, sig, comp, val / comp if comp else float("nan"), src))
    return out


if __name__ == "__main__":
    print(f"{'channel':10s} {'held':>9s} {'computed':>9s} {'ratio':>7s}  source")
    for label, val, sig, comp, ratio, src in calibrate():
        print(f"{label:10s} {val:9.4f} {comp:9.4f} {ratio:7.3f}  {src}")
