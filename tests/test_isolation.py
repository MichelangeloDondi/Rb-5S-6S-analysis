"""A fit that leaves out an effect must not change the next one in the same process (chapter 17, focus.py)."""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

from rb5s6s import model, two_beams

FOLDER = Path(__file__).resolve().parents[1] / "chapters" / "17_new_campaign"


@pytest.fixture(scope="module")
def focus():
    sys.path.insert(0, str(FOLDER))
    spec = importlib.util.spec_from_file_location("focus_of_chapter_17", FOLDER / "focus.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    sys.path.remove(str(FOLDER))


def line():
    return model.curves(model.COMPLETE.with_(isotope=87, F=1))["line"]


def test_nothing_of_a_lacking_model_stays(focus):
    kept, back = (model.component, two_beams.component, model.meeting), model.component(85, 3).back
    before = line()
    for name in focus.PARTS:
        with focus.lacking(focus.WIDE, name):
            if name == "loss into the other F":
                assert not np.array_equal(line(), before)
                assert model.component(85, 3).back == two_beams.component(85, 3).back == 1.0
        assert (model.component, two_beams.component, model.meeting) == kept, name
    with pytest.raises(ZeroDivisionError), focus.lacking(focus.SMALL, "loss into the other F"):
        raise ZeroDivisionError
    assert (model.component, two_beams.component, model.meeting) == kept
    assert model.component(85, 3).back == two_beams.component(85, 3).back == back < 0.8
    assert np.array_equal(line(), before)
