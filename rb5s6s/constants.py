"""Physical constants and fixed apparatus parameters."""

from __future__ import annotations

import math

# --------------------------------------------------------------------------
# Fundamental
# --------------------------------------------------------------------------
C_M_PER_S = 299_792_458.0  # m/s, exact. ESTABLISHED.
H_PLANCK_JS = 6.626_070_15e-34    # J*s, exact. ESTABLISHED (CODATA).
EPS0_F_PER_M = 8.854_187_8128e-12  # vacuum permittivity, F/m. ESTABLISHED (CODATA).

E_CHARGE_C = 1.602176634e-19
"""Elementary charge, C."""

A0_M = 5.29177210903e-11
"""Bohr radius, m."""

HBAR_JS = 1.054571817e-34
"""Reduced Planck constant, J s."""

HARTREE_J = 4.3597447222071e-18
"""Hartree energy, J."""

EPS0 = EPS0_F_PER_M
"""Alias for `EPS0_F_PER_M`, so that formulas can use the symbol of the textbook."""

TAU_5P32_S = 26.24e-9
"""5P3/2 lifetime."""

# --------------------------------------------------------------------------
# The 6S_1/2 upper state
# --------------------------------------------------------------------------
TAU_6S_S = 45.57e-9
"""6S1/2 lifetime, 45.57(17) ns."""

TAU_6S_ERR_S = 0.17e-9
"""One sigma on TAU_6S_S, the (17) of 45.57(17) ns."""

# The 7S_1/2 upper state, used for the upper limit of the transition sequence
# --------------------------------------------------------------------------
TAU_7S_S = 88.07e-9
"""7S1/2 lifetime, 88.07(40) ns."""

TAU_7S_ERR_S = 0.40e-9
"""One sigma on TAU_7S_S, the (40) of 88.07(40) ns."""

GAMMA_NAT_7S_HZ = 1.0 / (2.0 * math.pi * TAU_7S_S)
"""Natural Lorentzian FWHM of the 5S->7S two-photon line, on the transition axis."""

GAMMA_NAT_HZ = 1.0 / (2.0 * math.pi * TAU_6S_S)
"""Natural Lorentzian FWHM of the two-photon line, 3.4925 MHz on the transition axis (1.746 MHz
on the laser axis).
"""

GAMMA_NAT_ERR_HZ = GAMMA_NAT_HZ * (TAU_6S_ERR_S / TAU_6S_S)
"""One sigma on GAMMA_NAT_HZ, 13 kHz."""

TAU_5P12_S = 27.7e-9
"""5P1/2 lifetime."""

# --------------------------------------------------------------------------
# EOM frequency ruler
# --------------------------------------------------------------------------
OMEGA_EOM_HZ = 12.5e6
"""EOM drive frequency. ESTABLISHED (datasheet and test certificates); the RF oscillator is
accurate, so the value is exact at the precision used here.
"""

TOOTH_SPACING_LASER_HZ = OMEGA_EOM_HZ / 2.0
"""6.25 MHz between adjacent two-photon comb teeth on the LASER axis."""

TOOTH_SPACING_TRANSITION_HZ = OMEGA_EOM_HZ
"""Spacing of the same teeth on the transition axis: 12.5 MHz."""

# --------------------------------------------------------------------------
# The four hyperfine components (wavelengths of the file labels)
# --------------------------------------------------------------------------
PEAKS = {
    # label: vacuum wavelength (nm), isotope, hyperfine line (S->S, Delta F=0), F
    "4207": {"lambda_nm": 993.4207, "isotope": 87, "line": "F=2->2", "F": 2},
    "4192": {"lambda_nm": 993.4192, "isotope": 85, "line": "F=3->3", "F": 3},
    "4154": {"lambda_nm": 993.4154, "isotope": 85, "line": "F=2->2", "F": 2},
    "4121": {"lambda_nm": 993.4121, "isotope": 87, "line": "F=1->1", "F": 1},
}
"""ESTABLISHED (campaign file labels)."""


def peak_title(key: str) -> str:
    """Return the title stem of a trace figure: the full physical transition and the label
    wavelength.
    """
    info = PEAKS[key]
    F = info["F"]
    return (f"$^{{{info['isotope']}}}$Rb $5S_{{1/2}}$ F={F} "
            f"$\\rightarrow$ $6S_{{1/2}}$ F$'$={F} at 993.{key} nm")


def peak_label(key: str, isotope: bool = False, line: bool = False) -> str:
    """Return the label of a peak key: '993.4192 nm' by default, optionally '993.4192 nm (85Rb
    F=3->3)'.
    """
    s = f"993.{key} nm"
    info = PEAKS[key]
    extra = []
    if isotope:
        extra.append(f"{info['isotope']}Rb")
    if line:
        extra.append(info["line"])
    return s + (f" ({' '.join(extra)})" if extra else "")

def hyperfine_shift_hz(A_hz: float, I2: int, F: int) -> float:
    """Return the hyperfine shift in Hz of a J=1/2 level for nuclear spin I = I2/2."""
    I = I2 / 2.0
    return 0.5 * A_hz * (F * (F + 1) - I * (I + 1) - 0.75)


def two_photon_frequency_hz(key: str, centroid_isotope: int = 85) -> float:
    """Return the predicted two-photon transition frequency of one hyperfine component, in Hz."""
    from .polarizability import E_6S_CM
    info = PEAKS[key]
    iso, F = info["isotope"], info["F"]
    I2 = 3 if iso == 87 else 5
    A6 = A_6S_RB87_HZ if iso == 87 else A_6S_RB85_HZ
    # ground A from the measured total splitting: dE = A*(I + 1/2)
    split = HFS_GROUND_RB87_HZ if iso == 87 else HFS_GROUND_RB85_HZ
    A5 = split / (I2 / 2.0 + 0.5)
    centroid = E_6S_CM * 100.0 * C_M_PER_S
    if iso != centroid_isotope:
        centroid += ISOTOPE_SHIFT_85_87_HZ * (1 if iso == 85 else -1)
    return (centroid
            + hyperfine_shift_hz(A6, I2, F)
            - hyperfine_shift_hz(A5, I2, F))


def label_offset_mhz(key: str, centroid_isotope: int = 85) -> float:
    """Return the offset in MHz between a campaign label and the component it names."""
    lam_m = PEAKS[key]["lambda_nm"] * 1e-9
    return (2.0 * C_M_PER_S / lam_m - two_photon_frequency_hz(key, centroid_isotope)) / 1e6


ISOTOPE_SHIFT_85_87_HZ = -99.189e6
"""5S-6S isotope shift, 85 minus 87, -99.189(3) MHz."""


# --------------------------------------------------------------------------
# Hyperfine constants (used only for the cross-check of the line identification)
# --------------------------------------------------------------------------
HFS_GROUND_RB87_HZ = 6.834_682_610_904e9   # ESTABLISHED (87Rb ground splitting)
HFS_GROUND_RB85_HZ = 3.035_732_439_0e9     # ESTABLISHED (85Rb ground splitting)
A_6S_RB87_HZ = 807.355e6
"""87Rb 6S1/2 magnetic-dipole constant, 807.355(2) MHz."""
A_6S_RB85_HZ = 239.065e6
"""85Rb 6S1/2 magnetic-dipole constant, 239.065(2) MHz."""

RYD_RB_CM = 109736.605
"""Rydberg constant for Rb with the reduced-mass correction, cm^-1."""

# --------------------------------------------------------------------------
# AC-Stark shift and polarizability (physics with a fixed laser lock; prediction for 2025)
# --------------------------------------------------------------------------
DELTA_ALPHA_AU = -1131.8
"""Differential polarizability alpha(5S) - alpha(6S) at 993 nm, in atomic units.

results/polarizability_deep.csv carries the derivation.
"""

DELTA_ALPHA_ERR_AU = 5.9
"""One-sigma uncertainty on DELTA_ALPHA_AU.

`results/polarizability_deep.csv` carries the derivation, and `run_ultra_joint.py` divides
this value by its ALPHA_PRIOR_FRAC.
"""

DELTA_ALPHA_AU_ORSON2021 = 1093.0
"""Magnitude of alpha(5S) - alpha(6S) = -1093 a.u., printed by Orson et al. (2021) at 993 nm with a light shift of
-0.66 MHz. The paper does not print its definition of the polarizability, and docs/METHODS.md compares the two readings
of the sign.
"""

ATOMIC_POLARIZABILITY_SI = 1.648_772_7436e-41
"""1 atomic unit of polarizability = 4*pi*eps0*a0^3 in C^2 m^2 / J."""

# --------------------------------------------------------------------------
# Isotopic abundances (physics of the amplitude ratios)
# --------------------------------------------------------------------------
ABUNDANCE_RB85 = 0.7217
ABUNDANCE_RB87 = 0.2783
"""Natural isotopic abundances."""

SIGMA_D1_CM2 = 1.5e-11
"""Doppler-broadened peak absorption cross-section of the Rb D1 line (5S->5P1/2, 795 nm) at ~100
C.
"""

# --------------------------------------------------------------------------
# Atomic masses and Boltzmann constant (transit-broadening Monte Carlo)
# --------------------------------------------------------------------------
_U_KG = 1.660_539_066_60e-27            # atomic mass unit, ESTABLISHED
K_B_J_PER_K = 1.380_649e-23             # Boltzmann constant, exact. ESTABLISHED.
TORR_PA = 101_325.0 / 760.0             # one torr in pascal, exact by definition. ESTABLISHED.
MU_B_J_PER_T = 9.274_010_0783e-24        # Bohr magneton, CODATA 2018. ESTABLISHED.
M_RB87_KG = 86.909_180_53 * _U_KG      # ESTABLISHED
M_RB85_KG = 84.911_789_74 * _U_KG      # ESTABLISHED
LAMBDA_LASER_M = 993.4e-9              # drive wavelength (sets the Rayleigh range). ESTABLISHED.

# --------------------------------------------------------------------------
# Beam geometry
# --------------------------------------------------------------------------
W0_CENTRAL_M = 43e-6
"""Adopted beam waist, m. It is neither measured nor fitted."""

W0_ERR_M = 1e-6
"""Half-width of the ansatz band for the waist, m; it is not a propagated error."""

W0_BORE_CALC_M = 42.38e-6
"""Calculated beam waist, m, of the actual focus limited by the bore."""

W0_BAND_M = (42e-6, 44e-6)


W0_EXPLORE_BAND_M = (40e-6, 45e-6)
"""Range for scanning the waist. It is not a prediction band: a script that scans the waist
reads this range, and a prediction that carries the waist uncertainty reads W0_BAND_M.
"""

RHO_RETRO = 0.94
"""Retro-reflection power ratio (returning/forward intensity at the atoms)."""

RHO_RETRO_ERR = 0.04
"""One-sigma uncertainty on RHO_RETRO."""


W0_REFERENCE_LAMBDA_NM = 993.4
"""Wavelength at which W0_BORE_CALC_M is calculated, nm. W0_CENTRAL_M is quoted at the same
wavelength.
"""

DRIVE_LENS_F_M = 150e-3
"""Focal length of the cell's focusing lens L1, 150 mm, at W0_REFERENCE_LAMBDA_NM."""
EOM_APERTURE_RADIUS_M = 1.5e-3
"""Radius of the 3 mm clear bore of the modulator, which precedes the drive lens."""

DRIVE_LENS_IS_SINGLET = True
"""Whether L1 is treated as a single element, so that its focal length varies with wavelength."""

_FUSED_SILICA_SELLMEIER = ((0.6961663, 0.0684043),
                           (0.4079426, 0.1162414),
                           (0.8974794, 9.896161))
"""Malitson Sellmeier coefficients for fused silica, (B_i, C_i^0.5), with the wavelength in
micrometers.
"""


def refractive_index_fused_silica(lam_nm: float) -> float:
    """Return the refractive index of fused silica at `lam_nm` from the Sellmeier form."""
    if not 210.0 <= lam_nm <= 6700.0:
        raise ValueError(
            f"wavelength {lam_nm} nm is outside the fused-silica Sellmeier "
            "range 210 to 6700 nm")
    l2 = (lam_nm / 1e3) ** 2
    return math.sqrt(1.0 + sum(B * l2 / (l2 - C ** 2)
                               for B, C in _FUSED_SILICA_SELLMEIER))


def drive_lens_focal_m(lam_nm: float,
                       f_ref_m: float = DRIVE_LENS_F_M,
                       lam_ref_nm: float = W0_REFERENCE_LAMBDA_NM,
                       singlet: bool = DRIVE_LENS_IS_SINGLET) -> float:
    """Return the focal length of L1 at `lam_nm`, in m."""
    if not singlet:
        return f_ref_m
    n_ref = refractive_index_fused_silica(lam_ref_nm)
    return f_ref_m * (n_ref - 1.0) / (refractive_index_fused_silica(lam_nm) - 1.0)


def waist_at_drive(lam_nm: float,
                   w0_ref_m: float = W0_CENTRAL_M,
                   lam_ref_nm: float = W0_REFERENCE_LAMBDA_NM,
                   *,
                   input_beam: str,
                   singlet: bool = DRIVE_LENS_IS_SINGLET) -> float:
    """Return the focused waist in m at drive wavelength `lam_nm`.

    The waist at `lam_ref_nm` is given for the same lens and the same beam delivery.
    """
    scale = drive_lens_focal_m(lam_nm, lam_ref_nm=lam_ref_nm,
                               singlet=singlet) / drive_lens_focal_m(
        lam_ref_nm, lam_ref_nm=lam_ref_nm, singlet=singlet)
    if input_beam == "aperture":
        return w0_ref_m * (lam_nm / lam_ref_nm) * scale
    if input_beam == "resonator":
        return w0_ref_m * math.sqrt(lam_nm / lam_ref_nm) * scale
    raise ValueError(
        f"input_beam {input_beam!r} is not one of 'aperture', 'resonator'")


COLLECTION_LENS_F_M = 18e-3
"""Collection lens focal length, 18 mm."""

COLLECTION_LENS_F_ERR_M = 1e-3
"""One-sigma on COLLECTION_LENS_F_M."""

COLLECTION_IMAGE_DIST_M = 50e-3
"""Lens-to-cathode distance, 50 mm, the detector in focus with no second lens."""

COLLECTION_IMAGE_DIST_ERR_M = 5e-3


PMT_CATHODE_ALONG_BEAM_M = 12e-3
"""Long dimension of the R636-10 cathode, 12 mm, which lay along the beam in 2025 according to
the apparatus record (datasheet TPMS1016E gives 3 x 12 mm).
"""


def collection_z_ratio(f_m: float = COLLECTION_LENS_F_M,
                       image_dist_m: float = COLLECTION_IMAGE_DIST_M,
                       cathode_m: float = PMT_CATHODE_ALONG_BEAM_M,
                       w0_m: float = W0_CENTRAL_M,
                       lambda_m: float = LAMBDA_LASER_M) -> float:
    """Return half of the imaged axial extent in Rayleigh ranges.

    This is the ``z_ratio`` of lineshape.stark_ramp_axial.
    """
    if image_dist_m <= f_m:
        raise ValueError(
            f"image distance {image_dist_m} m is not beyond the focal length "
            f"{f_m} m, so no real image forms and there is no axial window")
    magnification = (image_dist_m - f_m) / f_m
    half_window_m = 0.5 * cathode_m / magnification
    rayleigh_m = math.pi * w0_m ** 2 / lambda_m
    return half_window_m / rayleigh_m


SIGMA_LASER_BOUND_2025_LASER_MHZ = 1.2
SIGMA_LASER_BOUND_2025_TRANSITION_MHZ = 2.0 * SIGMA_LASER_BOUND_2025_LASER_MHZ


def transit_fwhm_from_w0(w0_m: float, T_C: float, isotope: int = 87,
                         mass_kg: float | None = None) -> float:
    """Return the bare transit-time FWHM (MHz, transition axis) of the weak-field two-photon
    lineshape for a Gaussian beam of waist ``w0_m`` at temperature ``T_C``.
    """
    m = mass_kg if mass_kg is not None else (M_RB87_KG if isotope == 87 else M_RB85_KG)
    v_th = math.sqrt(2.0 * K_B_J_PER_K * (T_C + 273.15) / m)
    return math.log(2.0) * v_th / (math.pi * w0_m) / 1e6

# --------------------------------------------------------------------------
# 2025 campaign acquisition facts
# --------------------------------------------------------------------------
TRACE_N_POINTS = 2000       # ESTABLISHED (from the files themselves; all files)
TRACE_DT_S = 0.5e-3         # s/point => 1.000 s window. ESTABLISHED.
DRIFT_RATE_LASER_HZ_PER_MIN = 4e6
"""Scale of the drift between scans of the 2025 lock, on the laser axis."""
