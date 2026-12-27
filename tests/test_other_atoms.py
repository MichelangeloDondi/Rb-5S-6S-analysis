"""The library on atoms of other experiments."""

import csv
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from rb5s6s import nanofiber
from rb5s6s import positronium as ps
from rb5s6s.atom import Atom, cross

DATA = Path(__file__).resolve().parents[1] / "data" / "published" / "positronium_1s2s" / "one_speed.csv"


@pytest.mark.parametrize(
    "temperature, power, shift", [(100, 150, True), (460, 46, True), (100, 460, False), (600, 46, False)]
)
def test_positronium_of_one_speed_agrees_with_the_published_simulation(temperature, power, shift):
    """Absolute probabilities of ETH Zurich, two of the tables with the light shift and two without."""
    with open(DATA, encoding="utf-8") as f:
        rows = [
            r for r in csv.DictReader(f) if (float(r["temperature_K"]), float(r["power_W"])) == (temperature, power)
        ]
    detuning, excited, ionized = (
        np.array([float(r[k]) for r in rows]) for k in ("laser_detuning_MHz", "excited", "ionized")
    )
    v = ps.speed(temperature)
    alive = np.exp(-2e-3 / (v * ps.LIFE))
    ours = ps.crossing((2.0 * detuning - ps.doppler(v))[None], power, 310e-6, v, with_shift=shift)
    assert alive * ours[0][0] == pytest.approx(excited, abs=4e-3 * excited.max())
    assert alive * ours[1][0] == pytest.approx(ionized, abs=2e-4 * ionized.max())


def test_an_atom_in_a_standing_wave_meets_both_beams():
    """A weak standing wave excites an atom at the two Doppler frequencies, and a light shift breaks the symmetry."""
    nu = np.linspace(-10.0, 10.0, 81)
    t = np.linspace(-1.5, 1.5, 4001)[:, None]  # µs
    field = np.exp(-(t**2)) * np.cos(2.0 * np.pi * 5.0 * t + 0.6)
    atom = Atom(width=0.5, back=0.0, storage=1e-6)
    lines = [cross(atom, s * field[1::2] ** 2, 0.05 * field[::2], nu, 1e-6 * (t[2, 0] - t[0, 0])) for s in (0.0, 4.0)]
    assert np.allclose(lines[0], lines[0][::-1], rtol=1e-6)
    assert abs(nu[np.argmax(lines[0])]) == pytest.approx(5.0, abs=0.13)
    assert lines[1][nu > 0].sum() > 1.2 * lines[1][nu < 0].sum()


def test_the_field_of_a_nanofiber_obeys_the_maxwell_equations_and_carries_its_power():
    """At the surface the components along the glass are equal and the radial one jumps by the square of the index."""
    mode = nanofiber.Mode(200e-9)
    inside, outside = mode.field(200e-9 * (1.0 - 1e-9)), mode.field(200e-9)
    assert inside[1] == pytest.approx(outside[1], rel=1e-6)
    assert inside[2] == pytest.approx(outside[2], rel=1e-6)
    assert mode.index**2 * inside[0] == pytest.approx(outside[0], rel=1e-6)
    assert mode._power() == pytest.approx(1.0)
    for r in (120e-9, 260e-9):  # no charges: the divergence of the field times exp(i phi + i beta z) vanishes
        radial, around, along = mode.field(np.array([r - 1e-12, r, r + 1e-12]))
        change = ((r + 1e-12) * radial[2] - (r - 1e-12) * radial[0]) / 2e-12
        assert abs((change + 1j * around[1]) / r + 1j * mode.beta * along[1]) < 1e-4 * abs(mode.beta * along[1])
    angle, z = np.meshgrid(np.linspace(0, 2 * np.pi, 24, endpoint=False), np.linspace(0, np.pi / mode.beta, 16, False))
    square, product = mode.standing_wave(260e-9, angle, z, 1e-3)
    one_way = sum(abs(e) ** 2 for e in mode.field(260e-9)) * 1e-3
    assert square.mean() == pytest.approx(2.0 * one_way)
    assert product == pytest.approx(square)  # the two directions together are linearly polarized at every place


def test_only_the_calculated_sign_gives_a_signal_at_high_frequency():
    """Lines near a nanofiber at 2.4 mW: signal at +35 MHz over that at -35 MHz, which is 1.6 in the measurement."""
    path = Path(__file__).resolve().parents[1] / "chapters" / "18_other_lines" / "nanofiber.py"
    spec = importlib.util.spec_from_file_location("lines_near_a_nanofiber", path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    atoms = script.Atoms("linear", n_r=200)
    lines = {sign: atoms.line(1.44 * 2.4, sign) for sign in (1, -1)}
    ratio = {sign: np.interp(35.0, script.NU, y) / np.interp(-35.0, script.NU, y) for sign, y in lines.items()}
    x, y, _ = script.read()[2.4]
    assert np.interp(35.0, x, y) / np.interp(-35.0, x, y) > 1.3
    assert ratio[1] > 1.3
    assert ratio[-1] < 0.3
