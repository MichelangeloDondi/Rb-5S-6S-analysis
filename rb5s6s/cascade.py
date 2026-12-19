"""Hyperfine populations under repeated excitation: the cascade and the depletion it causes."""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = [
    "BRANCHING_F",
    "DRIVEN_F",
    "CascadePopulations",
    "surviving_fraction",
    "amplitude_factor",
    "branching_from_manifold",
]

BRANCHING_F: dict[str, float] = {
    "4121": 0.372478177,
    "4154": 0.347646,
    "4192": 0.248319,
    "4207": 0.223487,
}

DRIVEN_F: dict[str, tuple[str, int]] = {
    "4121": ("87Rb", 1),
    "4154": ("85Rb", 2),
    "4192": ("85Rb", 3),
    "4207": ("87Rb", 2),
}


def surviving_fraction(f: float, cycles: float, p_exc: float = 1.0,
                       repump_rate: float = 0.0) -> float:
    """Return the population remaining in the driven level after ``cycles`` expected excitations."""
    if not 0.0 <= f <= 1.0:
        raise ValueError(f"branching fraction out of range: {f}")
    if not 0.0 <= p_exc <= 1.0:
        raise ValueError(f"excitation probability out of range: {p_exc}")
    if cycles < 0.0:
        raise ValueError(f"cycle count must not be negative: {cycles}")
    loss = f * p_exc
    if repump_rate <= 0.0:
        return math.exp(-loss * cycles)
    # With repumping the driven level relaxes toward a nonzero steady state instead of
    # zero, at the total rate per expected cycle: dN/dn = -loss N + repump (1 - N).
    # The closed-form solution follows.
    total = loss + repump_rate
    steady = repump_rate / total
    return steady + (1.0 - steady) * math.exp(-total * cycles)


def amplitude_factor(peak: str, cycles: float, p_exc: float = 1.0,
                     repump_rate: float = 0.0) -> float:
    """Return the factor by which optical pumping reduces the observed amplitude of a line."""
    f = BRANCHING_F[peak]
    if cycles <= 0.0:
        return 1.0
    # Mean of the geometric decay over the crossing, evaluated on a fine grid:
    # closed forms differ between the repumped and unrepumped cases and the
    # grid is exact enough at this step for an amplitude correction.
    steps = 512
    dt = cycles / steps
    return sum(surviving_fraction(f, k * dt, p_exc, repump_rate)
               for k in range(steps + 1)) / (steps + 1)


@dataclass(frozen=True)
class CascadePopulations:
    """Ground-level populations of one line's two hyperfine levels."""

    peak: str
    cycles: float
    p_exc: float = 1.0
    repump_rate: float = 0.0

    @property
    def driven(self) -> float:
        return surviving_fraction(BRANCHING_F[self.peak], self.cycles,
                                  self.p_exc, self.repump_rate)

    @property
    def undriven(self) -> float:
        return 1.0 - self.driven

    @property
    def isotope(self) -> str:
        return DRIVEN_F[self.peak][0]

    def total(self) -> float:
        """Return the sum of the two populations, which equals 1."""
        return self.driven + self.undriven


def branching_from_manifold(peak: str) -> float:
    """Recompute ``BRANCHING_F[peak]`` on the full Zeeman manifold."""
    try:
        import sympy  # noqa: F401
    except ModuleNotFoundError as exc:  # pragma: no cover - environment
        raise RuntimeError(
            "branching_from_manifold needs sympy: pip install -e '.[cascade]'. "
            "BRANCHING_F carries the committed values without it."
        ) from exc
    from importlib import import_module
    mod = import_module("scripts.run_zeeman_depletion")
    return float(mod.cascade_matrix(DRIVEN_F[peak][0])[DRIVEN_F[peak][1]])
