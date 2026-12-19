"""Committed intervals have positive width, are not narrower than their grid, and contain
their point estimate."""
from __future__ import annotations

import csv
import re

import pytest

from rb5s6s import config as C

# lo/hi naming conventions used across the results tables
_PAIRS = (("_lo95", "_hi95"), ("_lo68", "_hi68"), ("lo95_", "hi95_"),
          ("_lo", "_hi"))


def _rows():
    for path in sorted(C.RESULTS_DIR.glob("*.csv")):
        try:
            with open(path) as fh:
                head = next(csv.reader(fh))
        except (StopIteration, OSError):
            continue
        if "quantity" not in head or "value" not in head:
            continue
        with open(path) as fh:
            for r in csv.DictReader(fh):
                yield path.name, r


def _numeric(s):
    s = (s or "").strip()
    return float(s) if re.fullmatch(r"[-+]?[0-9]*\.?[0-9]+([eE][-+]?[0-9]+)?", s) else None


def test_no_committed_interval_has_zero_or_negative_width():
    """Every lo/hi pair in the results tables satisfies hi > lo."""
    seen = {}
    for fname, r in _rows():
        q = (r.get("quantity") or "").strip()
        k = (r.get("key") or "").strip()
        v = _numeric(r.get("value"))
        if v is None:
            continue
        seen[(fname, q, k)] = v

    bad = []
    for (fname, q, k), v in sorted(seen.items()):
        for lo_tag, hi_tag in _PAIRS:
            if lo_tag not in q:
                continue
            partner = q.replace(lo_tag, hi_tag)
            hi = seen.get((fname, partner, k))
            if hi is None:
                continue
            if hi <= v:
                bad.append(f"{fname}: {q}={v} but {partner}={hi} "
                           f"(width {hi - v:+.6g}, must be positive)")
            break
    assert not bad, ("a committed interval is not an interval:\n  "
                     + "\n  ".join(bad))


def _partner(fname, quantity, key):
    """The value of `quantity` at `key` in the same file, or None."""
    for f2, r2 in _rows():
        if (f2 == fname and (r2.get("quantity") or "").strip() == quantity
                and (r2.get("key") or "").strip() == key):
            return _numeric(r2.get("value"))
    return None


@pytest.mark.parametrize("stem,default_step", [
    ("beta_self", 0.01),
])
def test_a_stated_interval_is_not_narrower_than_its_own_grid(stem, default_step):
    for fname, r in _rows():
        q = (r.get("quantity") or "").strip()
        if q != f"{stem}_lo95":
            continue
        k = (r.get("key") or "").strip()
        lo = _numeric(r.get("value"))
        hi = _partner(fname, f"{stem}_hi95", k)
        if lo is None or hi is None:
            continue
        step = _partner(fname, f"{stem.split('_')[0]}_grid_step", k)
        if step is None:
            step = _partner(fname, "beta_grid_step", k) or default_step
        width = hi - lo
        assert width > step, (
            f"{fname}: {stem} 95% interval [{lo}, {hi}] is {width:.6g} wide "
            f"against a grid step of {step}. An interval no wider than the grid "
            f"that resolves it is a membership test, not a crossing. Refine the "
            f"grid instead of widening the interval.")


def test_a_stated_interval_contains_its_own_point_estimate():
    """A stated interval contains its own best-fit value."""
    bad = []
    for fname, r in _rows():
        q = (r.get("quantity") or "").strip()
        if not q.endswith("_lo95"):
            continue
        stem = q[: -len("_lo95")]
        k = (r.get("key") or "").strip()
        lo = _numeric(r.get("value"))
        hi = _partner(fname, f"{stem}_hi95", k)
        if lo is None or hi is None:
            continue
        for cand in (f"{stem}_min", stem, f"{stem}_best", f"{stem}_fit"):
            point = _partner(fname, cand, k)
            if point is None:
                continue
            if not (lo <= point <= hi):
                bad.append(f"{fname}: {cand}={point} at key '{k}' is outside "
                           f"its own 95% interval [{lo}, {hi}]")
            break
    assert not bad, ("a committed interval excludes its own point estimate:\n  "
                     + "\n  ".join(bad))
