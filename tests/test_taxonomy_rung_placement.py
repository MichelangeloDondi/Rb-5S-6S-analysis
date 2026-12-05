"""`_by_rung` places a trace by its own recorded power, and refuses a clash."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
POWERS = np.array([0.025, 0.075, 0.125, 0.175, 0.225])
NCOND, NPOW = 3, 5


@pytest.fixture(scope="module")
def taxo():
    """Import the producer as a module; it must not run anything on import."""
    spec = importlib.util.spec_from_file_location(
        "taxo_for_test", ROOT / "scripts" / "run_observable_taxonomy.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["taxo_for_test"] = mod
    spec.loader.exec_module(mod)
    return mod


def _res(order_per_cond):
    """A res dict whose traces ARRIVE in the given per-condition rung order."""
    powers, block, mu3 = [], [], []
    for ci, order in enumerate(order_per_cond):
        for ri in order:
            powers.append(POWERS[ri])
            block.append(ci)
            mu3.append(100 * ci + ri)
    return ({"powers": np.array(powers), "block": np.array(block)},
            np.array(mu3, float))


WANT = np.array([[100 * c + r for r in range(NPOW)] for c in range(NCOND)],
                float)


def test_the_retired_reshape_disagrees_on_a_shuffled_draw():
    """The defect, shown rather than described."""
    rng = np.random.default_rng(7)
    orders = [list(rng.permutation(NPOW)) for _ in range(NCOND)]
    _, flat = _res(orders)
    assert not np.array_equal(flat.reshape(NCOND, NPOW), WANT), (
        "the retired reshape agreed with the lookup on a shuffled draw, so "
        "this module is no longer testing the defect it exists for")


