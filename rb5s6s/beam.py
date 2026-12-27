"""Intensity of the drive beam near its focus, for a Gaussian beam and for a beam clipped by the modulator."""

from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import RectBivariateSpline
from scipy.optimize import brentq
from scipy.special import j0

from .constants import BORE_RADIUS, LENS_F, WAIST, WAVELENGTH


class GaussianBeam:
    """Ideal Gaussian beam with the 1/e^2 radius `waist` at z = 0."""

    def __init__(self, waist: float = WAIST, wavelength: float = WAVELENGTH):
        self.waist = float(waist)
        self.rayleigh = math.pi * self.waist**2 / wavelength
        self.peak_per_watt = 2.0 / (math.pi * self.waist**2)  # intensity at the focus for 1 W, W/m^2

    def radius(self, z):
        """1/e^2 radius at the axial position z."""
        return self.waist * np.sqrt(1.0 + (np.asarray(z, float) / self.rayleigh) ** 2)

    def intensity(self, r, z):
        """Intensity at (r, z) relative to the center of the focus."""
        w = self.radius(z)
        return (self.waist / w) ** 2 * np.exp(-2.0 * np.asarray(r, float) ** 2 / w**2)


class ClippedBeam:
    """Gaussian beam of radius `input_radius` at the modulator, clipped by its bore and focused by the lens.

    The field near the focus follows from the Fresnel integral over the bore. The bore is taken at the lens, and z is
    measured from the focal plane. The waist is the 1/e^2 radius of the intensity in this plane.
    """

    def __init__(
        self,
        input_radius: float,
        bore: float = BORE_RADIUS,
        focal: float = LENS_F,
        wavelength: float = WAVELENGTH,
        z_max: float = 8e-3,
        r_max: float = 5e-4,
    ):
        self.input_radius, self.bore, self.focal = float(input_radius), float(bore), float(focal)
        self.k = 2.0 * math.pi / wavelength
        x, w = np.polynomial.legendre.leggauss(200)
        self._rho = 0.5 * self.bore * (x + 1.0)
        self._weight = 0.5 * self.bore * w * self._rho * np.exp(-((self._rho / self.input_radius) ** 2))
        power = 0.5 * math.pi * self.input_radius**2 * -math.expm1(-2.0 * (self.bore / self.input_radius) ** 2)
        focus = self._field_squared(np.zeros(1), 0.0)[0]
        self.peak_per_watt = focus / power  # per transmitted watt, W/m^2
        self.waist = self._radius_at(0.0)
        self.rayleigh = math.pi * self.waist**2 / wavelength  # of a Gaussian beam with the same waist
        self.z_max, self.r_max = float(z_max), float(r_max)
        z, r = np.linspace(-self.z_max, self.z_max, 81), np.linspace(0.0, self.r_max, 501)
        table = np.array([self._field_squared(r, zi) for zi in z]) / focus
        self._table = RectBivariateSpline(z, r, table)
        self._radius = np.array([self._radius_at(zi) for zi in z])
        self._z = z

    def _field_squared(self, r, z: float) -> np.ndarray:
        b = self.focal + z
        phase = np.exp(-0.5j * self.k * (z / self.focal) * self._rho**2 / b)
        return (self.k / b) ** 2 * np.abs(j0(self.k * np.outer(r, self._rho) / b) @ (self._weight * phase)) ** 2

    def field(self, r, z: float) -> np.ndarray:
        """Complex field at the distances r from the axis and at the place z, over that at the center of the focus."""

        def at(r, z):
            b = self.focal + z
            phase = np.exp(-0.5j * self.k * (z / self.focal) * self._rho**2 / b)
            lens = j0(self.k * np.outer(r, self._rho) / b) @ (self._weight * phase)
            return self.k / b * lens * np.exp(0.5j * self.k * np.asarray(r, float) ** 2 / b)

        return at(np.atleast_1d(r), float(z)) / abs(at(np.zeros(1), 0.0)[0])

    def _radius_at(self, z: float) -> float:
        center = self._field_squared(np.zeros(1), z)[0]
        r = np.linspace(0.0, 4.0 * self.focal / (self.k * min(self.bore, self.input_radius)) * 4.0, 400)
        below = int(np.argmax(self._field_squared(r, z) < center * math.exp(-2.0)))
        return brentq(
            lambda s: self._field_squared(np.array([s]), z)[0] - center * math.exp(-2.0), r[below - 1], r[below]
        )

    @classmethod
    def with_waist(cls, waist: float = WAIST, **kwargs) -> "ClippedBeam":
        """The clipped beam whose focus has the given waist.

        With the 3 mm bore and the 150 mm lens no input beam gives a waist below 41 um, the focus of a uniform beam.
        """
        bore, focal = kwargs.get("bore", BORE_RADIUS), kwargs.get("focal", LENS_F)
        k = 2.0 * math.pi / kwargs.get("wavelength", WAVELENGTH)
        x, w = np.polynomial.legendre.leggauss(200)
        rho = 0.5 * bore * (x + 1.0)
        amplitude = j0(k * waist * rho / focal)

        def excess(log_radius):  # field at the radius `waist`, minus 1/e of the field on the axis
            g = w * rho * np.exp(-((rho / math.exp(log_radius)) ** 2))
            return float(g @ amplitude / g.sum()) - math.exp(-1.0)

        lo, hi = math.log(0.05 * bore), math.log(50.0 * bore)
        if excess(hi) > 0.0:
            raise ValueError(f"a waist of {waist * 1e6:.1f} um is below the focus of the uniformly lit bore")
        return cls(math.exp(brentq(excess, lo, hi, xtol=1e-12)), **kwargs)

    def radius(self, z):
        """1/e^2 radius of the profile at the axial position z, relative to the axis at that z."""
        return np.interp(z, self._z, self._radius)

    def intensity(self, r, z):
        """Intensity at (r, z) relative to the center of the focus, and zero outside the table."""
        r, z = np.broadcast_arrays(np.asarray(r, float), np.asarray(z, float))
        inside = r <= self.r_max
        out = np.zeros(r.shape)
        out[inside] = np.maximum(self._table.ev(z[inside], r[inside]), 0.0)
        return out
