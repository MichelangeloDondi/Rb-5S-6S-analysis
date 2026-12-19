"""Depletion factor of the transit kernel read from the table of the Monte Carlo (rb5s6s/kernel_validation.py)."""
from __future__ import annotations

import pytest

from rb5s6s import kernel_validation as KV

LINE = "4192"


def _table(factors):
    """Return a table with passing nodes at the given waists, each with the given widening."""
    return {KV.node_key(w): {f"depletion_widening_rel_{LINE}": {"mc": str(x), "verdict": "PASS"}}
            for w, x in factors.items()}


def test_the_factor_at_a_node_is_one_plus_the_widening():
    table = _table({42.0: 0.010, 44.0: 0.020})
    assert KV.depletion_factor(42.0, LINE, table=table) == pytest.approx(1.010)


def test_the_factor_between_two_nodes_is_interpolated_linearly():
    table = _table({42.0: 0.010, 44.0: 0.020})
    assert KV.depletion_factor(43.0, LINE, table=table) == pytest.approx(1.015)


def test_a_waist_outside_the_nodes_is_refused():
    table = _table({42.0: 0.010, 44.0: 0.020})
    with pytest.raises(KV.KernelUnvalidated):
        KV.depletion_factor(45.0, LINE, table=table)


def test_a_gap_wider_than_the_limit_is_refused():
    table = _table({40.0: 0.010, 40.0 + KV.MAX_SPAN_UM + 1.0: 0.020})
    with pytest.raises(KV.KernelUnvalidated):
        KV.depletion_factor(44.0, LINE, table=table)


def test_the_committed_table_gives_a_factor_at_the_assumed_waist():
    factor = KV.depletion_factor(43.0, LINE)
    assert 1.0 < factor < 1.2
