"""The scripts of the figures run with the present library. The images themselves are not written."""

import importlib
import os
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pytest

FIGURES = Path(__file__).resolve().parents[1] / "figures"
NEED_TRACES = {"spectra", "calibration", "noise_and_signal", "wiki_twin"}
SCRIPTS = sorted(p.stem for p in FIGURES.glob("*.py") if p.stem not in ("style", "optics", "layout"))


@pytest.mark.parametrize("name", SCRIPTS)
def test_the_script_draws_its_figure(name, monkeypatch):
    monkeypatch.syspath_prepend(str(FIGURES))
    script = importlib.import_module(name)
    try:
        if name in NEED_TRACES and not os.environ.get("RB5S6S_TRACES"):
            pytest.skip("the raw traces are not public")
        drawn = []
        monkeypatch.setattr(script, "save", lambda fig, file: (fig.canvas.draw(), plt.close(fig), drawn.append(file)))
        script.main()
        assert drawn == [name]
    finally:
        sys.modules.pop(name)
