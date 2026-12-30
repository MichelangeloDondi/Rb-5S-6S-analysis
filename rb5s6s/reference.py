"""Reference experiment of the chapters: 500 sweeps at five powers, with the noise of 2025.

The vapor has the temperature of the model, 130 °C as in 2025 for the chapters 2 to 7 and 110 °C from chapter 8 on.

For every effect it gives the bias of the polarizability if an analysis neglects the effect, and the statistical
uncertainty if the analysis includes it. The analyses are (a) line center, (b) line shape and (c) joint fit.
"""

from __future__ import annotations

import numpy as np

from .constants import COLLECTION_HALF_LENGTH
from .density import density
from .experiment import speed
from .model import COMPLETE, Line, Setting, curves
from .sweeps import Noise, sweeps
from .three_ways import Series, by_center, by_fit

POWERS = (0.025, 0.075, 0.125, 0.175, 0.225)  # W
COUNT = 100  # sweeps at each power
WIDTHS = {"lorentz": 0.12, "sigma2": 0.37**2}  # collisions at 130 °C in MHz and laser noise in MHz^2 (chapter 5)
START = {"lorentz": 0.1, "sigma2": 0.14}  # first values of the two widths in a fit
STABILITY = 0.1  # MHz, scatter of the laser frequency from sweep to sweep
SAMPLES = 1177.0 / 50.0  # samples of a sweep for each MHz, as in 2025
STEP = 0.2  # MHz. The samples in each step stand as one, which loses nothing
X = np.arange(-25.0, 25.0, STEP)  # MHz
SIGNAL = 4.37  # V, height of the strongest line of 2025, at 225 mW and 130 °C
#: Relative uncertainty of an external measurement of the intensity at the atoms. A typical calibration determines the
#: power of both beams to 3% and the waist to 1%, which enters twice. A precise one determines them to 1% and 0.7%.
LABORATORIES = {"average": 0.036, "very good": 0.017}
LENGTH = 0.1  # relative error of the detected length, which follows from the lens and the slit of the detector
VOLTS = SIGNAL / curves(Setting(length=COLLECTION_HALF_LENGTH), **WIDTHS)["line"].max()  # for one unit of the line


def widths(temperature_C: float) -> dict:
    """The collisional width and the laser noise at another temperature."""
    grown = density(temperature_C) / density(130.0) * ((temperature_C + 273.15) / 403.15) ** 0.3
    return WIDTHS | {"lorentz": WIDTHS["lorentz"] * grown}


def volts(setting) -> float:
    """Signal in V for one unit of the line, which grows with density, speed and waist."""
    t = setting.temperature
    return VOLTS * density(t) / density(130.0) * speed(t) / speed(130.0) * setting.waist / 43e-6


def series(truth, model, x=X, count=COUNT, loss=0.0, **quantities):
    """Sweeps without noise that follow `truth`, for an analysis that assumes `model`.

    Both are functions that give the line for a power, or settings. Each sweep stands for the mean of `count` sweeps
    and carries the noise of this mean. `loss` is the relative loss of the detector at the highest signal, and
    `quantities` are those of the true line beside WIDTHS.
    """
    truth, model = (v if callable(v) else (lambda p, v=v: Line(v.with_(power=p))) for v in (truth, model))
    out = []
    here = truth(POWERS[0]).setting
    unit, quantities = volts(here), widths(here.temperature) | quantities
    largest = SIGNAL * unit / VOLTS  # of the series, close enough for the size of the loss
    for power in POWERS:
        nu, signal, noise = sweeps(truth(power), 1, x, unit, Noise(), None, compression=loss / largest, **quantities)[0]
        out.append(Series(model(power), [(nu, signal, noise / (count * SAMPLES * STEP) ** 0.5)]))
    return out


def three_ways(truth, model=None, ignored=(), x=X, count=COUNT, loss=0.0, true=None, fixed=None, free=None) -> dict:
    """Relative error of the polarizability that a wrong model causes, and statistical error, for the three analyses.

    Everything else is known exactly: power, waist, temperature and retroreflected beam. The line-center analysis takes
    the factor between center and light shift from the model. `ignored` names widths that the analysis leaves out, and
    `loss` is the detector compression, which the analysis neglects. `true` holds further quantities of the true line,
    `fixed` those that the analysis takes as known, and `free` the starting values of those that it fits."""
    model = model or truth
    fixed, free = fixed or {}, free or {}
    first = {name: value for name, value in START.items() if name not in ignored} | free
    start = {"alpha": 1.0} | first
    laser = STABILITY / count**0.5
    data = series(truth, model, x, count, loss, **(true or fixed))
    expected = series(model, model, x, count, **fixed)
    center, right = (by_center(v, reference=laser, start=first, fixed=fixed) for v in (data, expected))
    shape, joint = (by_fit(data, reference, start=start, fixed=fixed) for reference in (np.inf, laser))
    return {
        "usual": (center.alpha / right.alpha - 1.0, center.error / right.alpha),
        "shape": (shape.alpha - 1.0, shape.error),
        "joint": (joint.alpha - 1.0, joint.error),
        "factor": right.alpha,
    }


def length_effect(setting=COMPLETE, relative=LENGTH) -> float:
    """Relative error of the line-center analysis if the detected length is wrong by `relative`."""
    longer, right = (
        by_center(series(setting, setting, length=v), reference=STABILITY / COUNT**0.5, start=dict(START)).alpha
        for v in (1.0 + relative, 1.0)
    )
    return abs(longer / right - 1.0)
