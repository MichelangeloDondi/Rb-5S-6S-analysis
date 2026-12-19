"""Model comparison reported as a vector of evidence (several criteria), not as a single verdict."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

__all__ = [
    "ModelFit",
    "ComparisonEvidence",
    "compare",
    "interpret_model_comparison",
    "UNCALIBRATED",
]

UNCALIBRATED = True
_UNCALIBRATED_NOTE = (
    "UNCALIBRATED: bootstrap_p has no measured coverage for this noise "
    "structure; use it as an ordering statistic and not as a probability"
)


@dataclass(frozen=True)
class ModelFit:
    """One fitted model, reduced to what a comparison needs."""

    name: str
    chi2: float
    k: int
    n: int
    n_eff: float | None = None
    chi2_eff: float | None = None

    def __post_init__(self) -> None:
        if self.chi2 < 0:
            raise ValueError(f"{self.name}: chi2 must not be negative")
        if self.k < 0 or self.n <= 0:
            raise ValueError(f"{self.name}: bad parameter or point count")
        if self.n_eff is not None and not (0 < self.n_eff <= self.n):
            raise ValueError(f"{self.name}: n_eff must lie in (0, n]")
        if self.chi2_eff is not None and self.n_eff is None:
            raise ValueError(f"{self.name}: chi2_eff without n_eff is a "
                             "partial treatment and is rejected")

    def bic(self, effective: bool = False) -> float:
        """BIC with the raw sample size, or with the effective sample size n_eff."""
        if not effective:
            return self.chi2 + self.k * math.log(self.n)
        if self.n_eff is None or self.chi2_eff is None:
            raise ValueError(
                f"{self.name}: the effective BIC needs both chi2_eff and "
                "n_eff; supplying only the effective count would inflate the "
                "chi2 gain against a reduced penalty")
        return self.chi2_eff + self.k * math.log(self.n_eff)

    def aic(self) -> float:
        """Akaike information criterion, chi2 + 2 k."""
        return self.chi2 + 2 * self.k

    def aicc(self, effective: bool = False) -> float:
        """AIC with the small-sample correction, raw or effective; infinite if n - k - 1 <= 0."""
        if effective and (self.n_eff is None or self.chi2_eff is None):
            raise ValueError(f"{self.name}: the effective AICc needs both "
                             "chi2_eff and n_eff")
        n = self.n_eff if effective else self.n
        base = (self.chi2_eff if effective else self.chi2) + 2 * self.k
        denom = n - self.k - 1
        if denom <= 0:
            return math.inf
        return base + 2 * self.k * (self.k + 1) / denom


@dataclass(frozen=True)
class ComparisonEvidence:
    """Several statistics comparing one pair of nested models."""

    simpler: str
    richer: str
    delta_chi2: float
    delta_k: int
    likelihood_ratio_valid: bool
    f_statistic: float | None
    f_validity: str
    f_reason: str
    delta_bic: float
    delta_bic_eff: float | None
    delta_aic: float
    delta_aicc: float
    delta_aicc_eff: float | None
    bootstrap_p: float | None = None
    notes: tuple[str, ...] = field(default_factory=tuple)

    def favors_richer(self) -> dict[str, bool | None]:
        """For each criterion, whether it favors the richer model."""
        return {
            "delta_bic": self.delta_bic > 0,
            "delta_bic_eff": None if self.delta_bic_eff is None else self.delta_bic_eff > 0,
            "delta_aic": self.delta_aic > 0,
            "delta_aicc": self.delta_aicc > 0,
            "delta_aicc_eff": None if self.delta_aicc_eff is None else self.delta_aicc_eff > 0,
        }


def compare(simpler: ModelFit, richer: ModelFit, *,
            nested: bool = True, bootstrap_p: float | None = None) -> ComparisonEvidence:
    """Compute the evidence (chi-squared change, F ratio, BIC, AIC, AICc) for a pair of models."""
    if richer.k <= simpler.k:
        raise ValueError("the richer model must carry more parameters")
    if richer.n != simpler.n:
        raise ValueError("the two fits must be over the same points")

    dk = richer.k - simpler.k
    dchi2 = simpler.chi2 - richer.chi2

    dof = richer.n - richer.k
    if not nested:
        f_stat, validity = None, "not applicable"
        reason = "the models are not nested, so an F ratio has no meaning here"
    elif dof <= 0:
        f_stat, validity = None, "undefined"
        reason = "no residual degrees of freedom"
    else:
        f_stat = (dchi2 / dk) / (richer.chi2 / dof)
        validity = "conditional"
        reason = ("correlated samples and a fitted noise law: the reference "
                  "distribution is not F even after an n_eff substitution")
        if simpler.n_eff is not None and simpler.n_eff < simpler.n:
            reason += (f"; measured independence is {simpler.n_eff:.0f} of "
                       f"{simpler.n} points")

    notes = [_UNCALIBRATED_NOTE] if bootstrap_p is not None else []
    if simpler.chi2_eff is None or richer.chi2_eff is None:
        notes.append("no whitened chi2 supplied: the effective criteria are "
                     "absent, not equal to their raw counterparts")

    return ComparisonEvidence(
        simpler=simpler.name, richer=richer.name,
        delta_chi2=dchi2, delta_k=dk,
        likelihood_ratio_valid=bool(nested and dof > 0),
        f_statistic=f_stat, f_validity=validity, f_reason=reason,
        delta_bic=simpler.bic() - richer.bic(),
        delta_bic_eff=(simpler.bic(True) - richer.bic(True))
        if (simpler.chi2_eff is not None and richer.chi2_eff is not None) else None,
        delta_aic=simpler.aic() - richer.aic(),
        delta_aicc=simpler.aicc() - richer.aicc(),
        delta_aicc_eff=(simpler.aicc(True) - richer.aicc(True))
        if (simpler.chi2_eff is not None and richer.chi2_eff is not None) else None,
        bootstrap_p=bootstrap_p,
        notes=tuple(notes),
    )


def interpret_model_comparison(ev: ComparisonEvidence,
                               decisive_bic: float = 6.0) -> dict[str, object]:
    """Classify the evidence as unresolved, assumption-dependent, convention-dependent or robust.

    Differences below `decisive_bic` in every criterion are unresolved. If the raw and the
    effective criteria disagree, the answer depends on the treatment of correlation. If the
    criteria disagree among themselves, it depends on the convention. Otherwise it is robust.
    """
    directions = {k: v for k, v in ev.favors_richer().items() if v is not None}
    magnitudes = [abs(x) for x in (ev.delta_bic, ev.delta_bic_eff,
                                   ev.delta_aic, ev.delta_aicc,
                                   ev.delta_aicc_eff) if x is not None]

    raw = {k: v for k, v in directions.items() if not k.endswith("_eff")}
    eff = {k: v for k, v in directions.items() if k.endswith("_eff")}

    if max(magnitudes) < decisive_bic:
        verdict = "unresolved"
        why = (f"the largest criterion separation is {max(magnitudes):.2f}, "
               f"below the {decisive_bic} treated as decisive")
    elif eff and set(raw.values()) != set(eff.values()):
        verdict = "assumption-dependent"
        why = ("the raw and effective-sample-size forms point opposite ways, "
               "so the answer depends on the correlation treatment rather "
               "than on the models")
    elif len(set(directions.values())) > 1:
        verdict = "convention-dependent"
        why = ("the criteria disagree among themselves, so which model is "
               "preferred is a choice of convention")
    else:
        verdict = "robust"
        why = ("every available criterion agrees in direction and at least "
               "one separates decisively")

    return {
        "verdict": verdict,
        "reason": why,
        "favors_richer": (None if verdict in ("unresolved", "convention-dependent",
                                               "assumption-dependent")
                           else next(iter(directions.values()))),
        "directions": directions,
        "uncalibrated": UNCALIBRATED,
        "f_validity": ev.f_validity,
    }
