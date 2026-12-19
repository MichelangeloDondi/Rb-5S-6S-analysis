"""Dynamic scalar polarizabilities of Rb 5S1/2 and 6S1/2 ."""

from __future__ import annotations

from typing import Dict

import numpy as np
from scipy.optimize import brentq

CM_PER_HARTREE = 219474.6313632
E_6S_CM = 20132.510                       # NIST ASD

# (energy above 5S ground [cm^-1], RME [a.u.], RME 1-sigma)
LINES_5S = (
    (12578.950, 4.231, 0.003), (12816.545, 5.978, 0.005),
    (23715.081, 0.3236, 0.0009), (23792.591, 0.5230, 0.0008),
    (27835.02, 0.1154, 0.0081), (27870.11, 0.202, 0.011),
    (29834.94, 0.0598, 0.0057), (29853.79, 0.1110, 0.0074),
    (30958.91, 0.037, 0.003), (30970.19, 0.073, 0.005),
    (31653.85, 0.026, 0.002), (31661.16, 0.053, 0.004),
    (32113.55, 0.020, 0.001), (32118.52, 0.040, 0.003),
    (32433.50, 0.016, 0.001), (32437.04, 0.033, 0.002),
)
TAIL_5S, TAIL_5S_SIG = 0.097, 0.097       # Leonard tails (n>12), +-100%
CORE_5S, CORE_5S_SIG = 8.709, 0.093       # Leonard "core + vc"

E_5P12_CM = LINES_5S[0][0]                # 5P1/2 term energy, NIST ASD
E_5P32_CM = LINES_5S[1][0]                # 5P3/2 term energy, NIST ASD

LINES_6S = (
    (12578.950, 4.1462, 0.0082), (12816.545, 6.048, 0.013),
    (23715.081, 9.720, 0.025), (23792.591, 13.645, 0.036),
    (27835.02, 0.992, 0.018), (27870.11, 1.540, 0.025),
    (29834.94, 0.3936, 0.0054), (29853.79, 0.6285, 0.0096),
    (30958.91, 0.2312, 0.0099), (30970.19, 0.371, 0.016),
    (31653.85, 0.1580, 0.0068), (31661.16, 0.257, 0.011),
)
LINES_6S_5P_TO_8P = LINES_6S[:8]
LINES_6S_9P_10P = LINES_6S[8:]
assert (all(e < 30000.0 for e, _, _ in LINES_6S_5P_TO_8P) and len(LINES_6S_9P_10P) == 4
        and all(e > 30900.0 for e, _, _ in LINES_6S_9P_10P)), \
    ("LINES_6S changed: the 5P to 8P lines must lie below 30000 cm^-1 and the 9P, "
     "10P lines above 30900")
CORE_6S, CORE_6S_SIG = 9.1, 0.5
# tail level (a.u.) before the 9P and 10P lines are listed explicitly
_TAIL_6S_PRE_EXPLICIT_AU = 3.4
_TAIL_6S_NEW_LINES_STATIC_AU = sum(2.0 * d * d / ((e - E_6S_CM) / CM_PER_HARTREE)
                                   for e, d, _ in LINES_6S[-4:]) / 6.0
TAIL_6S = _TAIL_6S_PRE_EXPLICIT_AU - _TAIL_6S_NEW_LINES_STATIC_AU
TAIL_6S_SIG = 3.4

_POLES_5S_NM = sorted(1e7 / abs(e) for e, _, _ in LINES_5S)
_POLES_6S_NM = sorted(1e7 / abs(e - E_6S_CM) for e, _, _ in LINES_6S)


_LAM_NM_TRAP = 50.0


def _check_lam_nm(lam_nm: float) -> float:
    if 0.0 < lam_nm < _LAM_NM_TRAP or lam_nm < 0.0:
        raise ValueError(
            f"lam_nm = {lam_nm!r} is probably a unit mistake: the argument "
            f"is in nanometers, so 993.4 nm is lam_nm=993.4, not 993.4e-9. "
            f"(lam_nm = 0 is the static limit and is accepted.)")
    return lam_nm


def _alpha(lines, lam_nm, upper_cm=0.0, tail=0.0, core=0.0, scale=None,
           prefactor=1.0 / 6.0):
    """Scalar polarizability (a.u.) of a state from its line list.

    alpha0(w) = prefactor * sum 2*dE*d^2 / (dE^2 - w^2), with dE = E_line - E_state and
    prefactor = 1/(3(2J+1)): 1/6 for J=1/2 (5S/6S/7S), 1/18 for J=5/2 (5D5/2).
    """
    w = (1e7 / lam_nm) / CM_PER_HARTREE if lam_nm else 0.0
    s = 0.0
    for i, (e, d, _) in enumerate(lines):
        de = (e - upper_cm) / CM_PER_HARTREE
        dd = d if scale is None else scale[i]
        s += 2.0 * de * dd * dd / (de * de - w * w)
    return s * prefactor + tail + core


def alpha_5s(lam_nm: float, scale=None, tail=TAIL_5S, core=CORE_5S) -> float:
    """Dynamic scalar polarizability of 5S1/2 (a.u.); lam_nm=0 gives static."""
    _check_lam_nm(lam_nm)
    return _alpha(LINES_5S, lam_nm, 0.0, tail, core, scale)


def alpha_6s(lam_nm: float, scale=None, tail=TAIL_6S, core=CORE_6S) -> float:
    """Dynamic scalar polarizability of 6S1/2 (a.u.); lam_nm=0 gives static."""
    _check_lam_nm(lam_nm)
    return _alpha(LINES_6S, lam_nm, E_6S_CM, tail, core, scale)


def delta_alpha(lam_nm: float, **kw) -> float:
    """alpha_6S - alpha_5S (a.u.), the light shift's differential."""
    unknown = set(kw) - {"scale"}
    if unknown:
        raise TypeError(
            f"delta_alpha does not take {sorted(unknown)}: those arguments "
            f"are specific to one level and cannot be shared between alpha_5s and "
            f"alpha_6s. Call the two functions directly and subtract.")
    return alpha_6s(lam_nm, **kw) - alpha_5s(lam_nm, **kw)


def tuneout_5s(lo: float = 781.0, hi: float = 794.0) -> float:
    """5S scalar tune-out wavelength between the D lines, in nm.

    This is the validation anchor: 790.032326(32) nm, Leonard et al. as corrected by their 2017
    erratum [VERIFIED].
    """
    return brentq(lambda x: alpha_5s(x), lo, hi, xtol=1e-6)


def _crossings(f, lo, hi, poles, guard=1.5, n=400):
    """All sign changes of f in [lo, hi], searched between the poles."""
    edges = [lo] + sorted(p for p in poles if lo < p < hi) + [hi]
    out = []
    for a, b in zip(edges, edges[1:]):
        aa, bb = a + guard, b - guard
        if bb <= aa:
            continue
        g = np.linspace(aa, bb, n)
        v = [f(x) for x in g]
        for i in range(len(g) - 1):
            if v[i] * v[i + 1] < 0:
                out.append(float(brentq(f, g[i], g[i + 1], xtol=1e-6)))
    return out


def magic_wavelengths(lo: float = 950.0, hi: float = 1500.0):
    """All alpha_5S = alpha_6S crossings in [lo, hi] nm, searched between the 5S->nP and 6S->nP
    poles.
    """
    poles = sorted(set(_POLES_5S_NM) | set(_POLES_6S_NM))
    xs = _crossings(delta_alpha, lo, hi, poles)
    return [(x, float(alpha_5s(x))) for x in xs]


def mc_band(fn, n: int = 1500, seed: int = 0) -> Dict:
    """Deterministic uncertainty band: draw all matrix elements, cores and tails from their
    quoted 1-sigma; return the median and 16/84 percentiles of fn(draw), where fn(kw5, kw6)
    evaluates the derived quantity with kw5 = dict(scale=..., tail=..., core=...) for 5S and
    kw6 likewise for 6S.
    """
    rng = np.random.default_rng(seed)
    vals, failed = [], 0
    for _ in range(n):
        s5 = [max(d + rng.normal(0.0, sd), 0.0) for _, d, sd in LINES_5S]
        s6 = [max(d + rng.normal(0.0, sd), 0.0) for _, d, sd in LINES_6S]
        kw5 = dict(scale=s5, tail=TAIL_5S + rng.normal(0.0, TAIL_5S_SIG),
                   core=CORE_5S + rng.normal(0.0, CORE_5S_SIG))
        kw6 = dict(scale=s6, tail=TAIL_6S + rng.normal(0.0, TAIL_6S_SIG),
                   core=CORE_6S + rng.normal(0.0, CORE_6S_SIG))
        try:
            vals.append(fn(kw5, kw6))
        except Exception:
            failed += 1
    if not vals:
        return {"median": float("nan"), "lo": float("nan"),
                "hi": float("nan"), "n": 0, "failed": failed}
    v = np.sort(np.asarray(vals, float))
    return {"median": float(np.median(v)), "lo": float(np.percentile(v, 16)),
            "hi": float(np.percentile(v, 84)), "n": len(v), "failed": failed}


E_7S_CM = 26311.437                        # NIST ASD, 7S1/2 above 5S ground
E_5D52_CM = 25703.498                      # NIST ASD, 5D5/2 above 5S ground

# (energy above 5S [cm^-1], <7S||D||nP> [a.u.], 1-sigma): Safronova 2004 Table I
# all-order, 2% accuracy. nP energies are the same NIST values as LINES_5S/6S.
LINES_7S = (
    (12578.950, 0.954, 0.019), (12816.545, 1.352, 0.027),   # 5P1/2, 5P3/2
    (23715.081, 9.189, 0.184), (23792.591, 13.353, 0.267),  # 6P1/2, 6P3/2
    (27835.02, 16.844, 0.337), (27870.11, 23.587, 0.472),   # 7P1/2, 7P3/2
    (29834.94, 1.865, 0.037), (29853.79, 2.833, 0.057),     # 8P1/2, 8P3/2
)
CORE_7S, CORE_7S_SIG = 9.1, 0.5            # Rb+ ionic core (state-independent)
TAIL_7S, TAIL_7S_SIG = 0.3, 0.3           # n>=9 P states (small, far-poled)

_POLES_7S_NM = sorted(1e7 / abs(e - E_7S_CM) for e, _, _ in LINES_7S)

# Hamilton et al. 2023, adopted as published and not recomputed:
MAGIC_5S5D52_EXP_NM = 776.179              # +-0.005 (experimental)
MAGIC_5S5D52_THEORY_NM = 776.21            # (theoretical)
RME_5P32_5D52 = 1.80                       # +-0.06 a.u. (Hamilton, experimental)


def alpha_7s(lam_nm: float, scale=None, tail=TAIL_7S, core=CORE_7S) -> float:
    """Dynamic scalar polarizability of 7S1/2 (a.u.); lam_nm=0 gives static."""
    return _alpha(LINES_7S, lam_nm, E_7S_CM, tail, core, scale)


def delta_alpha_7s(lam_nm: float) -> float:
    """alpha_7S - alpha_5S (a.u.): the 5S->7S transition differential."""
    return alpha_7s(lam_nm) - alpha_5s(lam_nm)


STATIC_ALPHA_A011 = {
    "6S1/2": (5169.0, 21.0),
    "7S1/2": (32630.0, 140.0),
    "8S1/2": (133200.0, 650.0),
    "9S1/2": (417200.0, 2200.0),
    "10S1/2": (1094000.0, 6000.0),
    "5P1/2": (814.0, 8.0),
    "5P3/2": (875.0, 7.0),
    "6P1/2": (12420.0, 120.0),
    "6P3/2": (13440.0, 70.0),
    "7P1/2": (83270.0, 300.0),
    "7P3/2": (90350.0, 270.0),
    "4D3/2": (574.0, 25.0),
    "4D5/2": (541.0, 26.0),
    "5D3/2": (17880.0, 160.0),
    "5D5/2": (17500.0, 150.0),
    "6D3/2": (93900.0, 600.0),
    "6D5/2": (91580.0, 620.0),
}
"""Static scalar polarizability (a.u.) and its uncertainty, per state."""

STATIC_ALPHA_5S_A011 = (322.0, 4.0)
"""alpha(5S1/2) static, a.u., from Table V of the same paper, whose own comparison row gives
measured 319(6) and 329(23).
"""


def delta_alpha_5d(lam_nm: float) -> float:
    """alpha(5D5/2) - alpha(5S) at `lam_nm`, a.u., Hamilton-anchored."""
    def pole_term(lam):
        line = ((E_5P32_CM, RME_5P32_5D52, 0.0),)
        return _alpha(line, lam, E_5D52_CM, prefactor=1.0 / 18.0)

    mag = MAGIC_5S5D52_EXP_NM
    return ((pole_term(lam_nm) - pole_term(mag))
            - (alpha_5s(lam_nm) - alpha_5s(mag)))

def magic_5s7s(lo: float = 700.0, hi: float = 1000.0):
    """5S-7S magic wavelengths (= sign-flips of the 5S->7S light shift) in [lo, hi] nm: alpha_7S
    = alpha_5S crossings.
    """
    poles = sorted(set(_POLES_5S_NM) | set(_POLES_7S_NM))
    xs = _crossings(delta_alpha_7s, lo, hi, poles)
    return [(x, float(alpha_5s(x))) for x in xs]
