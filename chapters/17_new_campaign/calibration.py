"""From the recordings to mean spectra: every recording is calibrated by its own lines.

1. 40 wide and 12 narrow recordings taken before the measurement give the mean axis of both directions (`Axes`).
2. Every line of every recording is compared with the calculated one, which gives its displacement.
3. The displacements of all recordings together give the drift of the laser and four small changes of every sweep. Each
   mean spectrum has a displacement of its own, so nothing is taken from the light shift (`changes_of_recordings`).
4. Every sample moves to its calibrated detuning and enters the mean spectrum of its line (`mean_spectra`).

`measure` does all of this for one simulated measurement.
"""

from __future__ import annotations

from collections import defaultdict
from typing import NamedTuple

import numpy as np
from numpy.polynomial import Polynomial
from scipy.linalg import solveh_banded
from scipy.optimize import least_squares

from plan import COMPONENTS, FAR, FROM, PLACE, SETTINGS, STEP, STRONGEST, first, law, line, noise, of_line, schedule
from plan import TO, volts
from recordings import BEFORE, KINDS, WALK, Experiment

RATE = KINDS["wide"].span / KINDS["wide"].samples  # MHz, distance of two samples
STRONG = COMPONENTS.index(STRONGEST)
PARTS = 4  # of a narrow recording that are calibrated separately
#: Variations between recordings, with their typical magnitudes in MHz: offset of the laser, scale over the whole
#: range, time of the trigger, hysteresis and drift within the recording
CHANGES = np.array([0.08, 0.17, 0.14, 0.09, 0.15])
JITTER = 0.2  # MHz, noise of the laser while it crosses one line once
OF_PARTS = 0.065  # scatter of the lines in the parts of a narrow recording over the variance of the flicker noise
SPECTRA = {"wide": 16, "narrow": 4}  # mean spectra of a setting: halves of the sweeps, components and directions


def grid(wide_window):
    """Middles in MHz of the bins of a mean spectrum, with all replicas of the line or with the line alone."""
    reach = 145.0 if wide_window else 30.0
    return np.arange(-reach + STEP / 2, reach, STEP)


def windows(kind, number):
    """The lines of a recording in their order, as (sweep or part of the recording, direction, component, half).

    The direction is 0 for a sweep up and 1 for one down. The half is True for the sweeps with the modulator on. If the
    modulator stays on in all sweeps, both halves still have their own mean spectra. In a narrow recording all sweeps
    of one part, half and direction are averaged first.
    """
    if kind.name == "wide":
        halves = kind.on(number)
        return [(q, q % 2, j, bool(halves[q])) for q in range(kind.sweeps) for j in range(len(COMPONENTS))]
    return [(part, down, STRONG, half) for part in range(PARTS) for half in (True, False) for down in (0, 1)]


def crossings(kind):
    """How many sweeps a line of `windows` stands for, on average."""
    return 1 if kind.name == "wide" else kind.sweeps / 4 / PARTS


def design(kind, number):
    """Effect of the five CHANGES on every line of a recording, and the mean spectrum to which the line belongs."""
    rows, own = [], []
    for part, down, j, half in windows(kind, number):
        way = 1 - 2 * down
        if kind.name == "wide":
            s = (PLACE[COMPONENTS[j]] - FROM) / kind.span
            time = (part + (s if way > 0 else 1 - s)) / kind.sweeps - 0.5
            rows.append([1, s - 0.5, way, way * 4 * s * (1 - s), time])
            own.append((0 if half else 8) + 2 * j + down)
        else:
            rows.append([1, 0, way, 0, (part + 0.5) / PARTS - 0.5])
            own.append((0 if half else 2) + down)
    return np.array(rows, float), np.array(own)


def regression(columns, sigma):
    """Matrix that turns samples into the coefficients of the `columns` (weighted least squares), and their errors."""
    a = np.column_stack(columns) / sigma[:, None]
    covariance = np.linalg.inv(a.T @ a)
    return (covariance @ a.T) / sigma, np.sqrt(np.diag(covariance))


class Axes:
    """Mean frequency axes of the two kinds of recordings, and the comparison of a line with the calculated one."""

    def __init__(self, experiment):
        self.axis, self.nu, self._window, self._matrix, self._template = {}, {}, {}, {}, {}
        self.find_wide(experiment)
        self.find_narrow(experiment)

    def template(self, number, j, on):
        """Detuning, calculated signal in V at the first values of all parameters, and its slope."""
        if (number, j, on) not in self._template:
            component, x = COMPONENTS[j], np.arange(-300.0, 300.0, 0.05)
            own = of_line(law(first(), number, component, 1, on)[0])
            y = volts(SETTINGS[number], component) * line(number, component, on).evaluate(x, ["line"], **own)["line"]
            self._template[number, j, on] = x, y, np.gradient(y, x)
        return self._template[number, j, on]

    # ---- the mean axes, from recordings of the first setting before the measurement

    def find_wide(self, experiment):
        """First by the best overlap of the sweeps without modulation with the calculated lines, then three times by
        the centers of all lines and by the distances of their replicas, which give the local rate."""
        kind = KINDS["wide"]
        recordings = [experiment.record(0, kind, BEFORE + i)[0] for i in range(40)]
        times, rows = kind.times, []
        for q in np.flatnonzero(~kind.on(BEFORE)):
            nominal = kind.start + kind.span * (0.5 + 0.5 * times * kind.ways[q])
            for j, component in enumerate(COMPONENTS):
                x, y, _ = self.template(0, j, False)
                near = np.flatnonzero(np.abs(nominal - PLACE[component]) < 330)
                shape, v = np.interp(np.arange(-40, 40, RATE), x, y), recordings[0][q, near]
                overlap = np.correlate(v - v.mean(), shape - shape.mean(), "valid")
                middle = near[0] + np.argmax(overlap) + 0.5 * (shape.size - 1)
                rows.append([q % 2, j, times[int(middle)], 1.0, 0.3, np.inf])
        self.set_wide(np.array(rows), 4)
        for degree, count in ((5, 6), (7, 40), (7, 40)):
            found, rows = defaultdict(list), []
            for i, v in enumerate(recordings[:count]):
                for (_, down, j, _), row in zip(windows(kind, i), self.compare(v, 0, kind, i)[0]):
                    found[down, j].append(row)
            for (down, j), values in sorted(found.items()):
                nu, way = self.nu["wide", down], 1 - 2 * down
                moved, error, rate, rate_error = np.array(values).T
                weight, by_copies = 1 / (error**2 + JITTER**2), np.isfinite(rate_error)
                center = PLACE[COMPONENTS[j]] + (weight @ moved) / weight.sum()
                time = np.interp(center, nu[::way], times[::way])
                local = abs(np.interp(time, times, np.gradient(nu, times))) / (0.5 * kind.span)
                weights = 1 / rate_error[by_copies] ** 2
                rate = (weights @ rate[by_copies]) / weights.sum()
                errors = weight.sum() ** -0.5 + 0.01, weights.sum() ** -0.5 + 1e-4
                rows.append([down, j, time, local * (1 - rate), *errors])
            self.set_wide(np.array(rows), degree)

    def set_wide(self, rows, degree):
        """The axis of each direction as a polynomial of the time, from the lines (direction, component, time, local
        rate over the nominal one, errors of center and rate)."""
        axes = []
        for down in (0, 1):
            _, j, time, rate, error, rate_error = rows[rows[:, 0] == down].T
            matrix = np.vander(time, degree + 1, increasing=True) / error[:, None]
            values = np.array([PLACE[COMPONENTS[int(k)]] for k in j]) / error
            known = np.isfinite(rate_error)
            if known.any():
                slopes = np.column_stack([k * time ** max(k - 1, 0) for k in range(degree + 1)])
                slopes = slopes / (0.5 * KINDS["wide"].span) / rate_error[:, None]
                matrix = np.vstack([matrix, slopes[known]])
                values = np.append(values, ((1 - 2 * down) * rate / rate_error)[known])
            small = np.diag([0.0] * 3 + [2.0 ** (k - 3) / 60.0 for k in range(3, degree + 1)])  # high powers in MHz
            matrix, values = np.vstack([matrix, small]), np.append(values, np.zeros(degree + 1))
            axes.append(Polynomial(np.linalg.lstsq(matrix, values, rcond=None)[0]))
        self.set("wide", axes)

    def find_narrow(self, experiment):
        """A polynomial of the time for each direction, from a fit of the mean sweep with all replicas of the line."""
        kind, axes = KINDS["narrow"], []
        numbers = [BEFORE + 100 + i for i in range(12)]
        recordings = [(experiment.record(0, kind, i)[0], kind.on(i)) for i in numbers]
        x, y, _ = self.template(0, STRONG, True)
        used = np.abs(kind.times) < 0.86
        time = kind.times[used]
        limits = np.array([1e3, 1e3, 20.0, 1.5, 0.4, 0.2, 0.2, 0.2])  # MHz. The outer replicas are weak
        for down in (0, 1):
            v = np.mean([u[down::2][on[down::2]].mean(0) for u, on in recordings], 0)[used]
            sigma, half = noise(v, 0.0, 0) / (50 * len(recordings)) ** 0.5, 0.5 * kind.span * (1 - 2 * down)

            def misfit(q):
                columns = np.interp(np.polynomial.polynomial.polyval(time, q), x, y), np.ones(time.size), time
                a = np.column_stack(columns) / sigma[:, None]
                return np.append(a @ np.linalg.lstsq(a, v / sigma, rcond=None)[0] - v / sigma, q / limits)

            overlap = [(v - v.mean()) @ np.interp(half * time - m, x, y) for m in np.arange(-25, 25.1, 0.5)]
            start = np.zeros(8)
            start[:2] = 25 - 0.5 * np.argmax(overlap), half
            scale = np.array([1.0, 1.0, 1.0, 0.5, 0.5, 0.3, 0.3, 0.2])
            found = least_squares(misfit, start, x_scale=scale, diff_step=1e-5).x
            found[0] += PLACE[STRONGEST]
            axes.append(Polynomial(found))
        self.set("narrow", axes)

    def set(self, name, axes):
        """Take the axes of one kind of recording, and find the samples that belong to each line."""
        kind, self.axis[name] = KINDS[name], axes
        for down, axis in enumerate(axes):
            self.nu[name, down] = nu = axis(kind.times)
            for j in range(len(COMPONENTS)) if name == "wide" else (STRONG,):
                for on in (True, False):
                    x = nu - PLACE[COMPONENTS[j]]
                    inside = np.flatnonzero(np.abs(x) < (150 if on or name == "narrow" else 35))
                    here = slice(inside[0], inside[-1] + 1)
                    self._window[name, down, j, on] = here, x[here]
        self._matrix = {key: v for key, v in self._matrix.items() if key[0] != name}

    # ---- the lines of one recording

    def window(self, name, down, j, on, samples=0):
        """The samples of a line, moved by `samples` to where the laser has brought it, and this move in MHz."""
        here = self._window[name, down, j, on][0]
        moved, middle, nu = samples * (1 - 2 * down), (here.start + here.stop) // 2, self.nu[name, down]
        return slice(here.start + moved, here.stop + moved), nu[middle + moved] - nu[middle]

    def matrices(self, name, number, down, j, on):
        """Weights that turn the samples of a line into its height, its displacement and, by its replicas, the error of
        the local rate, and weights that turn them into the variance of the laser frequency beyond the calculated
        one."""
        key = name, number, down, j, on
        if key not in self._matrix:
            x, (nu, y, slope) = self._window[name, down, j, on][1], self.template(number, j, on)
            signal, by_nu, curved = (np.interp(x, nu, row) for row in (y, slope, 0.5 * np.gradient(slope, nu)))
            sigma, straight = noise(signal, by_nu, number), [np.ones(x.size), x / 100]
            move = regression([signal, -by_nu, *straight] + ([-by_nu * x] if on else []), sigma)
            matrix, errors = regression([signal, curved, -by_nu, *straight], sigma)
            self._matrix[key] = move, (matrix[:2], errors[1])
        return self._matrix[key]

    def compare(self, v, number, kind, recording, samples=0):
        """The lines of one recording, as (displacement, its error, error of the rate, its error), and the variances of
        their laser frequency as (value, square of the error). Last come the samples of every line."""
        count, moves, variances, kept = crossings(kind), [], [], []
        if kind.name == "narrow":
            halves, part, down = kind.on(recording), np.arange(kind.sweeps) * PARTS // kind.sweeps, kind.ways < 0
        for q, d, j, half in windows(kind, recording):
            on = half or SETTINGS[number].always_on
            here, moved = self.window(kind.name, d, j, on, samples)
            if kind.name == "wide":
                u = v[q, here]
            else:
                u = v[np.flatnonzero((part == q) & (halves == half) & (down == d))][:, here].mean(0)
            (matrix, errors), (of_variance, its_error) = self.matrices(kind.name, number, d, j, on)
            found, variance = matrix @ u, of_variance @ u
            rate = (found[4] / found[0], errors[4] / found[0]) if on else (0.0, np.inf)
            moves.append([moved + found[1] / found[0], errors[1] / found[0] / count**0.5, *rate])
            variances.append([variance[1] / variance[0], (its_error / variance[0]) ** 2 / count])
            kept.append(u)
        return np.array(moves), np.array(variances), kept


def changes_of_recordings(plan, moves, expected):
    """Laser frequency and sweep of every recording from the displacements of the lines of all recordings.

    `moves` holds the displacements of the lines and their errors by recording, and `expected` the frequency at which
    the laser was expected there. Returns the five changes of every recording, the residuals of the displacements,
    the covariance of the displacements of the mean spectra with the place of each group of them, and the change of the
    variance of the laser frequency in every mean spectrum.
    """
    place, total = {}, 0
    for key in ((n, name) for n in range(len(SETTINGS)) for name in KINDS):
        place[key], total = total, total + SPECTRA[key[1]]
    groups = defaultdict(list)  # recordings of one setting, kind and order of the modulator have the same matrices
    for i, key in enumerate(plan):
        groups[(*key, i % 2)].append(i)
    known, cross, free = np.zeros(len(plan)), np.zeros((len(plan), total)), np.eye(total) * 1e-2
    of_laser, of_spectra, matrices = np.zeros(len(plan)), np.zeros(total), {}
    for (n, name, parity), members in groups.items():
        rows, own = design(KINDS[name], parity)
        y = np.array([np.clip(moves[i][:, 0], expected[i] - 3, expected[i] + 3) for i in members])
        error = np.median([moves[i][:, 1] for i in members], 0)
        used = error**2 + JITTER**2 / crossings(KINDS[name])
        inverse = np.linalg.inv(np.diag(used) + (rows * CHANGES**2) @ rows.T)
        belongs = np.zeros((own.size, total))
        belongs[np.arange(own.size), place[n, name] + own] = 1
        one = inverse.sum(0)
        known[members], cross[members], of_laser[members] = one.sum(), belongs.T @ one, y @ one
        free += len(members) * (belongs.T @ inverse @ belongs)
        of_spectra += belongs.T @ inverse @ y.sum(0)
        matrices[n, name, parity] = rows, own, belongs, inverse, y, error, used

    # the laser frequency walks from recording to recording, but a block of its own begins anew
    settings = [n for n, _ in plan]
    follows = [a == b or not (SETTINGS[a].alone or SETTINGS[b].alone) for a, b in zip(settings, settings[1:])]
    link, band = np.array(follows) / WALK**2, np.zeros((2, len(plan)))
    band[1] = known + 1e-4
    band[1, :-1] += link
    band[1, 1:] += link
    band[0, 1:] = -link
    solved = solveh_banded(band, np.column_stack([cross, of_laser]))
    covariance = np.linalg.inv(free - cross.T @ solved[:, :-1])
    displaced = covariance @ (of_spectra - cross.T @ solved[:, -1])
    laser = solved[:, -1] - solved[:, :-1] @ displaced

    changes, rest = np.empty((len(plan), CHANGES.size)), [None] * len(plan)
    blur = {key: np.zeros((2, SPECTRA[key[1]])) for key in place}
    for (n, name, parity), members in groups.items():
        rows, own, belongs, inverse, y, error, used = matrices[n, name, parity]
        left = y - belongs @ displaced - laser[members, None]
        changes[members] = left @ inverse @ rows * CHANGES**2
        left = left - changes[members] @ rows.T
        changes[members, 0] += laser[members]
        for i, row in zip(members, left):
            rest[i] = row
        # A recording that is calibrated by its own noisy lines moves each line together with a part of its noise. This
        # changes the variance of the laser frequency that a mean spectrum shows by the variance of what the
        # calibration leaves of the changes, minus twice the part of the noise of the line that it takes along
        size = CHANGES**2 + np.array([WALK**2 / 2, 0, 0, 0, 0])
        gain = np.linalg.solve(np.diag(1 / size) + (rows.T / used) @ rows, rows.T / used)
        true = error**2 + np.clip(np.mean(left**2) - np.mean(error**2), 1e-4, 0.3)
        lost = np.eye(CHANGES.size) - gain @ rows
        after = rows @ (lost * size @ lost.T + gain * true @ gain.T) @ rows.T
        np.add.at(blur[n, name][0], own, np.diag(after) - 2 * np.sum(rows * gain.T, 1) * true)
        np.add.at(blur[n, name][1], own, 1)
    return changes, rest, (covariance, place), {key: v / np.maximum(count, 1) for key, (v, count) in blur.items()}


class Mean(NamedTuple):
    """The mean spectrum of one line, for one setting, kind of recording, state of the modulator and direction."""

    number: int  # of the setting
    kind: str
    on: bool
    component: tuple
    way: int
    count: np.ndarray  # samples in every bin
    detuning: np.ndarray  # MHz
    signal: np.ndarray  # V
    reference: float  # MHz, error of its laser frequency
    blur: float  # MHz^2, known change of the variance of its laser frequency
    flicker: float  # MHz^2, uncertainty of this variance


class Measured(NamedTuple):
    """A measurement after its calibration. The joint fit needs the first three and the last."""

    means: list
    between: dict  # samples and signal between the lines by setting and direction, in steps of FAR
    laser: dict  # MHz, error of the mean laser frequency by setting and kind of recording
    axes: Axes
    changes: np.ndarray  # MHz, the five CHANGES of every recording
    slow: float = 0.0  # MHz^2, variance of the flicker noise of the laser


def laser_errors(covariance, place):
    """Error of the mean laser frequency of every setting and kind of recording, against the others of the first block.

    A block of its own is free.
    """
    keys, out = list(place), dict.fromkeys(place, 1.0)
    mean = np.zeros((len(keys), len(covariance)))
    for row, key in zip(mean, keys):
        row[place[key] : place[key] + SPECTRA[key[1]]] = 1 / SPECTRA[key[1]]
    of_means = mean @ covariance @ mean.T
    for name in KINDS:
        i = [k for k, (n, kind) in enumerate(keys) if kind == name and not SETTINGS[n].alone]
        others = np.eye(len(i)) - 1 / len(i)
        errors = np.sqrt(np.diag(others @ of_means[np.ix_(i, i)] @ others.T))
        out |= {keys[k]: float(e) for k, e in zip(i, errors)}
    return out


def flicker(plan, variances):
    """Scatter in MHz^2 of the variance of the laser frequency from recording to recording, by kind.

    It comes from the strongest lines of the first four settings, without the part that the noise of the signal makes.
    """
    out = {}
    for name, kind in KINDS.items():
        found = []
        for n in range(4):
            values = {}
            for i, v in enumerate(variances):
                if plan[i] == (n, name):
                    for own, row in zip(design(kind, i)[1], v):
                        if name == "narrow" or own // 2 % 4 == STRONG:
                            values.setdefault(own, {}).setdefault(i, []).append(row)
            for of_spectrum in values.values():
                mean = [np.mean([v for v, _ in rows]) for rows in of_spectrum.values()]
                own_error = np.mean([sum(e for _, e in rows) / len(rows) ** 2 for rows in of_spectrum.values()])
                found.append((np.var(mean) - own_error, 2 * np.var(mean) ** 2 / len(mean)))
        value, error = np.array(found).T
        out[name] = max((value / error).sum() / (1 / error).sum(), 1e-8) ** 0.5
    return out


def measure(seed, share=1.0, say=print, **options):
    """One simulated measurement with all its recordings, up to the mean spectra. `share` shortens it."""
    experiment = Experiment(seed, **options)
    axes, plan = Axes(experiment), schedule(share)
    path = experiment.drift(len(plan))
    step = 0.0 if experiment.quiet else 2e-4  # V, in which the samples are kept, far below their noise
    moves, variances, samples, shifts, expected, between = [], [], [], [], [], {}
    laser, spread, bins = 0.0, 0.1, int((TO - FROM) / FAR) + 2  # where the lines are now, with its variance
    for i, (n, name) in enumerate(plan):
        kind, shift = KINDS[name], round(laser / RATE)
        v = experiment.record(n, kind, i, path[i])[0]
        found, of_laser, lines = axes.compare(v, n, kind, i, shift)
        moves.append(found[:, :2]), variances.append(of_laser), shifts.append(shift), expected.append(laser)
        samples.append([np.round(u / step).astype(np.int16) if step else u.astype(np.float32) for u in lines])
        if name == "wide":
            for q in np.flatnonzero(~(kind.on(i) | SETTINGS[n].always_on)):  # the background between the lines
                sums = between.setdefault((n, 1 - 2 * (int(q) % 2)), np.zeros((2, bins)))
                b = np.floor((axes.nu["wide", q % 2] - laser - FROM) / FAR).astype(int)
                b = np.clip(b, -1, bins - 2) + 1
                sums += np.bincount(b, minlength=bins), np.bincount(b, v[q], bins)
        weight = 1 / (found[:, 1] ** 2 + JITTER**2 / crossings(kind))
        here = (weight @ np.clip(found[:, 0], laser - 3, laser + 3)) / weight.sum()
        spread += 0.02
        gain = spread / (spread + 1 / weight.sum() + 0.02)
        laser, spread = laser + gain * (here - laser), spread * (1 - gain)
    changes, rest, (covariance, place), blur = changes_of_recordings(plan, moves, expected)
    means = mean_spectra(axes, plan, changes, samples, shifts, step or 1.0)
    free = defaultdict(lambda: np.zeros((2, 16)))
    for i, key in enumerate(plan):
        own = design(KINDS[key[1]], i)[1]
        np.add.at(free[key][0], own, rest[i] ** 2 - moves[i][:, 1] ** 2)
        np.add.at(free[key][1], own, 1)
    wander, out = flicker(plan, variances), []
    for (n, name, half, j, way), (count, detuning, signal) in means.items():
        squares, number = free[n, name]
        own = (0 if half else 8) + 2 * j + (way < 0) if name == "wide" else (0 if half else 2) + (way < 0)
        rows, whose = design(KINDS[name], 0)
        recordings = plan.count((n, name))
        of_sweeps = np.mean(np.sum((rows[whose == own][:, 1:] * CHANGES[1:]) ** 2, 1)) / recordings
        reference = (max(squares.sum() / number.sum(), 1e-3) / number[own] + of_sweeps) ** 0.5
        seen = count > 0
        spectrum = count, detuning[seen] / count[seen], signal[seen] / count[seen]
        known = reference, float(blur[n, name][own]), wander[name] / recordings**0.5
        on = half or SETTINGS[n].always_on
        out.append(Mean(n, name, on, COMPONENTS[j], way, spectrum[0][seen], *spectrum[1:], *known))
    squares, number = sum(v for (_, name), v in free.items() if name == "narrow").sum(1)
    slow = max(squares / number, 0.0) / OF_PARTS
    say(f"measurement {seed}: {len(plan)} recordings, {len(out)} mean spectra")
    return experiment, Measured(out, between, laser_errors(covariance, place), axes, changes, slow)


def mean_spectra(axes, plan, changes, samples, shifts, step):
    """Samples, sum of the detunings and sum of the signals in every bin of all mean spectra."""
    out, grids = {}, {on: grid(on) for on in (True, False)}
    for i, (n, name) in enumerate(plan):
        kind, w = KINDS[name], changes[i]
        rows = design(kind, i)[0] if name == "narrow" else None
        for k, ((q, down, j, half), u) in enumerate(zip(windows(kind, i), samples[i])):
            on, way = half or SETTINGS[n].always_on, 1 - 2 * down
            here = axes.window(name, down, j, on, shifts[i])[0]
            nu, middles = axes.nu[name, down][here], grids[on or name == "narrow"]
            if name == "wide":  # the five changes at the frequency and the time of every sample
                s, time = (nu - FROM) / kind.span, (q + 0.5 + 0.5 * kind.times[here]) / kind.sweeps - 0.5
                moved = w[0] + w[1] * (s - 0.5) + way * (w[2] + w[3] * 4 * s * (1 - s)) + w[4] * time
            else:
                moved = rows[k] @ w
            x = nu - PLACE[COMPONENTS[j]] - moved
            b = np.floor((x - middles[0]) / STEP + 0.5).astype(int)
            inside, size = (b >= 0) & (b < middles.size), middles.size
            b, x, u = b[inside], x[inside], u[inside] * step
            sums = out.setdefault((n, name, half, j, way), np.zeros((3, size)))
            found = np.bincount(b, minlength=size), np.bincount(b, x, size), np.bincount(b, u, size)
            sums += crossings(kind) * np.array(found)
    return out
