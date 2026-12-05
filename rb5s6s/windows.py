"""The half-widths of the windows in which the moments of the line are taken, defined once."""
from __future__ import annotations

#: the joint vector's half-widths, MHz. Every moment quoted by the MLE is taken here.
QUOTED: tuple[float, ...] = (1.0, 2.0, 5.0, 13.0)

#: computed, written with a reason, never quoted: the windows where an order is at or near its own zero.
DIAGNOSTIC: tuple[float, ...] = (3.0, 8.0, 21.0)

#: the window surface's grid: every quoted and diagnostic member, plus the ends the limits need.
SURFACE: tuple[float, ...] = (0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 13.0, 21.0)

LEGACY: tuple[float, ...] = (3.25, 6.0, 12.0)

#: the orders the record takes at every window.
ORDERS: tuple[int, ...] = (2, 3, 4, 5, 6, 7)


def all_windows() -> tuple[float, ...]:
    """Every half-width the record computes at, sorted: what a surface must span to serve them
    all.
    """
    return tuple(sorted(set(QUOTED) | set(DIAGNOSTIC) | set(SURFACE)))


def role_of(window: float) -> str:
    """`quoted`, `diagnostic`, `surface` or `legacy` for a half-width, so a row can name its own
    role.
    """
    w = float(window)
    if w in QUOTED:
        return "quoted"
    if w in DIAGNOSTIC:
        return "diagnostic"
    if w in LEGACY:
        return "legacy"
    if w in SURFACE:
        return "surface"
    return "unregistered"
