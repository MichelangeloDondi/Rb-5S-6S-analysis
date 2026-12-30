"""A simulated recording, sample by sample: the sweep of the laser, the four lines, the noise and the detector.

The properties of the apparatus defined here are hidden from the analysis. The sweep has a hysteresis, a creep after
every turn and a lag, and the trigger jitters. The laser drifts from recording to recording and has a flicker noise, and
the detector is slow. All of this differs from one simulated measurement to the next."""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
from scipy.signal import lfilter

from plan import (
    COMPONENTS,
    FASTER,
    FROM,
    PLACE,
    POINTS,
    RIPPLES,
    SECONDS,
    SETTINGS,
    SHAPES,
    STRONGEST,
    TO,
    hidden,
    law,
    line,
    noise,
    of_line,
    setting,
    volts,
)
from rb5s6s.density import density
from rb5s6s.sweeps import Noise
from rb5s6s.two_beams import seen_by_background

DT = SECONDS / POINTS  # s
GRID = 0.04  # MHz, step of the calculated signal
LAG = 0.3e-3  # s, of the laser behind the voltage of the sweep
WALK = 0.06  # MHz, drift of the laser from one recording to the next
BEFORE = 10**6  # number of the first recording taken before the measurement
#: Modulator on or off. A linear or quadratic drift cancels in the mean of both directions
PATTERN = np.array([1, 0, 0, 1, 0, 1, 1, 0], bool)


class Kind(NamedTuple):
    """One kind of recording: the number of its sweeps, and their first frequency and range in MHz."""

    name: str
    sweeps: int
    start: float
    span: float

    @property
    def samples(self) -> int:
        """Of one sweep."""
        return POINTS // self.sweeps

    @property
    def ways(self):
        """1 for the sweeps up and -1 for those down."""
        return np.where(np.arange(self.sweeps) % 2 == 0, 1.0, -1.0)

    @property
    def times(self):
        """Times of the samples of a sweep, from -1 at one turn to 1 at the next."""
        return (np.arange(self.samples) + 0.5) / self.samples * 2 - 1

    def on(self, number):
        """The half of the sweeps with the modulator on. The next recording has the opposite order."""
        states = np.tile(PATTERN, self.sweeps // PATTERN.size)
        return states if number % 2 == 0 else ~states


KINDS = {"wide": Kind("wide", 8, FROM, TO - FROM), "narrow": Kind("narrow", 200, PLACE[STRONGEST] - 172.0, 344.0)}


class Experiment:
    """Hidden values of one simulated measurement, and the properties of its apparatus.

    `changes` replaces some of the hidden values. A `quiet` experiment has neither noise nor drift.
    """

    def __init__(self, seed, quiet=False, **changes):
        self.seed, self.quiet, self.values, self._signals = seed, quiet, hidden(seed) | changes, {}
        rng = np.random.default_rng([29, seed])

        def about(size, spread=0.3):
            return size * (1.0 + spread * rng.normal())

        self.scan = {
            name: {
                "hysteresis": about(0.02),
                "chirp": about(0.012),
                "cubic": 0.004 * rng.normal(),
                "creep": about(0.002),
                "phase": rng.uniform(0, 6.28, 2),
            }
            for name in KINDS
        }
        self.places = {c: 0.1 * rng.normal() for c in COMPONENTS}  # MHz, errors of the places that the analysis uses
        self.delay = about(8e-6, 0.2)  # s, of the detector
        self.between = 2.0 * rng.normal()  # MHz, between the middles of the two kinds of sweeps

    def signal(self, number, on):
        """Signal in V of all four lines and their background, in steps of GRID from FROM - 60 MHz."""
        if (number, on) not in self._signals:
            s, p = SETTINGS[number], self.values
            nu = np.arange(FROM - 60.0, TO + 60.0, GRID)
            far = np.concatenate([np.linspace(-9000, -200, 3000), np.linspace(200, 9000, 3000)])
            moved = density(s.temperature) / density(130.0) * p["pressure"] + (p["modulator"] if on else 0.0)
            total = np.zeros(nu.size)
            for c in COMPONENTS:
                here, own = line(number, c, on), of_line(law(p, number, c, 1, on)[0])
                x = nu - PLACE[c] - self.places[c] - moved
                near = np.abs(x) < 220.0
                shape = np.interp(x, far, here.evaluate(far, ["line"], **own)["line"])
                shape[near] = here.evaluate(x[near], ["line"], **own)["line"]
                total += volts(s, c) * shape
            own = of_line(law(p, number, STRONGEST, 1, False)[0])
            seen = seen_by_background(setting(s, STRONGEST))
            mismatch = sum(share * p[name] for name, share in seen.items())
            x = np.arange(-2200.0, 7100.0, 5.0)
            below = line(number, STRONGEST, False, wide=True).evaluate(x, ["line"], mismatch=mismatch, **own)["line"]
            below = below - line(number, STRONGEST, False).evaluate(x, ["line"], **own)["line"]
            total += volts(s, STRONGEST) * np.interp(nu - PLACE[STRONGEST], x, below)
            self._signals[number, on] = total
        return self._signals[number, on]

    def axis(self, kind, late=0.0, hysteresis=0.0, scale=0.0):
        """Frequency in MHz of all samples of a recording without the noise of the laser, by sweep.

        `late` is the delay of the trigger in s, and `hysteresis` and `scale` are the relative changes of the two in
        this recording.
        """
        h, out = self.scan[kind.name], np.empty((kind.sweeps, kind.samples))
        t, long = (np.arange(kind.samples) + 0.5) * DT - late, kind.samples * DT
        for down in (0, 1):
            way, u = 1 - 2 * down, np.clip(t / long, 0, 1)
            s = u if way > 0 else 1 - u
            bow = s * (1 - s)
            y = s + 2 * bow * (h["chirp"] - way * h["hysteresis"] * (1 + hysteresis))
            y += h["cubic"] * 4 * bow * (2 * s - 1) - way * h["creep"] * (1 - np.exp(-u / 0.06)) * (1 - u)
            f = kind.start + kind.span * (0.5 + (y - 0.5) * (1 + scale))
            f = f - way * LAG * kind.span / long * (1 - 2 * np.exp(-np.maximum(t, 0) / LAG))  # the turns are round
            f = f + (0.3 * np.sin(6.2832 * 9 * s + h["phase"][down]) if kind.name == "wide" else self.between)
            for name in RIPPLES:
                f = f + self.values[f"{name} {way:+d}"] * SHAPES[name](f)
            out[down::2] = f
        return out

    def laser(self, rng):
        """Noise of the laser frequency in MHz: a white one as in 2025, and flicker noise from 0.2 Hz to 50 kHz."""
        f = np.arange(1, POINTS // 2 + 1)
        size = np.sqrt(self.values["sigma2"] / np.sum(1 / f)) * POINTS / 2
        spectrum = np.zeros(POINTS // 2 + 1, complex)
        spectrum[1:] = (rng.standard_normal(f.size) + 1j * rng.standard_normal(f.size)) * size / np.sqrt(f)
        return np.fft.irfft(spectrum, POINTS) + np.sqrt(Noise().d * FASTER) * rng.standard_normal(POINTS)

    def drift(self, count):
        """Drift of the laser in MHz at each of `count` recordings."""
        steps = np.random.default_rng([30, self.seed]).normal(size=count)
        return np.zeros(count) if self.quiet else WALK * np.cumsum(steps)

    def axis_of(self, kind, number):
        """The axis of the recording with this number, with its own trigger, hysteresis and scale."""
        rng = np.random.default_rng([31, self.seed, number])
        return self.axis(kind, 10e-6 * rng.normal(), 1e-3 * rng.normal(), 2e-5 * rng.normal()), rng

    def record(self, setting_number, kind, number, offset=0.0):
        """One recording: the signal in V by sweep, and the frequency of the laser in MHz at every sample.

        `offset` is the drift of the laser. The random numbers depend on the experiment and on the number of the
        recording alone.
        """
        axis, rng = self.axis_of(kind, number)
        nu = axis.ravel() + offset
        nu = nu if self.quiet else nu + self.laser(rng)
        place = (nu - (FROM - 60.0)) / GRID
        i = np.clip(place.astype(int), 0, int((TO - FROM + 120) / GRID) - 2)
        part, v = place - i, np.empty(POINTS)
        on = kind.on(number) | SETTINGS[setting_number].always_on
        for state in (True, False):
            signal, here = self.signal(setting_number, state), np.repeat(on == state, kind.samples)
            v[here] = signal[i[here]] * (1 - part[here]) + signal[i[here] + 1] * part[here]
        fast = 1 - np.exp(-DT / self.delay)
        v = lfilter([fast], [1, fast - 1], v)
        v = v * (1 - self.values["loss"] / 4.4 * v)
        v = v if self.quiet else v + noise(v, 0.0, setting_number) * rng.standard_normal(POINTS)
        return v.reshape(kind.sweeps, kind.samples), nu
