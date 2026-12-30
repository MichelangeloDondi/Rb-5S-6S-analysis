"""Line of two mismatched or non-Gaussian beams.

The retroreflected beam can differ from the forward beam in position, direction, waist and axial focus position. Two
complex numbers describe small differences at the focus:

    A = a + i b    a  distance of the two axes over the waist
                   b  angle between them over the divergence w / z_R of the beam
    E = e + i c    e  relative difference of the two waists
                   c  distance of the two foci over 2 z_R

The fraction |A|^2 + |E|^2 of the light is not coupled back into the fiber that delivers the beam. At the distance z
from the focus the numbers turn by the Gouy phase G = arctan(z / z_R): A by -G and E by -2 G. The real parts give the
two beams different intensities, which raises the light shift over the coupling. The imaginary parts give the coupling a
phase that changes across the beam, which broadens the line. Every effect on the line goes with a square (appendix of
chapter 4).

An atom on a path sees time profiles that differ a little from exp(-2 s^2) with s = v t / w. The file two_beams.npz
holds the derivatives of its excitations by the few profiles that occur. `python -m rb5s6s.two_beams` repeats it in ten
minutes.
"""

from __future__ import annotations

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from numpy.polynomial.chebyshev import chebvander
from scipy.optimize import brentq, minimize_scalar
from scipy.special import j0, j1, jv, jvp, k0, k1

from .atom import MHZ, SLOW, Atom, chebyshev, cross, gauss, rates
from .background import COMPONENTS
from .constants import WAVELENGTH
from .experiment import component
from .model import Copies, Line, Setting, evaluate
from .spectrum import at, jitter, nodes, refine, slope
from .vapor import WORKERS, _between, _polynomials
from .wide import Wide

TABLE = Path(__file__).resolve().parent / "two_beams.npz"
SHIFTS, COUPLINGS, RATES, DETUNINGS = (13, 6.0), (10, 6.0), 36, 64  # nodes, and the largest value in MHz
REACH = 3.2  # a path begins and ends at this s, and at 5.2 for a halo
#: Contents of the table: the atom itself, the derivatives by k for the light shift times 1 + k s^2 and 1 + k s^4, the
#: same for light shift and coupling together, the change by the phase 2 c s^2 of the coupling over c^2, and the
#: derivative by k for light shift and coupling with the profile exp(-2 s^2) + k exp(-s^2 / 2)
PROFILES = ("plain", "shift 2", "shift 4", "both 2", "both 4", "phase", "halo")

#: Mismatch parameters of the beams, each with the magnitude of a carefully aligned experiment. The first six are
#: squares. Each of them stands for 1% of the light that does not return into the fiber. "twist" is E for a
#: retroreflected beam that is oval, with opposite signs for its two axes. "polarization" is the square of the angle
#: between the polarizations. Then two for both beams together: the square of the relative difference of the two waists
#: of an oval focus, and the square of half of the distance between its two foci over z_R. "moved" is the square of the
#: distance in mm between the focus and the middle of the detected length. "halo" is the share of the power in a halo
#: twice as wide as the beam, and "ring" the amplitude of the ring mode, which a beam from a fiber contains.
SIZES = {
    "distance": 0.01,
    "angle": 0.01,
    "width": 0.01,
    "focus": 0.01,
    "twisted width": 0.01,
    "twisted focus": 0.01,
    "polarization": 0.05**2,
    "oval": 0.05**2,
    "oval focus": 0.1**2,
    "moved": 0.5**2,
    "halo": 0.01,
    "ring": 0.01,
}


def _one_atom(atom, shift, coupling, x, nu, of_shift, of_coupling, phase=0.0, reach=REACH):
    """Mean number of excitations for the time profiles `of_shift` and `of_coupling`, functions of s."""
    if x < SLOW * MHZ * atom.width:  # the state follows the light at every point
        gamma = MHZ * atom.width
        half, s, cycles = 0.5 * gamma, np.linspace(-reach, reach, 801), 0.0
        for p in s:
            moved = MHZ * (nu - shift * of_shift(p)) + 4.0 * phase * p * x
            pump = 0.5 * (MHZ * coupling * of_coupling(p)) ** 2 * half / (half**2 + moved**2)
            cycles = cycles + gamma * pump / (gamma + pump * (2.0 + gamma * atom.storage))
        lost = 1.0 - atom.back
        return -np.expm1(-lost * cycles * (s[1] - s[0]) / x) / lost
    step = min(0.4, 0.1 * max(1.0, 0.18 * MHZ * atom.width / x) ** 0.7)
    top = MHZ * max(float(np.max(coupling)), float(np.max(shift)), atom.width)
    n = int(max(130, 2.0 * reach / x * top / step))

    def with_steps(n):
        s = np.linspace(-reach, reach, 2 * n + 1)
        w = of_coupling(s[::2]) * (np.exp(2j * phase * s[::2] ** 2) if phase else 1.0)
        shifts, couplings = of_shift(s[1::2])[:, None, None, None] * shift, w[:, None, None, None] * coupling
        return cross(atom, shifts, couplings, nu, 2.0 * reach / x / n)

    return (4.0 * with_steps(2 * n) - with_steps(n)) / 3.0


def _one_rate(arguments):
    """All profiles for one atom and one rate x = v / w, times x / coupling^2, in the order of PROFILES."""
    atom, x = arguments
    shift, coupling = chebyshev(*SHIFTS)[:, None, None], chebyshev(*COUPLINGS)[None, :, None]
    nu = nodes(DETUNINGS)[None, None, :]

    def gauss(s):
        return np.exp(-2.0 * s**2)

    def run(of_shift, of_coupling, **options):
        return _one_atom(atom, shift, coupling, x, nu, of_shift, of_coupling, **options) * x / coupling**2

    plain, k = run(gauss, gauss), 0.05
    out = [plain]
    for both in (False, True):
        for power in (2, 4):
            up, down = ((lambda s, q=q: gauss(s) * (1.0 + q * s**power)) for q in (k, -k))
            out.append((run(up, up if both else gauss) - run(down, down if both else gauss)) / (2.0 * k))
    near, far = ((run(gauss, gauss, phase=c) - plain) / c**2 for c in (0.1, 0.2))
    out.append((4.0 * near - far) / 3.0)
    up, down = ((lambda s, q=q: gauss(s) + q * np.exp(-0.5 * s**2)) for q in (0.005, -0.005))
    out.append((run(up, up, reach=5.2) - run(down, down, reach=5.2)) / 0.01)
    return np.array(out)


def calculate(atoms) -> np.ndarray:
    """The table of several atoms by profile, rate, light shift, coupling, detuning and atom."""
    jobs = [(atom, x) for x in rates(RATES)[0] for atom in atoms]  # slow atoms take longest and come first
    with ProcessPoolExecutor(WORKERS) as pool:
        found = np.array(list(pool.map(_one_rate, jobs)))
    values = found.reshape(RATES, len(atoms), len(PROFILES), SHIFTS[0], COUPLINGS[0], DETUNINGS)
    return np.moveaxis(values, (1, 2), (-1, 0))


def compress(values, backs, precision=1e-4) -> dict:
    """The table as coefficients of Chebyshev polynomials in light shift and coupling, with few rates and detunings.

    The answers are smooth in both, so a small core and one matrix for each of these two axes hold them. `backs` are the
    shares of the decays that return, one for each atom.
    """
    for axis, (n, _) in ((2, SHIFTS), (3, COUPLINGS)):
        inverse = np.linalg.inv(chebvander(-np.cos(math.pi * (np.arange(n) + 0.5) / n), n - 1))
        values = np.moveaxis(np.tensordot(inverse, values, (1, axis)), 0, axis)
    x, weights = rates(RATES)
    scale = weights * x * np.exp(-0.5 * (x / 9.0e6) ** 2)  # the speeds count as in a vapor
    scale = np.maximum(scale / scale.max(), 1e-6)
    core, data = values * scale[:, None, None, None, None], {}
    size = math.sqrt((core**2).sum())
    for axis in (1, 4):
        others = tuple(k for k in range(6) if k != axis)
        strength, vectors = np.linalg.eigh(np.tensordot(core, core, (others, others)))
        kept = vectors[:, np.sqrt(np.cumsum(np.maximum(strength, 0.0))) > precision * size][:, ::-1]
        core = np.moveaxis(np.tensordot(kept.T, core, (1, axis)), 0, axis)
        data[f"matrix{axis}"] = kept
    data["matrix1"] = data["matrix1"] / scale[:, None]
    quantum = 4.0 * precision * size / math.sqrt(core.size)
    return data | {"core": np.round(core / quantum).astype(np.int32), "quantum": quantum, "backs": np.array(backs)}


class _Answers:
    """The table for one atom, summed over speeds and paths."""

    _data = None

    def __init__(self, atom: Atom):
        if _Answers._data is None:
            with np.load(TABLE) as data:
                _Answers._data = {k: data[k] for k in data.files}
        data = _Answers._data
        self.core = data["core"] @ _between(data["backs"], atom.back)[0] * float(data["quantum"])
        self.of_x, self.of_nu = data["matrix1"], data["matrix4"]
        self.x, self.weights = rates(RATES)
        self.kept: dict = {}

    def _over_speeds(self, transit):
        """Sums over the speeds with the weights 1, y^2 and y^4, y = v / u.

        The rows stand for light shift and coupling, the columns for weight, profile and detuning.
        """
        if transit not in self.kept:
            if len(self.kept) > 90:
                self.kept.clear()
            most = 2.0e6 * math.pi * transit
            y2 = (self.x / most) ** 2
            speeds = 4.0 * self.weights / most * y2 * np.exp(-y2) / self.x
            sums = np.tensordot(np.stack([speeds, speeds * y2, speeds * y2**2]) @ self.of_x, self.core, (1, 1))
            sums = np.moveaxis(sums, (2, 3), (0, 1))
            self.kept[transit] = sums.reshape(SHIFTS[0] * COUPLINGS[0], -1)
        return self.kept[transit]

    def at(self, shift, coupling, transit, n=20) -> dict:
        """Rows at the detunings nodes(64) for one place along the beam, in the unit of vapor.Table.line.

        The key (name, k) means that every path counts with t^k, where t is the square of its distance from the axis in
        radii. "by shift" and "by coupling" are derivatives by the logarithms of both, "fast" and "faster" the sums
        with y^2 and y^4.
        """
        if shift > 1.01 * SHIFTS[1] or coupling > 1.01 * COUPLINGS[1]:
            raise ValueError(f"light shift {shift:.3g} MHz or coupling {coupling:.3g} MHz outside the table")
        r, w = gauss(n)
        r, w = 1.15 * (r + 1.0), 1.15 * w
        a = np.exp(-2.0 * r**2)
        in_s, slope_s = _polynomials(a * shift, SHIFTS[1], SHIFTS[0])
        in_w, slope_w = _polynomials(a * coupling, COUPLINGS[1], COUPLINGS[0])
        slope_s, slope_w = slope_s * (a * shift)[:, None], slope_w * (a * coupling)[:, None] + 2.0 * in_w
        size = w * (a * coupling) ** 2
        sizes = [(size * r ** (2 * k))[:, None] for k in (0, 1, 2)]
        places = [(v * s).T @ c for s, c in ((in_s, in_w), (slope_s, in_w), (in_s, slope_w)) for v in sizes]
        places.append(((size * np.exp(1.5 * r**2))[:, None] * in_s).T @ in_w)  # the halo falls more slowly
        found = np.array(places).reshape(10, -1) @ self._over_speeds(transit)
        found = (found.reshape(30 * len(PROFILES), -1) @ self.of_nu.T).reshape(10, 3, len(PROFILES), -1)
        out = {(name, k): found[k, 0, i] for i, name in enumerate(PROFILES) for k in (0, 1, 2)}
        out |= {("by shift", k): found[3 + k, 0, 0] for k in (0, 1, 2)}
        out |= {("by coupling", k): found[6 + k, 0, 0] for k in (0, 1, 2)}
        out |= {("fast", k): found[k, 1, 0] for k in (0, 1, 2)}
        return out | {("faster", 0): found[0, 2, 0], ("halo", 0): found[9, 0, PROFILES.index("halo")]}


_answers: dict = {}


def answers(atom: Atom) -> _Answers:
    if atom.back not in _answers:
        _answers[atom.back] = _Answers(atom)
    return _answers[atom.back]


def mean_beam(z, e, c, retro=1.0):
    """The mean of two beams with the difference E = e + i c at the place z, in waists and Rayleigh lengths.

    Returns its radius, the center of the root of the product of both intensities, half of the logarithm of the ratio
    of the intensities as h0 + h1 t, and the coefficient q of the phase q t of the coupling, with t = (r / radius)^2.
    """
    w1, w2 = 1.0 + 0.5 * e, 1.0 - 0.5 * e
    z1, z2 = z + c, z - c  # the forward focus lies at -c, the other one at +c
    q1, q2 = w1**2 + (z1 / w1) ** 2, w2**2 + (z2 / w2) ** 2  # squares of the radii
    square = 2.0 / (1.0 / q1 + 1.0 / q2)
    curved = z1 / (z1**2 + w1**4) - z2 / (z2**2 + w2**4)
    h0 = 0.5 * math.log(q2 / q1 / retro)
    return math.sqrt(square), 1.0 / math.sqrt(q1 * q2), h0, square * (1.0 / q2 - 1.0 / q1), square * curved


def _place(p, z, transit, retro) -> dict:
    """Changes of the line at the place z (and -z) for the value 1 of every difference but "moved"."""

    def second(row):
        return at(slope(slope(refine(row))), nodes(DETUNINGS))

    radius, turn, tau = math.sqrt(1.0 + z**2), math.atan(z), (1.0 - retro) / (1.0 + retro)
    b2 = (transit / radius) ** 2
    plain, both = p["plain", 0], p["by shift", 0] + p["by coupling", 0]
    by_transit = 2.0 * p["fast", 0] - 3.0 * plain
    twice = 4.0 * p["faster", 0] - 16.0 * p["fast", 0] + 9.0 * plain  # second derivative by the logarithm
    shift_t = p["by shift", 1] + p["shift 2", 0]  # light shift times 1 + k t, and times 1 + k t^2
    shift_tt = p["by shift", 2] + 2.0 * p["shift 2", 1] + p["shift 4", 0]
    broad, broad_t = second(p["fast", 0]), second(p["fast", 1])
    distance, tilt = shift_t - 0.5 * both, b2 * broad  # for the local numbers a = 1 and b = 1
    out = {
        "distance": math.cos(turn) ** 2 * distance + math.sin(turn) ** 2 * tilt,
        "angle": math.sin(turn) ** 2 * distance + math.cos(turn) ** 2 * tilt,
        "polarization": -0.5 * p["by coupling", 0],
        "halo": 0.25 * p["halo", 0] - both,
    }
    ring = both - 4.0 * (p["by shift", 1] + p["by coupling", 1]) + 2.0 * (p["by shift", 2] + p["by coupling", 2])
    ring = ring - 4.0 * p["both 2", 0] + 4.0 * p["both 2", 1] + 2.0 * p["both 4", 0]
    out["ring"] = 2.0 * math.cos(4.0 * turn) * ring

    size = 0.02  # small enough for the second order of the mean beam
    for name, twisted, e, c in (("width", "twisted width", size, 0.0), ("focus", "twisted focus", 0.0, size)):
        round_, oval = 0.0, 0.0
        for sign in (1.0, -1.0):
            wide, g, h0, h1, q = mean_beam(z, sign * e, sign * c, retro)
            wider, stronger = math.log(wide / radius), math.log(g * radius**2)
            mean = wider * (plain - by_transit) + stronger * both
            h = 0.5 * math.log(1.0 / retro)
            k0 = tau * (h0 - h) + 0.5 * (h0 - h) ** 2
            k1, k2 = (tau + h0 - h) * h1, 0.5 * h1**2
            phase = (0.5 * q) ** 2
            round_ = round_ + mean + k0 * p["by shift", 0] + k1 * shift_t + k2 * shift_tt + phase * p["phase", 0]
            oval = oval + mean + 0.5 * k2 * shift_tt + phase * (0.5 * p["phase", 0] + 4.0 * b2 * broad_t)
        out[name], out[twisted] = 0.5 * round_ / size**2, 0.5 * oval / size**2

    angle = np.pi * (np.arange(12) + 0.5) / 12
    for name, e, c in (("oval", size, 0.0), ("oval focus", 0.0, size)):
        w1, w2 = 1.0 + 0.5 * e, 1.0 - 0.5 * e
        change = 0.0
        for sign in (1.0, -1.0):  # both sides of the focus
            qx, qy = w1**2 + ((sign * z + c) / w1) ** 2, w2**2 + ((sign * z - c) / w2) ** 2
            across = 0.5 * np.log((np.cos(angle) ** 2 / qx + np.sin(angle) ** 2 / qy) * radius**2)
            size_ = 0.5 * math.log(qx * qy / radius**4) + across  # width of the sum over the paths
            change = change + (size_ + 0.5 * size_**2).mean() * plain + (across + size_ * across).mean() * by_transit
            change = change + 0.5 * (across**2).mean() * twice + 0.5 * math.log(radius**4 / (qx * qy)) * both
        out[name] = 0.5 * change / size**2
    return {name: radius * row for name, row in out.items()}


@lru_cache(1000)
def changes(setting: Setting, share=1.0, alpha=1.0, gain=1.0, waist=1.0, length=1.0, speed=1.0) -> dict:
    """Changes of the line by the differences SIZES, for the value 1 of each, at the detunings spectrum.NU.

    The quantities are those of model.curves. The width by collisions and the trapped radiation change these small
    changes by little and are left out.
    """
    if alpha * gain * setting.shift < 0.0:  # the same changes with every detuning of the other sign
        found = changes(setting, share, -alpha, gain, waist, length, speed)
        return {name: row[::-1] for name, row in found.items()}
    atom = answers(component(setting.isotope, setting.F))
    s, w, b = alpha * gain * setting.shift, share * gain * setting.coupling, speed * setting.transit / waist
    total: dict = {}
    for z, weight in setting.slices(waist):
        z, g = length * z, 1.0 / (1.0 + (length * z) ** 2)
        found = _place(atom.at(s * g, w * g, b * math.sqrt(g)), z, b, setting.retro)
        for name, row in found.items():
            total[name] = total.get(name, 0.0) + weight * row
    total["moved"] = 0.0 * total["distance"]
    if setting.length:  # where the detected length begins and ends, some light is won and some is lost
        rayleigh = math.pi * (setting.waist * waist) ** 2 / WAVELENGTH
        end = length * setting.length / rayleigh
        g = 1.0 / (1.0 + end**2)
        p = atom.at(s * g, w * g, b * math.sqrt(g))
        by_transit = 2.0 * p["fast", 0] - 3.0 * p["plain", 0]
        both = p["by shift", 0] + p["by coupling", 0]
        total["moved"] = 0.5 * math.sqrt(g) * (p["plain", 0] - by_transit - 2.0 * both) * (1e-3 / rayleigh) ** 2
    return {name: waist * refine(row) for name, row in total.items()}


#: The quantities of the line by which changes() depends on them. "share" is the coupling of a replica
STEPPED = ("alpha", "gain", "waist", "length", "speed", "share")


@lru_cache(700)
def slopes_of_changes(
    setting: Setting, share=1.0, alpha=1.0, gain=1.0, waist=1.0, length=1.0, speed=1.0, step=0.02
) -> dict:
    """Derivatives of changes() by the quantities STEPPED at these values, from differences of the relative size `step`.

    They belong to the derivatives of the line in a fit. With the slopes of the nominal values a fit that ends far from
    them stops beside its minimum. `near` lets one set serve for all values within a quarter of a percent.
    """
    here, out = dict(zip(STEPPED, (alpha, gain, waist, length, speed, share))), {}
    for quantity, value in here.items():
        h = step * (abs(value) or 1.0)
        up, down = (changes.__wrapped__(setting, **(here | {quantity: value + s})) for s in (h, -h))
        out[quantity] = {name: (up[name] - down[name]) / (2.0 * h) for name in up}
    return out


def near(value: float) -> float:
    """The nearest multiple of 0.005."""
    return round(200.0 * value) / 200.0


def modes_of_fiber(v: float, count=9) -> np.ndarray:
    """Amplitudes of the Laguerre-Gaussian modes L_p in the beam of a step-index fiber with the parameter V.

    A lens images the end of the fiber to the focus. The first mode is the Gaussian beam that holds most of the light,
    and the sum of all squares is one.
    """
    u = brentq(lambda u: _jump(u, v), 1e-6, min(v, 2.4048) - 1e-9)  # the field is smooth at the edge of the core
    w, x = math.sqrt(v**2 - u**2), np.linspace(1e-6, 15.0, 6000)  # in radii of the core
    field = np.where(x < 1.0, j0(u * x) / j0(u), k0(w * x) / k0(w))

    def shares(waist, count):
        rings = np.polynomial.laguerre.lagvander(2.0 * (x / waist) ** 2, count - 1).T
        return (field * np.exp(-((x / waist) ** 2)) * rings * x).sum(1) / waist

    waist = minimize_scalar(lambda waist: -shares(waist, 1)[0], bounds=(0.8, 3.0), method="bounded").x
    return shares(waist, count) / np.sqrt((field**2 * x).sum() * (x[1] - x[0]) / 4.0) * (x[1] - x[0])


def ring_of_fiber(v: float) -> float:
    """Size "ring" of the beam of a fiber, the amplitude of the ring mode over that of its Gaussian part."""
    modes = modes_of_fiber(v)
    return float(modes[2] / modes[0])


def _jump(u, v):
    w = math.sqrt(v**2 - u**2)
    return u * j1(u) / j0(u) - w * k1(w) / k0(w)


def seen_by_background(setting: Setting) -> dict:
    """Contribution of every difference to the quantity `mismatch` of the background (wide.py), for its value 1.

    The background shows the real parts of the two numbers alone, as a mean over the detected length.
    """
    z, weight = np.array(setting.slices()).T
    weight, turn = weight / (1.0 + z**2), np.arctan(z)
    parts = {"distance": np.cos(turn), "angle": np.sin(turn), "width": np.cos(2.0 * turn), "focus": np.sin(2.0 * turn)}
    out = {name: float(weight @ v**2 / weight.sum()) for name, v in parts.items()}
    return out | {"twisted width": out["width"], "twisted focus": out["focus"], "polarization": 1.0}


class _RealBeams:
    """A line of model.py with the differences SIZES as further quantities."""

    #: True takes the derivatives of these small changes at the nominal values. This saves time in the first steps of a
    #: fit, and its last steps need better ones
    rough = False
    #: True takes them exactly at the values of the quantities, and False at rounded ones (`near`), which saves time. If
    #: two quantities nearly compensate each other, a fit with the rounded ones stops beside its minimum
    exact = False
    _kept = None, None

    def _shares(self, quantities) -> dict:
        """Distance and coupling of every replica of the line."""
        return {0.0: 1.0}

    def _turns(self, quantities) -> list:
        """Derivative of each of these couplings by the modulation index."""
        return [0.0]

    def _slopes(self, share, quantities) -> dict:
        """The derivatives of changes() for a replica with the coupling `share`."""
        here = {} if self.rough else {k: v for k, v in quantities.items() if k in STEPPED}
        if self.exact and not self.rough:
            return slopes_of_changes(self.setting, share, step=0.005, **here)
        return slopes_of_changes(self.setting, near(share) or 0.005, **{k: near(v) for k, v in here.items()})

    def _changes(self, sigma2=0.0, **quantities) -> dict:
        """Rows of changes() for every coupling, averaged over the wander of the laser."""
        known = {k: v for k, v in quantities.items() if k in ("alpha", "gain", "waist", "length", "speed")}
        shares = {v for v in self._shares(quantities).values() if v > 1e-3}
        if self._kept[0] != (known, shares, sigma2):
            rows = {v: changes(self.setting, v, **known) for v in shares}
            rows = {v: dict(zip(r, jitter(np.array(list(r.values())), sigma2**0.5))) for v, r in rows.items()}
            self._kept = (known, shares, sigma2), rows
        return self._kept[1]

    def evaluate(self, nu, names, **quantities) -> dict:
        nu, own = np.asarray(nu, float), [n for n in names if n in SIZES]
        sizes = {n: quantities.pop(n) for n in SIZES if n in quantities}
        out = super().evaluate(nu, [n for n in names if n not in SIZES], **quantities)
        moved = [n for n in ("line", "detuning", *STEPPED, "sigma2", "index") if n in out and any(sizes.values())]
        if not (own or moved):
            return out
        out |= {n: np.zeros(nu.shape) for n in own}
        changed, wander = self._changes(**quantities), quantities.get("sigma2", 0.0) ** 0.5
        for (place, share), turn in zip(self._shares(quantities).items(), self._turns(quantities)):
            if share in changed:
                rows = dict(changed[share])
                rows["line"] = sum(v * rows[n] for n, v in sizes.items())
                rows["detuning"] = slope(rows["line"])
                rows["sigma2"] = 0.5 * slope(rows["detuning"])
                if set(moved) - {"line", "detuning", "sigma2"}:
                    known = self._slopes(share, quantities)
                    by = jitter(np.array([sum(v * known[q][n] for n, v in sizes.items()) for q in STEPPED]), wander)
                    rows |= dict(zip(STEPPED, by))
                    rows["index"] = turn * rows["share"]
                for name, row in evaluate(rows, nu - place, own + moved).items():
                    out[name] = out[name] + row
        return out


class RealLine(_RealBeams, Line):
    """model.Line for real beams."""


class RealWide(_RealBeams, Wide):
    """wide.Wide for real beams, the line with its Doppler background."""


class RealCopies(_RealBeams, Copies):
    """model.Copies for real beams."""

    def _shares(self, quantities):
        return {k * self.frequency: round(abs(float(jv(k, quantities.get("index", 0.0)))), 9) for k in self.orders}

    def _turns(self, quantities):
        index = quantities.get("index", 0.0)
        return [math.copysign(1.0, jv(k, index)) * float(jvp(k, index)) for k in self.orders]


def main():
    atoms = sorted((component(*key) for key in COMPONENTS), key=lambda atom: atom.back)
    np.savez_compressed(TABLE, **compress(calculate(atoms), [atom.back for atom in atoms]))


if __name__ == "__main__":
    sys.exit(main())
