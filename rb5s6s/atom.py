"""One atom that crosses the center of a Gaussian beam, for every light shift, coupling, speed and detuning.

A path at the distance r from the axis sees the intensity exp(-2 r^2 / w^2) exp(-2 v^2 t^2 / w^2). It is the path
through the center with a light shift and a coupling that are lower by the same factor. One function of three
variables, the light shift S, the coupling W and the rate x = v / w, therefore holds every path of every beam. The
line of a vapor is a weighted sum of its values (vapor.py).

The function is the mean number of excitations P of one atom, from the optical Bloch equations of chapter 3. The
table holds P / W^2 times x, which stays finite in the weak-field limit and for a slow atom.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

MHZ = 2.0e6 * math.pi  # rad/s
PATH = 2.9  # a path begins and ends where exp(-2 PATH^2) of the intensity is left


@dataclass(frozen=True)
class Atom:
    """The decay of the upper level. An atom that does not return to the driven level is lost for the line."""

    width: float  # natural width in MHz
    back: float  # share of the decays that return to the driven level
    storage: float  # s, mean time between the decay of the upper level and the return
    extra: float = 0.0  # width in MHz of collisions that disturb the coherence alone
    ionization: float = 0.0  # width in MHz at which the light ionizes the upper level, for each MHz of light shift


@lru_cache(None)
def gauss(n):
    """Nodes between -1 and 1 and their weights, for a sum in place of an integral."""
    nodes, weights = np.polynomial.legendre.leggauss(n)
    nodes.setflags(write=False)
    weights.setflags(write=False)
    return nodes, weights


def chebyshev(n, top):
    """Nodes between 0 and top for interpolation."""
    return 0.5 * top * (1.0 - np.cos(math.pi * (np.arange(n) + 0.5) / n))


def rates(n=56, middle=5.0e6, top=6.0e7):
    """Nodes x = v / w in 1/s and their quadrature weights, dense at low speed."""
    y, w = gauss(n)
    limit = top / (top + middle)
    y, w = 0.5 * limit * (y + 1.0), 0.5 * limit * w
    return middle * y / (1.0 - y), w * middle / (1.0 - y) ** 2


def cross(atom: Atom, shift, coupling, nu, h, history: list | None = None, vapor=None, start=(1.0, 0.0)):
    """Mean number of excitations of an atom on its way through the light, from the optical Bloch equations.

    `coupling` holds the two-photon Rabi frequency at the ends of the time steps, and `shift` the light shift in the
    middle of each step. Their first axis is the time and the others are broadcast against the detunings `nu`, all in
    MHz. The coupling may be complex, for a drive whose phase changes. `h` is the length of a step in seconds. A list
    `history` receives the populations after every step: driven level, upper level, levels in between.

    `vapor` holds five rates in 1/s for the light of the other atoms in the middle of each step (trapped.py). By the
    first two atoms leave the driven level for good and for the time of the storage, the third counts atoms that enter
    it, and the last two are the stimulated emission of the upper level and the absorption by the levels in between.
    `start` holds the atoms in the driven level and those stored by this light before the path begins.
    """
    gamma, leave = MHZ * atom.width, 1.0 / atom.storage
    shape = np.broadcast(shift[0], coupling[0], nu).shape
    c = np.zeros(shape, complex)
    low, held = (v * np.ones(shape) for v in start)
    up, between, count = np.zeros(shape), np.zeros(shape), np.zeros(shape)
    decay = 1j * MHZ * nu - 0.5 * gamma - 0.5 * MHZ * atom.extra
    turn = 1j * MHZ + 0.5 * MHZ * atom.ionization  # rotation and loss of the coherence for each MHz of light shift
    rate = (lambda w, c: (np.conj(w) * c).imag) if np.iscomplexobj(coupling) else (lambda w, c: w * c.imag)
    keep_up, keep_between = np.exp(-gamma * h), np.exp(-leave * h)
    feed = gamma / (leave - gamma) * (keep_up - keep_between)  # upper -> between within a step

    def of_the_vapor(i, c, low, up, between, held):
        """The slow changes by the light of the other atoms in half of a step."""
        lost, stored, gained, emitted, absorbed = (0.5 * h * v[i] for v in vapor)
        moved = emitted * up - absorbed * between
        returned = held * -math.expm1(-0.5 * h * leave)
        c = c * np.exp(-0.5 * (lost + stored + emitted))
        low, held = low * np.exp(-lost - stored) + gained + returned, held + stored * low - returned
        return c, low, up - moved, between + moved, held

    for i, (s, w0, w1) in enumerate(zip(shift, coupling[:-1], coupling[1:])):
        w0, w1 = MHZ * w0, MHZ * w1
        if vapor is not None:
            c, low, up, between, held = of_the_vapor(i, c, low, up, between, held)
        if atom.ionization:
            survive = np.exp(-0.5 * MHZ * atom.ionization * np.abs(s) * h)  # in each half of the step
            up = up * survive
        y = (decay - turn * s) * h
        e = np.exp(y)
        phi1 = (e - 1.0) / y
        phi2 = (phi1 - 1.0) / y
        f0 = 0.5j * w0 * (low - up)
        r0 = rate(w0, c)
        # first the free decay with the rates at the start of the step, then the rates at its end
        up1 = up * keep_up + h * r0 * keep_up
        low1 = low - h * r0 + atom.back * (between * (1.0 - keep_between) + up * (1.0 - keep_up - feed))
        f1 = 0.5j * w1 * (low1 - up1)
        c = e * c + h * (phi1 * f0 + phi2 * (f1 - f0))
        r1 = rate(w1, c)
        gain = 0.5 * h * (r0 + r1)
        middle = 0.5 * h * (r0 * keep_up + r1)
        out = up * (1.0 - keep_up) + (gain - middle)
        up = up * keep_up + middle
        returned = between * (1.0 - keep_between) + out * leave * h * 0.5
        between = between + out - returned
        low = low - gain + atom.back * returned
        if atom.ionization:
            up = up * survive
        if vapor is not None:
            c, low, up, between, held = of_the_vapor(i, c, low, up, between, held)
        count += gain
        if history is not None:
            history.append((low, up, between))
    return count


def _slow(atom: Atom, shift, coupling, x, nu, square=0.0, n=801):
    """The same for an atom that stays for hundreds of lifetimes. Its state follows the light at every point."""
    gamma = MHZ * atom.width
    half = 0.5 * gamma + 0.5 * MHZ * atom.extra
    position = np.linspace(-PATH, PATH, n)
    cycles = 0.0
    for u in np.exp(-2.0 * position**2):
        moved = MHZ * (nu - shift * u - square * u**2)
        pump = 0.5 * (MHZ * coupling * u) ** 2 * half / (half**2 + moved**2)
        cycles = cycles + gamma * pump / (gamma + pump * (2.0 + gamma * atom.storage))
    cycles = cycles * (position[1] - position[0]) / x
    lost = 1.0 - atom.back
    return -np.expm1(-lost * cycles) / lost if lost > 0.0 else cycles


SLOW = 0.0045  # an atom that crosses at less than this share of the decay rate follows the light


def excitations(atom: Atom, shift, coupling, x, nu, step=None, square=0.0):
    """Mean number of excitations of an atom with the rate x = v / w. Two step sizes remove the leading error.

    `square` is a further shift in MHz that follows the square of the intensity (chapter 6).
    """
    if x < SLOW * MHZ * atom.width:
        return _slow(atom, shift, coupling, x, nu, square)
    if step is None:  # slow atoms count less and may have larger steps
        step = min(0.5, 0.1 * max(1.0, 0.18 * MHZ * atom.width / x) ** 0.7)
    top = MHZ * max(float(np.max(coupling)), float(np.max(np.abs(shift))), atom.width)
    n = int(max(120, 2.0 * PATH / x * top / step))

    def with_steps(n):
        u = np.exp(-2.0 * np.linspace(-PATH, PATH, 2 * n + 1) ** 2)
        shifts, couplings = (np.asarray(v, float)[None] for v in (shift, coupling))
        u = u.reshape((-1,) + (1,) * max(shifts.ndim - 1, couplings.ndim - 1))
        return cross(atom, u[1::2] * shifts + u[1::2] ** 2 * square, u[::2] * couplings, nu, 2.0 * PATH / x / n)

    return (4.0 * with_steps(2 * n) - with_steps(n)) / 3.0
