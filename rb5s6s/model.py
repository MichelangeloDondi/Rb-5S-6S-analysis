"""Line of one setting of the experiment, and its derivatives with respect to every parameter of a fit."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
from scipy.special import jv, jvp

from .atom import gauss
from .background import WIDE, doppler_sigma, slow_atom_table
from .constants import COLLECTION_HALF_LENGTH, WAVELENGTH
from .experiment import component, coupling, light_shift, transit_rate
from .modulator import meeting, push
from .spectrum import at, jitter, slope
from .trapped import trapped_light
from .vapor import table
from .window import slices as soft_slices

WEAK = 1e-3  # MHz, a coupling that changes nothing


@dataclass(frozen=True)
class Setting:
    """Settings of the experiment. The values are the defaults of all chapters."""

    power: float = 0.225  # W, of the forward beam
    waist: float = 43e-6  # m, assumed
    temperature: float = 130.0  # °C
    retro: float = 0.94  # power of the retroreflected beam over that of the forward beam
    isotope: int = 85
    F: int = 3
    length: float = 0.0  # m, half of the length of the beam that the detector sees (chapter 4)
    strong: bool = True  # False for the weak-field limit (chapters 1 and 2)
    wave: bool = False  # True with the atoms of low axial velocity (chapter 7)
    trapped: bool = False  # True with the light of the decay that stays in the vapor (chapter 5)
    soft: bool = False  # True with the scattering of the detected fluorescence in the vapor (chapter 5)

    @property
    def shift(self) -> float:
        """Light shift S0 at the center of the focus in MHz."""
        return light_shift(self.power, self.waist, self.retro)

    @property
    def coupling(self) -> float:
        """Two-photon Rabi frequency at the center of the focus in MHz."""
        return coupling(self.power, self.waist, self.retro)

    @property
    def transit(self) -> float:
        """b = u / (2 pi w) in MHz."""
        return transit_rate(self.waist, self.temperature, self.isotope)

    def slices(self, waist: float = 1.0, n: int | None = None):
        """Distances from the focus in Rayleigh lengths and their weights, for the waist over its nominal value.

        The number of slices `n` on each side grows with the detected length, so that the line is right to 1e-5.
        """
        if self.length == 0.0:
            return ((0.0, 1.0),)
        rayleigh = np.pi * self.waist**2 / WAVELENGTH
        if self.soft:
            return tuple((z / waist**2, w) for z, w in soft_slices(self.length, rayleigh, self.temperature, n or 6))
        n = n or 3 + math.ceil(2.5 * max(0.0, self.length / rayleigh - 0.6))
        x, w = gauss(2 * n)
        return tuple(zip(self.length * x[n:] / (rayleigh * waist**2), w[n:]))  # both sides of the focus are equal

    def with_(self, **changes) -> Setting:
        return replace(self, **changes)


#: The simulated experiment of the chapters 8 to 17, with all effects of the chapters 1 to 7. Its vapor is cooler than
#: that of 2025, because a denser one holds back too much of its own light (chapter 5).
COMPLETE = Setting(temperature=110.0, length=COLLECTION_HALF_LENGTH, wave=True, trapped=True, soft=True)


def _with_trapped_light(setting, shift, coupling, transit, waist, lorentz, slices, size, square) -> dict:
    """The rows of Table.line with `size` times the effect of radiation trapping, slice by slice.

    This light is as strong as the line itself, so a loss k at first order leaves the share 1 / (1 + k). "trapped" is
    the derivative by `size`, and "radius" that by the logarithm of the waist at the same transit rate.
    """
    total, own = {}, (setting.isotope, setting.F)
    for z, weight in slices:
        wide = 1.0 + z**2
        rows = table(component(*own)).line(shift, coupling, transit, lorentz, ((z, weight),), square=square)
        radius = setting.waist * waist * math.sqrt(wide)
        here = shift / wide, coupling / wide, transit / math.sqrt(wide)
        loss = trapped_light().weakening(own, setting.temperature, radius, *here)
        left, line, far = 1.0 / (1.0 + size * loss["line"]), rows["line"], 2.0 * z**2 / wide
        by_length = 0.5 * far * (loss["radius"] - loss["transit"]) - far * (loss["shift"] + loss["coupling"])
        more = {"shift": loss["shift"] / shift if shift else 0.0 * line, "coupling": loss["coupling"]}
        more |= {"transit": loss["transit"], "length": by_length, "radius": loss["radius"]}
        rows["radius"], moved = 0.0 * line, rows.get("square", 0.0 * line)
        rows = {name: left * v - size * left**2 * line * more.get(name, 0.0) for name, v in rows.items()}
        rows["trapped"] = -(left**2) * line * loss["line"]
        if square:  # the trapped radiation also reduces the change by the shift of the other replicas
            for name, by in more.items():
                rows[f"square by {name}"] = rows.get(f"square by {name}", 0.0) - size * left**2 * moved * by
            rows["square by trapped"] = -(left**2) * moved * loss["line"]
        total = {name: total.get(name, 0.0) + v for name, v in rows.items()}
    return total


def _mirrored(found: dict) -> dict:
    """The curves for a light shift of the other sign, where every detuning changes its sign."""
    out = {name: v if name == "tilts" else v[::-1] for name, v in found.items()}
    out |= {name: -out[name] for name in ("alpha", "detuning", "square") if name in out}  # they turn with the detuning
    out["tilts"] = {name: v if name == "alpha" else -v for name, v in found["tilts"].items()}
    return out


def curves(
    setting: Setting,
    alpha=1.0,
    gain=1.0,
    waist=1.0,
    length=1.0,
    lorentz=0.0,
    sigma2=0.0,
    back=0.0,
    speed=1.0,
    share=1.0,
    square=0.0,
    trapped=0.0,
    met=None,
) -> dict:
    """The line at the detunings spectrum.NU and its derivatives, by name.

    `alpha`, `gain`, `waist` and `length` are the polarizability, the intensity at the center of the focus, the waist
    and the detected length over their values in the setting. `lorentz` is the width in MHz that collisions add, and
    `sigma2` the variance of the slow laser noise in MHz^2. `back` is a small change of the share of the decays that
    return, and `speed` the speed of the atoms over that at the temperature of the setting. For a replica of the line
    behind a modulator, `share` is its coupling over that without modulation and `square` its shift in MHz by the other
    replicas (chapter 6). The derivative "share" is that by the logarithm of the coupling. `met` holds the weights of
    the atoms resonant with two replicas (modulator.meeting), and the derivatives "one" and "both" are those by them.
    `trapped` is the relative deviation of the effect of radiation trapping from the calculated one."""
    if alpha * gain * setting.shift < 0.0:
        return _mirrored(
            curves(setting, -alpha, gain, waist, length, lorentz, sigma2, back, speed, share, -square, trapped, met)
        )
    s, w, b = alpha * gain * setting.shift, share * gain * setting.coupling, speed * setting.transit / waist
    slices = [(length * z, weight) for z, weight in setting.slices(waist)]
    strong = setting.strong
    if setting.trapped and strong:
        by = _with_trapped_light(setting, s, w, b, waist, lorentz, slices, 1.0 + trapped, bool(square))
    else:
        atom = table(component(setting.isotope, setting.F))
        by = atom.line(s, w if strong else WEAK, b, lorentz, slices, square=bool(square))
    if not strong:
        by = {name: curve * (w / WEAK) ** 2 for name, curve in by.items()}
        by |= {"coupling": 2.0 * by["line"], "square by coupling": 2.0 * by["square"]}
    line, by_intensity = by["line"], s * by["shift"] + by["coupling"]
    rows = {
        "line": waist * line,
        "alpha": waist * gain * setting.shift * by["shift"],
        "gain": waist / gain * by_intensity,
        "waist": line - by["transit"] - 2.0 * by["length"] + by.get("radius", 0.0),
        "length": waist / length * by["length"],
        "lorentz": waist * by["extra"],
        "share": waist * by["coupling"],
        "back": waist * by["back"],
        "speed": waist / speed * by["transit"],
        "trapped": waist * by.get("trapped", 0.0 * line),
    }
    rows["line"] = rows["line"] + back * rows["back"]
    if met is not None:
        rows |= {"one": 0.0 * line, "both": 0.0 * line}
    if square:  # so small that the first order is enough
        names = ("shift", "coupling", "transit", "length")
        by_shift, by_coupling, by_transit, by_length = (by[f"square by {name}"] for name in names)
        rows["square"] = waist * by["square"]
        changed = {
            "line": rows["square"],
            "alpha": waist * gain * setting.shift * by_shift,
            "gain": waist / gain * (s * by_shift + by_coupling),
            "waist": by["square"] - by_transit - 2.0 * by_length,
            "length": waist / length * by_length,
            "share": waist * by_coupling,
            "speed": waist / speed * by_transit,
        }
        if "square by trapped" in by:
            changed["trapped"] = waist * by["square by trapped"]
            changed["waist"] = changed["waist"] + by["square by radius"]
        rows |= {name: rows[name] + square * change for name, change in changed.items()}
    values = np.array(list(rows.values()))
    tilts = {}
    if setting.wave:  # change by the atoms of low axial velocity, and its derivatives
        sigma = doppler_sigma(setting.temperature, setting.isotope)
        behind = {} if met is None else {"light": gain * setting.coupling, "met": met}
        found = slow_atom_table().change(s, w, b, sigma, slices, **behind)
        by = {name: np.append(*v) for name, v in found.items()}
        added = {
            "line": waist * by["line"],
            "alpha": waist / alpha * by["shift"] if alpha else 0.0 * by["shift"],
            "gain": waist / gain * (by["shift"] + by["coupling"] + by["light"]),
            "waist": by["line"] - by["transit"] - 2.0 * by["length"],
            "length": waist / length * by["length"],
            "share": waist * by["coupling"],
            "speed": waist / speed * by["transit"],
        }
        if met is not None:
            added |= {name: waist * by[name] for name in ("one", "both")}
        for name, change in added.items():
            values[list(rows).index(name)] += change[:-1]
            tilts[name] = float(change[-1])
    out = dict(zip(rows, jitter(values, sigma2**0.5)))
    out["tilts"] = tilts
    out["detuning"] = slope(out["line"])
    out["sigma2"] = 0.5 * slope(out["detuning"])  # a Gaussian average obeys the heat equation
    return out


def evaluate(found: dict, nu, names) -> dict:
    """Curves at the detunings `nu`, with the tilt that the atoms of low axial velocity give to the background."""
    out = dict(zip(names, at(np.array([found[name] for name in names]), nu)))
    tilts = found.get("tilts")
    if tilts:
        for name in set(names) & set(tilts):
            out[name] = out[name] + tilts[name] * nu / (nu**2 + WIDE**2)
        if "detuning" in out:
            out["detuning"] = out["detuning"] + tilts["line"] * (WIDE**2 - nu**2) / (nu**2 + WIDE**2) ** 2
    return out


class Line:
    """The line of a setting as the fits need it: its values and derivatives at any detuning."""

    def __init__(self, setting: Setting):
        self.setting, self.power = setting, setting.power
        self._last = None, None

    def curves(self, **quantities) -> dict:
        if self._last[0] != quantities:
            self._last = quantities, curves(self.setting, **quantities)
        return self._last[1]

    def evaluate(self, nu, names, **quantities) -> dict:
        """Rows of the given names at the detunings `nu` in MHz."""
        return evaluate(self.curves(**quantities), np.asarray(nu, float), names)


class Copies(Line):
    """The line behind a phase modulator, with its replicas at the distances k x `frequency` in MHz.

    The quantity `index` is the two-photon modulation index. "share:1" multiplies the coupling of the replica
    with k = 1, and so on, since a real modulator does not follow the Bessel functions exactly. The replicas depend on
    each other in two ways: every replica shifts the others, and some atoms are resonant with two replicas.
    """

    def __init__(self, setting: Setting, frequency: float = 40.0, reach: int = 3):
        super().__init__(setting)
        self.frequency, self.orders = frequency, range(-reach, reach + 1)
        self.sigma = doppler_sigma(setting.temperature, setting.isotope)

    def curves(self, index=0.0, gain=1.0, waist=1.0, **quantities) -> dict:
        """The curves of each replica, by its order."""
        key = (index, gain, waist, quantities)
        if self._last[0] != key:
            coupling, out = gain * self.setting.coupling, {}
            for k in self.orders:
                share, moved = jv(k, index), push(k, coupling, index, self.frequency)
                own = quantities.get(f"share:{k}", 1.0)
                common = {name: v for name, v in quantities.items() if not name.startswith("share:")} | {"gain": gain}
                size, h = max(abs(share * own), 1e-6), 1e-4
                here, up, down = (meeting(k, index + d, self.frequency, self.sigma) for d in (0.0, h, -h))
                out[k] = curves(self.setting, share=size, square=moved, waist=waist, met=here, **common)
                turned = {"share": own * jvp(k, index) * math.copysign(1.0, share) / size}
                turned |= dict(zip(("one", "both"), (up - down) / (2.0 * h)))
                for rows in (out[k], out[k]["tilts"]):  # the tilts are empty without the atoms of low axial velocity
                    if rows:
                        rows["index"] = sum(by * rows[name] for name, by in turned.items())
                        rows[f"share:{k}"] = rows["share"] / own
                if moved:  # the shift by the other replicas goes with the square of the intensity
                    up, down = (push(k, coupling, index + d, self.frequency) for d in (h, -h))
                    out[k]["gain"] = out[k]["gain"] + 2.0 * moved / gain * out[k]["square"]
                    out[k]["index"] = out[k]["index"] + (up - down) / (2.0 * h) * out[k]["square"]
            self._last = key, out
        return self._last[1]

    def evaluate(self, nu, names, **quantities) -> dict:
        nu = np.asarray(nu, float)
        total = {name: np.zeros(nu.shape) for name in names}
        for k, found in self.curves(**quantities).items():
            mine = [name for name in names if name in found]
            for name, row in evaluate(found, nu - k * self.frequency, mine).items():
                total[name] += row
        return total


class Sized:
    """A line with a scale factor of saturation, optical pumping and radiation trapping, the quantity `size`.

    It multiplies the combined change of the line by these three effects. With 1 the line is the calculated one, and
    with 0 that in the weak-field limit. `line` is any line of this package, and `weak` is the same line with the
    setting `strong=False`."""

    def __init__(self, line, weak):
        self.line, self.weak, self.setting, self.power = line, weak, line.setting, line.power

    def evaluate(self, nu, names, size=1.0, **quantities) -> dict:
        own = [name for name in dict.fromkeys(("line", *names)) if name != "size"]
        full, weak = (line.evaluate(nu, own, **quantities) for line in (self.line, self.weak))
        out = {name: weak[name] + size * (full[name] - weak[name]) for name in own}
        return out | {"size": full["line"] - weak["line"]}
