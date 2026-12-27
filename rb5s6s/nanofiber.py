"""The line 5S-6S of cold atoms around a nanofiber: guided light, light shift, coupling and the attraction of the glass.

The nanofiber is a glass cylinder in vacuum that guides only its fundamental mode HE11. The fields are those of F. Le
Kien et al., Opt. Commun. 242, 445 (2004). All frequencies are those of the transition in MHz.
"""

from __future__ import annotations

from math import pi

import numpy as np
from scipy.optimize import brentq
from scipy.special import jv, jvp, kv, kvp

from .constants import A0, ALPHA_AU, EPS0, HARTREE, WAVELENGTH, C, H
from .experiment import two_photon_element
from .polarizability import DELTA_ALPHA, ELEMENTS

INDEX = 1.4504  # of silica at 993 nm
INDEX_795 = 1.4533


class Mode:
    """Fundamental mode of a nanofiber with the radius `a` for one wavelength, both in m."""

    def __init__(self, a: float, wavelength: float = WAVELENGTH, index: float = INDEX):
        self.a, self.index, self.k = a, index, 2.0 * pi / wavelength
        self.beta = self._propagation(self.k)
        step = 1e-4 * self.k
        self.group = 2.0 * step / (self._propagation(self.k + step) - self._propagation(self.k - step))  # over c
        self.scale = 1.0
        self.scale = self._power() ** -0.5

    def _propagation(self, k):
        """Solution of the equation of the mode HE11 for the propagation constant in 1/m."""
        n = self.index

        def equation(beta):
            h, q = np.sqrt((n * k) ** 2 - beta**2) * self.a, np.sqrt(beta**2 - k**2) * self.a
            glass, vacuum = jv(0, h) / (h * jv(1, h)), kvp(1, q) / (q * kv(1, q))
            root = np.hypot((n**2 - 1) / (2 * n**2) * vacuum, beta / (n * k) * (q**-2 + h**-2))
            return glass + (n**2 + 1) / (2 * n**2) * vacuum - h**-2 + root

        beta = np.linspace(k * (1 + 1e-6), n * k * (1 - 1e-9), 4000)
        v = np.array([equation(b) for b in beta])
        i = np.flatnonzero((v[:-1] * v[1:] < 0) & (np.abs(v[:-1]) < 5) & (np.abs(v[1:]) < 5))[-1]
        return brentq(equation, beta[i], beta[i + 1], xtol=1e-3)

    def field(self, r):
        """Radial, azimuthal and longitudinal amplitude in V/m at the radius r, for 1 W of quasi-circular light."""
        n, a, beta, r = self.index, self.a, self.beta, np.asarray(r, float)
        h, q = np.sqrt((n * self.k) ** 2 - beta**2), np.sqrt(beta**2 - self.k**2)
        s = ((h * a) ** -2 + (q * a) ** -2) / (
            jvp(1, h * a) / (h * a * jv(1, h * a)) + kvp(1, q * a) / (q * a * kv(1, q * a))
        )
        ratio, outside = jv(1, h * a) / kv(1, q * a), r >= a
        out, into = np.where(outside, r, a), np.where(outside, a, r)
        k0, k2 = (1 - s) * kv(0, q * out), (1 + s) * kv(2, q * out)
        j0, j2 = (1 - s) * jv(0, h * into), (1 + s) * jv(2, h * into)
        radial = np.where(outside, beta / (2 * q) * ratio * (k0 + k2), beta / (2 * h) * (j0 - j2))
        around = np.where(outside, -beta / (2 * q) * ratio * (k0 - k2), -beta / (2 * h) * (j0 + j2))
        along = np.where(outside, ratio * kv(1, q * out), jv(1, h * into))
        return 1j * self.scale * radial, self.scale * around, self.scale * along

    def _power(self):
        """Power of the light, from its energy per length and the group velocity."""
        x, w = np.polynomial.legendre.leggauss(200)
        far = self.a + 12.0 / np.sqrt(self.beta**2 - self.k**2)
        total = 0.0
        for low, high, n in ((0.0, self.a, self.index), (self.a, far, 1.0)):
            r = low + 0.5 * (high - low) * (x + 1.0)
            total += 0.5 * (high - low) * np.sum(w * 2.0 * pi * r * n**2 * sum(abs(e) ** 2 for e in self.field(r)))
        return 0.5 * EPS0 * C * self.group * total

    def standing_wave(self, r, angle, z, power, polarization="linear"):
        """Square of the field and size of its scalar product with itself in (V/m)^2, for `power` in W from each end.

        "linear": the same quasi-linear polarization from both ends, along angle 0. "crossed": two quasi-linear
        polarizations at a right angle. "circular": two fields that rotate in the same sense in space.
        """
        radial, around, along = self.field(r)
        ends = np.sqrt(power) * np.exp(1j * self.beta * z), np.sqrt(power) * np.exp(-1j * self.beta * z)
        field = 0.0
        for i, (end, sign) in enumerate(zip(ends, (1, -1))):
            if polarization == "circular":
                field = field + end * np.array(np.broadcast_arrays(radial, around, sign * along, angle)[:3])
                continue
            phi = angle - 0.5 * pi * (i if polarization == "crossed" else 0)
            parts = radial * np.cos(phi), 1j * around * np.sin(phi), sign * along * np.cos(phi)
            field = field + np.sqrt(2.0) * end * np.array(parts)
        return np.sum(np.abs(field) ** 2, axis=0), np.abs(np.sum(field**2, axis=0))


def light_shift(square):
    """Light shift from the square of the amplitude of the field in (V/m)^2."""
    return -0.25e-6 * DELTA_ALPHA * ALPHA_AU / H * square


def coupling(product):
    """Two-photon Rabi frequency from the scalar product of the field with itself in (V/m)^2."""
    return 0.5e-6 * two_photon_element() * ALPHA_AU / H * product


def attraction(index: float = INDEX) -> float:
    """Difference between the van der Waals coefficients C3 of 6S and 5S at a flat glass surface, in MHz um^3."""
    square = {state: 0.5 * sum(d**2 for pair in rows.values() for d, _ in pair) for state, rows in ELEMENTS.items()}
    unit = 1e-6 * HARTREE / H * (1e6 * A0) ** 3
    return (index**2 - 1) / (index**2 + 1) * (square["6S"] - square["5S"]) / 12.0 * unit
