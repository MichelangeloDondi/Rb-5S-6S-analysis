"""Coordinates built from the windowed moments of the line (ratios and window derivatives).

The module also selects which coordinates enter a likelihood, according to the bias of each
coordinate measured on the digital twin, and provides the replica covariance and the
log-likelihood of the moment block.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

import numpy as np

from rb5s6s._compat import trapezoid
from rb5s6s.moments import linear_baseline, wing_baseline

__all__ = [
    "windowed_moments_fixed_center",
    "raw_window_moment",
    "window_derivative",
    "tent_window_moment",
    "cross_product_estimate",
    "Coordinate",
    "NAMED_RATIOS",
    "NAMED_ANCHOR",
    "s0_w0_power",
    "build_catalog",
    "CoordinateTrial",
    "Selection",
    "select_coordinates",
    "hartlap_factor",
    "dodelson_schneider_factor",
    "shrink_to_diagonal",
    "ReplicaCovariance",
    "replica_covariance",
    "moment_block_nll",
    "monomial_to_legendre",
    "legendre_window_moments",
    "whitened_set_bias",
    "shannon_coordinate_budget",
    "moment_s0_support",
]

BaselineArg = Union[str, float, None, Tuple[str, Tuple[float, float], Tuple[float, float]]]


def _apply_baseline(grid: np.ndarray, y: np.ndarray, baseline: BaselineArg) -> np.ndarray:
    """Subtract the baseline, with the convention of `moments._centered_window_moments`.

    "wings" subtracts the scalar pedestal of `wing_baseline`, None leaves the trace unchanged,
    a number subtracts that scalar, and `("linear", (lo, hi), (lo, hi))` subtracts the line of
    `linear_baseline` through the two strips.
    """
    if isinstance(baseline, str) and baseline == "wings":
        return y - wing_baseline(grid, y)
    if baseline is None:
        return y
    if isinstance(baseline, (tuple, list)) and len(baseline) == 3 and baseline[0] == "linear":
        line = linear_baseline(grid, y, baseline[1], baseline[2])
        return y - line
    return y - float(baseline)


def _fixed_center_core(nu: np.ndarray, y: np.ndarray, center: float, half_width: float, top: int,
                        baseline: BaselineArg, n_points: int
                        ) -> Tuple[Optional[np.ndarray], Dict[str, float]]:
    """Central moments mu_1..mu_top about the fixed `center`, over [center - half_width, center +
    half_width], from one quadrature, without iteration or recentering.
    """
    grid = np.asarray(nu, dtype=float)
    yb = _apply_baseline(grid, np.asarray(y, dtype=float), baseline)
    w = float(half_width)
    c = float(center)
    if w <= 0:
        raise ValueError(f"_fixed_center_core: half_width must be positive, got {w!r}")
    if (c - w) < grid[0] or (c + w) > grid[-1]:
        return None, {"center": c, "in_span": 0.0}
    g = np.linspace(c - w, c + w, n_points)
    yy = np.interp(g, grid, yb)
    area = trapezoid(yy, g)
    if not (area > 0):
        return None, {"center": c, "in_span": 1.0, "area": float(area)}
    yyn = yy / area
    mu = np.array([trapezoid((g - c) ** k * yyn, g) for k in range(1, top + 1)])
    return mu, {"center": c, "in_span": 1.0, "area": float(area)}


def windowed_moments_fixed_center(nu: np.ndarray, y: np.ndarray, center: float,
                                   windows: Sequence[float], orders: Sequence[int],
                                   baseline: BaselineArg = None, n_points: int = 4001
                                   ) -> Tuple[Dict[float, Dict[int, float]], Dict[float, Dict[str, float]]]:
    """Central moments about a given fixed center, at every window in `windows` and every order
    in `orders`, with the window, interpolation and quadrature conventions of
    `moments.windowed_moments` (see `_fixed_center_core`).
    """
    windows = tuple(float(w) for w in windows)
    orders = tuple(int(o) for o in orders)
    if not windows:
        raise ValueError("windowed_moments_fixed_center: windows is empty")
    if not orders:
        raise ValueError("windowed_moments_fixed_center: orders is empty")
    top = max(orders)
    values: Dict[float, Dict[int, float]] = {}
    info: Dict[float, Dict[str, float]] = {}
    for w in windows:
        mu, inf = _fixed_center_core(nu, y, center, w, top, baseline, n_points)
        info[w] = inf
        if mu is None:
            values[w] = {o: float("nan") for o in orders}
            continue
        values[w] = {o: float(mu[o - 1]) for o in orders}
    return values, info


def raw_window_moment(nu: np.ndarray, y: np.ndarray, center: float, half_width: float, order: int,
                       baseline: BaselineArg = None, n_points: int = 4001) -> float:
    """Unnormalized n-th moment about a fixed center, N_n(W) = integral_{c-W}^{c+W} (x-c)^n
    f(x) dx, with f the baseline-subtracted trace. It is the numerator alone, without division
    by the area of the window.
    """
    grid = np.asarray(nu, dtype=float)
    yb = _apply_baseline(grid, np.asarray(y, dtype=float), baseline)
    w = float(half_width)
    c = float(center)
    n = int(order)
    if w <= 0:
        raise ValueError(f"raw_window_moment: half_width must be positive, got {w!r}")
    if (c - w) < grid[0] or (c + w) > grid[-1]:
        return float("nan")
    g = np.linspace(c - w, c + w, n_points)
    yy = np.interp(g, grid, yb)
    return float(trapezoid((g - c) ** n * yy, g))


def window_derivative(nu: np.ndarray, y: np.ndarray, center: float, half_width: float, order: int,
                       baseline: BaselineArg = None) -> float:
    """Derivative dN_n/dW of the unnormalized moment N_n(W) with respect to the half-width W.

    It equals W^n (f(c + W) + (-1)^n f(c - W)), evaluated on the baseline-subtracted trace f.
    """
    grid = np.asarray(nu, dtype=float)
    yb = _apply_baseline(grid, np.asarray(y, dtype=float), baseline)
    w = float(half_width)
    c = float(center)
    n = int(order)
    if w <= 0:
        raise ValueError(f"window_derivative: half_width must be positive, got {w!r}")
    if (c - w) < grid[0] or (c + w) > grid[-1]:
        return float("nan")
    f_hi = float(np.interp(c + w, grid, yb))
    f_lo = float(np.interp(c - w, grid, yb))
    sign = 1.0 if n % 2 == 0 else -1.0
    return (w ** n) * (f_hi + sign * f_lo)


def tent_window_moment(nu: np.ndarray, y: np.ndarray, center: float, w_max: float, order: int,
                        baseline: BaselineArg = None, n_points: int = 4001,
                        normalize: bool = True) -> float:
    """n-th moment of the trace under a tent (triangular) window of half-width `w_max` centered
    on `center`: weight (w_max - |x - center|) over [center - w_max, center + w_max], zero
    outside it. The moment is divided by the total weight if `normalize` is set.
    """
    grid = np.asarray(nu, dtype=float)
    yb = _apply_baseline(grid, np.asarray(y, dtype=float), baseline)
    wmax = float(w_max)
    c = float(center)
    n = int(order)
    if wmax <= 0:
        raise ValueError(f"tent_window_moment: w_max must be positive, got {wmax!r}")
    if (c - wmax) < grid[0] or (c + wmax) > grid[-1]:
        return float("nan")
    g = np.linspace(c - wmax, c + wmax, n_points)
    yy = np.interp(g, grid, yb)
    tent = wmax - np.abs(g - c)
    weighted = yy * tent
    num = trapezoid((g - c) ** n * weighted, g)
    if not normalize:
        return float(num)
    mass = trapezoid(weighted, g)
    if not (mass > 0):
        return float("nan")
    return float(num / mass)


def cross_product_estimate(*replicas: Iterable[float]) -> Tuple[float, float]:
    """Estimate the product of the means of several quantities from independent replica arrays.

    The element-wise product of the arrays is averaged, which is unbiased because the replicas
    are independent. Returns the estimate and its standard error.
    """
    arrays = [np.asarray(list(a) if not hasattr(a, "__len__") else a, dtype=float) for a in replicas]
    if len(arrays) < 2:
        raise ValueError("cross_product_estimate: need at least two independent replica arrays")
    n = arrays[0].size
    for a in arrays[1:]:
        if a.size != n:
            raise ValueError("cross_product_estimate: replica arrays must have the same length "
                              f"({[a.size for a in arrays]})")
    if n < 2:
        raise ValueError("cross_product_estimate: need at least two paired replicas for a standard error")
    prod = np.ones(n, dtype=float)
    for a in arrays:
        prod = prod * a
    est = float(np.mean(prod))
    se = float(np.std(prod, ddof=1) / math.sqrt(n))
    return est, se


# ----------------------------------------------------------------------------------------------------
# Coordinate catalog: orders, ratios, derivatives and integrals, each with its S0 power
# ----------------------------------------------------------------------------------------------------

def s0_w0_power(factors: Iterable[Tuple[int, int]]) -> Tuple[int, int]:
    """Return (w0_power, s0_power) of a product of moments mu_n^p, given as (n, p) pairs.

    Under the scaling mu_n proportional to S0^n of the bare ramp, the S0 power is the sum of
    n * p. The w0 power is 0. Examples: mu4/mu2^2, mu3^2/mu2^3 and mu1^3/mu3 give (0, 0), so
    they do not depend on S0; mu5/mu3 gives (0, 2), so it depends on S0 and measures the shift.
    """
    total = sum(int(order) * int(power) for order, power in factors)
    return 0, int(total)


NAMED_RATIOS: Dict[str, Tuple[Tuple[int, int], ...]] = {
    "mu4/mu2^2": ((4, 1), (2, -2)),
    "mu3^2/mu2^3": ((3, 2), (2, -3)),
    "mu1^3/mu3": ((1, 3), (3, -1)),
    "mu5/mu3": ((5, 1), (3, -1)),
}
NAMED_ANCHOR: Dict[str, float] = {
    "mu4/mu2^2": 12.0 / 5.0,
    "mu3^2/mu2^3": 8.0 / 25.0,
    "mu1^3/mu3": -40.0,
    "mu5/mu3": 20.0 / 63.0,
}


@dataclass(frozen=True)
class Coordinate:
    """One catalog entry: the structure of a coordinate, before its bias is measured on the
    digital twin.
    """
    name: str
    window: float
    kind: str
    factors: Tuple[Tuple[int, int], ...] = ()
    s0_power: Optional[int] = None
    w0_power: Optional[int] = None
    order: Optional[int] = None
    depends_on: Tuple[Tuple[str, float], ...] = ()
    rank_group: Optional[str] = None
    replicas_needed: int = 1
    anchor: Optional[float] = None

    def trial(self, level: str, bias: float, bias_se: float, replica_sd: float, **kw) -> "CoordinateTrial":
        """Build the `CoordinateTrial` (the counterpart measured on the twin) of this entry.

        The structural fields (`depends_on`, `rank_group`) are copied from the entry, so the
        caller supplies only what the twin measured.
        """
        return CoordinateTrial(coordinate=self.name, window=self.window, level=level, bias=bias,
                                bias_se=bias_se, replica_sd=replica_sd, depends_on=self.depends_on,
                                rank_group=self.rank_group, **kw)


def build_catalog(windows: Sequence[float], max_order: int = 12, *, min_order: int = 1,
                     ratios: Mapping[str, Tuple[Tuple[int, int], ...]] = NAMED_RATIOS,
                     even_derivative_order: int = 2, odd_derivative_order: int = 3,
                     integral_orders: Sequence[int] = (1, 2, 3, 4)) -> Tuple[Coordinate, ...]:
    """Build the catalog of coordinates for the given windows.

    For every window: the moments mu_min_order..mu_max_order, each ratio of `ratios` (also in
    a version from two independent replicas, 'cross'), the window derivatives of one even and
    one odd order, and the tent-window moments of the orders `integral_orders`.
    """
    windows = tuple(float(w) for w in windows)
    if not windows:
        raise ValueError("build_catalog: windows is empty")
    if max_order < min_order:
        raise ValueError(f"build_catalog: max_order ({max_order}) < min_order ({min_order})")
    coords: List[Coordinate] = []
    for w in windows:
        for n in range(min_order, max_order + 1):
            w0p, s0p = s0_w0_power(((n, 1),))
            coords.append(Coordinate(name=f"mu{n}", window=w, kind="moment", factors=((n, 1),),
                                      s0_power=s0p, w0_power=w0p, order=n))
        for name, factors in ratios.items():
            depends = tuple((f"mu{n}", w) for n, _p in factors)
            w0p, s0p = s0_w0_power(factors)
            anchor = NAMED_ANCHOR.get(name)
            coords.append(Coordinate(name=name, window=w, kind="ratio", factors=factors,
                                      s0_power=s0p, w0_power=w0p, depends_on=depends, anchor=anchor))
            coords.append(Coordinate(name=f"{name} (cross)", window=w, kind="cross_ratio",
                                      factors=factors, s0_power=s0p, w0_power=w0p, depends_on=depends,
                                      replicas_needed=2, anchor=anchor))
        coords.append(Coordinate(name=f"dmu{even_derivative_order}/dW", window=w, kind="derivative",
                                  order=even_derivative_order, rank_group=f"deriv_even@{w:g}"))
        coords.append(Coordinate(name=f"dmu{odd_derivative_order}/dW", window=w, kind="derivative",
                                  order=odd_derivative_order, rank_group=f"deriv_odd@{w:g}"))
        for n in integral_orders:
            coords.append(Coordinate(name=f"tent_mu{n}", window=w, kind="integral", order=n))
    return tuple(coords)


@dataclass(frozen=True)
class CoordinateTrial:
    """One trial of a catalog coordinate on the digital twin at one noise level.

    `select_coordinates` reads these rows to apply its selection criteria (a) to (d).
    """
    coordinate: str
    window: float
    level: str
    bias: float
    bias_se: float
    replica_sd: float
    resolved: bool = True
    forecast_ok: Optional[bool] = None
    leverage: Optional[float] = None
    depends_on: Tuple[Tuple[str, float], ...] = ()
    rank_group: Optional[str] = None

    @property
    def key(self) -> Tuple[str, float]:
        return (self.coordinate, self.window)


def _field(row, name: str, default=None):
    """Read `name` from a table row, which may be a `CoordinateTrial`, another object with the
    same attributes, or a mapping (for example one CSV row read as a dictionary), so that
    `select_coordinates` accepts a table of dictionaries directly.
    """
    if isinstance(row, Mapping):
        return row.get(name, default)
    return getattr(row, name, default)


@dataclass(frozen=True)
class Selection:
    """Result of `select_coordinates`: every input cell appears in exactly one of the three
    groups, keyed by `(coordinate, window)`.
    """
    admitted: Tuple[Tuple[str, float], ...]
    diagnostic: Dict[Tuple[str, float], str] = field(default_factory=dict)
    refused: Dict[Tuple[str, float], str] = field(default_factory=dict)

    def __post_init__(self):
        admitted_set = set(self.admitted)
        if len(admitted_set) != len(self.admitted):
            raise ValueError("Selection: a cell is admitted more than once")
        overlap = (admitted_set & set(self.diagnostic)) | (admitted_set & set(self.refused)) \
            | (set(self.diagnostic) & set(self.refused))
        if overlap:
            raise ValueError(f"Selection: {sorted(overlap)} placed in more than one bucket")


def select_coordinates(table: Iterable, *, level: str = "archive", se_frac: float = 0.2,
                        leverage_threshold: float = 0.01, require_leverage: bool = False) -> Selection:
    """Select the coordinates that may enter the likelihood, from a table of twin trials.

    A cell is rejected if its bias has too large a standard error against the replica
    spread (a), if it is below its numerical floor (c) or its bias cannot be forecast across
    neighboring true values (b). It is diagnostic only if its leverage is unmeasured or below
    `leverage_threshold`, or if forecastability was not checked (d). Cells that pass are ranked
    by |bias| / replica_sd and admitted in that order, unless they are an exact function of
    admitted cells or share a rank group with one.
    """
    rows = [r for r in table if _field(r, "level") == level]
    if not rows:
        raise ValueError(f"select_coordinates: no rows at level {level!r}")
    cells: Dict[Tuple[str, float], object] = {}
    for r in rows:
        key = (str(_field(r, "coordinate")), float(_field(r, "window")))
        if key in cells:
            raise ValueError(f"select_coordinates: duplicate row for coordinate {key[0]!r} at "
                              f"window {key[1]:g}, level {level!r}")
        cells[key] = r

    status: Dict[Tuple[str, float], str] = {}
    reason: Dict[Tuple[str, float], str] = {}
    for key, r in cells.items():
        sd = _field(r, "replica_sd")
        se = _field(r, "bias_se")
        if sd is None or not math.isfinite(sd) or not (sd > 0):
            status[key], reason[key] = "REFUSED", "criterion (a): replica_sd is not a usable positive number"
            continue
        if se is None or not math.isfinite(se):
            status[key], reason[key] = "REFUSED", "criterion (a): bias_se is not a usable number"
            continue
        if se > se_frac * sd:
            status[key], reason[key] = "REFUSED", f"criterion (a): bias_se/replica_sd = {se / sd:.3g} > {se_frac:g}"
            continue
        if _field(r, "resolved", True) is False:
            status[key], reason[key] = "REFUSED", "criterion (c): below its numerical floor (halved-grid check)"
            continue
        if _field(r, "forecast_ok", None) is False:
            status[key], reason[key] = "REFUSED", "criterion (b): bias not forecastable across neighboring values"
            continue
        leverage = _field(r, "leverage", None)
        if leverage is None:
            if require_leverage:
                status[key] = "REFUSED"
                reason[key] = "criterion (d): leverage unmeasured and require_leverage=True"
            else:
                status[key] = "DIAGNOSTIC"
                reason[key] = "criterion (d): leverage unmeasured; carried diagnostic"
            continue
        if leverage < leverage_threshold:
            status[key] = "DIAGNOSTIC"
            reason[key] = f"criterion (d): leverage {leverage:.3g} < {leverage_threshold:g}"
            continue
        if _field(r, "forecast_ok", None) is None:
            status[key] = "DIAGNOSTIC"
            reason[key] = "criterion (b): forecastability not yet checked"
            continue
        status[key], reason[key] = "PASS", "criteria (a) to (d) satisfied"

    passed = [k for k, s in status.items() if s == "PASS"]

    def _rank(k):
        r = cells[k]
        sd = _field(r, "replica_sd")
        bias = _field(r, "bias")
        bias = 0.0 if bias is None else abs(bias)
        return (bias / sd if sd else float("inf"), k[0], k[1])
    passed.sort(key=_rank)

    def _deps(k) -> Tuple[Tuple[str, float], ...]:
        return tuple(tuple(d) for d in (_field(cells[k], "depends_on", ()) or ()))

    admitted: List[Tuple[str, float]] = []
    admitted_set: set = set()
    group_used: Dict[str, Tuple[str, float]] = {}
    refused: Dict[Tuple[str, float], str] = {k: v for k, v in reason.items() if status[k] == "REFUSED"}
    diagnostic: Dict[Tuple[str, float], str] = {k: v for k, v in reason.items() if status[k] == "DIAGNOSTIC"}

    for key in passed:
        group = _field(cells[key], "rank_group", None)
        if group is not None and group in group_used:
            other = group_used[group]
            refused[key] = (f"rank_group {group!r} already has an admitted representative "
                             f"({other[0]}@{other[1]:g}); a second order at this window is an exact "
                             f"scalar multiple of the first")
            continue
        depends_on = _deps(key)
        missing = [d for d in depends_on if d not in admitted_set]
        if depends_on and not missing:
            refused[key] = ("an exact function of " +
                             ", ".join(f"{n}@{w:g}" for n, w in depends_on) + ", already admitted")
            continue
        tentative = admitted_set | {key}
        completed = [a for a in admitted
                     if key in _deps(a) and _depends_on_fully_in(_deps(a), tentative)]
        if completed:
            refused[key] = ("admitting this would complete the exact dependency set of " +
                             ", ".join(f"{n}@{w:g}" for n, w in completed))
            continue
        admitted.append(key)
        admitted_set.add(key)
        if group is not None:
            group_used[group] = key

    return Selection(admitted=tuple(admitted), diagnostic=diagnostic, refused=refused)


def _depends_on_fully_in(deps: Tuple[Tuple[str, float], ...], present: set) -> bool:
    """True if every entry of `deps` is in `present`, that is, the set of prerequisites is
    complete.
    """
    return all(d in present for d in deps)


# ----------------------------------------------------------------------------------------------------
# Replica covariance (Hartlap factor, Ledoit-Wolf shrinkage) and log-likelihood of the moment block
# ----------------------------------------------------------------------------------------------------

def hartlap_factor(n_rep: int, n_data: int) -> float:
    """Hartlap factor (n_rep - n_data - 2)/(n_rep - 1) that corrects the bias of the inverse of a
    sample covariance estimated from `n_rep` replicas of `n_data` coordinates.
    """
    n_rep = int(n_rep)
    n_data = int(n_data)
    if n_rep < 2:
        raise ValueError(f"hartlap_factor: need at least two replicas, got {n_rep}")
    if n_data < 1:
        raise ValueError(f"hartlap_factor: n_data must be at least 1, got {n_data}")
    return (n_rep - n_data - 2) / (n_rep - 1)


def dodelson_schneider_factor(n_rep: int, n_data: int, n_params: int) -> float:
    """Dodelson-Schneider factor 1 + B (n_data - n_params) for the covariance of parameter
    estimates, with B = (d - 2)/((d - 1)(d - 4)) and d = n_rep - n_data.
    """
    n_rep = int(n_rep)
    n_data = int(n_data)
    n_params = int(n_params)
    if n_rep < 1 or n_data < 1 or n_params < 0:
        raise ValueError(f"dodelson_schneider_factor: need n_rep >= 1, n_data >= 1, n_params >= 0, "
                          f"got ({n_rep}, {n_data}, {n_params})")
    d = n_rep - n_data
    denom = (d - 1) * (d - 4)
    if denom == 0:
        raise ValueError(f"dodelson_schneider_factor: undefined at n_rep - n_data = {d} "
                          f"(the denominator (d-1)(d-4) vanishes at d = 1 or d = 4)")
    b = (d - 2) / denom
    return 1.0 + b * (n_data - n_params)


def shrink_to_diagonal(X: np.ndarray) -> Tuple[np.ndarray, np.ndarray, float, str]:
    """Shrink the off-diagonal elements of the sample covariance of X (n replicas by p columns).

    Returns the sample covariance, the shrunk covariance, the shrinkage intensity kappa and the
    name of the method: Ledoit-Wolf from scikit-learn if it is installed, otherwise the
    diagonal shrinkage of Schafer and Strimmer.
    """
    X = np.asarray(X, dtype=float)
    n, p = X.shape
    try:
        # optional dependency, checked directly
        from sklearn.covariance import ledoit_wolf  # noqa: PLC0415
        S_shrunk, kappa = ledoit_wolf(X)
        Xc = X - X.mean(0)
        S = (Xc.T @ Xc) / max(n - 1, 1)
        return S, np.asarray(S_shrunk, dtype=float), float(kappa), "sklearn.covariance.ledoit_wolf"
    except ImportError:
        pass
    Xc = X - X.mean(0)
    S = (Xc.T @ Xc) / max(n - 1, 1)
    if n < 3 or p < 2:
        return S, S.copy(), 0.0, "diagonal-shrinkage (Schafer-Strimmer): n or p too small, kappa=0"
    Wbar = S * (n - 1) / n
    norms2 = np.einsum("ki,ki->k", Xc, Xc)
    quad = np.einsum("ki,ij,kj->k", Xc, Wbar, Xc)
    frob2_wbar = float(np.sum(Wbar ** 2))
    term = norms2 ** 2 - 2.0 * quad + frob2_wbar
    c = n / (n - 1.0) ** 3
    pi_total = c * float(term.sum())
    diag_dev = Xc ** 2 - np.diag(Wbar)[None, :]
    pi_diag = c * float((diag_dev ** 2).sum())
    pi_off = max(pi_total - pi_diag, 0.0)
    lam_off = float((Wbar ** 2).sum() - (np.diag(Wbar) ** 2).sum())
    kappa = 0.0 if lam_off <= 0 else float(np.clip(pi_off / lam_off, 0.0, 1.0))
    S_shrunk = S.copy()
    off = ~np.eye(p, dtype=bool)
    S_shrunk[off] = (1.0 - kappa) * S[off]
    return S, S_shrunk, kappa, "diagonal-shrinkage (Schafer-Strimmer): sklearn unavailable"


@dataclass(frozen=True)
class ReplicaCovariance:
    """Covariance and precision matrix of a coordinate vector measured on replicas.

    The shrinkage and the condition numbers are included.
    """
    coord_names: Tuple[str, ...]
    n_rep: int
    n_data: int
    cov: np.ndarray
    cov_shrunk: np.ndarray
    shrinkage_kappa: float
    shrinkage_engine: str
    hartlap: Optional[float]
    precision: np.ndarray
    cond_before: float
    cond_after: float


_NO_HARTLAP_ON_SHRUNK = ("no Hartlap factor: (n_rep-n_data-2)/(n_rep-1) removes the bias of the "
                          "inverse of an unshrunk Wishart sample covariance (Hartlap, Simon & "
                          "Schneider 2007); a shrunk covariance is biased toward its target and "
                          "is not Wishart-distributed, so the correction does not apply to it; "
                          "the coverage of this precision is calibrated on the replicas of the "
                          "twin")


def replica_covariance(X: np.ndarray, coord_names: Optional[Sequence[str]] = None, *,
                        shrinkage: bool = False) -> ReplicaCovariance:
    """Build the `ReplicaCovariance` of a (n_rep, n_data) matrix of coordinate vectors.

    There is one row per independent twin replica and one column per admitted coordinate
    (typically `Selection.admitted` from `select_coordinates`, taken from the same replicas as
    the bias table). Without shrinkage the precision carries the Hartlap factor.
    """
    X = np.asarray(X, dtype=float)
    if X.ndim != 2:
        raise ValueError(f"replica_covariance: X must be 2-D (n_rep, n_data), got shape {X.shape}")
    n_rep, n_data = X.shape
    if coord_names is None:
        coord_names = tuple(f"c{i}" for i in range(n_data))
    coord_names = tuple(coord_names)
    if len(coord_names) != n_data:
        raise ValueError(f"replica_covariance: {len(coord_names)} names for {n_data} columns")
    with np.errstate(divide="ignore", invalid="ignore"):
        cond_before = float(np.linalg.cond(np.cov(X, rowvar=False)))
    if shrinkage:
        S, S_shrunk, kappa, engine = shrink_to_diagonal(X)
        hl: Optional[float] = None
        precision = np.linalg.pinv(S_shrunk)
        engine = f"{engine}; {_NO_HARTLAP_ON_SHRUNK}"
    else:
        Xc = X - X.mean(0)
        S = (Xc.T @ Xc) / max(n_rep - 1, 1)
        S_shrunk, kappa = S.copy(), 0.0
        hl = hartlap_factor(n_rep, n_data)
        precision = hl * np.linalg.pinv(S_shrunk)
        engine = ("none (shrinkage=False): the plain sample covariance, with the Hartlap "
                  "correction (Hartlap, Simon & Schneider 2007; valid here because the "
                  "covariance is unshrunk)")
    cond_after = float(np.linalg.cond(S_shrunk))
    return ReplicaCovariance(coord_names=coord_names, n_rep=n_rep, n_data=n_data, cov=S,
                              cov_shrunk=S_shrunk, shrinkage_kappa=kappa, shrinkage_engine=engine,
                              hartlap=hl, precision=precision, cond_before=cond_before,
                              cond_after=cond_after)


def moment_block_nll(observed: np.ndarray, predicted: np.ndarray, cov: np.ndarray, *,
                      precision: Optional[np.ndarray] = None, n_rep: Optional[int] = None,
                      form: str = "sellentin_heavens") -> float:
    """Negative log-likelihood (up to a constant) of the observed moment vector.

    `form='hartlap'` is the Gaussian form, quad + log det, with the precision corrected by the
    Hartlap factor. `form='sellentin_heavens'` is n_rep log(1 + quad/(n_rep - 1)) + log det.
    The covariance `cov` must be positive definite.
    """
    if form not in ("hartlap", "sellentin_heavens"):
        raise ValueError(f"moment_block_nll: unknown form {form!r}; want 'hartlap' or 'sellentin_heavens'")
    r = np.asarray(observed, dtype=float) - np.asarray(predicted, dtype=float)
    cov = np.asarray(cov, dtype=float)
    if cov.ndim != 2 or cov.shape[0] != cov.shape[1] or cov.shape[0] != r.size:
        raise ValueError(f"moment_block_nll: cov must be ({r.size}, {r.size}), got {cov.shape}")
    sign, logdet = np.linalg.slogdet(cov)
    if sign <= 0:
        raise ValueError("moment_block_nll: cov is not positive definite")
    p = r.size

    if precision is not None:
        prec = np.asarray(precision, dtype=float)
        if prec.shape != cov.shape:
            raise ValueError(f"moment_block_nll: precision shape {prec.shape} does not match cov {cov.shape}")
    else:
        prec = np.linalg.inv(cov)
        if form == "hartlap":
            if n_rep is None:
                raise ValueError("moment_block_nll: form='hartlap' needs n_rep to apply the Hartlap "
                                  "factor when `precision` is not given directly")
            prec = hartlap_factor(n_rep, p) * prec

    quad = float(r @ prec @ r)
    if form == "hartlap":
        return quad + logdet

    if n_rep is None:
        raise ValueError("moment_block_nll: form='sellentin_heavens' needs n_rep")
    nu = int(n_rep) - 1
    if nu <= 0:
        raise ValueError(f"moment_block_nll: form='sellentin_heavens' needs n_rep > 1, got {n_rep}")
    return float(n_rep) * math.log1p(quad / nu) + logdet


def monomial_to_legendre(max_order: int) -> np.ndarray:
    """T with t^n = sum_k T[n, k] P_k(t) on [-1, 1], for n, k = 0..max_order (lower triangular)."""
    from numpy.polynomial import legendre as _leg
    n = int(max_order) + 1
    if n < 1:
        raise ValueError(f"monomial_to_legendre: max_order must be >= 0, got {max_order!r}")
    T = np.zeros((n, n))
    for k in range(n):
        c = np.zeros(k + 1)
        c[k] = 1.0
        row = _leg.poly2leg(c)
        T[k, :len(row)] = row
    return T


def legendre_window_moments(nu: np.ndarray, y: np.ndarray, center: float, half_width: float,
                            max_order: int, baseline: BaselineArg = None, n_points: int = 4001) -> np.ndarray:
    """Legendre projections of the window, L_k = integral_{c-W}^{c+W} P_k((x - c)/W) f(x) dx for
    k = 0..max_order, with f the baseline-subtracted trace. They are unnormalized (the area is
    L_0) and form an orthogonal basis for the moments of the window.
    """
    from numpy.polynomial import legendre as _leg
    grid = np.asarray(nu, dtype=float)
    yb = _apply_baseline(grid, np.asarray(y, dtype=float), baseline)
    w, c, n = float(half_width), float(center), int(max_order)
    if w <= 0:
        raise ValueError(f"legendre_window_moments: half_width must be positive, got {w!r}")
    if (c - w) < grid[0] or (c + w) > grid[-1]:
        return np.full(n + 1, np.nan)
    g = np.linspace(c - w, c + w, n_points)
    yy = np.interp(g, grid, yb)
    tt = (g - c) / w
    out = np.empty(n + 1)
    for k in range(n + 1):
        coef = np.zeros(k + 1)
        coef[k] = 1.0
        out[k] = trapezoid(_leg.legval(tt, coef) * yy, g)
    return out


def whitened_set_bias(bias: np.ndarray, cov: np.ndarray, n_rep: Optional[int] = None) -> Dict[str, float]:
    """Chi-squared of the bias of the whole set of admitted coordinates, whitened by `cov`.

    The criterion on the bias applies to the set, not to each coordinate separately. Returns
    chi2, its expected mean p / n_rep under the null hypothesis, p and the condition number
    of `cov`.
    """
    b = np.asarray(bias, dtype=float).ravel()
    S = np.asarray(cov, dtype=float)
    if S.shape != (b.size, b.size):
        raise ValueError(f"whitened_set_bias: cov is {S.shape}, bias has {b.size} coordinates")
    if not (np.all(np.isfinite(b)) and np.all(np.isfinite(S))):
        raise ValueError("whitened_set_bias: a non-finite bias or covariance entry")
    try:
        Lc = np.linalg.cholesky(S)
    except np.linalg.LinAlgError as e:
        raise ValueError("whitened_set_bias: the covariance is not positive definite, so the set carries a "
                         "coordinate that is a function of the others") from e
    z = np.linalg.solve(Lc, b)
    p = int(b.size)
    return {"chi2": float(z @ z), "null_mean": (p / float(n_rep)) if n_rep else float("nan"),
            "p": float(p), "cond": float(np.linalg.cond(S))}


def shannon_coordinate_budget(half_width_mhz: float, gamma_mhz: float, snr: float) -> float:
    """Number of independent coordinates per trace, about 2 W t_c (bunker1983).

    Here t_c = ln(snr)/(pi Gamma) is the time at which the Fourier transform exp(-pi Gamma t)
    of a Lorentzian line of FWHM Gamma falls to 1/snr of its peak; beyond it the transform is
    noise. W is the half-width of the window.
    """
    if not (half_width_mhz > 0 and gamma_mhz > 0 and snr > 1):
        raise ValueError("shannon_coordinate_budget: needs half_width_mhz > 0, gamma_mhz > 0 and snr > 1")
    return 2.0 * float(half_width_mhz) * math.log(float(snr)) / (math.pi * float(gamma_mhz))


def moment_s0_support(order: int, clean: Iterable[int] = (3, 4, 5, 6, 7, 8, 9, 10, 11, 12)) -> Tuple[int, ...]:
    """S0 powers present in the central moment mu_n.

    The moments are built with the recursion mu_m = sum_k C(m-1, k-1) kappa_k mu_(m-k), where
    kappa_k has the S0 power k for the orders in `clean` and the powers k and 0 otherwise.
    """
    n = int(order)
    if n < 0:
        raise ValueError(f"moment_s0_support: order must be >= 0, got {order!r}")
    clean = {int(k) for k in clean}

    def kappa(k: int) -> Dict[int, float]:
        if k == 1:
            return {}
        return {k: 1.0} if k in clean else {k: 1.0, 0: 1.0}

    def mul(a: Dict[int, float], b: Dict[int, float], s: float = 1.0) -> Dict[int, float]:
        out: Dict[int, float] = {}
        for i, x in a.items():
            for j, v in b.items():
                out[i + j] = out.get(i + j, 0.0) + s * x * v
        return out

    mu: List[Dict[int, float]] = [{0: 1.0}]
    for m in range(1, n + 1):
        acc: Dict[int, float] = {}
        for k in range(1, m + 1):
            for pw, v in mul(kappa(k), mu[m - k], float(math.comb(m - 1, k - 1))).items():
                acc[pw] = acc.get(pw, 0.0) + v
        mu.append({pw: v for pw, v in acc.items() if v != 0.0})
    return tuple(sorted(mu[n]))

