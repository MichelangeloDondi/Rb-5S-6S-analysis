"""Comparison of line-shape model forms: Voigt profile against the Lehmann cusp."""

from __future__ import annotations

from typing import Dict, List

import numpy as np
from scipy.optimize import least_squares

from ._compat import trapezoid
from .constants import GAMMA_NAT_HZ
from .lineshape import lorentzian, gaussian, two_sided_exponential
from .linefit import adaptive_halfwidth
from .noise import signal_level, sigma_of_v
from .fitutil import feasible_p0

GNAT = GAMMA_NAT_HZ / 1e6
SHAPES = {"voigt": ("gamma_coll", "gauss"),
          "lehmann": ("gamma_coll", "exp"),
          "full": ("gamma_coll", "gauss", "exp")}

# which forms contain which, so that a comparison can check its own arithmetic
CONTAINS = {"full": ("voigt", "lehmann")}


def info_criteria(chi2: float, k: int, n: int,
                  effective_n: float | None = None) -> Dict:
    """AIC, corrected AIC and BIC (also with an effective sample size) of a weighted fit.

    All criteria use one convention for the chi-squared and the parameter count.
    """
    lnn = float(np.log(n)) if n > 1 else 0.0
    aic = chi2 + 2.0 * k
    denom = n - k - 1
    aicc = aic + (2.0 * k * (k + 1) / denom if denom > 0 else np.inf)
    out = {"chi2": float(chi2), "k": int(k), "n": int(n),
           "aic": float(aic), "aicc": float(aicc), "bic": float(chi2 + k * lnn),
           "penalty_per_param_aic": 2.0, "penalty_per_param_bic": lnn}
    if effective_n is not None:
        if effective_n <= 1:
            raise ValueError(f"effective_n={effective_n} is not a sample size")
        out["effective_n"] = float(effective_n)
        out["bic_eff"] = float(chi2 + k * np.log(effective_n))
    return out


def compare_ic(simple: Dict, rich: Dict, nested: bool = True,
               tol: float = 0.01) -> Dict:
    """Compare two fitted forms under each criterion; a positive difference favors `rich`."""
    out = {"dchi2": simple["chi2"] - rich["chi2"],
           "dk": rich["k"] - simple["k"]}
    crits = ["aic", "aicc", "bic"]
    if "bic_eff" in simple and "bic_eff" in rich:
        crits.append("bic_eff")
    for crit in crits:
        out["d" + crit] = simple[crit] - rich[crit]
    # The numerical differences are the output. A single agree/split label would merge three
    # different situations (marginal, moderate, large but opposed).
    signs = {np.sign(out["d" + c]) for c in crits if out["d" + c] != 0}
    out["panel_split"] = bool(len(signs) > 1)
    viol = nested and (rich["chi2"] - simple["chi2"]) > tol
    out["nesting_violated"] = bool(viol)
    out["interpretable"] = not viol
    if viol:
        out["note"] = (f"the richer form fits worse by "
                       f"{rich['chi2'] - simple['chi2']:.2f} chi2, which it "
                       f"cannot do at its own optimum: this is a convergence "
                       f"failure and no criterion can be read off it")
    return out


def _profile(kind, shape, grid_pad=6.0):
    """Build (grid, area-normalized profile) for a model form from its shape parameters,
    a dictionary with the keys gamma_coll and, optionally, gauss and exp.
    """
    homog = GNAT + max(shape.get("gamma_coll", 0.0), 0.0)
    widths = [homog] + [max(shape[k], 1e-6) for k in ("gauss", "exp") if k in shape]
    span = grid_pad * (sum(widths) + max(widths)) + 5.0
    dnu = max(min(widths) / 12.0, 1e-3)
    n = int(np.ceil(span / dnu)); g = np.arange(-n, n + 1) * dnu
    prof = lorentzian(g, homog)
    if "gauss" in shape:
        prof = np.convolve(prof, gaussian(g, shape["gauss"]), "same") * dnu
    if "exp" in shape:
        prof = np.convolve(prof, two_sided_exponential(g, shape["exp"]), "same") * dnu
    area = trapezoid(prof, g)
    return g, (prof / area if area > 0 else prof)


def fit_form(freqs: List[np.ndarray], volts: List[np.ndarray], kind: str,
             law: Dict = None) -> Dict:
    """Fit all repeats of one condition jointly with the model form `kind`."""
    names = SHAPES[kind]
    ntr = len(freqs)
    # fit window, seeds and weights
    wf, wv, ws, c0s, a0s, b0s = [], [], [], [], [], []
    for nu, v in zip(freqs, volts):
        lev, base = signal_level(v)
        c0 = float(nu[int(np.argmax(lev))])
        m = np.abs(nu - c0) <= adaptive_halfwidth(nu, v)
        wf.append(nu[m]); wv.append(v[m])
        ws.append(sigma_of_v(np.maximum(lev, 0.0), law)[m] if law is not None
                  else np.full(int(m.sum()), max(np.std(np.diff(v)) / np.sqrt(2.0), 1e-6)))
        c0s.append(c0); a0s.append(float(lev.max())); b0s.append(base)
    nshape = len(names)
    seed_shape = {"gamma_coll": 0.3, "gauss": 1.5, "exp": 1.0}
    p0 = [seed_shape[n] for n in names]
    for i in range(ntr):
        p0 += [a0s[i], c0s[i], b0s[i], 0.0]
    p0 = np.array(p0)
    lo = np.full_like(p0, -np.inf); hi = np.full_like(p0, np.inf)
    lo[:nshape] = 0.0
    for i in range(ntr):
        lo[nshape + 4 * i] = 0.0

    def resid(p):
        shape = {names[j]: p[j] for j in range(nshape)}
        g, prof = _profile(kind, shape)
        out = []
        for i in range(ntr):
            A, c, b0, b1 = p[nshape + 4 * i: nshape + 4 * i + 4]
            model = A * np.interp(wf[i] - c, g, prof, left=0.0, right=0.0) + b0 + b1 * wf[i]
            out.append((wv[i] - model) / ws[i])
        return np.concatenate(out)

    p0 = feasible_p0(p0, lo, hi)  # project seed into bounds
    sol = least_squares(resid, p0, bounds=(lo, hi), max_nfev=40000)
    if not sol.success:
        raise RuntimeError(f"{kind} fit failed: {sol.message}")
    n = sum(len(x) for x in wv); k = len(p0)
    chi2 = float(2.0 * sol.cost)
    out = {"kind": kind, "chi2_red": chi2 / max(n - k, 1),
           "shape": {names[j]: float(sol.x[j]) for j in range(nshape)}}
    # all criteria come from one helper, so that every caller uses the same penalty
    out.update(info_criteria(chi2, k, n))
    return out


def compare_forms(freqs, volts, law=None, kinds=("voigt", "lehmann", "full")) -> Dict:
    """Fit each form and return the per-form results, the Voigt-minus-Lehmann difference under
    every criterion, and the nesting checks of the richer form.
    """
    res = {k: fit_form(freqs, volts, k, law) for k in kinds}
    out = {"forms": res}
    if "voigt" in res and "lehmann" in res:
        # a difference of the BIC values
        out["dBIC_voigt_minus_lehmann"] = res["voigt"]["bic"] - res["lehmann"]["bic"]
        out["voigt_vs_lehmann"] = compare_ic(res["voigt"], res["lehmann"],
                                             nested=False)
    for rich, simples in CONTAINS.items():
        if rich not in res:
            continue
        for simple in simples:
            if simple in res:
                out[f"{simple}_vs_{rich}"] = compare_ic(res[simple], res[rich],
                                                        nested=True)
    return out
