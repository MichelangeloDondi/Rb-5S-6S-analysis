#!/usr/bin/env python3
"""Compute the differential polarizability of 6S and 5S at the drive wavelength.

The sum over intermediate states extends to 12P and beyond, the quadrupole and magnetic-dipole
channels are bounded, and every uncertainty is propagated. The result is written to
results/polarizability_deep.csv.
"""
from __future__ import annotations
import csv
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rb5s6s import config as C                                          # noqa: E402
from rb5s6s.pmfmt import pm_cells                                       # noqa: E402
from rb5s6s.constants import A_6S_RB85_HZ                             # noqa: E402
from rb5s6s.polarizability import (LINES_5S, LINES_6S_5P_TO_8P, E_6S_CM, CM_PER_HARTREE,   # noqa: E402
                                   CORE_5S, CORE_5S_SIG, TAIL_5S, TAIL_5S_SIG,
                                   alpha_5s, delta_alpha)
from rb5s6s.coulomb_approx import (reduced_e1_s_to_p, n_star,   # noqa: E402
                                   E_ION_CM, RYD_RB_CM, calibrate)
from rb5s6s.model_potential import continuum_polarizability   # noqa: E402
from rb5s6s.constants import ATOMIC_POLARIZABILITY_SI, DELTA_ALPHA_AU_ORSON2021, H_PLANCK_JS   # noqa: E402

Z0_OHM = 376.730313668                            # impedance of free space

OUT = C.RESULTS_DIR / "polarizability_deep.csv"
LAM_DRIVE_NM = 2e7 / E_6S_CM                      # the two-photon line, NIST 6S level
W_HA = (1e7 / LAM_DRIVE_NM) / CM_PER_HARTREE
CORE_6S_SS, CORE_6S_SS_SIG = 9.076, 0.5           # core of Safronova and Safronova (2011). The uncertainty 0.5 is from Safronova et al. (2004)
OTHER_6S_STATIC, OTHER_6S_STATIC_SIG = 49.0, 1.0  # Safronova and Safronova (2011), Table VI, row "Other" of 6s
N_MAX = 40
SEED = 20260912


def enh(de_cm):
    """Return the enhancement factor of a line at the drive, relative to its static contribution."""
    de = de_cm / CM_PER_HARTREE
    return de * de / (de * de - W_HA * W_HA)


def term(de_cm, d):
    """One line's contribution to a J=1/2 scalar polarizability at the drive, a.u."""
    de = de_cm / CM_PER_HARTREE
    return (1.0 / 6.0) * 2.0 * de * d * d / (de * de - W_HA * W_HA)


def term_static(de_cm, d):
    """Return the static contribution of one line to a J=1/2 scalar polarizability, in a.u."""
    de = de_cm / CM_PER_HARTREE
    return (1.0 / 6.0) * 2.0 * d * d / de


def quantum_defects():
    """Return the quantum defects of the np1/2 and np3/2 series from the tabulated 5p to 12p term energies.

    The result also contains the scatter of the fit, which is the energy uncertainty of every level built from it.
    """
    e12 = [e for e, _, _ in LINES_5S][0::2]; e32 = [e for e, _, _ in LINES_5S][1::2]
    out = {}
    for j, es in ((0.5, e12), (1.5, e32)):
        ns = np.arange(5, 5 + len(es))
        d = ns - np.array([n_star(e) for e in es])
        # the defect varies slowly with n (Ritz expansion); linear fit in 1/n*^2 over n>=7
        m = ns >= 7
        A = np.column_stack([np.ones(m.sum()), 1.0 / (ns[m] - d[m]) ** 2])
        coef, *_ = np.linalg.lstsq(A, d[m], rcond=None)
        resid = d[m] - A @ coef
        out[j] = (coef, float(np.std(resid, ddof=1)))
    return out


def np_energy(n, j, qd):
    """Return the term energy (cm^-1) of the level np_j from the fitted quantum defects."""
    coef, _ = qd[j]
    d = coef[0]
    for _ in range(5):                       # Ritz iteration
        d = coef[0] + coef[1] / (n - d) ** 2
    return E_ION_CM - RYD_RB_CM / (n - d) ** 2


def main() -> int:
    """Compute the polarizability sums, the Monte Carlo uncertainty and write the table."""
    qd = quantum_defects()
    rows = []
    def add(q, key, v, e, unit, note, status="DIAGNOSTIC"):
        """Append a row to the table.

        A value with an uncertainty is written through rb5s6s.pmfmt.pm_cells, so that the uncertainty has two
        significant digits and the value has the matching decimals. A value without an uncertainty
        is passed already formatted.
        """
        if e not in ("", None):
            v, e = pm_cells(float(v), float(e))
        rows.append(dict(quantity=q, key=key, value=v, err=e, unit=unit, note=note, status=status))

    # ---- 1. the calibration factor for the outer 6s-nP elements
    cal = {lab: r for lab, val, sig, comp, r, src in calibrate()}
    c8 = np.mean([cal["6s-8p1/2"], cal["6s-8p3/2"]]); c7 = np.mean([cal["6s-7p1/2"], cal["6s-7p3/2"]])
    C_FAC, C_SIG = float(c8), float(abs(c7 - c8))
    add("calibration_6s_7p", "held/computed", f"{c7:.3f}", "", "ratio",
        "tabulated reduced matrix elements of the 6s-7p pair divided by those of the Coulomb approximation", "CALIB")
    add("calibration_6s_8p", "held/computed", f"{c8:.3f}", "", "ratio",
        f"the same ratio for the 6s-8p pair. Its mean, {c8:.3f}, is the factor applied to 9P and above. The difference from the 7p pair, {abs(c7 - c8):.3f}, is its uncertainty", "CALIB")
    add("calibration_factor", "applied", C_FAC, C_SIG, "ratio",
        "tabulated divided by computed for the 6s-8p pair, the pair closest to the levels with n >= 9. The uncertainty is the difference from the 6s-7p pair. The factor multiplies every computed 6s-nP element with n >= 9", "CALIB")

    # ---- 2. the 6s-nP elements for n = 9..N_MAX, and their static and dynamic sums
    hi_lines = []
    for n in range(9, N_MAX + 1):
        for j in (0.5, 1.5):
            e = np_energy(n, j, qd)
            d = C_FAC * reduced_e1_s_to_p(E_6S_CM, e, j)
            hi_lines.append((n, j, e, d))
    stat_hi = sum(term_static(e - E_6S_CM, d) for n, j, e, d in hi_lines)
    dyn_hi = sum(term(e - E_6S_CM, d) for n, j, e, d in hi_lines)
    # continuum and n > N_MAX: the n*^-3 tail of the last ten levels, at the limiting enhancement
    last = [t for t in hi_lines if t[0] > N_MAX - 10]
    stat_last = sum(term_static(e - E_6S_CM, d) for n, j, e, d in last)
    # sum_{n>N} n^-3 ~ 1/(2 N^2). the last ten n contribute ~ (1/(2(N-10)^2) - 1/(2N^2))
    geom = (1.0 / (2 * N_MAX ** 2)) / (1.0 / (2 * (N_MAX - 10) ** 2) - 1.0 / (2 * N_MAX ** 2))
    stat_cont = stat_last * geom
    dyn_cont = stat_cont * enh(E_ION_CM - E_6S_CM)
    for n in (9, 10, 11, 12):
        for j in (0.5, 1.5):
            e, d = [(e, d) for nn, jj, e, d in hi_lines if nn == n and jj == j][0]
            add(f"rme_6s_{n}p{'1/2' if j == 0.5 else '3/2'}", "computed", d, d * C_SIG / C_FAC, "a.u.",
                f"Coulomb approximation times the calibration factor. Level at {e:.1f} cm^-1 from the fitted quantum defect, "
                f"enhancement {enh(e - E_6S_CM):.2f} at the drive wavelength")
    add("static_6s_9p_and_above", "computed", stat_hi + stat_cont, (stat_hi + stat_cont) * 2 * C_SIG / C_FAC, "a.u.",
        f"explicit sum up to {N_MAX}P plus the remainder of the discrete Rydberg series above it, {stat_cont:.2f}, from the n*^-3 scaling. The continuum is given in a separate row")
    stat_7p8p = sum(term_static(e - E_6S_CM, d) for e, d, _ in LINES_6S_5P_TO_8P[4:])
    other_resid = OTHER_6S_STATIC - stat_7p8p - CORE_6S_SS
    other_resid_sig = np.hypot(OTHER_6S_STATIC_SIG, np.hypot(
        2 * 0.0182 * term_static(LINES_6S_5P_TO_8P[4][0] - E_6S_CM, LINES_6S_5P_TO_8P[4][1]),
        2 * 0.0162 * term_static(LINES_6S_5P_TO_8P[5][0] - E_6S_CM, LINES_6S_5P_TO_8P[5][1])))
    add("static_6s_9p_and_above", "SS2011_residual", other_resid, other_resid_sig, "a.u.",
        f"row 'Other' of Table VI of Safronova and Safronova (2011), {OTHER_6S_STATIC}({OTHER_6S_STATIC_SIG:.0f}), minus the tabulated 7P and 8P terms ({stat_7p8p:.2f}) and the core ({CORE_6S_SS}). "
        "The computed sum of the row above is compared with this published value", "CALIB")
    E_ION_6S_CM = E_ION_CM - E_6S_CM          # the ionization threshold above 6S
    W_DRIVE_CM = 1e7 / LAM_DRIVE_NM           # the drive, half the 6S term energy
    tail_disc = stat_hi + stat_cont
    tail_disc_sig = tail_disc * 2 * C_SIG / C_FAC
    cont_resid_static = other_resid - tail_disc
    cont_resid_static_sig = float(np.hypot(other_resid_sig, tail_disc_sig))
    e_thr = (E_ION_6S_CM ** 2) / (E_ION_6S_CM ** 2 - W_DRIVE_CM ** 2)
    mpc = continuum_polarizability(E_6S_CM, W_DRIVE_CM)
    cont_dyn = mpc["alpha_at_omega"]
    join = mpc["threshold_density_continuum"] / mpc["threshold_density_discrete"]
    trk = mpc["f_bound"] + mpc["f_continuum"]
    own_frac = float(np.sqrt((1.0 - join) ** 2 + (trk - 1.0) ** 2 + (2 * 0.022) ** 2))   # the threshold join, the excess over the TRK sum rule, the scatter of the 6S E1 elements on R^2
    resid_dyn_mid = cont_resid_static * (1.0 + e_thr) / 2.0
    cont_dyn_sig = float(np.hypot(cont_dyn * own_frac, abs(cont_dyn - resid_dyn_mid)))
    add("continuum_6s", "model_potential_static", f"{mpc['alpha_static']:.2f}", "", "a.u.",
        f"continuum 6s -> eps p from rb5s6s.model_potential (energy-normalized p waves continued from the np series through the quantum defect). Density of oscillator strength at threshold divided by the discrete law f_n n*^3: {join:.2f}. Thomas-Reiche-Kuhn sum of the valence electron: {trk:.3f}")
    add("continuum_6s", "at_drive", cont_dyn, cont_dyn_sig, "a.u.",
        f"the same at the drive wavelength (enhancement {cont_dyn / mpc['alpha_static']:.2f}, and {e_thr:.2f} at threshold). The uncertainty is {own_frac:.0%} of the value (threshold ratio, sum rule, scatter of the matrix elements) in quadrature with the difference from the row below")
    add("continuum_6s", "SS2011_residual_construction", cont_resid_static, cont_resid_static_sig, "a.u.",
        "row 'Other' of Safronova and Safronova (2011) minus the calibrated discrete sum, in the static limit. Their row contains the discrete np levels with n <= 26 and a discrete representation of the continuum (their pp. 8-9), so the difference is the static contribution of the continuum. Second estimate of the first continuum row")
    add("continuum_enhancement_at_threshold", "computed", f"{e_thr:.2f}", "", "", f"the ionization threshold lies {E_ION_6S_CM:.0f} cm^-1 above 6S and the drive photon has {W_DRIVE_CM:.0f} cm^-1")
    pull = ((stat_hi + stat_cont) - other_resid) / np.hypot((stat_hi + stat_cont) * 2 * C_SIG / C_FAC, other_resid_sig)
    add("static_tail_pull", "computed_vs_SS2011", f"{pull:+.2f}", "", "sigma",
        "computed static sum for n >= 9 minus the published residual, in units of the combined uncertainty")
    add("dynamic_6s_9p_and_above", "at_drive", dyn_hi + dyn_cont, (dyn_hi + dyn_cont) * 2 * C_SIG / C_FAC, "a.u.",
        f"the same group at {LAM_DRIVE_NM:.4f} nm")

    # ---- 3. the full 6S and 5S sums at the drive, term by term
    a6_expl = sum(term(e - E_6S_CM, d) for e, d, _ in LINES_6S_5P_TO_8P)
    a6 = a6_expl + CORE_6S_SS + dyn_hi + dyn_cont + cont_dyn
    a5 = alpha_5s(LAM_DRIVE_NM)
    d_alpha = a6 - a5
    add("alpha_6s_explicit_5p_8p", "at_drive", f"{a6_expl:.2f}", "", "a.u.", "the four tabulated fine-structure pairs, 5P to 8P, at the drive wavelength")
    add("alpha_6s", "at_drive", f"{a6:.1f}", "", "a.u.", "sum of the explicit terms, the core, the computed group with n >= 9 and the continuum")
    add("alpha_5s", "at_drive", f"{a5:.1f}", "", "a.u.", "rb5s6s.polarizability.alpha_5s: D lines, 6P, tabulated 7P to 12P, remainder and core (Leonard et al. 2015)")

    k_au = 2 * np.pi * 0.0529177 / LAM_DRIVE_NM
    a_e2_5s, a_e2_5s_sig = 6525.0, 37.0
    scale_r2 = (n_star(E_6S_CM) / n_star(0.0)) ** 4
    scale_de = 19356.0 / 777.0
    a_e2_6s_bound = a_e2_5s * scale_r2 * scale_de
    e2_rel = a_e2_6s_bound * k_au ** 2 / abs(d_alpha)
    add("alpha_E2_5s", "SS2011", a_e2_5s, a_e2_5s_sig, "a0^5",
        "quadrupole polarizability of the ground state, Table V of Safronova and Safronova (2011). The value for 6s is scaled from it", "CALIB")
    add("alpha_E2_6s_bound", "scaled", f"{a_e2_6s_bound:.1e}", "", "a0^5",
        f"order of magnitude: the 5s value times (n*_6s/n*_5s)^4 = {scale_r2:.1f} for the radial moment and 19356/777 = {scale_de:.0f} "
        "for the 6s-4d energy denominator. The Coulomb approximation is not valid for 4d and is not used", "BOUND")
    add("E2_over_E1_shift", "at_drive", f"{e2_rel:.0e}", "", "ratio",
        f"quadrupole light shift relative to the dipole one, alpha_E2 (k a0)^2 / |delta_alpha| with (k a0)^2 = {k_au**2:.2e}. "
        "It is far below the uncertainty of delta_alpha and is neglected", "BOUND")
    alpha_fs = 1 / 137.035999
    hf_hz = 3.0 * A_6S_RB85_HZ                      # the 85Rb 6S interval, 717 MHz: the smaller of the two isotopes, so it gives the larger bound
    m1_rel = (alpha_fs / 2) ** 2 / (hf_hz / 6.5797e15) / abs(d_alpha) / 137.035999 ** 2
    add("M1_over_E1_shift", "at_drive", f"{m1_rel:.0e}", "", "ratio",
        "mu_B^2 divided by the hyperfine interval of 85Rb 6s, 3A = 717 MHz, in the magnetic field of the wave, B0 = E0/c: alpha_M/(alpha_E c^2), an upper value in the static limit. At the drive frequency the magnetic polarizability is smaller by (dE_hf/omega)^2", "BOUND")

    # ---- 5. the Monte Carlo, with independent and fully correlated fine-structure pairs
    rng = np.random.default_rng(SEED)
    def draw(correlated, n=20000):
        """Return the Monte Carlo draws of the differential polarizability.

        `correlated` is False (independent elements), True (fine-structure pairs share one draw) or
        "all" (one draw for every element of a state).
        """
        out = np.empty(n)
        for k in range(n):
            a6k = 0.0
            zg6, zg5 = rng.normal(), rng.normal()
            for i in range(0, len(LINES_6S_5P_TO_8P), 2):
                z1 = zg6 if correlated == "all" else rng.normal()
                z2 = z1 if correlated else rng.normal()
                (e1, d1, s1), (e2, d2, s2) = LINES_6S_5P_TO_8P[i], LINES_6S_5P_TO_8P[i + 1]
                a6k += term(e1 - E_6S_CM, d1 + s1 * z1) + term(e2 - E_6S_CM, d2 + s2 * z2)
            cfac = C_FAC + C_SIG * rng.normal()
            a6k += (dyn_hi + dyn_cont) * (cfac / C_FAC) ** 2
            a6k += CORE_6S_SS + CORE_6S_SS_SIG * rng.normal()
            a6k += cont_dyn + cont_dyn_sig * rng.normal()
            # the 5S side: every element varied by its uncertainty, with the pairs treated in the same way
            sc = []
            for i in range(0, len(LINES_5S), 2):
                z1 = zg5 if correlated == "all" else rng.normal()
                z2 = z1 if correlated else rng.normal()
                sc += [LINES_5S[i][1] + LINES_5S[i][2] * z1, LINES_5S[i + 1][1] + LINES_5S[i + 1][2] * z2]
            a5k = alpha_5s(LAM_DRIVE_NM, scale=sc, tail=TAIL_5S + TAIL_5S_SIG * rng.normal(),
                           core=CORE_5S + CORE_5S_SIG * rng.normal())
            out[k] = a6k - a5k
        return out
    mc_i, mc_c, mc_a = draw(False), draw(True), draw("all")
    si, sc_, sa = float(np.std(mc_i, ddof=1)), float(np.std(mc_c, ddof=1)), float(np.std(mc_a, ddof=1))
    sig = max(si, sc_, sa)
    add("delta_alpha_sigma_independent", "MC", f"{si:.1f}", "", "a.u.", "every matrix element drawn independently", "ENVELOPE")
    add("delta_alpha_sigma_pairs", "MC", f"{sc_:.1f}", "", "a.u.", "the two elements of each fine-structure pair drawn fully correlated", "ENVELOPE")
    add("delta_alpha_sigma_all", "MC", f"{sa:.1f}", "", "a.u.",
        "all elements of one state drawn fully correlated. The largest of the three values is the uncertainty of delta_alpha", "ENVELOPE")
    add("delta_alpha", "at_drive", d_alpha, sig, "a.u.",
        f"alpha_6s - alpha_5s at {LAM_DRIVE_NM:.4f} nm, with the group n >= 9 summed at the drive frequency and the continuum as a separate term. "
        f"Orson et al. (2021) give {DELTA_ALPHA_AU_ORSON2021:.0f} in magnitude", "CALCULATED")
    add("delta_alpha_shift_from_module", "at_drive", f"{d_alpha - delta_alpha(LAM_DRIVE_NM):+.1f}", "", "a.u.",
        "difference from rb5s6s.polarizability.delta_alpha, which sums 9P and 10P explicitly and takes the levels above as a static remainder. Here the levels with n >= 11 are summed at the drive frequency")
    add("delta_alpha_vs_orson", "at_drive_percent",
        f"{100 * (abs(d_alpha) - abs(DELTA_ALPHA_AU_ORSON2021)) / abs(DELTA_ALPHA_AU_ORSON2021):+.1f}", "",
        "percent", "magnitude of this value minus that of Orson et al. (2021), as a fraction of theirs. "
        "The predicted directions of the light shift are opposite (docs/METHODS.md)")
    add("delta_alpha_vs_orson", "at_drive_sigma", f"{(abs(d_alpha) - abs(DELTA_ALPHA_AU_ORSON2021)) / sig:+.1f}", "", "sigma",
        "the same difference of magnitudes in units of the uncertainty of this value. Orson et al. give no uncertainty")
    # the light shift at the conditions of Orson et al. (2021): 0.8 W, waist radius 63 um, E^2 = Z0 I, I = 2P/(pi r^2)
    e2 = Z0_OHM * 2.0 * 0.8 / (np.pi * 63e-6 ** 2)
    mhz_per_au = 0.5 * ATOMIC_POLARIZABILITY_SI * e2 / H_PLANCK_JS / 1e6
    add("light_shift_at_0.8W_63um", "this_work", -d_alpha * mhz_per_au, sig * mhz_per_au, "MHz",
        "shift of the transition frequency, -delta_alpha E^2/(2h), at the conditions of Orson et al. (2021): 0.8 W, "
        "waist radius 63 um, E^2 = Z0 I with I = 2P/(pi r^2). A positive value is a shift to higher frequency", "CALCULATED")
    add("light_shift_at_0.8W_63um", "orson_2021_printed", "-0.66", "", "MHz",
        "printed by Orson et al. (2021) as alpha_56 E^2/(2h) with alpha_56 = alpha(5S) - alpha(6S) = -1093 a.u. "
        "The sign of that expression is discussed in docs/METHODS.md")

    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["quantity", "key", "value", "err", "unit", "note", "status"], lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    for r in rows:
        print(f"  {r['quantity']:32s} {r['key']:18s} {r['value']:>10s} {('+- ' + r['err']) if r['err'] else '':>10s} {r['unit']}")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
