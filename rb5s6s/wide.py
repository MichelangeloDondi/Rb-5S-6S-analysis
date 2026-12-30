"""Sweep over the Doppler background: the line, and the absorption of two photons from one beam (chapter 7)."""

from __future__ import annotations

import numpy as np

from .background import background, doppler_sigma, place
from .model import Line, Setting, curves
from .spectrum import area

COMPONENTS = ((85, 3), (85, 2), (87, 2), (87, 1))


class Wide(Line):
    """The line with its background, whose area in the weak-field limit is (1 + mismatch) / 2 of that of the line.

    The quantity `mismatch` is zero for two equal beams with parallel polarizations. The width of the background gives
    the speed of the atoms. The lines of the other three components are not part of the model: `without_others` leaves
    them out of the sweep.
    """

    def evaluate(self, nu, names, mismatch=0.0, speed=1.0, **quantities) -> dict:
        nu, s = np.asarray(nu, float), self.setting
        known = [n for n in names if n != "mismatch"]
        out = super().evaluate(nu, known, speed=speed, **quantities)
        # both photons from one beam: two side lines, each with half of the coupling and the same light shift
        alone = curves(Setting(**{**s.__dict__, "wave": False}), speed=speed, share=0.5, **quantities)

        def shape(factor):
            """Background for the area one, with the speed of the atoms multiplied by `factor`."""
            hot = (s.temperature + 273.15) * factor**2 - 273.15
            return background(nu, 1.0, hot, (s.isotope, s.F), 2.0 * (1.0 + mismatch))

        here = shape(speed)
        for name in known:
            if name == "detuning":
                out[name] = out[name] + area(alone["line"]) * np.gradient(here, nu)
            elif name != "sigma2":  # which does not change the area
                out[name] = out[name] + area(alone[name]) * here
        if "speed" in known:
            out["speed"] = out["speed"] + area(alone["line"]) * (shape(speed + 1e-3) - shape(speed - 1e-3)) / 2e-3
        if "mismatch" in names:
            out["mismatch"] = area(alone["line"]) * here / (1.0 + mismatch)
        return out


def without_others(nu, component=(85, 3), away=40.0) -> np.ndarray:
    """True for the detunings that are far from the lines of the other components."""
    places = [place(*c) - place(*component) for c in COMPONENTS if c != tuple(component)]
    return np.all([np.abs(nu - p) > away for p in places], axis=0)


__all__ = ["Wide", "doppler_sigma", "without_others"]
