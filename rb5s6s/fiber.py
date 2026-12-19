"""Minimal model of the guided (nanofiber) geometry: transit width and the HE11 mode."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from .constants import C_M_PER_S as c, EPS0_F_PER_M as epsilon_0   # CODATA 2018 values from constants.py throughout
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import jv, jvp, kv, kvp

from .constants import GAMMA_NAT_HZ, K_B_J_PER_K as K_B, M_RB87_KG  # noqa: F401

M_RB87 = M_RB87_KG

# Fused silica, Malitson, at the wavelengths used in this study. The values are an
# ENVELOPE at four decimals: the fourth digit is not significant given the diameter
# uncertainty of the fiber and is kept only so that the mode solution is reproducible.
def n_silica_malitson(lambda_nm: float) -> float:
    """Return the fused silica index from the Malitson (1965) three-term Sellmeier form,
    valid for 0.21-3.71 um.
    """
    l2 = (lambda_nm / 1000.0) ** 2
    return round(math.sqrt(
        1.0
        + 0.6961663 * l2 / (l2 - 0.0684043 ** 2)
        + 0.4079426 * l2 / (l2 - 0.1162414 ** 2)
        + 0.8974794 * l2 / (l2 - 9.896161 ** 2)), 5)


# The tabulated wavelengths used in this study, generated from the function above so
# that each value follows from its source. Tests and callers enumerate this table; a new
# wavelength is added as a key.
N_SILICA = {lam: n_silica_malitson(lam)
            for lam in (480.0, 482.0, 762.0, 780.0, 852.0, 993.4181, 1064.0)}

# The velocity convention is an explicit argument, because "the thermal velocity" names
# two different numbers that differ by 6 percent, which is the size of the effects that
# this model resolves.
VELOCITY_CONVENTIONS = ("mean", "rms")


def thermal_velocity(temperature_k: float, convention: str = "mean") -> float:
    """Return the thermal speed in m/s for the named convention, "mean" or "rms"."""
    if convention not in VELOCITY_CONVENTIONS:
        raise ValueError(
            f"velocity convention {convention!r} not in {VELOCITY_CONVENTIONS}")
    if temperature_k < 0.0:
        raise ValueError("temperature must be non-negative")
    if convention == "mean":
        return math.sqrt(8.0 * K_B * temperature_k / (math.pi * M_RB87))
    return math.sqrt(3.0 * K_B * temperature_k / M_RB87)


@dataclass(frozen=True)
class TransitEstimate:
    """Transit width together with the convention and temperature that produced it."""
    fwhm_hz: float
    convention: str
    temperature_k: float
    decay_length_m: float


def transit_kernel_factor(weight: str = "flux") -> float:
    """Return the ensemble transit factor, computed from its own quadrature."""
    k = {"flux": 1, "speed": 0}[weight]

    def integral(b: float) -> float:
        return quad(lambda t: t ** (4 + k) * math.exp(-t * t)
                    / (t * t + b * b) ** 2, 0.0, math.inf, limit=400)[0]

    half = integral(0.0) / 2.0
    lo, hi = 1e-6, 5.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if integral(mid) > half:
            lo = mid
        else:
            hi = mid
    return lo * math.sqrt(math.pi) / 2.0


TRANSIT_KERNEL_FACTOR = {
    "amplitude_lorentzian": 1.0,     # amplitude Lorentzian, listed for comparison
    "single_velocity": 0.6436,       # squared Lorentzian, sqrt(sqrt(2)-1)
    "ensemble_flux": 0.4387,         # transit_kernel_factor("flux")
    "ensemble_speed": 0.2422,        # transit_kernel_factor("speed")
}


def transit_fwhm(temperature_k: float, decay_length_m: float,
                 convention: str = "mean",
                 alpha: float = 1.0,
                 kernel: str = "ensemble_flux") -> TransitEstimate:
    """Return the guided transit FWHM in Hz, factor * v(T)/(pi*Lambda)."""
    if decay_length_m <= 0.0:
        raise ValueError("decay length must be positive")
    if kernel not in TRANSIT_KERNEL_FACTOR:
        raise ValueError(f"unknown transit kernel {kernel!r}; "
                         f"choose from {sorted(TRANSIT_KERNEL_FACTOR)}")
    if kernel.startswith("ensemble_") and convention != "mean":
        raise ValueError(
            f"transit kernel {kernel!r} is normalized to the mean speed, so "
            f"convention={convention!r} would apply the speed ratio twice. "
            f"Use convention='mean' with an ensemble kernel, or a "
            f"single-velocity kernel with another convention")
    v = thermal_velocity(temperature_k, convention)
    if alpha != 1.0:
        # v already carries T**0.5; rescale to T**(alpha/2).
        v = v * (temperature_k ** ((alpha - 1.0) / 2.0)) if temperature_k > 0 else 0.0
    factor = TRANSIT_KERNEL_FACTOR[kernel]
    return TransitEstimate(fwhm_hz=factor * v / (math.pi * decay_length_m),
                           convention=convention,
                           temperature_k=temperature_k,
                           decay_length_m=decay_length_m)


def homogeneous_width(temperature_k: float, density_units: float, *,
                      gamma_l_hz: float, decay_length_m: float,
                      beta_self_hz_per_unit: float = 0.0,
                      gamma_0_hz: float = 0.0,
                      convention: str = "mean",
                      alpha: float = 1.0) -> float:
    """Return the minimal width budget: the sum of the laser, transit, collisional and
    residual widths.
    """
    tr = transit_fwhm(temperature_k, decay_length_m, convention, alpha)
    return (gamma_l_hz
            + tr.fwhm_hz
            + beta_self_hz_per_unit * density_units
            + gamma_0_hz)


@dataclass(frozen=True)
class ModeEstimate:
    """HE11 solution for a step-index fiber in vacuum."""
    neff: float
    v_number: float
    diameter_nm: float
    lambda_nm: float
    amplitude_decay_nm: float     # 1/q, the field's 1/e length
    intensity_decay_nm: float     # 1/(2q); the two differ by a factor of two

    @property
    def single_mode(self) -> bool:
        return self.v_number < 2.405


def _he11_residual(neff: float, a_m: float, lam_m: float,
                   n1: float, n2: float) -> float:
    k0 = 2.0 * math.pi / lam_m
    beta = neff * k0
    u = a_m * math.sqrt(max(n1 * n1 * k0 * k0 - beta * beta, 1e-30))
    w = a_m * math.sqrt(max(beta * beta - n2 * n2 * k0 * k0, 1e-30))
    ju, kw = jv(1, u), kv(1, w)
    if abs(ju) < 1e-300 or abs(kw) < 1e-300:
        return float("nan")
    a_term = jvp(1, u) / (u * ju)
    b_term = kvp(1, w) / (w * kw)
    lhs = (a_term + b_term) * (n1 * n1 * a_term + n2 * n2 * b_term)
    rhs = (neff * neff) * (1.0 / (u * u) + 1.0 / (w * w)) ** 2
    return lhs - rhs


def solve_he11(diameter_nm: float, lambda_nm: float,
               n_core: float | None = None, n_clad: float = 1.0) -> ModeEstimate:
    """Solve the HE11 eigenvalue equation for a nanofiber in vacuum."""
    if n_core is None:
        n_core = n_silica_malitson(lambda_nm)
    a_m = diameter_nm * 1e-9 / 2.0
    lam_m = lambda_nm * 1e-9
    grid = n_clad + np.concatenate([
        np.logspace(-12, -3, 3000),
        np.linspace(1e-3, (n_core - n_clad) * (1.0 - 1e-9), 3000)])
    vals = [_he11_residual(x, a_m, lam_m, n_core, n_clad) for x in grid]
    root = None
    for i in range(len(grid) - 1):
        f0, f1 = vals[i], vals[i + 1]
        if math.isfinite(f0) and math.isfinite(f1) and f0 * f1 < 0.0:
            root = brentq(_he11_residual, grid[i], grid[i + 1],
                          args=(a_m, lam_m, n_core, n_clad), xtol=1e-14)
    if root is None:
        raise ValueError(
            f"no HE11 root for d={diameter_nm} nm at {lambda_nm} nm")
    k0 = 2.0 * math.pi / lam_m
    q = math.sqrt((root * k0) ** 2 - (n_clad * k0) ** 2)
    v = k0 * a_m * math.sqrt(n_core * n_core - n_clad * n_clad)
    return ModeEstimate(neff=root, v_number=v, diameter_nm=diameter_nm,
                        lambda_nm=lambda_nm,
                        amplitude_decay_nm=1e9 / q,
                        intensity_decay_nm=1e9 / (2.0 * q))


def evanescent_intensity(distance_nm: float, diameter_nm: float,
                         lambda_nm: float, n_core: float | None = None,
                         n_clad: float = 1.0) -> float:
    """Return the axial flux at `distance_nm` from the surface, relative to the surface value."""
    if n_core is None:
        n_core = n_silica_malitson(lambda_nm)
    fld = HE11Field(diameter_nm, lambda_nm, n1=n_core, n2=n_clad)
    return float(fld.intensity_at(distance_nm * 1e-9))


class HE11Field:
    """Fields of the HE11 mode of a step-index fiber, built from the solved mode."""

    def __init__(self, diameter_nm, lambda_nm, n1=None, n2=1.0):
        if n1 is None:
            n1 = n_silica_malitson(lambda_nm)
        m = solve_he11(diameter_nm, lambda_nm, n_core=n1, n_clad=n2)
        self.neff = m.neff
        self.a = diameter_nm / 2 * 1e-9
        self.lam = lambda_nm * 1e-9
        self.k0 = 2 * np.pi / self.lam
        self.w = self.k0 * c                      # angular frequency
        self.n1, self.n2 = n1, n2
        self.beta = self.neff * self.k0
        self.h = np.sqrt(n1**2 * self.k0**2 - self.beta**2)   # inside
        self.q = np.sqrt(self.beta**2 - n2**2 * self.k0**2)   # outside
        ha, qa = self.h * self.a, self.q * self.a
        self.ha, self.qa = ha, qa
        self.s = ((1/ha**2 + 1/qa**2)
                  / (jvp(1, ha)/(ha*jv(1, ha)) + kvp(1, qa)/(qa*kv(1, qa))))
        # amplitude continuity factor for the outside fields
        self.A = 1.0
        self.B = jv(1, ha) / kv(1, qa)

    # --- transverse E, at azimuth phi, for the cos-polarized HE11 ---------
    def E(self, r, phi=0.0):
        a, s, beta = self.a, self.s, self.beta
        if r < a:
            u = self.h * r
            Er = -(beta/(2*self.h)) * ((1-s)*jv(0, u) - (1+s)*jv(2, u))
            Ep = (beta/(2*self.h)) * ((1-s)*jv(0, u) + (1+s)*jv(2, u))
            Ez = jv(1, u)
        else:
            v = self.q * r
            f = self.B
            Er = -f*(beta/(2*self.q)) * ((1-s)*kv(0, v) + (1+s)*kv(2, v))
            Ep = f*(beta/(2*self.q)) * ((1-s)*kv(0, v) - (1+s)*kv(2, v))
            Ez = f*kv(1, v)
        return (Er*np.cos(phi), Ep*np.sin(phi), Ez*np.cos(phi))

    # --- transverse H --------------------------------------------------
    def H(self, r, phi=0.0):
        a, s, beta = self.a, self.s, self.beta
        we = self.w
        # The H fields carry a region-dependent s. Using one s in both regions
        # breaks the continuity of H_phi by exactly n1^2/n2^2 (1.4525^2 = 2.11).
        if r < a:
            u = self.h * r
            n2loc = self.n1**2
            sj = s * (beta/(self.k0*self.n1))**2
            Hr = -(we*epsilon_0*n2loc/(2*self.h)) * ((1-sj)*jv(0, u) + (1+sj)*jv(2, u))
            Hp = -(we*epsilon_0*n2loc/(2*self.h)) * ((1-sj)*jv(0, u) - (1+sj)*jv(2, u))
        else:
            v = self.q * r
            f = self.B
            n2loc = self.n2**2
            sj = s * (beta/(self.k0*self.n2))**2
            Hr = -f*(we*epsilon_0*n2loc/(2*self.q)) * ((1-sj)*kv(0, v) - (1+sj)*kv(2, v))
            Hp = -f*(we*epsilon_0*n2loc/(2*self.q)) * ((1-sj)*kv(0, v) + (1+sj)*kv(2, v))
        return (Hr*np.sin(phi), Hp*np.cos(phi))

    def Sz(self, r, phi=0.0):
        Er, Ep, _ = self.E(r, phi)
        Hr, Hp = self.H(r, phi)
        return 0.5*(Er*Hp - Ep*Hr)

    def Sz_azimuthal_mean(self, r):
        return quad(lambda p: self.Sz(r, p), 0, 2*np.pi, limit=200)[0]/(2*np.pi)

    def power(self, rmax_factor=60):
        f = lambda r: self.Sz_azimuthal_mean(r)*2*np.pi*r
        inner = quad(f, 1e-12, self.a, limit=400)[0]
        outer = quad(f, self.a, rmax_factor*self.a, limit=400)[0]
        return inner + outer, inner, outer

    def stark_area_m2(self):
        """Return P / I_equivalent, the area by which the power is divided to obtain the light
        shift.
        """
        P, _, _ = self.power()
        r = self.a * 1.000001
        return P / (0.5 * c * epsilon_0 * self.e_squared_azimuthal_mean(r))

    def effective_area_m2(self, reference="azimuthal_mean"):
        """Return P / I(a+) in m^2."""
        P, _, _ = self.power()
        r = self.a * 1.000001
        iref = (self.Sz_azimuthal_mean(r) if reference == "azimuthal_mean"
                else self.Sz(r, 0.0))
        return P / iref

    def e_squared(self, r, phi=0.0):
        """Return |E|^2 at (r, phi), summed over all three components."""
        Er, Ep, Ez = self.E(r, phi)
        return Er*Er + Ep*Ep + Ez*Ez

    def e_squared_azimuthal_mean(self, r):
        """Return |E|^2 at radius r, averaged over the azimuth."""
        return quad(lambda p: self.e_squared(r, p), 0, 2*np.pi,
                    limit=200)[0] / (2*np.pi)

    def stark_fraction_at(self, distance_m, reference="azimuthal_mean"):
        """Return |E|^2 at `distance_m` from the surface, relative to the surface value."""
        r = self.a + distance_m
        if reference == "azimuthal_mean":
            return (self.e_squared_azimuthal_mean(r)
                    / self.e_squared_azimuthal_mean(self.a * 1.000001))
        return self.e_squared(r, 0.0) / self.e_squared(self.a * 1.000001, 0.0)

    def intensity_at(self, distance_m, reference="azimuthal_mean"):
        """Return the axial flux at `distance_m` from the surface, relative to the surface value."""
        r = self.a + distance_m
        if reference == "azimuthal_mean":
            return self.Sz_azimuthal_mean(r) / self.Sz_azimuthal_mean(self.a * 1.000001)
        return self.Sz(r, 0.0) / self.Sz(self.a * 1.000001, 0.0)
