"""Where the atoms are, and how the signal leaves: the platform layer."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import numpy as np

from . import constants as C
from . import density as D
from .hyperpolarizability import two_photon_rabi_hz
from .detection import ir_branching_5p12, mean_5p_lifetime_s
from ._compat import trapezoid  # the seam, never the numpy name

H_PLANCK_JS = C.H_PLANCK_JS
C_M_PER_S = C.C_M_PER_S
KB_J_PER_K = C.K_B_J_PER_K

CELL_130C_DENSITY_CM3 = float(D.number_density_cm3(130.0))

#: Population decay rate of 6S, in 1/s. Gamma_nat is a FWHM in Hz, so the
#: population rate is 2 pi times it. tau = 45.57 ns inverts to the same number.
GAMMA_POP_PER_S = 2.0 * np.pi * C.GAMMA_NAT_HZ


@dataclass(frozen=True)
class Platform:
    """One place to put atoms, with the detection chain that reads them."""

    name: str
    kind: str                 # cell | mot | molasses | hcpcf | onf
    temperature_k: float
    density_cm3: float
    w0_m: float
    length_m: float
    duty_cycle: float
    detection: str            # fluorescence | absorption
    guided: bool
    collection_eff: float = 0.162
    detector_qe: float = 0.15
    t_bbr_k: Optional[float] = None
    note: str = ""


ENCLOSURE_FLOOR_K = 200.0


def bbr_temperature_k(p: "Platform") -> float:
    """The temperature of the blackbody field ``p``'s atoms sit in, in kelvin."""
    if p.t_bbr_k is not None:
        return float(p.t_bbr_k)
    if p.temperature_k < ENCLOSURE_FLOOR_K:
        raise ValueError(
            f"{p.name}: temperature_k = {p.temperature_k:g} K is a kinetic "
            f"temperature, not an enclosure's. Set t_bbr_k to the temperature "
            f"of the walls the atoms actually radiate against (293.15 K for a "
            f"room-temperature chamber or fibre).")
    return float(p.temperature_k)


def rayleigh_range_m(w0_m: float, lam_m: float = C.LAMBDA_LASER_M) -> float:
    """z_R of a free Gaussian beam."""
    return np.pi * w0_m ** 2 / lam_m


def effective_length_m(p: Platform) -> float:
    """The length that actually contributes to a two-photon rate."""
    if p.guided:
        return p.length_m
    return float(min(rayleigh_range_m(p.w0_m), p.length_m))


def probe_volume_m3(p: Platform) -> float:
    """Pi w0^2 times the effective length."""
    return float(np.pi * p.w0_m ** 2 * effective_length_m(p))


def atoms_in_probe(p: Platform) -> float:
    return float(p.density_cm3 * 1e6 * probe_volume_m3(p))


def excited_fraction(power_w: float, p: Platform, rho: float = 0.94) -> float:
    """Steady-state 6S population on resonance, saturation included."""
    omega_hz = two_photon_rabi_hz(power_w, p.w0_m, rho)
    s = 2.0 * (omega_hz / C.GAMMA_NAT_HZ) ** 2
    return float(0.5 * s / (1.0 + s))


CASCADE_DEAD_TIME_S = C.TAU_6S_S + mean_5p_lifetime_s()


def trap_depth_uk(power_w: float, w0_m: float,
                  lam_nm: float = C.W0_REFERENCE_LAMBDA_NM,
                  rho: float = 0.0, at_antinode: bool = False) -> float:
    """Depth of the ground-state dipole potential, in microkelvin."""
    if at_antinode and rho:
        raise ValueError(
            "trap_depth_uk: pass rho for the fringe-averaged depth OR "
            "at_antinode=True for the trapped one, never both: the antinode is "
            "4x the travelling wave, not 4x the (1+rho) average.")
    from .polarizability import alpha_5s    # local: keeps the import graph acyclic
    alpha_au = alpha_5s(lam_nm)
    intensity = 2.0 * power_w / (np.pi * w0_m ** 2)
    if at_antinode:
        intensity *= 4.0
    elif rho:
        intensity *= (1.0 + rho)
    depth_j = alpha_au * (C.E_CHARGE_C ** 2 * C.A0_M ** 2 / C.HARTREE_J) * intensity / (2.0 * C.EPS0 * C.C_M_PER_S)
    return depth_j / C.K_B_J_PER_K * 1e6


def trap_eta(power_w: float, w0_m: float, t_radial_k: float,
             lam_nm: float = C.W0_REFERENCE_LAMBDA_NM, rho: float = 0.0,
             at_antinode: bool = False) -> float:
    """U0 / kT, the only parameter of the trapped shift weight."""
    return trap_depth_uk(power_w, w0_m, lam_nm, rho, at_antinode) / (t_radial_k * 1e6)


def cascade_saturation_factor() -> float:
    """How much the cascade multiplies the saturation parameter, `1 + t5/2t6`."""
    return float(1.0 + mean_5p_lifetime_s() / (2.0 * C.TAU_6S_S))


def cascade_ceiling_per_s() -> float:
    """The strong-drive ceiling of the three-level steady state."""
    return float(1.0 / (2.0 * C.TAU_6S_S + mean_5p_lifetime_s()))


def cycle_limited_rate_per_s() -> float:
    """The most excitations one atom can complete per second."""
    return 1.0 / CASCADE_DEAD_TIME_S


def excitation_rate_per_atom(power_w: float, p: Platform,
                             rho: float = 0.94) -> float:
    """6S productions per atom per second."""
    omega_hz = two_photon_rabi_hz(power_w, p.w0_m, rho)
    s = 2.0 * (omega_hz / C.GAMMA_NAT_HZ) ** 2
    rho_ee = 0.5 * s / (1.0 + s * cascade_saturation_factor())
    return float(GAMMA_POP_PER_S * rho_ee)


def events_per_s_profile(power_w: float, p: Platform, rho: float = 0.94,
                         cascade: bool = True) -> float:
    """Excitations per second in the whole mode, integrated over its profile."""
    omega_hz = two_photon_rabi_hz(power_w, p.w0_m, rho)
    s_ax = 2.0 * (omega_hz / C.GAMMA_NAT_HZ) ** 2
    f = cascade_saturation_factor() if cascade else 1.0
    n_per_m3 = p.density_cm3 * 1e6
    if p.guided:
        radial = np.pi * p.w0_m ** 2 / (8.0 * f) * np.log1p(f * s_ax)
        return float(n_per_m3 * GAMMA_POP_PER_S * radial * p.length_m)
    z_r = rayleigh_range_m(p.w0_m)
    half = 0.5 * p.length_m
    z = np.linspace(-half, half, 4001)
    w2 = p.w0_m ** 2 * (1.0 + (z / z_r) ** 2)
    radial = np.pi * w2 / (8.0 * f) * np.log1p(f * s_ax * (p.w0_m ** 2 / w2) ** 2)
    return float(n_per_m3 * GAMMA_POP_PER_S * trapezoid(radial, z))


def drive_absorbed_fraction_per_pass(power_w: float, p: Platform, rho: float = 0.94,
                                     cascade: bool = True) -> float:
    """Drive absorbed fraction per pass."""
    events_per_s = events_per_s_profile(power_w, p, rho, cascade=cascade)
    photon_energy_j = H_PLANCK_JS * C_M_PER_S / C.LAMBDA_LASER_M
    return float(events_per_s * photon_energy_j / power_w)


def events_per_s_on_axis(power_w: float, p: Platform, rho: float = 0.94) -> float:
    """The retired convention: the on-axis rate times the conventional volume."""
    return float(excitation_rate_per_atom(power_w, p, rho) * atoms_in_probe(p))


def signal_and_noise(power_w: float, p: Platform, integration_s: float,
                     rho: float = 0.94,
                     background_cps: float = 6000.0) -> Dict[str, float]:
    """Detected signal, its noise, and the resulting SNR, per detection mode."""
    events_per_s = events_per_s_profile(power_w, p, rho)
    t_eff = integration_s * p.duty_cycle
    photon_energy = H_PLANCK_JS * C_M_PER_S / C.LAMBDA_LASER_M
    flux = power_w / photon_energy                      # probe photons per second

    if p.detection == "fluorescence":
        det = (events_per_s * ir_branching_5p12()
               * p.collection_eff * p.detector_qe)
        sig = det * t_eff
        noise = np.sqrt(max(sig + background_cps * t_eff, 1e-30))
        return {"events_per_s": events_per_s, "detected": sig,
                "noise": noise, "snr": sig / noise if noise > 0 else 0.0,
                "absorbed_fraction": np.nan}

    if p.detection == "absorption":
        absorbed_fraction = 2.0 * events_per_s / flux
        detected_photons = flux * p.detector_qe * t_eff
        noise_frac = 1.0 / np.sqrt(max(detected_photons, 1e-30))
        return {"events_per_s": events_per_s, "detected": detected_photons,
                "noise": noise_frac, "snr": absorbed_fraction / noise_frac,
                "absorbed_fraction": absorbed_fraction}

    raise ValueError(f"unknown detection mode {p.detection!r}")


def transit_fwhm_mhz(p: Platform) -> float:
    """The transit width this platform's temperature and waist imply."""
    return float(C.transit_fwhm_from_w0(p.w0_m, p.temperature_k - 273.15))


#: The standard set. Densities and temperatures for the trapped platforms are
#: DESIGN FIGURES; the cell's are this record's own measured conditions.
PLATFORMS: Dict[str, Platform] = {
    "cell_130C": Platform(
        "cell_130C", "cell", 403.15, CELL_130C_DENSITY_CM3, C.W0_CENTRAL_M, 0.05, 1.0,
        "fluorescence", False,
        note="the 2025 archive's own conditions, the only measured row here (the waist is "
             "C.W0_CENTRAL_M itself, not a second copy of it). The density is "
             "density.number_density_cm3(130), the central law, not a typed copy."),
    "cell_130C_tight": Platform(
        "cell_130C_tight", "cell", 403.15, CELL_130C_DENSITY_CM3, 16e-6, 0.05, 1.0,
        "fluorescence", False,
        note="the tight-waist campaign proposal, outside the approximations this model rests on"),
    "mot": Platform(
        "mot", "mot", 150e-6, 3e10, 16e-6, 5e-4, 0.01,
        "fluorescence", False, t_bbr_k=293.15,
        note="cloud-limited length. The duty cycle is load against probe window. "
             "The atoms are at 150 uK and the blackbody field is the CHAMBER's, "
             "still at room temperature"),
    "molasses": Platform(
        "molasses", "molasses", 20e-6, 1e10, 16e-6, 5e-4, 0.005,
        "fluorescence", False, t_bbr_k=293.15,
        note="colder and thinner than the MOT, and a shorter window. The "
             "radiation temperature is the chamber's, not the atoms'"),
    "hcpcf_warm": Platform(
        "hcpcf_warm", "hcpcf", 403.15, CELL_130C_DENSITY_CM3, 19e-6, 0.10, 1.0,
        "absorption", True,
        note="vapour-filled kagome mode. The length is the fibre and not z_R"),
    "hcpcf_cold": Platform(
        "hcpcf_cold", "hcpcf", 150e-6, 1e10, 19e-6, 0.01, 0.01,
        "absorption", True, t_bbr_k=293.15,
        note="atoms loaded into the guided mode, and the density is a DESIGN figure a published measurement scales down: Xin 2018 uses about 1e4 atoms in a 4 cm fibre read in transmission, against the 1.13e5 this row puts in the mode. The comparison is the ATOM NUMBER and not the linear density, since absorbed_fraction is twice the excitation rate over the probe flux and the rate counts the atoms the mode drives. Per millimetre the same pair returns 45, which is this ratio times the two fibres' length ratio. So the absorbed fraction and the signal-to-noise are optimistic by 11.3 against the number their interferometer uses, or by 5.2 against the 2.2e4 their own OD-to-atoms conversion implies at the OD they report, which puts SNR 10 at 34 or 7 minutes rather than 16 seconds. The loading mechanism is Wang 2020, whose cold narrow-core comparison is 3 per cent into a 7 um core over 3 cm. Its 3.2 per cent is a 45 um core over 10 cm and belongs to the warm row. Length is the loaded column"),
    "onf": Platform(
        "onf", "onf", 150e-6, 1e9, 0.4e-6, 0.005, 0.01,
        "absorption", True, t_bbr_k=293.15,
        note="ORDER OF MAGNITUDE ONLY. Atoms sit in the evanescent tail "
             "outside the glass. Use rb5s6s.fibre for anything quantitative. "
             "t_bbr_k is the FAR-FIELD room temperature. A few hundred "
             "nanometres from warm silica the NEAR field is a different and "
             "larger term this record does not carry"),
}
