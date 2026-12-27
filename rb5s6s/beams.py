"""Beams of a real experiment, point by point: a returning beam that differs, and a beam cut by an aperture."""

from __future__ import annotations

import math

import numpy as np

from .beam import ClippedBeam


def shift_over_coupling(power=1.0, width=1.0, offset=0.0, angle=0.0) -> float:
    """Light shift over coupling for two Gaussian beams, relative to its value for equal beams.

    `power` and `width` are those of the returning beam over those of the forward beam. `offset` is the distance of the
    two axes in waists of the forward beam, and `angle` the angle between the two linear polarizations. The result is
    the root of the mean square over the line, in which every place counts with its signal.
    """
    both = 1.0 + width**2
    unequal = (1.0 + (power / width) ** 2) * both / (4.0 * power) * np.exp(2.0 * offset**2 / both)
    return np.sqrt(0.5 * (1.0 + unequal)) / np.cos(angle)


class Pair:
    """Light shift and coupling of two unequal Gaussian beams across the focus, for paths.path_line."""

    def __init__(self, setting, width=1.0, offset=0.0, angle=0.0):
        self.setting, self.width, self.offset, self.angle = setting, width, offset * setting.waist, angle

    def __call__(self, x, y):
        s, q = self.setting, self.width
        forward = np.exp(-2.0 * ((x - 0.5 * self.offset) ** 2 + y**2) / s.waist**2)
        back = np.exp(-2.0 * ((x + 0.5 * self.offset) ** 2 + y**2) / (q * s.waist) ** 2) / q**2
        shift = s.shift * (forward + s.retro * back) / (1.0 + s.retro)
        return shift, s.coupling * np.sqrt(forward * back) * math.cos(self.angle)


class Fields:
    """The same for two Gaussian beams from their complex fields, at the place `z` Rayleigh lengths from the focus.

    `distance`, `angle`, `width` and `focus` are the numbers a, b, e and c of two_beams.py, here of any size. Half of
    each difference belongs to the forward beam. The coupling is complex, since its phase changes across the beam.
    """

    def __init__(self, setting, z=0.0, distance=0.0, angle=0.0, width=0.0, focus=0.0):
        self.setting, self.z, self.numbers = setting, z, np.array([distance, angle, width, focus])

    def _field(self, x, y, half):
        """Field of a beam that runs along +z and has `half` of the differences, in units of waist and z_R."""
        place, angle, wider, focus = half * self.numbers
        radius = 1.0 + wider
        q = radius**2 + 1j * (self.z + 2.0 * focus)  # c is half of the distance between the foci
        x = x - place - angle * self.z
        return radius / q * np.exp(-(x**2 + y**2) / q + 2j * angle * x)

    def __call__(self, x, y):
        s, x, y = self.setting, x / self.setting.waist, y / self.setting.waist
        forward, back = self._field(x, y, 0.5), self._field(x, y, -0.5)
        shift = s.shift * (np.abs(forward) ** 2 + s.retro * np.abs(back) ** 2) / (1.0 + s.retro)
        return shift, s.coupling * forward * np.conj(back)


def oval_line(line, transit, ratio, directions=24):
    """The line of a focus with one axis `ratio` times longer than the other, and with the same area as a round one.

    `line` gives the line of a round focus for its transit rate, and `transit` is that of the round focus with the same
    area. On each path an oval Gaussian beam acts like a round one that has its width along this direction.
    """
    angle = np.pi * (np.arange(directions) + 0.5) / directions
    across = np.sqrt(ratio * np.sin(angle) ** 2 + np.cos(angle) ** 2 / ratio)  # one over the width along the path
    return sum(a * line(transit * a) for a in across) / directions


class Clipped:
    """The same for a beam cut by the bore of the modulator, with the same radius at 1/e^2 and the same power."""

    def __init__(self, setting, z=0.0):
        self.setting, self.z = setting, z
        self.beam = ClippedBeam.with_waist(setting.waist, z_max=max(8e-3, 1.1 * abs(z)))
        self.peak = self.beam.peak_per_watt * 0.5 * math.pi * setting.waist**2  # over that of a Gaussian beam

    def __call__(self, x, y):
        u = self.peak * self.beam.intensity(np.hypot(x, y), self.z)
        return self.setting.shift * u, self.setting.coupling * u
