"""The joint fit of all mean spectra of a simulated measurement.

The intensity at the atoms, the size of the saturation and M^2 are free parameters. The laws between the settings and
the lines are those of plan.py.
"""

from __future__ import annotations

import multiprocessing
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize_scalar

from calibration import RATE
from plan import COMPONENTS, FAR, FROM, PLACE, POINTS, SETTINGS, SHAPES, STEP, STRONGEST
from plan import first, label, law, line, noise, of_line, priors, volts
from rb5s6s.joint import RATIOS, Condition, JointFit
from rb5s6s.two_beams import _RealBeams
from rb5s6s.wide import without_others

POSITIVE = ("sigma2", "sigma2 narrow")
FACTORS = (*RATIOS, "alpha", "power", "M2", "ratio", "size", "imaging", "index")
#: The parameters of interest
MAIN = "alpha power waist M2 ratio size beta speed trapped loss gas".split()


@dataclass
class Spectrum(Condition):
    """A mean spectrum, whose quantities follow from the shared parameters by plan.law."""

    own: tuple = ()  # number of the setting, component, direction, state of the modulator, narrow, background
    moved: float = 0.0  # MHz, displacement of the recorded line from the calculated one, if it was looked for

    def quantities(self, parameters):
        return law(parameters, *self.own)[0]

    def links(self, parameters):
        return law(parameters, *self.own)[1]


#: Autocorrelation of a noise with the power 1/f from 0.2 Hz to 50 kHz, by the distance of two samples
FLICKER = np.fft.irfft(np.append(0.0, 1.0 / np.arange(1, POINTS // 2 + 1)), POINTS)[:3000]
FLICKER /= FLICKER[0]
REACH = 8.0  # MHz, how far from its calculated place a line is looked for


def slow_noise(variance, crossed):
    """Covariance in MHz^2 of the laser frequency at two points of a mean spectrum, by their distance in MHz.

    The flicker noise of the laser changes little while the laser goes from one replica of a line to the next. It moves
    the replicas against each other, and the mean spectrum averages this over the `crossed` sweeps.
    """
    return lambda distance: variance / crossed * np.interp(distance / RATE, np.arange(FLICKER.size), FLICKER)


def spectrum(own, sweep, reference, **options):
    """The condition of the joint fit for the arguments `own` of plan.law and one sweep (detuning, signal, noise)."""
    number, component, _, on, _, background = own
    here = line(number, component, on, wide=background)
    return Spectrum(here, [sweep], {}, reference=reference, full_scale=4.4, axis=SHAPES, own=own, **options)


class SharedFit(JointFit):
    """A joint fit whose normal equations several processes calculate, each for some of the settings.

    It has exact derivatives of the small changes by the beams.
    """

    def __init__(self, conditions, start, known, workers=1):
        super().__init__(conditions, start, known, POSITIVE, FACTORS)
        self.helpers = []
        if workers > 1:
            context, here = multiprocessing.get_context("fork"), [c.own[0] % workers for c in self.conditions]
            for w in range(workers):
                rows = [i for i, helper in enumerate(here) if helper == w]
                part = JointFit([self.conditions[i] for i in rows], start, None, POSITIVE, FACTORS)
                mine, other = context.Pipe()
                process = context.Process(target=_help, args=(part, other), daemon=True)
                process.start()
                self.helpers.append((mine, rows, process))

    def close(self):
        for pipe, _, process in self.helpers:
            pipe.send(None)
            process.join()
        self.helpers = []

    def first_offsets(self, p):
        return np.zeros((len(self.conditions), 3))

    def _normal(self, p, local, keep=False):
        if not self.helpers or keep:
            return _exact(super()._normal, p, local, keep)
        for pipe, rows, _ in self.helpers:
            pipe.send((p, local[rows]))
        chi2, matrix, gradient, steps = 0.0, 0.0, 0.0, [None] * len(local)
        for pipe, rows, _ in self.helpers:
            part = pipe.recv()
            chi2, matrix, gradient = chi2 + part[0], matrix + part[1], gradient + part[2]
            for i, step in zip(rows, part[3]):
                steps[i] = step
        for name, (value, error) in self.priors.items():
            i = self.names.index(name)
            chi2 += ((p[i] - value) / error) ** 2
            matrix[i, i] += error**-2
            gradient[i] -= (p[i] - value) / error**2
        return chi2, matrix, gradient, steps, []


def _exact(normal, p, local, keep=False):
    """The normal equations with exact derivatives. Chi squared is infinite where the line is not calculated, so that
    the fit goes back and takes a shorter step."""
    _RealBeams.exact = True
    try:
        return normal(p, local, keep)
    except ValueError:  # outside the table of the line
        return np.inf, 0.0, 0.0, [None] * len(local), []
    finally:
        _RealBeams.exact = False


def _help(part, pipe):
    while (job := pipe.recv()) is not None:
        pipe.send(_exact(part._normal, *job)[:4])


def around(number, p):
    """Function that gives the signal in V beside a line at the detuning x: the wings of the other lines, and the
    background unless the line itself has it."""
    s, u = SETTINGS[number], np.linspace(-9000, 9000, 4501)

    def row(component, wide=False):
        own = of_line(law(p, number, component, 1, False, background=wide)[0])
        return volts(s, component) * line(number, component, False, wide).evaluate(u, ["line"], **own)["line"]

    rows = {c: row(c) for c in COMPONENTS}
    below = row(STRONGEST, wide=True) - rows[STRONGEST]

    def signal(x, component, background=False):
        nu = x + PLACE[component]
        out = sum(np.interp(nu - PLACE[c], u, rows[c]) for c in COMPONENTS if c != component)
        return out if background else out + np.interp(nu - PLACE[STRONGEST], u, below)

    return signal


def solve(columns, values, count):
    """Coefficients of the columns by least squares, for bins with `count` samples."""
    root = count**0.5
    return np.linalg.lstsq(np.column_stack(columns) * root[:, None], values * root, rcond=None)[0]


def place_of(here, values, x, v, count):
    """Displacement in MHz of the recorded line `v` from the calculated one.

    The recordings are calibrated with lines of the calculated light shift. With another light shift, and above all with
    the opposite sign, the line lies elsewhere in the mean spectrum.
    """
    nu = np.arange(x[0] - REACH, x[-1] + REACH + STEP, STEP)
    shape = here.evaluate(nu, ["line"], **values)["line"]

    def misfit(moved):
        columns = np.interp(x - moved, nu, shape), np.ones(x.size), x / 1000
        rest = v - np.column_stack(columns) @ solve(columns, v, count)
        return float(rest**2 @ count)

    middle = min(np.arange(1.0 - REACH, REACH), key=misfit)
    return float(minimize_scalar(misfit, bounds=(middle - 1, middle + 1), method="bounded", options={"xatol": 1e-3}).x)


def spectra(measured, p, search=False):
    """The conditions of the joint fit, with the small signals beside the lines calculated for the parameters `p`.

    The volts are not known beforehand, so these signals are scaled by the measured height of the strongest line. The
    noise of a bin follows from the calculated signal. Taken from the measured one, a bin that is low by chance would
    have more weight. With `search` the calculated signal is moved to the place of the recorded line.
    """
    beside, scale, out = {n: around(n, p) for n in range(len(SETTINGS))}, {}, []
    for m in measured.means:
        if (m.kind, m.component, m.way, m.on) == ("narrow", STRONGEST, 1, SETTINGS[m.number].always_on):
            own, here = of_line(law(p, m.number, STRONGEST, 1, m.on, narrow=True)[0]), line(m.number, STRONGEST, m.on)
            moved = place_of(here, own, m.detuning, m.signal, m.count) if search else 0.0
            signal = here.evaluate(m.detuning - moved, ["line"], **own)["line"]
            signal = volts(SETTINGS[m.number], STRONGEST) * signal + beside[m.number](m.detuning, STRONGEST)
            columns = signal, np.ones(signal.size), m.detuning / 100
            scale[m.number] = float(solve(columns, m.signal, m.count)[0])
    for m in measured.means:
        background = m.kind == "wide" and not m.on and m.component == STRONGEST
        x, v, count = m.detuning, m.signal, m.count
        own = m.number, m.component, m.way, m.on, m.kind == "narrow", background
        here, values = line(m.number, m.component, m.on, background), of_line(law(p, *own)[0])
        moved = place_of(here, values, x, v, count) if search else 0.0
        if background:  # with the region between the lines and slightly beyond, where the axis is calibrated
            seen, total = (row[1:-1] for row in measured.between[m.number, m.way])
            nu = FROM + (np.arange(seen.size) + 0.5) * FAR
            used = (seen > 0) & (nu > min(PLACE.values()) - 700) & (nu < max(PLACE.values()) + 700)
            far = nu - PLACE[STRONGEST]
            used &= without_others(far, away=155.0) & (np.abs(far) > 155.0)
            x, v = np.append(x, far[used]), np.append(v, total[used] / seen[used])
            count, order = np.append(count, seen[used]), np.argsort(x)
            x, v, count = x[order], v[order], count[order]
        extra = scale[m.number] * beside[m.number](x, m.component, background)
        rows = here.evaluate(x - moved, ["line", "detuning"], **values)
        columns = rows["line"], np.ones(x.size), x / 1000
        height = solve(columns, v - extra, count)
        signal = np.column_stack(columns) @ height + extra
        sigma = noise(signal, height[0] * rows["detuning"], m.number) / count**0.5
        slow = slow_noise(measured.slow, np.median(m.count) * RATE / STEP)
        more = {"blur": m.blur, "flicker": m.flicker, "slow": slow, "moved": moved}
        out.append(spectrum(own, (x, v - extra, sigma), m.reference, **more))
    return out


def placed(conditions, p):
    """The parameters `p` with the places at which the lines of the `conditions` were found."""
    found = defaultdict(list)
    for c in conditions:
        _, component, way, _, narrow, _ = c.own
        found[f"narrow {way:+d}" if narrow else f"{label(component)} {way:+d}"].append(c.moved)
    return p | {f"place {sweep}": float(np.mean(moved)) for sweep, moved in found.items()}


#: How far a parameter may move in the first stage, in which the narrow recordings cannot separate all of them
FIRST_STAGE = {"beta": 2.0, "speed": 0.02, "waist": 0.05, "waist 43": 0.05, "power": 0.1, "M2": 0.15, "alpha": 0.3}
FIRST_STAGE |= {"size": 0.3}
#: First values of the polarizability and of the size of the saturation. The next pair is tried if the first stage ends
#: in a false minimum, which chi squared shows.
STARTS = ((1.0, 1.0), (1.0, 0.5), (0.8, 0.5), (1.25, 0.5))
TOO_LARGE = 2.0  # chi squared over the degrees of freedom, only in a false minimum
ROUNDS = 12  # of a fit at most


def at_rest(fit_from, p, say=print):
    """The fit `fit_from(p)`, which starts from the parameters `p`, repeated from its end until it is at rest.

    The last round moves no parameter of interest by more than a tenth of its error.
    """
    for number in range(ROUNDS):
        joint = fit_from(p)
        found = joint.run(iterations=60, tolerance=0.05)
        joint.close()
        moved = max(abs(found[name] - p[name]) / found.error(name) for name in (*MAIN, "waist 43"))
        p = dict(zip(found.names, found.values))
        if moved < 0.1:
            say(f"joint fit of {len(joint.conditions)} mean spectra: chi2 {found.chi2:.1f}, rounds {number + 1}")
            return found
    raise RuntimeError("the joint fit did not come to rest")


def first_stage(measured, known, workers, say, sign=None):
    """Parameters near the minimum, from the narrow recordings below 100 °C and with simple derivatives of the small
    changes by the beams. The hot settings have so little noise that they would lead the first steps far away."""
    search, sign = sign is not None, sign or 1.0
    p = first() | {"alpha": sign}
    cool = [c for c in spectra(measured, p, search) if c.own[4] and SETTINGS[c.own[0]].temperature < 100.0]
    p = placed(cool, p) if search else p
    free = {name: (value, FIRST_STAGE.get(name, 0.4)) for name, value in p.items() if name not in known}
    _RealBeams.rough = True
    try:
        for alpha, size in STARTS:
            joint = SharedFit(cool, p | {"alpha": sign * alpha, "size": size}, known | free, workers)
            try:
                found = joint.run(iterations=60, tolerance=5.0)
            except RuntimeError:  # no convergence
                continue
            finally:
                joint.close()
            if found.chi2 < TOO_LARGE * found.dof:
                return dict(zip(found.names, found.values))
            say(f"false minimum from alpha {sign * alpha} and size {size}: chi2 {found.chi2:.0f} for {found.dof}")
    finally:
        _RealBeams.rough = False
    raise RuntimeError("no start of the fit leads to the spectra")


def fit(measured, workers=4, say=print, sign=None, **more):
    """The joint fit of all mean spectra, after a first stage with the narrow ones below 100 °C.

    The small signals beside the lines are calculated again before every round. The polarizability starts with the
    calculated sign, or with the opposite one for a `sign` of -1. It changes by factors, so it keeps this sign. With a
    `sign` of 1 or -1 every recorded line is also looked for, and the fit starts from its place. The recordings are
    calibrated with lines of the calculated light shift, and a line of the opposite one lies about 2 MHz from there.
    """
    known, search = priors(measured.laser, **more), sign is not None
    p = first_stage(measured, known, workers, say, sign)
    p = placed(spectra(measured, p, search), p) if search else p
    found = at_rest(lambda p: SharedFit(spectra(measured, p, search), p, known, workers), p, say)
    if found.chi2 > TOO_LARGE * found.dof:
        raise RuntimeError("the joint fit ended in a false minimum")
    return found


def fit_either_sign(measured, workers=4, say=print):
    """The fits from first values with either sign of the polarizability, {sign: result}. A fit that ends in no minimum
    is left out. The one with the lower chi squared counts."""
    found = {}
    for sign in (1, -1):
        try:
            found[sign] = fit(measured, workers, say, sign)
        except RuntimeError as error:
            say(f"sign {sign:+d}: {error}")
    return found
