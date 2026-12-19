"""Compute the theoretical self-broadening coefficient of the 5S-6S line with its uncertainty budget."""
from __future__ import annotations

import csv
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _script_lock import take_script_lock  # noqa: E402
from rb5s6s import config as _CFG  # noqa: E402
from rb5s6s import vanderwaals as V  # noqa: E402


def cells(value, err):
    """Return the pair of table cells: the value at full precision and the uncertainty."""
    return repr(float(value)), repr(float(err))


T_REF = 403.15          # 130 C, the temperature at which every row is given
T_COLD = 343.15         # 70 C, the lowest temperature of the 2025 data


def main() -> int:
    """Compute the calculated coefficient and its budget and write results/beta_self_theory.csv."""
    take_script_lock("run_beta_self_theory")
    a = V.beta_self_anchored(T_REF)
    b = V.beta_self_budget(T_REF)
    terms = b["terms_rel"]
    rel_measured = V.ZAMEROSKI_7S_BROADENING_ERR / V.ZAMEROSKI_7S_BROADENING_KHZ_PER_MTORR

    rows: list[dict] = []

    def add(case, quantity, value, err, unit, basis, note, status):
        rows.append(dict(case=case, quantity=quantity, value=value, err=err,
                         unit=unit, basis=basis, note=note, status=status))

    unit_k = "kHz per 1e12 cm^-3 at 403.15 K"
    add("beta_self_6s", "anchored", *cells(b["beta6_khz"], b["err_khz"]), unit_k,
        "measured self-broadening of the 5S-7S line (Zameroski et al. 2014), scaled to 5S-6S with impact "
        "theory: the 2/5 power of the ratio of the differences of the van der Waals coefficients and the "
        "ratio of the exchange factors",
        f"calculated value, {b['beta6_khz']:.2f} +- {b['err_khz']:.2f}",
        "CALCULATED")
    add("beta_self_6s", "first_principles", f"{a['beta6_first_principles_khz']:.4f}", "", unit_k,
        "impact width of Lindholm and Foley, computed directly from the 5S-6S van der Waals coefficient",
        "this value contains the absolute scale of the impact formula, which cancels in the scaled value "
        "of the row above",
        "ENVELOPE")
    lead = max(terms, key=terms.get)
    add("beta_self_6s", "rel_uncertainty", f"{100 * b['rel']:.2f}", "", "percent",
        "quadrature sum of the terms of the budget below",
        f"the largest term is {lead} with {100 * terms[lead]:.2f} percent",
        "ENVELOPE")
    add("beta_self_6s_mhz", "anchored", *cells(b["beta6_khz"] / 1e3, b["err_khz"] / 1e3),
        "MHz per 1e12 cm^-3 at 403.15 K",
        "the calculated value in the unit of `rb5s6s.beta.fit_beta_self` and of results/beta_self.csv",
        "",
        "ENVELOPE")

    add("beta_self_7s", "measured", f"{a['beta7_measured_khz']:.4f}",
        f"{a['beta6_err_khz'] / (b['beta6_khz'] / a['beta7_measured_khz']):.2f}", unit_k,
        "Zameroski et al. (2014), 129 +- 13 kHz/mTorr (their Table 3, total uncertainty), converted to a "
        "rate per density at the effective temperature of their fit and scaled to 403.15 K with T^0.3",
        "reference measurement of the scaling",
        "CALIB")
    add("beta_self_7s", "predicted", f"{a['beta7_predicted_khz']:.4f}", "", unit_k,
        "the same impact formula applied to the 5S-7S van der Waals coefficient",
        "comparison of the impact formula with the measurement",
        "ENVELOPE")
    add("beta_self_7s", "recipe_scale_error", f"{100 * b['recipe_scale_error_on_7s']:.2f}", "", "percent",
        "predicted divided by measured, minus one, both at 403.15 K",
        f"{abs(b['recipe_scale_error_on_7s']) / rel_measured:.3f} of the relative uncertainty of the "
        f"measurement ({100 * rel_measured:.2f} percent). The scaling assumes that this error is the same "
        "for 6S and 7S. A dependence on the principal quantum number is not included in the budget",
        "ENVELOPE")

    for key, frac in sorted(terms.items(), key=lambda kv: -kv[1]):
        add("budget", key, f"{100 * frac:.2f}", "", "percent",
            "change of the calculated value when this input is displaced by its uncertainty",
            "term of the quadrature sum (`rb5s6s.vanderwaals.beta_self_budget`)",
            "ENVELOPE")
    add("budget", "anchor_density_uncertainty", "5.00", "", "percent",
        "uncertainty of the vapor density given by Zameroski et al.",
        "contained in their total of 129 +- 13 kHz/mTorr and therefore not added again. It accounts for "
        "the difference from their 129 +- 11",
        "DIAGNOSTIC")

    fit95 = math.sqrt(max(rel_measured ** 2 - 0.01 ** 2 - 0.05 ** 2, 1e-12))
    for lab, t in (("gaussian_1.96", 1.96), ("t_dof6_2.45", 2.447), ("t_dof3_3.18", 3.182)):
        add("measurement_uncertainty_one_sigma", lab,
            f"{100 * math.sqrt((fit95 / t) ** 2 + 0.01 ** 2 + 0.05 ** 2):.2f}", "", "percent",
            "total uncertainty of Zameroski et al. with its fit part divided by this coverage factor, as if "
            "the fit part were a 95 percent interval",
            f"not used. The budget takes the published total of {100 * rel_measured:.2f} percent as one "
            "standard deviation, which is larger", "DIAGNOSTIC")
    add("measurement_uncertainty_one_sigma", "fit_part_95pc", f"{100 * fit95:.2f}", "", "percent",
        "sqrt(13^2 - 6.45^2 - 1.29^2)/129, the total without the two systematic terms",
        "equal to the 11.2 percent that their Section 2.5 rounds to +-11. The two published uncertainties "
        "are therefore the interval of the fit and the total", "CALIB")

    add("anchor", "effective_temperature_k", f"{a['zameroski_eff_t_k']:.1f}",
        f"{(V.zameroski_effective_T('unit') - V.zameroski_effective_T('inv_p2')) / 2:.0f}", "K",
        "the published rate is a slope fitted between 353 and 438 K (their Fig. 7). The effective "
        "temperature is that of the fit, and its uncertainty is half the difference between two weightings "
        "of the points",
        "",
        "ENVELOPE")
    add("anchor", "t_factor_to_403k", f"{a['t_factor']:.6f}", "", "dimensionless",
        f"(403.15/{a['zameroski_eff_t_k']:.1f})^0.3",
        "scaling from the effective temperature of the measurement to 130 C. The exponent 0.3 is that of "
        "the impact width at fixed density",
        "CALIB")

    for k, lab in (("c6_5s5s_au", "c6_5s_5s"), ("c6_5s6s_au", "c6_5s_6s"),
                   ("c6_5s7s_au", "c6_5s_7s")):
        add("pair_coefficients", lab, f"{a[k]:.3f}", "", "a.u.",
            "sum over the tabulated dipole matrix elements (`rb5s6s.vanderwaals`)",
            "the scaling uses the differences from the 5S-5S coefficient. With the published 4691 a.u. for "
            f"5S-5S the calculated value changes by {100 * terms['ground_pair_truncation']:.2f} percent",
            "CALIB")

    spread = (T_REF / T_COLD) ** 0.3 - 1.0
    add("fit_convention", "t_independence_cost_70_to_130c", f"{100 * spread:.2f}", "", "percent",
        "(403.15/343.15)^0.3 - 1",
        "the fits of the data use one coefficient between 70 and 130 C (`rb5s6s.beta`), whereas the impact "
        "width at fixed density varies as T^0.3",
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
