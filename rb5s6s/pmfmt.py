"""Format of the value and uncertainty cells of the results tables."""
from __future__ import annotations

import math


def fmt_err(e: float) -> str:
    """Two significant digits on a positive uncertainty, carry included."""
    if not (e > 0) or not math.isfinite(e):
        return ""
    exp = int(math.floor(math.log10(e)))
    digits = max(0, 1 - exp)
    out = f"{round(e, 1 - exp):.{digits}f}"
    rounded = float(out)
    if rounded > 0:
        digits2 = max(0, 1 - int(math.floor(math.log10(rounded))))
        if digits2 != digits:
            out = f"{e:.{digits2}f}"
    return out


def pm_cells(v: float, e: float) -> tuple[str, str]:
    """(value, err) cell strings, the value matching the err's decimals."""
    es = fmt_err(e)
    if not es:
        return f"{v:.2f}", ""
    dec = len(es.split(".")[1]) if "." in es else 0
    return f"{v:.{dec}f}", es


def in_plain_band(v: float, e: float) -> bool:
    """Whether a value and its uncertainty are printed in plain decimal notation.

    Plain notation applies while the larger of the two magnitudes is at least 1e-3 and the
    printed uncertainty is below 100.
    """
    if not (e > 0) or not math.isfinite(e):
        return True
    if max(abs(v), e) < 1e-3:
        return False
    printed = fmt_err(e)
    try:
        return float(printed) < 100
    except ValueError:
        return True

