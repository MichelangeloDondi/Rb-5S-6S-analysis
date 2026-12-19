"""Numerov model-potential solver for rubidium.

It provides bound radial functions at the measured energies and energy-normalized continuum
p waves, for the polarizability sums.
"""
import math

import numpy as np

from ._compat import trapezoid
from .coulomb_approx import E_ION_CM, RYD_RB_CM
from .polarizability import CM_PER_HARTREE

Z = 37
ALPHA_C = 9.0760                                   # core polarizability (Marinescu et al. 1994)
MSD = {0: (3.69628474, 1.64915255, -9.86069196, 0.19579987, 1.66242117),
       1: (4.44088978, 1.92828831, -16.79597770, -0.8163314, 1.50195124),   # a4 as in ARC
       2: (3.78717363, 1.57027864, -11.65588970, 0.52942835, 4.86851938),
       3: (2.39848933, 1.76810544, -12.07106780, 0.77256589, 4.79831327)}

def V(r, l):
    a1, a2, a3, a4, rc = MSD[min(l, 3)]
    zl = 1.0 + (Z - 1.0) * np.exp(-a1 * r) - r * (a3 + a4 * r) * np.exp(-a2 * r)
    return -zl / r - ALPHA_C / (2.0 * r ** 4) * (1.0 - np.exp(-(r / rc) ** 6))

# Inner limit x_min = 0.5, i.e. r_min = 0.25 a0. With it the E2 element to 4d is 1.003 to 1.004 times the value of
# Safronova and Safronova (2011), against 1.07 with the inner limit alpha_c^(1/3) of ARC. The E1 elements of 5s do not
# depend on the limit.
X_MIN = 0.5
def solve(E_h, l, x_max=None, dx=0.005, x_min=X_MIN):
    """Inward Numerov integration at energy E_h (Hartree, negative).

    Returns r and the normalized radial function P.
    """
    n_eff = 1.0 / math.sqrt(-2.0 * E_h)
    if x_max is None:
        x_max = math.sqrt(2.0 * n_eff * (n_eff + 15.0))
    x = np.arange(x_min, x_max, dx)[::-1]         # inward
    r = x ** 2
    F = 2.0 * (V(r, l) + l * (l + 1) / (2.0 * r ** 2) - E_h)
    G = 4.0 * r * F + 3.0 / (4.0 * r)              # 4 x^2 F + 3/(4 x^2)
    Q = np.zeros_like(x); Q[0] = 0.0; Q[1] = 1e-10
    h2 = dx * dx / 12.0
    for i in range(1, len(x) - 1):
        Q[i + 1] = (2.0 * Q[i] * (1.0 + 5.0 * h2 * G[i]) - Q[i - 1] * (1.0 - h2 * G[i - 1])) / (1.0 - h2 * G[i + 1])
        if abs(Q[i + 1]) > 1e250:                  # rescale: the inward solution grows
            Q[: i + 2] /= 1e250
    P = np.sqrt(x) * Q
    # The divergent inner part of the solution is not used: the normalization integral is
    # taken over the grid returned here.
    r, P = r[::-1], P[::-1]
    norm = np.sqrt(trapezoid(P * P, r))
    return r, P / norm

def radial(Pa, ra, Pb, rb, k):
    r = ra if len(ra) >= len(rb) else rb
    Pa_i = np.interp(r, ra, Pa, left=0.0, right=0.0); Pb_i = np.interp(r, rb, Pb, left=0.0, right=0.0)
    return float(trapezoid(Pa_i * r ** k * Pb_i, r))

def energy_h(level_cm):
    return -(E_ION_CM - level_cm) / CM_PER_HARTREE

# np quantum defect continued above threshold (Seaton): j-average of 2.6549 and 2.6417
MU_P = 2.648
R_MAX_C = 600.0

def continuum(eps, l=1, mu=MU_P):
    """Inward Numerov integration at energy eps > 0, starting from the Coulomb asymptote.

    The phase is fixed by the quantum defect (Seaton's theorem: delta_l = pi mu_l at
    threshold), so the p wave is the analytic continuation of the bound np series and its
    threshold density joins the discrete one.
    """
    x = np.arange(X_MIN, math.sqrt(R_MAX_C), 0.005)[::-1]; r = x ** 2
    F = 2.0 * (V(r, l) + l * (l + 1) / (2.0 * r ** 2) - eps)
    G = 4.0 * r * F + 3.0 / (4.0 * r)
    lam2 = (l + 0.5) ** 2
    def p_c(rr):
        return np.sqrt(np.maximum(2.0 * (eps + 1.0 / rr) - lam2 / rr ** 2, 0.0))
    r0 = (-1.0 + math.sqrt(1.0 + 2.0 * eps * lam2)) / (2.0 * eps) if eps > 0 else lam2 / 2.0   # inner turning point of the Coulomb + Langer potential
    rq = np.linspace(r0, R_MAX_C, 200001)
    pq = p_c(rq)
    phi_max = float(trapezoid(pq, rq)) + math.pi / 4.0
    def P_asym(rr):
        phi = phi_max - float(trapezoid(pq[rq >= rr], rq[rq >= rr]))
        return math.sqrt(2.0 / math.pi) / math.sqrt(float(p_c(np.array([rr]))[0])) * math.sin(phi + math.pi * mu)
    Q = np.zeros_like(x)
    Q[0] = P_asym(r[0]) / np.sqrt(x[0]); Q[1] = P_asym(r[1]) / np.sqrt(x[1])
    h2 = 0.005 * 0.005 / 12.0
    for i in range(1, len(x) - 1):
        Q[i + 1] = (2.0 * Q[i] * (1.0 + 5.0 * h2 * G[i]) - Q[i - 1] * (1.0 - h2 * G[i - 1])) / (1.0 - h2 * G[i + 1])
    P = np.sqrt(x) * Q
    return r[::-1], P[::-1]


def np_level_cm(n: int, j: float) -> tuple[float, float]:
    """Rb np level (cm^-1) and its effective quantum number, from the quantum defects of the
    series, delta(n) = d0 + d2/(n - d0)^2 (Lorenzen and Niemax; consistent with NIST).
    """
    d0, d2 = (2.6548849, 0.2900) if j == 0.5 else (2.6416737, 0.2950)
    ns = n - d0 - d2 / (n - d0) ** 2
    return E_ION_CM - RYD_RB_CM / ns ** 2, ns


def continuum_polarizability(level_cm: float, omega_cm: float, eps_max: float = 6.0) -> dict:
    """Oscillator strength and polarizability (static and at omega_cm) of the s -> eps p
    continuum for the s state at level_cm.

    The result includes the continuum density at threshold and the density extrapolated from
    the discrete series, and the bound-state f-sum, as checks.
    """
    Es = energy_h(level_cm)
    rs, Ps = solve(Es, 0)
    w = omega_cm / CM_PER_HARTREE
    f_sum = 0.0; f_thr = []
    for n in range(5, 61):
        for j, wj in ((0.5, 1.0 / 3.0), (1.5, 2.0 / 3.0)):
            lev, ns = np_level_cm(n, j)
            rp, Pp = solve(energy_h(lev), 1)
            R = radial(Ps, rs, Pp, rp, 1)
            f = (2.0 / 3.0) * (energy_h(lev) - Es) * R * R * wj
            f_sum += f
            if n >= 45:
                f_thr.append(f * ns ** 3 / wj)
    eps = np.concatenate([np.linspace(5e-4, 0.02, 40), np.geomspace(0.021, eps_max, 90)])
    dfde = np.empty_like(eps); a_stat = np.empty_like(eps); a_dyn = np.empty_like(eps)
    for i, e in enumerate(eps):
        rc, Pc = continuum(e, 1)
        R = radial(Ps, rs, Pc, rc, 1)
        dE = e - Es
        dfde[i] = (2.0 / 3.0) * dE * R * R
        a_stat[i] = (2.0 / 3.0) * R * R / dE
        a_dyn[i] = (2.0 / 3.0) * R * R * dE / (dE * dE - w * w)
    return {"f_bound": f_sum, "f_continuum": float(trapezoid(dfde, eps)),
            "threshold_density_continuum": float(dfde[0]), "threshold_density_discrete": float(np.mean(f_thr)),
            "alpha_static": float(trapezoid(a_stat, eps)), "alpha_at_omega": float(trapezoid(a_dyn, eps))}
