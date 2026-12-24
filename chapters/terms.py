"""Sizes of the effects that the model leaves out. Writes results/numbers.csv and brings TERMS.md up to date."""

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from rb5s6s.background import HYPERFINE, population  # noqa: E402
from rb5s6s.constants import E_6S_CM, KB, MASS, WAVELENGTH, C, H  # noqa: E402
from rb5s6s.density import density  # noqa: E402
from rb5s6s.experiment import component, speed  # noqa: E402
from rb5s6s.model import Setting, curves  # noqa: E402
from rb5s6s.report import write_numbers  # noqa: E402
from rb5s6s.vapor import COUPLINGS, EXTRAS, SHIFTS, _between, _polynomials, table  # noqa: E402

BOHR = 1.399_624_5  # MHz/G, magneton of Bohr


def magnetic(field):
    """Shift of the transition F = 3, m = 0 of 85Rb in kHz for a field in G. The linear shifts of both levels cancel."""
    ground, excited, spin, _ = HYPERFINE[85]
    level = lambda a: (2.0023 * BOHR * field) ** 2 / (4 * a * (spin + 0.5))  # noqa: E731
    return 1e3 * (level(excited) - level(ground))


def absorbed(setting, reach=4.0):
    """Share of the light of both beams that the atoms absorb, within `reach` Rayleigh lengths of the focus."""
    rayleigh = math.pi * setting.waist**2 / WAVELENGTH
    line = curves(setting.with_(length=reach * rayleigh))["line"].max()
    atoms = density(setting.temperature) * 1e18 * population(setting.isotope, setting.F)
    rate = atoms * 2.0 * reach * rayleigh * speed(setting.temperature) * setting.waist * line  # excitations per second
    return rate * 2.0 * H * C / WAVELENGTH / (setting.power * (1.0 + setting.retro))


def width_by_speed(y):
    """Collisional width of an atom with the speed y across the beam, over its thermal mean. Speeds in units of u.

    The van der Waals interaction broadens the line with the power 3/5 of the relative speed. The mean is over the
    velocities of the partners and over the velocity of the atom along the beam.
    """
    t, w = np.polynomial.hermite.hermgauss(24)
    w = w / math.sqrt(math.pi)
    a, b, c = np.meshgrid(t, t, t, indexing="ij")
    weight = np.einsum("i,j,k->ijk", w, w, w)
    mean = lambda v: (weight * ((v - a) ** 2 + b**2 + 2.0 * c**2) ** 0.3).sum()  # noqa: E731
    thermal = (weight * (2.0 * (a**2 + b**2 + c**2)) ** 0.3).sum()
    return np.array([mean(v) for v in np.minimum(y, 5.0)]) / thermal


def collisions_by_speed(setting, gamma=0.12):
    """Relative change of the fitted collisional width if slow atoms have a smaller one, at first order."""
    atoms = table(component(setting.isotope, setting.F))
    most = 2.0e6 * math.pi * setting.transit
    y = atoms.x / most
    speeds = 4.0 * atoms.x_weights / most * y**2 * np.exp(-(y**2)) / atoms.x * (width_by_speed(y) - 1.0)
    both = np.outer(_between(EXTRAS, gamma)[1] @ atoms.of_extra, speeds @ atoms.of_x).ravel() @ atoms.core
    r, r_weights = np.polynomial.legendre.leggauss(24)
    a = np.exp(-2.0 * (1.15 * (r + 1.0)) ** 2)
    in_s = _polynomials(a * setting.shift, SHIFTS[1], SHIFTS[0])[0] @ atoms.of_s
    in_w = _polynomials(a * setting.coupling, COUPLINGS[1], COUPLINGS[0])[0] @ atoms.of_w
    place = (in_s * (1.15 * r_weights * (a * setting.coupling) ** 2)[:, None]).T @ in_w
    change = np.tensordot(place, both.reshape(atoms.shape[3], atoms.shape[4], -1), 2) @ atoms.of_nu.T
    rows = curves(setting, lorentz=gamma)
    fitted = np.linalg.lstsq(np.array([rows[k] for k in ("lorentz", "line", "detuning")]).T, change, rcond=None)[0]
    return float(fitted[0])


def main():
    transition = 100 * C * E_6S_CM  # Hz
    square = 3 * KB * 403.15 / MASS[85]  # mean square of the speed
    write_numbers(
        HERE,
        {
            "magnetic field": f"{magnetic(0.5):.1f} kHz",
            "second-order Doppler": f"{1e-3 * transition * square / (2 * C**2):.1f} kHz",
            "light force": f"{H * 0.8e6 / (KB * 403.15):.0e}".replace("e-0", " × 10⁻").replace("7", "⁷", 1),
            "absorbed light": f"{100 * absorbed(Setting()):.2f}%",
            "collisions by speed": f"{-100 * collisions_by_speed(Setting()):.0f}%",
        },
        "TERMS.md",
    )


if __name__ == "__main__":
    main()
