"""The joint fit of chapter 17 for a light shift whose sign is not known."""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

FOLDER = Path(__file__).resolve().parents[1] / "chapters" / "17_new_campaign"


@pytest.mark.parametrize("on", (False, True))
def test_a_line_is_found_where_it_was_recorded(on, monkeypatch):
    """The recordings are calibrated with lines of the calculated light shift, so a line of the opposite one lies
    elsewhere in the mean spectrum."""
    monkeypatch.syspath_prepend(str(FOLDER))
    spec = importlib.util.spec_from_file_location("fit_of_chapter_17", FOLDER / "fit.py")
    fit = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, fit)  # its dataclass looks for its module
    spec.loader.exec_module(fit)
    here = fit.line(0, fit.STRONGEST, on)
    own = fit.of_line(fit.law(fit.first() | {"alpha": -1.0}, 0, fit.STRONGEST, 1, on)[0])
    x = np.arange(-60.0, 60.0, fit.STEP)
    recorded = 0.7 * here.evaluate(x - 1.73, ["line"], **own)["line"] + 0.01 + 1e-5 * x
    assert fit.place_of(here, own, x, recorded, np.full(x.size, 20.0)) == pytest.approx(1.73, abs=2e-3)
