"""Beams of a real experiment: a returning beam that differs from the forward one, and a beam cut by an aperture."""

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
        self.setting, self.z, self.beam = setting, z, ClippedBeam.with_waist(setting.waist)
        self.peak = self.beam.peak_per_watt * 0.5 * math.pi * setting.waist**2  # over that of a Gaussian beam

    def __call__(self, x, y):
        u = self.peak * self.beam.intensity(np.hypot(x, y), self.z)
        return self.setting.shift * u, self.setting.coupling * u


class Halo:
    """The same for a beam with a weak halo, `width` times wider than the beam, that holds the share `power` of it."""

    def __init__(self, setting, power=0.01, width=2.0):
        self.setting, self.power, self.width = setting, power, width

    def __call__(self, x, y):
        r2 = 2.0 * (x**2 + y**2) / self.setting.waist**2
        u = (1.0 - self.power) * np.exp(-r2) + self.power / self.width**2 * np.exp(-r2 / self.width**2)
        return self.setting.shift * u, self.setting.coupling * u
