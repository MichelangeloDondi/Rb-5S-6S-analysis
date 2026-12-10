"""The THEORY self-broadening coefficient of the 5S-6S line, with its budget."""
from __future__ import annotations

import csv
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _producer_lock import take_producer_lock  # noqa: E402
from rb5s6s import config as _CFG  # noqa: E402
from rb5s6s import vanderwaals as V  # noqa: E402


def cells(value, err):
    """The committed pair: the VALUE at full precision, the BAR at two digits."""
    return repr(float(value)), repr(float(err))

T_REF = 403.15          # 130 C, the temperature every theory row here is quoted at
T_COLD = 343.15         # 70 C, the cold end of the archive's temperature arm


def dataset_fit_ratio_range(theory_mhz: float) -> tuple[float, float]:
    """Min/max of the archive's four per-peak `beta_self.csv` fits, each divided by the anchored
    theory value, both in the estimator's own MHz-per-1e12-cm^-3 units.
    """
    path = os.path.join(str(_CFG.RESULTS_DIR), "beta_self.csv")
    with open(path, newline="", encoding="utf-8") as fh:
        ratios = [float(row["beta_self"]) / theory_mhz for row in csv.DictReader(fh)]
    return min(ratios), max(ratios)


def main() -> int:
    take_producer_lock("run_beta_self_theory")
    a = V.beta_self_anchored(T_REF)
    b = V.beta_self_budget(T_REF)
    fit_lo, fit_hi = dataset_fit_ratio_range(b["beta6_khz"] / 1e3)
    fit_ratio_words = f"{fit_lo:.1f} to {fit_hi:.1f} times"
    fit_ratio_compact = f"{fit_lo:.1f}-{fit_hi:.1f}x"

    rows: list[dict] = []

    def add(case, quantity, value, err, unit, basis, note, status):
        rows.append(dict(case=case, quantity=quantity, value=value, err=err,
                         unit=unit, basis=basis, note=note, status=status))

    unit_k = "kHz per 1e12 cm^-3 at 403.15 K"
    add("beta_self_6s", "anchored", *cells(b["beta6_khz"], b["err_khz"]), unit_k,
        "Zameroski's measured 7S rate carried to 6S by the ratio of pair-coefficient "
        "differences and of exchange-branch factors",
        "The adopted value, quoted in prose as 3.50 +- 0.37 with two significant digits on the "
        "bar and the value matching its decimals",
        "CALCULATED")
    add("beta_self_6s", "first_principles", f"{a['beta6_first_principles_khz']:.4f}", "", unit_k,
        "the Lindholm-Foley impact width run directly on the 6S pair coefficient",
        "an independent route, not an independent bar: it carries the recipe's own "
        "absolute scale, which the anchored row divides out. It sits "
        f"{(a['beta6_first_principles_khz'] - b['beta6_khz']) / b['err_khz']:.2f} of the "
        "adopted bar above it, which is the consistency and not a second measurement",
        "ENVELOPE")
    _terms = b["terms_rel"]
    _terms = _terms if isinstance(_terms, dict) else {}
    _lead = max(_terms, key=_terms.get) if _terms else "anchor_measurement"
    add("beta_self_6s", "rel_uncertainty", f"{100 * b['rel']:.2f}", "", "per cent",
        "the quadrature sum of the measured budget rows below",
        (f"{100 * b['rel']:.2f} per cent, of which {100 * _terms[_lead]:.2f} is the {_lead.replace('_', ' ')} alone"
         if _terms else f"{100 * b['rel']:.2f} per cent"),
        "ENVELOPE")
    add("beta_self_6s_mhz", "anchored", *cells(b["beta6_khz"] / 1e3, b["err_khz"] / 1e3),
        "MHz per 1e12 cm^-3 at 403.15 K",
        "the same number in the estimator's own units",
        "what `rb5s6s.beta.fit_beta_self` returns and what `results/beta_self.csv` "
        f"is compared against. The archive's fits sit {fit_ratio_words} above it",
        "ENVELOPE")

    add("beta_self_7s", "measured", f"{a['beta7_measured_khz']:.4f}",
        f"{a['beta6_err_khz'] / (b['beta6_khz'] / a['beta7_measured_khz']):.2f}", unit_k,
        "Zameroski 2014, 129 +- 13 kHz/mTorr (TABLE 3, the total), converted at the "
        "slope's effective temperature and carried to 403.15 K by T^0.3",
        "the anchor. The only measured nS self-broadening rate in rubidium",
        "CALIB")
    add("beta_self_7s", "predicted", f"{a['beta7_predicted_khz']:.4f}", "", unit_k,
        "the same recipe run on the 7S pair coefficient",
        "the one place the recipe can be graded against an experiment",
        "ENVELOPE")
    add("beta_self_7s", "recipe_scale_error", f"{100 * b['recipe_scale_error_on_7s']:.2f}", "", "per cent",
        "predicted over measured, minus one, both at 403.15 K",
        f"{abs(b['recipe_scale_error_on_7s']) / (V.ZAMEROSKI_7S_BROADENING_ERR / V.ZAMEROSKI_7S_BROADENING_KHZ_PER_MTORR):.3f} "
        f"of the measurement's own bar ({100 * V.ZAMEROSKI_7S_BROADENING_ERR / V.ZAMEROSKI_7S_BROADENING_KHZ_PER_MTORR:.2f} "
        "per cent, his TABLE 3 total). The anchor divides this out "
        "assuming it is common to 6S and 7S, and its n-dependence is the budget's first open term",
        "ENVELOPE")

    for key, frac in sorted(b["terms_rel"].items(), key=lambda kv: -kv[1]):
        add("budget", key, f"{100 * frac:.2f}", "", "per cent",
            "measured by displacing that one input and reading beta",
            "a row of the quadrature. See `vanderwaals.beta_self_budget` for what each "
            "displacement is and why it enters where it does",
            "ENVELOPE")
    add("budget", "retracted_double_count_claim", "5.00", "", "per cent",
        "Zameroski's 5 per cent vapour-pressure(density) uncertainty",
        "RETRACTED the same day it was written. This record removed the term as a "
        "double count on 2026-09-15, reading his section 2.5 as putting it inside the "
        "+-11. It is not inside it: section 2.5 quotes 129 +- 11 and TABLE 3 quotes "
        "129 +- 13, and sqrt(11^2 + 6.45^2 + 1.29^2) = 12.8 closes on the paper's own "
        "recipe, so the 5 per cent is the DIFFERENCE between the two bars. The source's "
        "total is adopted and the row is kept so the deletion cannot return",
        "ARTIFACT")

    fit95 = math.sqrt(max((V.ZAMEROSKI_7S_BROADENING_ERR
                           / V.ZAMEROSKI_7S_BROADENING_KHZ_PER_MTORR) ** 2
                          - 0.01 ** 2 - 0.05 ** 2, 1e-12))
    for lab, t in (("gaussian_1.96", 1.96), ("t_dof6_2.45", 2.447), ("t_dof3_3.18", 3.182)):
        add("anchor_bar_one_sigma", lab,
            f"{100 * math.sqrt((fit95 / t) ** 2 + 0.01 ** 2 + 0.05 ** 2):.2f}", "", "per cent",
            "the paper's stated composition solved for the fit half and divided by that "
            "t-factor",
            "NOT ADOPTED. Recorded so the size of the conservatism is known: the adopted "
            "bar carries his 10.08 per cent whole", "DIAGNOSTIC")
    add("anchor_bar_one_sigma", "fit_half_95pc", f"{100 * fit95:.2f}", "", "per cent",
        "sqrt(13^2 - 6.45^2 - 1.29^2) over 129, the TOTAL with the two systematics removed",
        "it reproduces the 11.2 per cent section 2.5 prints as +-11, which is how the two "
        "bars are known to be the fit interval and the total rather than two readings of "
        "one thing", "CALIB")

    add("anchor", "effective_temperature_k", f"{a['zameroski_eff_t_k']:.1f}",
        f"{(V.zameroski_effective_T('unit') - V.zameroski_effective_T('inv_p2')) / 2:.0f}", "K",
        "the rate is a SLOPE fitted over 353 to 438 K (figure 7 caption), not a rate at one "
        "temperature. A point's influence on a SLOPE is its regression leverage w(P-Pbar) "
        "and not its weight, and the Rb pressure is exponential in T, so the hot end "
        "carries it whatever the weighting: 402 to 429 K across the defensible families",
        "the 393 K this record carried for one afternoon is Table 4's note, giving the "
        "self-broadening contribution to a different experiment at that experiment's "
        "temperature. Retracted the same day it was written",
        "ENVELOPE")
    add("anchor", "t_factor_to_403k", f"{a['t_factor']:.6f}", "", "dimensionless",
        "(403.15/T_eff)^0.3 with T_eff the effective temperature above, and the 0.3 is measured on `beta_self_vdw` to six digits",
        "the second of the two steps, from the anchor's temperature to 130 C",
        "CALIB")

    for k, lab in (("c6_5s5s_au", "c6_5s_5s"), ("c6_5s6s_au", "c6_5s_6s"),
                   ("c6_5s7s_au", "c6_5s_7s")):
        add("pair_coefficients", lab, f"{a[k]:.3f}", "", "a.u.",
            "this module's direct sum over the tabulated matrix elements",
            "the ratio of DIFFERENCES against the ground pair is what the anchor uses, and "
            "swapping the ground pair for the literature 4691 a.u. moves beta by 0.28 per cent",
            "CALIB")

    spread = (T_REF / T_COLD) ** 0.3 - 1.0
    add("estimator_convention", "t_independence_cost_70_to_130c", f"{100 * spread:.2f}", "", "per cent",
        "(403.15/343.15)^0.3 - 1",
        "`rb5s6s.beta` regresses gamma_coll on N(T) with ONE beta across 70 to 130 C, "
        "so it treats the coefficient as temperature-independent while the impact width "
        "goes as T^0.3. That is 4.9 per cent of model form on the fitted coefficient, "
        f"small against the {fit_ratio_compact} the fits sit above theory but not zero, and it is "
        "not in any bar the fits quote",
        "ENVELOPE")

    dest = os.path.join(str(_CFG.RESULTS_DIR), "beta_self_theory.csv")
    with open(dest, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {dest} with {len(rows)} rows")
    print(f"  beta_self(6S) = {b['beta6_khz']:.2f} +- {b['err_khz']:.2f} "
          f"kHz per 1e12 cm^-3 at 130 C")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
