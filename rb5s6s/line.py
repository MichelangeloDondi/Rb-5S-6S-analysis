"""The two-photon line of a vapor, summed over the paths of the atoms through the focused beam.

An atom crosses the beam on a straight path at the distance b from the axis, at the axial position z and with the
transverse speed v. The two-photon excitation follows the intensity along the path, and so does the light shift. The
amplitude of the excited state is therefore a Fourier integral along the path,

    a(nu) = integral dt u(t) exp(2 pi i [S0 integral^t u dt' - nu t]),      u = intensity / peak intensity,

where S0 is the light shift at the center of the focus. In the weak-field limit the line is the sum of |a|^2 over the
flux of atoms through the collected volume. This sum is computed by Gauss-Legendre quadrature over b, z and v. The
natural and collisional widths (a Lorentzian) and the laser linewidth (a Gaussian) are common to all atoms and broaden
the sum. Frequencies are in MHz on the transition axis.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.fft import irfft, next_fast_len, rfft

from .beam import ClippedBeam
from .constants import COLLECTION_HALF_LENGTH, GAMMA_NAT, KB, MASS, WAIST

STEP = 0.01  # MHz, spacing of the frequency grid
GRID = np.arange(-6500, 6501) * STEP  # +-65 MHz
_FWHM2 = 8.0 * math.log(2.0)  # squared FWHM of a Gaussian over its variance


def lorentzian(nu, width):
    """Lorentzian of unit area with the given FWHM."""
    return width / (2.0 * math.pi) / (nu**2 + 0.25 * width**2)


def gaussian(nu, width):
    """Gaussian of unit area with the given FWHM."""
    variance = width**2 / _FWHM2
    return np.exp(-(nu**2) / (2.0 * variance)) / math.sqrt(2.0 * math.pi * variance)


def interpolate(curve, nu):
    """Linear interpolation of a curve tabulated on GRID."""
    x = (nu - GRID[0]) / STEP
    i = np.clip(x.astype(int), 0, GRID.size - 2)
    return curve[i] + (x - i) * (curve[i + 1] - curve[i])


def broaden(curve, kernel):
    """Broaden a curve on GRID by a kernel of unit area that is centered on GRID."""
    n = next_fast_len(2 * GRID.size)
    middle = GRID.size // 2
    return irfft(rfft(curve, n) * rfft(kernel, n), n)[middle : middle + GRID.size] * STEP


def fwhm(curve, nu=GRID) -> float:
    """Full width at half maximum of a single peak, with linear interpolation of the crossings."""
    half = 0.5 * curve.max()
    above = np.flatnonzero(curve >= half)
    a, b = above[0], above[-1]
    left = nu[a] - (curve[a] - half) / (curve[a] - curve[a - 1]) * (nu[a] - nu[a - 1])
    right = nu[b] + (curve[b] - half) / (curve[b] - curve[b + 1]) * (nu[b + 1] - nu[b])
    return float(right - left)


def thermal_speed(temperature_C: float, isotope: int) -> float:
    """sqrt(k T / m), the standard deviation of one velocity component, in m/s."""
    return math.sqrt(KB * (temperature_C + 273.15) / MASS[isotope])


def _path_spectrum(u, dx, cycles_per_field=0.0, pad=4):
    """|Fourier transform|^2 along the paths (rows of `u`), with the phase that the light shift adds."""
    f = u if cycles_per_field == 0.0 else u * np.exp(2j * math.pi * cycles_per_field * dx * np.cumsum(u, axis=1))
    return np.fft.fftshift(np.abs(np.fft.fft(f, pad * u.shape[1], axis=1)) ** 2, axes=1) * dx**2


def atomic_line(
    beam,
    temperature_C: float,
    isotope: int,
    light_shift: float = 0.0,
    half_length: float = COLLECTION_HALF_LENGTH,
    n_z: int = 7,
    n_b: int = 32,
    n_v: int = 64,
    n_x: int = 512,
    reach: float = 8.0,
) -> np.ndarray:
    """Line of the atoms on GRID before the broadening that all atoms share, with unit area.

    `light_shift` is S0 in MHz, positive toward higher frequency. `half_length` is half the length of the beam that the
    detector sees, and zero gives a thin slice at the focus. Paths reach out to `reach` beam radii.
    """
    s = thermal_speed(temperature_C, isotope)
    if half_length > 0.0:
        z_nodes, z_weights = np.polynomial.legendre.leggauss(n_z)
        z_nodes = half_length * z_nodes
    else:
        z_nodes, z_weights = np.zeros(1), np.ones(1)
    b_x, b_w = np.polynomial.legendre.leggauss(n_b)
    v_x, v_w = np.polynomial.legendre.leggauss(n_v)
    speeds = 2.5 * s * (v_x + 1.0)
    # The flux of atoms with speed v is proportional to v^2 exp(-v^2 / 2 s^2), and the signal of one atom to 1 / v^2.
    speed_weights = v_w * np.exp(-0.5 * (speeds / s) ** 2)
    line = np.zeros_like(GRID)
    for z, z_weight in zip(z_nodes, z_weights):
        r_max = reach * float(beam.radius(z))
        b, b_weights = 0.5 * r_max * (b_x + 1.0), 0.5 * r_max * b_w
        path = np.linspace(-r_max, r_max, n_x, endpoint=False)
        dx = path[1] - path[0]
        u = beam.intensity(np.hypot(b[:, None], path[None, :]), z)
        k = np.fft.fftshift(np.fft.fftfreq(4 * n_x, d=dx))
        spectrum = b_weights @ _path_spectrum(u, dx)
        for v, weight in zip(speeds, speed_weights):
            if light_shift != 0.0:
                spectrum = b_weights @ _path_spectrum(u, dx, light_shift * 1e6 / v)
            line += z_weight * weight * np.interp(GRID * 1e6 / v, k, spectrum, left=0.0, right=0.0)
    return line / (line.sum() * STEP)


def sampled_line(
    beam,
    temperature_C: float,
    isotope: int,
    rng: np.random.Generator,
    n_atoms: int = 20000,
    light_shift: float = 0.0,
    half_length: float = COLLECTION_HALF_LENGTH,
    n_x: int = 256,
    reach: float = 6.0,
) -> np.ndarray:
    """The same line from atoms drawn at random, as an independent check of the quadrature.

    It shares only the beam with `atomic_line`. The speeds are drawn from the thermal distribution of one velocity
    component and weighted by v^2, the flux factor. Half of the distances b follow a Gaussian as wide as the signal and
    half are uniform.
    """
    z = rng.uniform(-half_length, half_length, n_atoms)
    v = thermal_speed(temperature_C, isotope) * np.abs(rng.normal(size=n_atoms))
    radius = beam.radius(z)
    scale = radius / math.sqrt(8.0)
    b = np.where(
        rng.random(n_atoms) < 0.5, np.abs(rng.normal(size=n_atoms)) * scale, rng.random(n_atoms) * reach * radius
    )
    density = 0.5 * math.sqrt(2.0 / math.pi) / scale * np.exp(-0.5 * (b / scale) ** 2) + 0.5 / (reach * radius)
    weight = v**2 / density
    k = np.fft.fftshift(np.fft.fftfreq(4 * n_x))
    line = np.zeros_like(GRID)
    for start in range(0, n_atoms, 2000):
        part = slice(start, start + 2000)
        dx = 2.0 * reach * radius[part] / n_x
        path = (np.arange(n_x) - 0.5 * n_x) * dx[:, None]
        u = beam.intensity(np.hypot(b[part, None], path), np.broadcast_to(z[part, None], path.shape))
        dt = dx / v[part]
        phase = 2.0 * math.pi * light_shift * 1e6 * dt[:, None] * np.cumsum(u, axis=1)
        amplitude = np.fft.fftshift(np.fft.fft(u * np.exp(1j * phase), 4 * n_x, axis=1), axes=1) * dt[:, None]
        for row, step, w in zip(np.abs(amplitude) ** 2, dt, weight[part]):
            line += w * np.interp(GRID * 1e6 * step, k, row, left=0.0, right=0.0)
    return line / (line.sum() * STEP)


class Line:
    """A line of the atoms with the Lorentzian and Gaussian broadening that all atoms share."""

    NARROW = 0.1  # MHz. Below this laser linewidth the first order in its square is used

    def __init__(self, atoms: np.ndarray):
        self.atoms = atoms

    def profile(self, collisional: float = 0.0, laser: float = 0.0) -> np.ndarray:
        """Line of unit area on GRID for a collisional FWHM and a laser FWHM in MHz."""
        return self.derivatives(collisional, laser**2)[0]

    def derivatives(self, collisional: float, laser2: float):
        """The profile and its derivatives with respect to the collisional width, the squared laser width and nu."""
        width = GAMMA_NAT + collisional
        narrow = laser2 < self.NARROW**2
        broadened = self.atoms if narrow else broaden(self.atoms, gaussian(GRID, math.sqrt(laser2)))
        profile = broaden(broadened, lorentzian(GRID, width))
        d_lorentzian = (GRID**2 - 0.25 * width**2) / (2.0 * math.pi) / (GRID**2 + 0.25 * width**2) ** 2
        d_collisional = broaden(broadened, d_lorentzian)
        d_laser2 = np.gradient(np.gradient(profile, STEP), STEP) / (2.0 * _FWHM2)  # a Gaussian obeys the heat equation
        if narrow:
            profile = profile + laser2 * d_laser2
        return profile, d_collisional, d_laser2, np.gradient(profile, STEP)


class Lines:
    """The lines of all conditions for one beam. Each line is computed once and then kept."""

    def __init__(self, waist: float = WAIST, beam=None, longer: float = 0.0):
        self.beam = beam or ClippedBeam.with_waist(waist)
        self.half_length = COLLECTION_HALF_LENGTH + 0.5 * longer
        self._lines = {}

    def __call__(self, temperature_C: float, isotope: int, light_shift: float = 0.0) -> Line:
        key = (temperature_C, isotope, round(light_shift, 6))
        if key not in self._lines:
            self._lines[key] = Line(atomic_line(self.beam, temperature_C, isotope, key[2], self.half_length))
        return self._lines[key]


def shift_distribution(beam, x, half_length: float = COLLECTION_HALF_LENGTH, n_z: int = 41, n_r: int = 20001):
    """Distribution of the light shift over the signal, on the edges `x` of bins between 0 and 1 in units of S0.

    Each point of the beam is weighted by its two-photon rate, the squared intensity. For a thin slice of a Gaussian
    beam the distribution is a ramp, 2 x.
    """
    z = np.linspace(-half_length, half_length, n_z) if half_length > 0.0 else np.zeros(1)
    total = np.zeros(len(x) - 1)
    for zi in z:
        r = np.linspace(0.0, 6.0 * float(beam.radius(zi)), n_r)
        u = beam.intensity(r, zi)
        total += np.histogram(u, bins=x, weights=u**2 * r * r[1])[0]
    return total / (total.sum() * np.diff(x))
