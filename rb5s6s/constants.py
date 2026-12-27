"""Physical constants, the rubidium lines and the geometry of the 2025 apparatus.

Frequencies of the line, widths and detunings are on the transition axis, which is twice the axis of the laser
frequency, because the atom absorbs two photons.
"""

from __future__ import annotations

import math

# --- fundamental constants (CODATA) ---
C = 299_792_458.0  # speed of light, m/s
H = 6.626_070_15e-34  # Planck constant, J s
HBAR = H / (2.0 * math.pi)
KB = 1.380_649e-23  # Boltzmann constant, J/K
EPS0 = 8.854_187_8128e-12  # vacuum permittivity, F/m
A0 = 5.291_772_109_03e-11  # Bohr radius, m
HARTREE = 4.359_744_722_2071e-18  # J
CM_PER_HARTREE = 219_474.631_3632
ALPHA_AU = 1.648_772_7436e-41  # atomic unit of polarizability, C^2 m^2 / J
TORR = 101_325.0 / 760.0  # Pa
U = 1.660_539_066_60e-27  # atomic mass unit, kg

# --- rubidium ---
MASS = {85: 84.911_789_74 * U, 87: 86.909_180_53 * U}  # kg

E_6S_CM = 20_132.510  # 6S1/2 above the ground state, cm^-1 (NIST ASD)
WAVELENGTH = 2.0 / (E_6S_CM * 100.0)  # of each of the two photons, m
TAU_6S, TAU_6S_ERR = 45.57e-9, 0.17e-9  # lifetime of 6S1/2, s (Gomez et al. 2005)
GAMMA_NAT = 1e-6 / (2.0 * math.pi * TAU_6S)  # natural width of the line, FWHM in MHz

#: The four hyperfine components F -> F' = F, keyed by the last digits of the wavelength in nm (993.xxxx) in the files.
PEAKS = {
    "4121": {"isotope": 87, "F": 1},
    "4154": {"isotope": 85, "F": 2},
    "4192": {"isotope": 85, "F": 3},
    "4207": {"isotope": 87, "F": 2},
}

# --- drive beam ---
BORE_RADIUS = 1.5e-3  # radius of the clear aperture of the modulator, m
LENS_F = 0.150  # focal length of the lens that focuses the beam into the cell, m
WAIST = 43e-6  # assumed 1/e^2 radius of the focus, m. It was not measured
RETRO = 0.94  # power ratio of the returning and forward beams at the atoms

# --- fluorescence collection ---
COLLECTION_F = 18e-3  # focal length of the collection lens, m
COLLECTION_IMAGE = 50e-3  # distance from this lens to the photocathode, m
CATHODE_LENGTH = 12e-3  # length of the photocathode along the beam, m
COLLECTION_HALF_LENGTH = 0.5 * CATHODE_LENGTH * COLLECTION_F / (COLLECTION_IMAGE - COLLECTION_F)  # 3.4 mm
CATHODE_WIDTH = 3e-3 * COLLECTION_F / (COLLECTION_IMAGE - COLLECTION_F)  # of the photocathode of 3 mm, at the beam, m
CELL_RADIUS, DEPTH = 12.5e-3, 2e-3  # m, radius of the cell, and distance of the beam from the wall before the lens

# --- frequency calibration ---
MODULATION_MHZ = 12.5  # drive of the modulator, which is also the spacing of the comb on the transition axis

# --- the campaign of 17 and 18 July 2025 ---
TEMPERATURES_C = (70, 90, 110, 130)


def transit_fwhm(waist: float, temperature_C: float, isotope: int) -> float:
    """Transit-time width of the line in MHz for a thin slice of a Gaussian beam (Biraben et al. 1979).

    The line of the thermal vapor is a two-sided exponential in the detuning. Its FWHM is ln 2 v / (pi w0), where
    v = sqrt(2 k T / m) is the most probable speed.
    """
    v = math.sqrt(2.0 * KB * (temperature_C + 273.15) / MASS[isotope])
    return 1e-6 * math.log(2.0) * v / (math.pi * waist)
