"""Van der Waals C6 coefficient for the 5S+6S asymptote, and the self-broadening rate beta_self
that it implies."""

from __future__ import annotations

import math

import numpy as np

from ._compat import trapezoid
from .polarizability import LINES_5S, LINES_6S, E_6S_CM, CM_PER_HARTREE
from . import constants as _C

HARTREE_J = _C.HARTREE_J
BOHR_M = _C.A0_M
HBAR = _C.HBAR_JS
KB = _C.K_B_J_PER_K
M_RB87 = _C.M_RB87_KG

C6_RB2_GROUND_LIT_AU = 4691.0

ZAMEROSKI_7S_BROADENING_KHZ_PER_MTORR = 129.0
ZAMEROSKI_7S_BROADENING_ERR = 13.0

ZAMEROSKI_7S_FIT_T_RANGE_K = (353.0, 438.0)


def zameroski_effective_T(weighting: str = "unit", n: int = 601) -> float:
    """Effective temperature of a slope fitted over `ZAMEROSKI_7S_FIT_T_RANGE_K`."""
    import numpy as _np
    T = _np.linspace(*ZAMEROSKI_7S_FIT_T_RANGE_K, n)
    P = 10.0 ** (7.193 - 4040.0 / T)                 # torr, Alcock liquid branch
    w = {"unit": _np.ones_like(T),
         "inv_width2": (P * T ** -0.7) ** -2.0,
         "inv_p2": P ** -2.0}[weighting]
    lev = w * (P - _np.average(P, weights=w))        # regression leverage
    lev = _np.abs(lev)
    return float(_np.average(T, weights=lev * P))


#: Adopted value: the leverage-weighted effective temperature under equal weight in T.
ZAMEROSKI_7S_EFF_T_K = zameroski_effective_T("unit")


LINDHOLM_FOLEY_PREFACTOR_QUOTED = 8.16


def impact_prefactors() -> dict:
    """Lindholm-Foley prefactors for a -C6/R^6 potential, computed from the Gamma function."""
    g = -math.gamma(-0.4)
    i_c = g * math.cos(0.2 * math.pi) / 5.0
    i_s = g * math.sin(0.2 * math.pi) / 5.0
    a = (3.0 * math.pi / 8.0) ** 0.4
    hwhm = 2.0 * math.pi * i_c * a
    return {"hwhm": hwhm, "fwhm": 2.0 * hwhm, "shift_over_hwhm": i_s / i_c}


LINDHOLM_FOLEY_PREFACTOR = impact_prefactors()["fwhm"]   # 8.0828, from impact_prefactors()


def speed_average_factor(p: float = 0.6) -> float:
    """<v^p> over the Maxwell distribution of the relative speed, divided by vbar^p.

    Here vbar is the mean relative speed. The impact width goes as v^(3/5), and the average of
    the power of the speed differs from the power of the average speed.
    <v^p> = (2kT/mu)^(p/2) 2 Gamma((p+3)/2) / sqrt(pi); vbar = sqrt(8kT/(pi mu)).
    """
    return 2.0 * math.gamma((p + 3.0) / 2.0) / math.sqrt(math.pi) / (4.0 / math.pi) ** (p / 2.0)


def alpha_imaginary(lines, w_au: float, upper_cm: float = 0.0,
                    prefactor: float = 1.0 / 6.0) -> float:
    """Valence scalar polarizability at imaginary frequency i*w_au (a.u.)."""
    s = 0.0
    for e, d, _ in lines:
        de = (e - upper_cm) / CM_PER_HARTREE
        s += 2.0 * de * d * d / (de * de + w_au * w_au)
    return s * prefactor


def c6_coefficient(lines_a, upper_a: float, lines_b, upper_b: float,
                   w_max: float = 25.0, n: int = 60000) -> float:
    """Casimir-Polder C6 (a.u.) between two states, from their alpha(i w)."""
    w = np.linspace(1e-8, w_max, n)
    fa = np.array([alpha_imaginary(lines_a, x, upper_a) for x in w])
    fb = np.array([alpha_imaginary(lines_b, x, upper_b) for x in w])
    return float(3.0 / math.pi * trapezoid(fa * fb, w))


def c6_direct(lines_a, upper_a: float, lines_b, upper_b: float) -> float:
    """Direct (non-exchange) C6 coefficient in a.u. between two states, from sums over the nP
    levels of their line lists."""
    s = 0.0
    for ea, da, _ in lines_a:
        d_a = (ea - upper_a) / CM_PER_HARTREE
        for eb, db, _ in lines_b:
            d_b = (eb - upper_b) / CM_PER_HARTREE
            s += da * da * db * db / (d_a + d_b)
    return s / 6.0


def _np_groups(lines_g, lines_x):
    """nP levels that both tables reach, matched by energy and grouped by n.

    A fine-structure pair lies within 300 cm^-1. Returns (g, x, groups).
    """
    g = {round(e, 2): d for e, d, _ in lines_g}
    x = {round(e, 2): d for e, d, _ in lines_x}
    groups: list = []
    for e in sorted(set(g) & set(x)):
        if groups and e - groups[-1][-1] < 300.0:
            groups[-1].append(e)
        else:
            groups.append([e])
    return g, x, groups


def exchange_signs(lines_g, lines_x, e_x: float) -> dict:
    """Signs of the nP groups that minimize the exchange sum, with the residual and diagnostics."""
    import itertools
    g, x, groups = _np_groups(lines_g, lines_x)
    def resid(signs):
        return abs(sum(s * (e / CM_PER_HARTREE + (e - e_x) / CM_PER_HARTREE) * g[e] * x[e]
                       for s, grp in zip(signs, groups) for e in grp))
    best = min(((resid((1,) + p), (1,) + p) for p in itertools.product((1, -1), repeat=len(groups) - 1)), key=lambda t: t[0])
    gauge = sum((e / CM_PER_HARTREE) * d * d for e, d, _ in lines_g) / 3.0
    return {"signs": best[1], "groups": [round(grp[0]) for grp in groups], "residual": best[0],
            "residual_all_positive": resid((1,) * len(groups)), "gauge_f_sum": gauge}


def c6_exchange(lines_g, lines_x, e_x: float, sign_6p=None) -> float:
    """Exchange part of the C6 coefficient (a.u.), using the best-fit signs or `sign_6p` for the 6P
    and higher groups."""
    g, x, groups = _np_groups(lines_g, lines_x)
    if sign_6p is None:
        signs = exchange_signs(lines_g, lines_x, e_x)["signs"]
    else:
        signs = (1.0,) + (float(sign_6p),) * (len(groups) - 1)
    sg = {e: s for s, grp in zip(signs, groups) for e in grp}
    common = sorted(sg)
    s = 0.0
    for ek in common:
        pk = sg[ek] * g[ek] * x[ek]
        d_k = (ek - e_x) / CM_PER_HARTREE
        for el in common:
            pl = sg[el] * g[el] * x[el]
            s += pk * pl / (d_k + el / CM_PER_HARTREE)
    return s / 6.0


def branch_average(f: float) -> float:
    """Width factor of a pair potential split into C6 (1 +- f) branches sampled with equal weight.

    The impact width goes as C6^(2/5), so the factor is ((1+f)^(2/5) + (1-f)^(2/5)) / 2, which
    is 0.974 at f = 0.45 and 0.985 at 0.35.
    """
    return 0.5 * ((1.0 + f) ** 0.4 + (1.0 - f) ** 0.4)


def c6_5s5s() -> float:
    """Ground-state Rb2 C6, used as a validation number."""
    return c6_coefficient(LINES_5S, 0.0, LINES_5S, 0.0)


def c6_5s6s() -> float:
    """C6 for the Rb(5S)+Rb(6S) asymptote."""
    return c6_direct(LINES_5S, 0.0, LINES_6S, E_6S_CM)


def c6_5s7s() -> float:
    """C6 for the Rb(5S)+Rb(7S) asymptote, the pair coefficient of the anchoring measurement."""
    from .polarizability import LINES_7S, E_7S_CM
    return c6_direct(LINES_5S, 0.0, LINES_7S, E_7S_CM)


def mean_relative_speed(T_K: float) -> float:
    """Mean relative speed of two Rb atoms (reduced mass m/2), in m/s."""
    return math.sqrt(8.0 * KB * T_K / (math.pi * (M_RB87 / 2.0)))


def beta_self_anchored(T_K: float = 403.15, n_cm3: float = 1e12) -> dict:
    """beta_self(6S) anchored on Zameroski's measured 7S rate.

    This module supplies only the ratio of van der Waals coefficients, taken as the ratio of
    their differences from the ground pair.
    """
    from .polarizability import LINES_5S, LINES_6S, LINES_7S, E_6S_CM, E_7S_CM
    c6_5 = c6_direct(LINES_5S, 0.0, LINES_5S, 0.0)
    c6_6 = c6_direct(LINES_5S, 0.0, LINES_6S, E_6S_CM)
    c6_7 = c6_direct(LINES_5S, 0.0, LINES_7S, E_7S_CM)
    dc6_6, dc6_7 = c6_6 - c6_5, c6_7 - c6_5
    ex6 = [c6_exchange(LINES_5S, LINES_6S, E_6S_CM) / dc6_6]
    ex7 = [c6_exchange(LINES_5S, LINES_7S, E_7S_CM) / dc6_7]
    br6 = [branch_average(abs(f)) for f in ex6]
    br7 = [branch_average(abs(f)) for f in ex7]
    branch_ratio = br6[0] / br7[0]
    n_per_mtorr = (1e-3 * _C.TORR_PA) / (KB * ZAMEROSKI_7S_EFF_T_K) * 1e-6   # cm^-3 per mTorr
    t_factor = (T_K / ZAMEROSKI_7S_EFF_T_K) ** 0.3
    beta7_meas = ZAMEROSKI_7S_BROADENING_KHZ_PER_MTORR / (n_per_mtorr / n_cm3) * t_factor
    err7 = ZAMEROSKI_7S_BROADENING_ERR / (n_per_mtorr / n_cm3) * t_factor
    scale = (dc6_6 / dc6_7) ** 0.4 * branch_ratio
    return {"beta6_khz": beta7_meas * scale,
            "beta6_err_khz": err7 * scale,
            "beta6_first_principles_khz": beta_self_vdw(dc6_6, T_K, n_cm3) / 1e3 * (sum(br6) / len(br6)),
            "exchange_fraction_6s": tuple(ex6), "exchange_fraction_7s": tuple(ex7),
            "branch_factor_6s": tuple(br6), "branch_factor_7s": tuple(br7),
            "beta6_khz_no_exchange": beta7_meas * (dc6_6 / dc6_7) ** 0.4,
            "c6_5s5s_au": c6_5, "c6_5s6s_au": c6_6, "c6_5s7s_au": c6_7,
            "beta7_measured_khz": beta7_meas,
            "zameroski_eff_t_k": ZAMEROSKI_7S_EFF_T_K, "t_factor": t_factor,
            "beta7_predicted_khz": beta_self_vdw(dc6_7, T_K, n_cm3) / 1e3,
            "dc6_ratio": dc6_6 / dc6_7,
            "c6_ratio": c6_6 / c6_7,
            "prefactor_discrepancy": (beta_self_vdw(dc6_7, T_K, n_cm3) / 1e3) / beta7_meas}


def beta_self_budget(T_K: float = 403.15, n_cm3: float = 1e12) -> dict:
    """Error budget of beta_self(6S); each row is obtained by displacing the input."""
    a = beta_self_anchored(T_K, n_cm3)
    c5, c6, c7 = a["c6_5s5s_au"], a["c6_5s6s_au"], a["c6_5s7s_au"]
    branch = a["branch_factor_6s"][0] / a["branch_factor_7s"][0]

    def beta6(g=ZAMEROSKI_7S_BROADENING_KHZ_PER_MTORR, t_z=ZAMEROSKI_7S_EFF_T_K,
              c5_=c5, c6_=c6, c7_=c7, br=branch):
        n_pm = (1e-3 * _C.TORR_PA) / (KB * t_z) * 1e-6
        b7 = g / (n_pm / n_cm3) * (T_K / t_z) ** 0.3
        return b7 * ((c6_ - c5_) / (c7_ - c5_)) ** 0.4 * br

    center = beta6()
    assert abs(center / a["beta6_khz"] - 1) < 1e-12, (center, a["beta6_khz"])

    terms = {
        "anchor_measurement": beta6(g=ZAMEROSKI_7S_BROADENING_KHZ_PER_MTORR
                                    + ZAMEROSKI_7S_BROADENING_ERR),
        "anchor_conversion_temperature": max(
            abs(beta6(t_z=zameroski_effective_T(wt)) / beta6() - 1.0)
            for wt in ("unit", "inv_width2", "inv_p2")) / math.sqrt(3.0),
        "ground_pair_truncation": beta6(c5_=C6_RB2_GROUND_LIT_AU),
        "matrix_elements_2pc_differential": beta6(c6_=c6 * 1.04),
        "exchange_branches": beta6(br=1.0),
    }
    # the conversion-temperature row is already a fraction and not a displaced value
    frac = {k: (v if k == "anchor_conversion_temperature" else abs(v / center - 1.0))
            for k, v in terms.items()}
    rel = math.sqrt(sum(f * f for f in frac.values()))
    return {"beta6_khz": center, "err_khz": center * rel, "rel": rel,
            "terms_rel": frac,
            "recipe_scale_error_on_7s": a["prefactor_discrepancy"] - 1.0,
            "open_terms": (
            "Zameroski's Rb pressure axis against the density curve used here, ~20 percent",
            "the 7S+5S -> 5P+5P inelastic exit, ~1 to 3 percent",
            "the scale error of the anchoring recipe, which may depend on n")}


def beta_self_vdw(delta_c6_au: float, T_K: float, n_cm3: float = 1e12,
                  prefactor: float = LINDHOLM_FOLEY_PREFACTOR) -> float:
    """Impact-broadening FWHM (Hz) from a van der Waals C6, at density n_cm3."""
    c6_si = delta_c6_au * HARTREE_J * BOHR_M ** 6    # J m^6
    c6_rate = c6_si / HBAR                            # rad/s m^6
    v = mean_relative_speed(T_K)
    n = n_cm3 * 1e6                                   # m^-3
    # <v^(3/5)> over the Maxwell relative-speed distribution (not vbar^(3/5))
    fwhm_ang = prefactor * c6_rate ** 0.4 * v ** 0.6 * speed_average_factor(0.6) * n
    return fwhm_ang / (2.0 * math.pi)
