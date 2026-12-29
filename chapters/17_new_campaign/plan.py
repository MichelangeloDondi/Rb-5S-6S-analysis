"""The plan of the new campaign: its settings, what its lines have in common, and the hidden values of a simulation.

A recording has 500,000 samples in 5 s. A wide one sweeps eight times over all four components, up and down in turn, and
a narrow one 200 times over the strongest component at the same speed. The modulator is on in half of the sweeps, and
at 125 °C in all of them. Half of the recordings of every setting are wide and half are narrow.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import jv

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rb5s6s.background import COMPONENTS, place, population  # noqa: E402
from rb5s6s.constants import COLLECTION_HALF_LENGTH  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.design import QUANTITIES, copies  # noqa: E402
from rb5s6s.experiment import speed  # noqa: E402
from rb5s6s.imperfections import AXIS, SIZES  # noqa: E402
from rb5s6s.model import COMPLETE, Copies, Line  # noqa: E402
from rb5s6s.reference import VOLTS  # noqa: E402
from rb5s6s.sweeps import Noise  # noqa: E402
from rb5s6s.two_beams import SIZES as BEAMS  # noqa: E402
from rb5s6s.two_beams import RealCopies, RealLine, RealWide, _RealBeams, ring_of_fiber, seen_by_background  # noqa: E402
from rb5s6s.wide import Wide  # noqa: E402

POWER, WAIST, TEMPERATURE = 0.225, 25e-6, 95.0  # W, m, °C
COPY = 40.0  # MHz, modulation frequency
POINTS, SECONDS = 500_000, 5.0  # of a recording
FROM, TO = -2800.0, 5800.0  # MHz, range of a wide recording
PLACE = {c: place(*c) for c in COMPONENTS}  # MHz
STRONGEST, WAYS = (85, 3), (1, -1)  # sweeps up and down
STEP, FAR = 0.125, 10.0  # MHz, steps of the mean spectra at the lines and between them
FASTER = 50.0  # a sample lasts 10 µs in place of 0.5 ms as in 2025, so its noise has 50 times the variance
RIPPLES = [name for name in AXIS if name != "bend"]
POWERS = {"bend": 2, "cubic": 3, "quartic": 4, "quintic": 5, "sextic": 6}


def _power(n):
    return lambda x: np.where(np.abs(x) < 150.0, x / 100.0, 0.0) ** n


#: Deviations of the frequency axis from a straight line close to a line, in MHz for the value 1
SHAPES = {name: AXIS[name] for name in RIPPLES} | {name: _power(n) for name, n in POWERS.items()}
OF_SWEEP = ("center", "stretch", "compression", *SHAPES)
#: The differences between real and ideal beams, as they are known beforehand with their errors. Most are squares of
#: numbers whose standard deviation is known, which have this mean and this error. The halo holds 0 to 2% of the power.
#: The beams come from a fiber, whose ring mode follows from its data.
OF_BEAMS = {name: (size, 2**0.5 * size) for name, size in BEAMS.items()}
OF_BEAMS |= {"halo": (BEAMS["halo"], BEAMS["halo"] / 3**0.5), "ring": (ring_of_fiber(2.2), BEAMS["ring"])}


def constant_carrier(power):
    """Modulation index of the pair of photons that keeps the drive of the central copy at a third of the power."""
    return brentq(lambda both: jv(0, both) * power - POWER / 3, 0, 2.4) if power > POWER / 3 * 1.0001 else 0.0


@dataclass(frozen=True)
class Choice:
    """One setting of the campaign. The defaults are those of the first one."""

    name: str
    hours: float
    power: float = POWER  # W
    temperature: float = TEMPERATURE  # °C
    index: float = 1.43  # modulation index of the pair of photons
    waist: float = WAIST  # m
    returned: float = 0.94  # power of the returning beam over that of the forward beam
    magnification: float = 1.8  # of the detection, which sets the detected length
    alone: bool = False  # recorded after the first block, in a block of its own
    always_on: bool = False  # the modulator is on in all sweeps


SETTINGS = (
    Choice("225 mW", 0.6),
    Choice("depth 0.9", 0.3, index=0.9),
    Choice("depth 1.9", 0.3, index=1.9),
    Choice("depth 2.4", 0.6, index=2.405),
    Choice("75 mW", 0.3, power=0.075),
    Choice("125 mW", 0.3, power=0.125, index=constant_carrier(0.125)),
    Choice("175 mW", 0.3, power=0.175, index=constant_carrier(0.175)),
    Choice("weak returning beam", 0.6, returned=0.235),
    Choice("110 °C", 0.4, temperature=110.0, alone=True),
    Choice("125 °C", 0.7, temperature=125.0, alone=True, always_on=True),  # or the infrared gain is too high
    Choice("focus of 43 µm", 0.5, waist=43e-6, alone=True),
    Choice("half the magnification", 0.6, magnification=0.9, alone=True),
)
CYCLE = (0, 1, 3, 2, 7, 4, 0, 5, 3, 6, 7)  # order of the first eight settings, forward and backward in turn


def schedule(share=1.0):
    """The recordings in the order in which they are taken, as (number of the setting, kind).

    `share` shortens the campaign.
    """

    def pairs(hours):
        return range(round(hours * 3600 / SECONDS * share / 2))

    orders, out = (("wide", "narrow"), ("narrow", "wide")), []  # in turn, so that both kinds have both orders of states
    for cycle in pairs(0.3):
        out += [(n, kind) for n in CYCLE[:: 1 - 2 * (cycle % 2)] for kind in orders[cycle % 2]]
    for n, choice in enumerate(SETTINGS):
        if choice.alone:
            out += [(n, kind) for pair in pairs(choice.hours) for kind in orders[pair % 2]]
    return out


def setting(choice, component, **changes):
    """The setting of the model for one component."""
    length = COLLECTION_HALF_LENGTH * SETTINGS[0].magnification / choice.magnification
    here = COMPLETE.with_(power=choice.power, waist=choice.waist, temperature=choice.temperature, length=length)
    return here.with_(retro=choice.returned, isotope=component[0], F=component[1], **changes)


def volts_of(temperature, component=STRONGEST, waist=WAIST):
    """Signal in V for one unit of the line."""
    grown = density(temperature) / density(130.0) * speed(temperature) / speed(130.0)
    return VOLTS * grown * waist / 43e-6 * population(*component) / population(*STRONGEST)


def volts(choice, component):
    return volts_of(choice.temperature, component, choice.waist)


class SizedLine:
    """A line whose saturation, pumping and light of the vapor have a common size, the quantity `size`.

    This is model.Sized for real beams, whose small changes are those of the line with the calculated size.
    """

    def __init__(self, line, weak):
        self.line, self.weak, self.setting, self.power = line, weak, line.setting, line.power

    def evaluate(self, nu, names, size=1.0, **quantities) -> dict:
        own = [name for name in dict.fromkeys(("line", *names)) if name != "size"]
        plain = [name for name in own if name not in BEAMS]
        ideal = {k: v for k, v in quantities.items() if k not in BEAMS}
        out = self.line.evaluate(nu, own, **quantities)
        full = super(_RealBeams, self.line).evaluate(nu, plain, **ideal)  # the same line for ideal beams
        weak = self.weak.evaluate(nu, plain, **ideal)
        out = out | {name: out[name] + (size - 1.0) * (full[name] - weak[name]) for name in plain}
        return out | {"size": full["line"] - weak["line"]}


@lru_cache(None)
def line(number, component, on, wide=False):
    """The line of one setting with the modulator `on` or off, and with the Doppler background if it is `wide`."""
    real, ideal = (RealCopies, Copies) if on else (RealWide, Wide) if wide else (RealLine, Line)
    more = (COPY, 4) if on else ()
    strong, weak = (setting(SETTINGS[number], component, strong=strong) for strong in (True, False))
    return SizedLine(real(strong, *more), ideal(weak, *more))


@lru_cache(None)
def height(number):
    """Highest signal in V of a recording, which sets the range of the oscilloscope."""
    s, widths = SETTINGS[number], {"sigma2": 0.1, "lorentz": 0.08}
    widths |= {"index": s.index} if s.always_on else {}
    top = line(number, STRONGEST, s.always_on).evaluate(np.arange(-2.0, 5.0, 0.1), ["line"], **widths)
    return float(volts(s, STRONGEST) * top["line"].max())


def noise(signal, slope, number):
    """Noise of one sample in V."""
    return Noise().sigma(signal, slope, height(number)) * FASTER**0.5


def label(component):
    return f"{component[0]} F = {component[1]}"


def law(p, number, component, way, on, narrow=False, background=False):
    """The quantities of one line and of its sweep for the shared parameters `p`, and their derivatives.

    `way` is 1 for a sweep up and -1 for one down. The narrow recordings have an axis, a laser frequency and a laser
    noise of their own. With `background` the line stands on the Doppler background, which shows how well the beams
    meet. The derivatives are a list of (parameter, quantity, derivative).
    """
    s = SETTINGS[number]
    meter, imaging = f"meter {s.power:.3f}", f"imaging {s.magnification}"
    waist = "waist" if s.waist == WAIST else "waist 43"
    sweep = f"narrow {way:+d}" if narrow else f"{label(component)} {way:+d}"
    laser, wander = (f"laser {number} narrow", "sigma2 narrow") if narrow else (f"laser {number}", "sigma2")

    # The light shift goes with the sum of both beams and the coupling with the root of their product
    w, r, power = p[waist], p["ratio"], p["power"] * (1.0 + p[meter])
    gain = power / w**2 * r**0.5
    unequal = (1.0 + s.returned * r) / (1.0 + s.returned) / r**0.5
    by_ratio = s.returned / (1.0 + s.returned) / r**0.5 - 0.5 * unequal / r
    dense = density(s.temperature)
    grown = 1e-3 * dense * ((s.temperature + 273.15) / 403.15) ** 0.3
    dense = dense / density(130.0)

    values = {"gain": gain, "alpha": p["alpha"] * unequal, "waist": w, "length": p["M2"] * p[imaging]}
    values |= {"size": p["size"], "speed": p["speed"], "sigma2": p[wander], "trapped": p["trapped"]}
    values |= {"lorentz": grown * p["beta"] + p["gas"], "compression": p["loss"]} | {name: p[name] for name in BEAMS}
    values |= {"center": p[f"place {sweep}"] + p[laser] + dense * p["pressure"]}
    values |= {"stretch": p[f"rate {sweep}"], "bend": p[f"bend {sweep}"]}
    links = [
        ("power", "gain", gain / p["power"]),
        (meter, "gain", gain / (1.0 + p[meter])),
        (waist, "gain", -2.0 * gain / w),
        ("ratio", "gain", 0.5 * gain / r),
        ("alpha", "alpha", unequal),
        ("ratio", "alpha", p["alpha"] * by_ratio),
        (waist, "waist", 1.0),
        ("M2", "length", p[imaging]),
        (imaging, "length", p["M2"]),
        ("beta", "lorentz", grown),
        ("gas", "lorentz", 1.0),
        ("loss", "compression", 1.0),
        (wander, "sigma2", 1.0),
        (f"place {sweep}", "center", 1.0),
        (laser, "center", 1.0),
        ("pressure", "center", dense),
        (f"rate {sweep}", "stretch", 1.0),
        (f"bend {sweep}", "bend", 1.0),
    ]
    links += [(name, name, 1.0) for name in ("size", "speed", "trapped", *BEAMS)]
    of_axis = {name: f"{name} {way:+d}" for name in RIPPLES}
    of_axis |= {name: f"{name} {sweep}" for name in POWERS if name != "bend"} if narrow else {}
    values |= {name: p[own] for name, own in of_axis.items()}
    links += [(own, name, 1.0) for name, own in of_axis.items()]
    if on:  # the line may lie elsewhere with the modulator on
        values |= {"index": s.index * p["index"], "center": values["center"] + p["modulator"]}
        links += [("index", "index", s.index), ("modulator", "center", 1.0)]
        for name, terms in copies(s.index).items():
            values |= {name: p[own] for own in terms}
            links += [(own, name, 1.0) for own in terms]
    if background:
        seen = seen_by_background(setting(s, component))
        values["mismatch"] = sum(share * p[name] for name, share in seen.items())
        links += [(name, "mismatch", share) for name, share in seen.items()]
    return values, links


def of_line(values):
    """The quantities of the line alone, without those of the sweep and of the detector."""
    return {name: v for name, v in values.items() if name not in OF_SWEEP}


def copy_names():
    """The couplings of the copies at all modulation indices."""
    return list(dict.fromkeys(name for s in SETTINGS for terms in copies(s.index).values() for name in terms))


def first():
    """First values of all shared parameters."""
    ones = ("alpha", "power", "waist", "waist 43", "ratio", "M2", "imaging 1.8", "imaging 0.9", "size", "speed")
    out = dict.fromkeys(ones, 1.0) | {"beta": QUANTITIES["beta"], "gas": QUANTITIES["gas"], "sigma2": 0.12}
    out |= {"index": 1.0, "loss": 0.0, "trapped": 0.0, "pressure": 0.0, "modulator": 0.0}
    out |= {name: value for name, (value, _) in OF_BEAMS.items()}
    sweeps = [f"{label(c)} {way:+d}" for c in COMPONENTS for way in WAYS]
    out |= {f"{name} {sweep}": 0.0 for sweep in sweeps for name in ("place", "rate", "bend")}
    out |= {f"{name} {way:+d}": 0.0 for name in RIPPLES for way in WAYS}
    out |= {f"meter {s.power:.3f}": 0.0 for s in SETTINGS} | {f"laser {n}": 0.0 for n in range(len(SETTINGS))}
    out |= {f"{name} narrow {way:+d}": 0.0 for name in ("place", "rate", *POWERS) for way in WAYS}
    out |= {f"laser {n} narrow": 0.0 for n in range(len(SETTINGS))} | {"sigma2 narrow": out["sigma2"]}
    return out | dict.fromkeys(copy_names(), 1.0)


def priors(laser, **more):
    """What is known beforehand, as {parameter: (value, error)}.

    The ratio of the beams is known to 4%, the magnification to 2%, the light of the vapor to 20% and the coupling of a
    copy to 5%. `laser` holds the errors in MHz of the mean laser frequency by setting and kind of recording.
    """
    out = {"trapped": (0.0, SIZES["trapped"]), "ratio": (1.0, 0.04)} | OF_BEAMS
    out |= {"imaging 1.8": (1.0, 0.02), "imaging 0.9": (1.0, 0.02)}
    out |= {f"{name} {way:+d}": (0.0, SIZES[name]) for name in RIPPLES for way in WAYS}
    out |= {f"meter {s.power:.3f}": (0.0, SIZES["meter"]) for s in SETTINGS}
    out |= {f"{name} narrow {way:+d}": (0.0, 0.2) for name in POWERS if name != "bend" for way in WAYS}
    out |= dict.fromkeys(copy_names(), (1.0, 0.05))
    for n in range(len(SETTINGS)):
        out |= {f"laser {n}": (0.0, laser[n, "wide"]), f"laser {n} narrow": (0.0, laser[n, "narrow"])}
    return out | more


def hidden(seed):
    """The hidden values of one simulated measurement."""
    rng = np.random.default_rng([28, seed])
    out = first() | {"alpha": rng.uniform(0.7, 1.4), "power": rng.uniform(0.9, 1.1)}
    out |= {name: rng.uniform(0.95, 1.05) for name in ("waist", "waist 43")}
    out |= {"ratio": rng.uniform(0.93, 1.06), "M2": rng.uniform(1.0, 1.3)}
    out |= {name: 1.0 + 0.02 * rng.normal() for name in ("imaging 1.8", "imaging 0.9")}
    out |= {"size": rng.uniform(0.0, 1.1), "speed": rng.uniform(0.98, 1.02), "beta": rng.uniform(2.0, 6.0)}
    out |= {"gas": rng.uniform(0.0, 0.1), "sigma2": rng.uniform(0.02, 0.14), "index": rng.uniform(0.98, 1.02)}
    out |= {"loss": rng.uniform(0.0, 0.005), "trapped": 0.2 * rng.normal(), "pressure": 0.03 * rng.normal()}
    out |= {name: size * rng.normal() ** 2 for name, size in BEAMS.items()}
    out |= {"halo": rng.uniform(0.0, 2.0 * BEAMS["halo"]), "ring": rng.normal(*OF_BEAMS["ring"])}
    out |= {f"{name} {way:+d}": SIZES[name] * rng.normal() for name in RIPPLES for way in WAYS}
    for s in SETTINGS:
        out[f"meter {s.power:.3f}"] = SIZES["meter"] * rng.normal()
    out |= {name: 1.0 + 0.02 * rng.normal() for name in copy_names()}
    return out | {"modulator": 0.05 * rng.normal()}
