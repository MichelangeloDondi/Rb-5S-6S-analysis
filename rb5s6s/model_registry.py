"""Registry of the physical terms of the forward model.

For each term, each computation path (fit, digital twin, Monte Carlo of atom trajectories) and
each regime (the 2025 data, a new campaign) the registry states whether the term is carried, not implemented,
neglected, absorbed into another parameter or not applicable, and where the code implements it.
`preflight` compares the terms that a computation is about to execute with the registry.
`scripts/make_model_terms.py` writes the registry to `results/model_terms.csv`.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, fields
from typing import Iterable, Optional

__all__ = [
    "ModelTerm", "REGISTRY", "TERM_IDS", "VALID_KINDS", "REGIMES", "CONSUMERS",
    "kind_of", "status_fields", "carried_term_ids", "executed_digest", "registry_digest",
    "consumer_digest", "ModelReduced", "to_csv_rows", "CSV_COLUMNS",
    "preflight", "pairing_gaps", "impl_gaps", "PAIRING_BASELINE", "IMPL_BASELINE",
]

# ---------------------------------------------------------------------------
# The vocabulary
# ---------------------------------------------------------------------------

VALID_KINDS: tuple[str, ...] = ("carried", "not_implemented", "neglected", "absorbed", "n/a")
REGIMES: tuple[str, ...] = ("2025", "campaign")
CONSUMERS: tuple[str, ...] = ("fitter", "twin", "mc")

#: The evidence for a `neglected:<size>` row must start with a path of this repository, so that
#: a size is not asserted from prose alone.
_EVIDENCE_PATH_PREFIXES: tuple[str, ...] = (
    "results/", "rb5s6s/", "scripts/", "docs/", "tests/", "examples/",
)

_KEBAB_TAG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def kind_of(status: str) -> str:
    """Return the kind part of a `kind[:detail]` status string, checked against `VALID_KINDS`."""
    kind = status.split(":", 1)[0]
    if kind not in VALID_KINDS:
        raise ValueError(
            f"unknown status kind {kind!r} in {status!r}; valid kinds are {VALID_KINDS}")
    return kind


def _detail_of(status: str) -> str:
    parts = status.split(":", 1)
    return parts[1] if len(parts) == 2 else ""


def _looks_like_evidence(evidence: str) -> bool:
    return bool(evidence) and evidence.startswith(_EVIDENCE_PATH_PREFIXES)


#: the six status columns, in the order of the CSV
STATUS_FIELDS: tuple[str, ...] = tuple(
    f"status_{consumer}_{regime}" for consumer in CONSUMERS for regime in REGIMES
)


def status_fields() -> tuple[str, ...]:
    return STATUS_FIELDS


# ---------------------------------------------------------------------------
# The row
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ModelTerm:
    """One physical term of the forward model, and how each computation path treats it."""

    term_id: str
    status_fitter_2025: str
    status_twin_2025: str
    status_mc_2025: str
    status_fitter_campaign: str
    status_twin_campaign: str
    status_mc_campaign: str
    physics: str
    impl_fitter: str
    impl_twin: str
    impl_mc: str
    param_keys: str
    evidence: str

    def __post_init__(self) -> None:
        if not self.term_id:
            raise ValueError("a term_id is required")
        _impl_of = {"fitter": self.impl_fitter, "twin": self.impl_twin, "mc": self.impl_mc}
        for consumer in CONSUMERS:
            impl = _impl_of[consumer]
            if impl != "-" and ":" not in impl:
                raise ValueError(
                    f"{self.term_id}: impl_{consumer}={impl!r} is neither '-' nor 'module:function'")
            for regime in REGIMES:
                status = getattr(self, f"status_{consumer}_{regime}")
                kind = kind_of(status)  # raises an error for an unknown kind
                if kind == "carried" and impl == "-":
                    raise ValueError(
                        f"{self.term_id}: status_{consumer}_{regime}={status!r} is carried but "
                        f"impl_{consumer} names no code site")
                if kind == "neglected":
                    size = _detail_of(status)
                    if not size:
                        raise ValueError(
                            f"{self.term_id}: status_{consumer}_{regime}={status!r} is neglected "
                            "without a stated size (write 'neglected:<size>')")
                    if not _looks_like_evidence(self.evidence):
                        raise ValueError(
                            f"{self.term_id}: status_{consumer}_{regime}={status!r} is neglected "
                            f"but evidence={self.evidence!r} does not start with a path of this "
                            "repository")
                if kind == "not_implemented":
                    tag = _detail_of(status)
                    if not tag:
                        raise ValueError(
                            f"{self.term_id}: status_{consumer}_{regime}={status!r} has "
                            "no tag (write 'not_implemented:<tag>', a short tag in kebab case)")
                    if not _KEBAB_TAG_RE.match(tag):
                        raise ValueError(
                            f"{self.term_id}: status_{consumer}_{regime}={status!r}'s tag "
                            f"{tag!r} is not kebab-case (lowercase, digits, single hyphens)")


REGISTRY: tuple[ModelTerm, ...] = (

    ModelTerm(
        term_id="natural_width",
        status_fitter_2025="carried", status_twin_2025="carried", status_mc_2025="carried",
        status_fitter_campaign="carried", status_twin_campaign="carried", status_mc_campaign="carried",
        physics="The radiative decay rate Gamma_nat of the 5S-6S transition, a fixed Lorentzian "
                "component included in every model of the line before any broadening.",
        impl_fitter="rb5s6s.lineshape:model_profile",
        impl_twin="rb5s6s.volume_line:joint_spectrum",
        impl_mc="scripts.run_kernel_mc:run_node",
        param_keys="gamma_nat_mhz, gamma_hom_mhz",
        evidence="rb5s6s/constants.py",
    ),

    ModelTerm(
        term_id="transit",
        status_fitter_2025="carried", status_twin_2025="carried", status_mc_2025="carried",
        status_fitter_campaign="carried", status_twin_campaign="carried", status_mc_campaign="carried",
        physics="Finite crossing time through the focused beam: a two-sided exponential (cusp) "
                "kernel in the fit, and the transit time w(z)/v of each atom in the twin and in "
                "the Monte Carlo.",
        impl_fitter="rb5s6s.lineshape:model_profile",
        impl_twin="rb5s6s.volume_line:sample_atoms",
        impl_mc="scripts.run_kernel_mc:run_node",
        param_keys="transit_fwhm, transit_ref_mhz, w0_m",
        evidence="results/kernel_mc.csv",
    ),

    ModelTerm(
        term_id="transit_chirp",
        status_fitter_2025="not_implemented:odd-channel-chirp", status_twin_2025="carried",
        status_mc_2025="not_implemented:odd-channel-chirp",
        status_fitter_campaign="not_implemented:odd-channel-chirp", status_twin_campaign="carried",
        status_mc_campaign="not_implemented:odd-channel-chirp",
        physics='The AC-Stark phase and the transit width are correlated within one crossing (the '
                'same beam sets both), so the coherent line is not exactly a product of '
                'independent ramp and transit factors.',
        impl_fitter="rb5s6s.fullmodel:full_profile",
        impl_twin="rb5s6s.volume_line:joint_spectrum",
        impl_mc="-",
        param_keys="phi(t), sign, S0_mhz",
        evidence="rb5s6s/ramp_transit.py",
    ),

    ModelTerm(
        term_id="laser_kernel",
        status_fitter_2025="carried", status_twin_2025="carried", status_mc_2025="n/a",
        status_fitter_campaign="carried", status_twin_campaign="carried", status_mc_campaign="n/a",
        physics="The frequency noise of the laser, described by a Gaussian kernel, a Lorentzian "
                "kernel or both. The kernel broadens the core of transit and collisions "
                "(doubled for the two photons).",
        impl_fitter="rb5s6s.lineshape:model_profile",
        impl_twin="rb5s6s.volume_line:joint_spectrum",
        impl_mc="-",
        param_keys="sigma_laser_fwhm, gamma_l, laser_kind, sigma_laser_mhz",

        evidence="the Monte Carlo of atom trajectories has no laser-noise source "
                 "(scripts/run_kernel_mc.py)",
    ),

    ModelTerm(
        term_id="self_broadening_vdw",
        status_fitter_2025="carried", status_twin_2025="carried", status_mc_2025="n/a",
        status_fitter_campaign="carried", status_twin_campaign="carried", status_mc_campaign="n/a",
        physics="Rb-Rb collisional (van der Waals) broadening, gamma_coll = beta_self * N(T): a "
                "Lorentzian whose width tracks the vapor density.",
        impl_fitter="rb5s6s.beta:fit_beta_self",
        impl_twin="rb5s6s.volume_line:joint_spectrum",
        impl_mc="-",
        param_keys="gamma_coll, beta_self, beta_rel, gamma_hom_mhz",
        evidence="the Monte Carlo of atom trajectories validates the transit, the distribution of "
                 "light shifts, the saturation and the depletion. It does not contain the fitted "
                 "collisional width (scripts/run_kernel_mc.py)",
    ),

    ModelTerm(
        term_id="self_broadening_T03",
        status_fitter_2025="not_implemented:beta-self-temperature-law",
        status_twin_2025="not_implemented:beta-self-temperature-law", status_mc_2025="n/a",
        status_fitter_campaign="not_implemented:beta-self-temperature-law",
        status_twin_campaign="not_implemented:beta-self-temperature-law", status_mc_campaign="n/a",
        physics="A kinetic-theory T^0.3 correction to the collisional cross-section, in addition "
                "to the temperature dependence of the density N(T). Every fit treats beta_self as "
                "one constant coefficient across the series of temperatures, without a separate "
                "power-law term.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="beta_self",
        evidence="rb5s6s/beta.py:fit_beta_self (gamma_coll(T) = beta_self * N(T), no T-power term)",
    ),

    ModelTerm(
        term_id="foreign_gas",
        status_fitter_2025="absorbed:gamma_l", status_twin_2025="absorbed:gamma_hom_mhz",
        status_mc_2025="n/a",
        status_fitter_campaign="absorbed:gamma_l", status_twin_campaign="absorbed:gamma_hom_mhz",
        status_mc_campaign="n/a",
        physics="Gas permeated from the atmosphere (helium, then neon) adds a constant Lorentzian "
                "width of exactly the same shape as gamma_l/gamma_hom_mhz. Its value is therefore "
                "a prior on that shared width, without a second term. No coefficient is known for "
                "5S-6S.",
        impl_fitter="rb5s6s.lineshape:permeated_gas_width_mhz",
        impl_twin="-",
        impl_mc="-",
        param_keys="gamma_l, fit_gamma_l, gamma_hom_mhz",
        evidence="rb5s6s/lineshape.py, docstring of permeated_gas_width_mhz: the value is a prior "
                 "on gamma_l and adds no second term",
    ),

    ModelTerm(
        term_id="ac_stark_ramp",
        status_fitter_2025="carried", status_twin_2025="carried", status_mc_2025="carried",
        status_fitter_campaign="carried", status_twin_campaign="carried", status_mc_campaign="carried",
        physics="The distribution of AC-Stark shifts produced by a focused beam and weighted by "
                "I^2: a triangular ramp on [0, S0] or its generalization with saturation and axial "
                "mixing.",
        impl_fitter="rb5s6s.fullmodel:full_profile",
        impl_twin="rb5s6s.volume_line:joint_spectrum",
        impl_mc="scripts.run_kernel_mc:run_node",
        param_keys="s0, S0_mhz, stark_shift_S0_mhz",
        evidence="results/kernel_mc.csv (ramp_mu2_rel, ramp_mu3_rel)",
    ),

    ModelTerm(
        term_id="doppler_pedestal",
        status_fitter_2025="absorbed:baseline", status_twin_2025="not_implemented:doppler-pedestal-in-twin",
        status_mc_2025="n/a",
        status_fitter_campaign="absorbed:baseline",
        status_twin_campaign="not_implemented:doppler-pedestal-in-twin",
        status_mc_campaign="n/a",
        physics="The Doppler-broadened pedestal (~931 MHz at 130 C) from the absorption of two "
                "co-propagating photons, under the narrow Doppler-free line, at about three parts "
                "in a thousand of its height.",
        impl_fitter="rb5s6s.fullmodel:doppler_pedestal_fwhm_mhz",
        impl_twin="rb5s6s.forecast:build_simulated_trace",
        impl_mc="-",
        param_keys="pedestal_height_frac",
        evidence="over the span of the 2025 traces (below 100 MHz) the pedestal is a nearly "
                 "constant offset, degenerate with the free baseline of each trace in every fit",
    ),

    ModelTerm(
        term_id="saturation",
        status_fitter_2025="carried", status_twin_2025="not_implemented:saturated-arm", status_mc_2025="carried",
        status_fitter_campaign="carried", status_twin_campaign="not_implemented:saturated-arm",
        status_mc_campaign="carried",
        physics="Homogeneous broadening and reshaping of the ramp by a non-perturbative two-photon "
                "drive: the companion width scales as Gamma*(sqrt(1+2(Omega/Gamma)^2)-1), and the "
                "local density of the ramp saturates from x to G(Px)/x.",
        impl_fitter="rb5s6s.fullmodel:saturation_companion_mhz",
        impl_twin="-",
        impl_mc="rb5s6s.platforms:excitation_rate_per_atom",
        param_keys="omega_mhz, saturated_ramp_density, excitation_rate_per_atom",
        evidence="rb5s6s/volume_line.py, module docstring: the weak-field limit only, with the "
                 "saturated case deferred",
    ),

    ModelTerm(
        term_id="hyperfine_pumping",
        status_fitter_2025="carried", status_twin_2025="not_implemented:saturated-arm", status_mc_2025="carried",
        status_fitter_campaign="carried", status_twin_campaign="not_implemented:saturated-arm",
        status_mc_campaign="carried",
        physics="Optical pumping into the other F state mid-crossing, F-dependent through the "
                "cascade's branching fraction (0.223 to 0.372 across the four lines).",
        impl_fitter="rb5s6s.fullmodel:saturation_companion_mhz",
        impl_twin="-",
        impl_mc="rb5s6s.cascade:BRANCHING_F",
        param_keys="pump_scale, peak, F_PER_LINE, BRANCHING_F",
        evidence="joint_spectrum has no peak/F argument at all (rb5s6s/volume_line.py)",
    ),

    ModelTerm(
        term_id="companion_pull_reduction",
        status_fitter_2025="not_implemented:companion-pull-reduction",
        status_twin_2025="not_implemented:companion-pull-reduction", status_mc_2025="carried",
        status_fitter_campaign="not_implemented:companion-pull-reduction",
        status_twin_campaign="not_implemented:companion-pull-reduction", status_mc_campaign="carried",
        physics="Saturation and optical pumping reduce the mean shift of the ramp by about two "
                "percent, because the saturated rate gives less weight to the brightest, most "
                "shifted part of the beam.",
        impl_fitter="-", impl_twin="-",
        impl_mc="scripts.run_kernel_mc:run_node",
        param_keys="ramp_mean, m_s, m_w",
        evidence="scripts/run_kernel_mc.py: run_node computes the mean of the distribution of "
                 "light shifts with and without saturation. No fit and no simulation applies the "
                 "reduction to the fitted shift",
    ),

    ModelTerm(
        term_id="axial_collection_window",
        status_fitter_2025="not_implemented:collection-window-in-fitter", status_twin_2025="carried",
        status_mc_2025="carried",
        status_fitter_campaign="not_implemented:collection-window-in-fitter", status_twin_campaign="carried",
        status_mc_campaign="carried",
        physics="Beam divergence over the collected column: the local ramp edge falls as "
                "S(zeta)/(1+zeta^2) and the per-z weight as (1+zeta^2)^(1-n), mixing the "
                "transverse law axially at z_ratio = Z/z_R.",
        impl_fitter="rb5s6s.linefit:condition_joint_table",
        impl_twin="rb5s6s.volume_line:sample_atoms",
        impl_mc="scripts.run_kernel_mc:run_node",
        param_keys="z_ratio, half_window_m, collection_z_ratio_m2",
        evidence="rb5s6s/linefit.py: the window enters the fit through the fixed ratio of the "
                 "collected half-length to the Rayleigh range (JOINT_Z_RATIO). It is not fitted",
    ),

    ModelTerm(
        term_id="bore_clipping",
        status_fitter_2025="not_implemented:bore-limited-recompute", status_twin_2025="carried",
        status_mc_2025="carried",
        status_fitter_campaign="not_implemented:bore-limited-recompute",
        status_twin_campaign="carried",
        status_mc_campaign="carried",
        physics="The 3 mm bore of the EOM clips the focused Gaussian beam. The on-axis focal "
                "intensity per recorded watt decreases, and diffraction at the aperture reshapes "
                "the profile (side lobes and effective M2) as well as the transit kernel and the "
                "shift distribution f(s) of the ramp.",
        impl_fitter="rb5s6s.lineshape:aperture_onaxis_factor_actual",
        impl_twin="rb5s6s.beam_field:ClippedBeam",
        impl_mc="rb5s6s.beam_field:ClippedBeam",
        param_keys="aperture_onaxis, w_act_m, EOM_APERTURE_RADIUS_M",
        evidence="rb5s6s/lineshape.py: aperture_onaxis_factor_actual applies the on-axis "
                 "correction to S0",
    ),

    ModelTerm(
        term_id="retro_mismatch",
        status_fitter_2025="not_implemented:retro-waist", status_twin_2025="not_implemented:retro-waist",
        status_mc_2025="not_implemented:retro-waist",
        status_fitter_campaign="not_implemented:retro-waist",
        status_twin_campaign="not_implemented:retro-waist", status_mc_campaign="not_implemented:retro-waist",
        physics='The returning (retro) beam wider than the forward one at the atoms, about 1.2 '
                "times, reducing the standing-wave fringe contrast and the Doppler-free rate's "
                'uniformity.',
        impl_fitter="rb5s6s.fullmodel:fringe_survival_mc",
        impl_twin="rb5s6s.volume_line:ReturnBeam", impl_mc="-",
        param_keys="rho, e1_dot_e2",
        evidence="The kernel Monte Carlo applies it through a separate field for the return beam "
                 "(rb5s6s.volume_line.ReturnBeam). It has not been run yet.",
    ),

    ModelTerm(
        term_id="retro_offset",
        status_fitter_2025="not_implemented:retro-waist", status_twin_2025="not_implemented:retro-waist",
        status_mc_2025="not_implemented:retro-waist",
        status_fitter_campaign="not_implemented:retro-waist",
        status_twin_campaign="not_implemented:retro-waist", status_mc_campaign="not_implemented:retro-waist",
        physics="A returning beam displaced by about 0.2 w0 makes the local fringe contrast a "
                "function of transverse position and not a single number.",
        impl_fitter="rb5s6s.fullmodel:fringe_survival_mc",
        impl_twin="rb5s6s.volume_line:ReturnBeam", impl_mc="-",
        param_keys="offset_m",
        evidence="The kernel Monte Carlo applies it through a separate field for the return beam "
                 "(rb5s6s.volume_line.ReturnBeam). It has not been run yet.",
    ),

    ModelTerm(
        term_id="fringe_tail",
        status_fitter_2025="not_implemented:fringe-resolved-skew", status_twin_2025="not_implemented:fringe-resolved-skew",
        status_mc_2025="n/a",
        status_fitter_campaign="not_implemented:fringe-resolved-skew",
        status_twin_campaign="not_implemented:fringe-resolved-skew", status_mc_campaign="n/a",
        physics="Atoms that resolve the lambda/2 fringes of the standing wave, without "
                "averaging over many of them, see a skewness reduced by about 7 percent at the "
                "waist of the 2025 data.",
        impl_fitter="rb5s6s.fullmodel:fringe_survival_mc",
        impl_twin="-",
        impl_mc="-",
        param_keys="coherence_s, fringe_variance_weight",
        evidence="results/fringe_tail.csv gives the size of the term. It is off by default in "
                 "rb5s6s/forecast.py (fringe_density) and absent from the trajectory-resolved line "
                 "and from the Monte Carlo",
    ),

    ModelTerm(
        term_id="retro_tilt",
        status_fitter_2025="absorbed:sigma_laser_fwhm", status_twin_2025="not_implemented:retro-tilt-in-twin",
        status_mc_2025="n/a",
        status_fitter_campaign="absorbed:sigma_laser_fwhm",
        status_twin_campaign="not_implemented:retro-tilt-in-twin",
        status_mc_campaign="n/a",
        physics="A residual tilt between the forward and retro beams leaves an un-canceled "
                "two-photon wave-vector 2k sin(theta/2), broadening without shifting: 0.47 MHz "
                "per mrad at 110 C.",
        impl_fitter="rb5s6s.fullmodel:residual_doppler_fwhm_mhz",
        impl_twin="-", impl_mc="-",
        param_keys="retro_tilt_rad",
        evidence="a Gaussian width at fixed intensity: the fit assigns it to sigma_laser and the "
                 "waist is unaffected (rb5s6s/fullmodel.py: residual_doppler_fwhm_mhz)",
    ),

    ModelTerm(
        term_id="beam_quality_m2",
        status_fitter_2025="not_implemented:collection-window-in-fitter", status_twin_2025="carried",
        status_mc_2025="carried",
        status_fitter_campaign="not_implemented:collection-window-in-fitter", status_twin_campaign="carried",
        status_mc_campaign="carried",
        physics="M^2 enters exactly once, the Rayleigh range z_R = pi w0^2/(M^2 lambda), hence "
                "every axial-collection and beam-divergence quantity built from z_R.",
        impl_fitter="rb5s6s.linefit:fitter_beam",
        impl_twin="rb5s6s.volume_line:GaussianBeam",
        impl_mc="scripts.run_kernel_mc:run_node",
        param_keys="m2, M2, collection_z_ratio_m2",
        evidence="rb5s6s/linefit.py: M^2 is a fixed argument of the fit (m2). The fit does not "
                 "identify it, because it is degenerate with the waist",
    ),

    ModelTerm(
        term_id="collisional_shift",
        status_fitter_2025="absorbed:center_mhz", status_twin_2025="absorbed:center_mhz",
        status_mc_2025="n/a",
        status_fitter_campaign="absorbed:center_mhz", status_twin_campaign="absorbed:center_mhz",
        status_mc_campaign="n/a",
        physics="Collisions shift the line as well as broaden it. No model in this repository "
                "includes a collisional shift term, so the shift is absorbed by the free center of "
                "each trace.",
        impl_fitter="rb5s6s.linefit:fit_condition",
        impl_twin="rb5s6s.twin_volume:synthetic_traces",
        impl_mc="-",
        param_keys="center_mhz, center_i",
        evidence="results/collisional_shift_bound.csv",
    ),

    ModelTerm(
        term_id="second_order_doppler",
        status_fitter_2025="neglected:4e-4-MHz", status_twin_2025="not_implemented:second-order-doppler",
        status_mc_2025="n/a",
        status_fitter_campaign="neglected:4e-4-MHz",
        status_twin_campaign="not_implemented:second-order-doppler", status_mc_campaign="n/a",
        physics="The relativistic (v/c)^2 time-dilation correction to the two-photon resonance "
                "condition.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="-",
        evidence="rb5s6s/constants.py and the estimate -<v^2>/(2 c^2) times the transition frequency: "
                 "4e-4 MHz (0.39 kHz) at 130 C, 7e-5 of the observed width and under a tenth of the "
                 "uncertainty of the center of each trace. The free center absorbs it",
    ),

    ModelTerm(
        term_id="blackbody",
        status_fitter_2025="absorbed:center_mhz", status_twin_2025="not_implemented:blackbody-in-twin",
        status_mc_2025="n/a",
        status_fitter_campaign="absorbed:center_mhz", status_twin_campaign="not_implemented:blackbody-in-twin",
        status_mc_campaign="n/a",
        physics="Thermal (blackbody) radiation from the cell walls Stark-shifts the atomic levels. "
                "The line center moves by about -0.16 kHz at 130 C, negligible compared with the "
                "MHz-scale width.",
        impl_fitter="rb5s6s.fullmodel:full_profile",
        impl_twin="rb5s6s.forecast:build_simulated_trace",
        impl_mc="-",
        param_keys="t_bbr_k, shift_hz",
        evidence="rb5s6s/fullmodel.py, UNFITTABLE['t_bbr_k']: a shift of the center, absorbed "
                 "exactly by the free center of each trace",
    ),

    ModelTerm(
        term_id="two_photon_absorption",
        status_fitter_2025="not_implemented:drive-depletion",
        status_twin_2025="not_implemented:drive-depletion", status_mc_2025="n/a",
        status_fitter_campaign="not_implemented:drive-depletion",
        status_twin_campaign="not_implemented:drive-depletion", status_mc_campaign="n/a",
        physics="The two-photon transition itself depletes the driving beam's power as it "
                "propagates, at about one part in a thousand per pass, affecting the forward/retro "
                "power ratio rho.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="rho",
        evidence="no forward-model term feeds an absorbed-power correction back into rho anywhere "
                 "in this package",
    ),

    ModelTerm(
        term_id="kerr_lens",
        status_fitter_2025="not_implemented:kerr-lens-moments", status_twin_2025="not_implemented:kerr-lens-moments",
        status_mc_2025="n/a",
        status_fitter_campaign="not_implemented:kerr-lens-moments",
        status_twin_campaign="not_implemented:kerr-lens-moments", status_mc_campaign="n/a",
        physics="The intensity-dependent refractive index of the vapor focuses or defocuses the "
                "drive beam, by an angle of order 1e-4 to 1e-3 rad on the axis.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="-",
        evidence="no module in this repository computes a Kerr-lens term",
    ),

    ModelTerm(
        term_id="radiation_trapping",
        status_fitter_2025="not_implemented:trapping-window",
        status_twin_2025="not_implemented:trapping-window", status_mc_2025="n/a",
        status_fitter_campaign="not_implemented:trapping-window",
        status_twin_campaign="not_implemented:trapping-window", status_mc_campaign="n/a",
        physics='Trapped D-line cascade photons are re-emitted from a volume larger than the one '
                'the 993 nm drive excites, so the photons the detector collects come from a window'
                ' whose effective extent grows with the density: re-emission blurs the collected '
                'window with temperature.'
,
        impl_fitter="-",
        impl_twin="rb5s6s.forecast:build_simulated_trace",
        impl_mc="-",
        param_keys="halo_fraction",
        evidence="results/trapping_channels.csv gives the size of the reabsorption channels. No "
                 "fit has a term for the enlarged emission volume, so a width that grows with the "
                 "density is assigned to beta_self",
    ),

    ModelTerm(
        term_id="photoionization",
        status_fitter_2025="not_implemented:photoionization-channel",
        status_twin_2025="not_implemented:photoionization-channel", status_mc_2025="n/a",
        status_fitter_campaign="not_implemented:photoionization-channel",
        status_twin_campaign="not_implemented:photoionization-channel", status_mc_campaign="n/a",
        physics="One-photon ionization of the excited atom by the drive. The photon energy at 993 nm, 1.25 eV, is "
                "below the binding energy of 6S, 1.68 eV, so the channel is closed for the 6S state.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="-",
        evidence="no module in this repository computes or bounds it",
    ),

    ModelTerm(
        term_id="depletion_cascade",
        status_fitter_2025="not_implemented:saturated-arm", status_twin_2025="not_implemented:saturated-arm",
        status_mc_2025="carried",
        status_fitter_campaign="not_implemented:saturated-arm",
        status_twin_campaign="not_implemented:saturated-arm", status_mc_campaign="not_implemented:monte-carlo-node-coverage",
        physics="The F-changing relaxation through the 5P cascade depletes the driven ground-state "
                "population while an atom crosses the beam. The depletion depends on the "
                "transverse speed and widens the transit kernel of the remaining atoms by about 12 "
                "percent at three mean cycles.",
        impl_fitter="-",
        impl_twin="-",
        impl_mc="scripts.run_kernel_mc:run_node",
        param_keys="q, BRANCHING_F, depletion_factor, cycles",
        evidence="results/kernel_mc.csv: the Monte Carlo gives the factor by which depletion "
                 "widens the transit kernel at each node (depletion_widening_rel). The fit does "
                 "not model the depletion. The nodes cover the conditions of the 2025 data, and "
                 "two waists up to 500 mW (scripts/run_kernel_mc.py)",
    ),

    ModelTerm(
        term_id="hyperfine_shares",
        status_fitter_2025="not_implemented:hyperfine-shares-untied",
        status_twin_2025="not_implemented:hyperfine-shares-untied", status_mc_2025="carried",
        status_fitter_campaign="not_implemented:hyperfine-shares-untied",
        status_twin_campaign="not_implemented:hyperfine-shares-untied", status_mc_campaign="carried",
        physics="The relative amplitudes of the four hyperfine lines: abundance times "
                "(2F+1)/G_iso, reweighted by the cascade depletion of each line.",
        impl_fitter="-",
        impl_twin="rb5s6s.forecast:build_simulated_trace",
        impl_mc="rb5s6s.amplitudes:predicted_shares",
        param_keys="predicted_shares, shares_abs, shares_shift_abs",
        evidence="every fit leaves the amplitude of each trace free. No fit or twin model links "
                 "the amplitudes of the peaks through predicted_shares",
    ),

    ModelTerm(
        term_id="quench_4D",
        status_fitter_2025="not_implemented:beta-envelope", status_twin_2025="not_implemented:beta-envelope",
        status_mc_2025="not_implemented:beta-envelope",
        status_fitter_campaign="not_implemented:beta-envelope", status_twin_campaign="not_implemented:beta-envelope",
        status_mc_campaign="not_implemented:beta-envelope",
        physics="The inelastic exit channel 6S+5S -> 4D+5S (777 cm^-1 released), a collisional "
                "loss channel folded, unresolved, into the empirically fitted beta_self.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="-",
        evidence="rb5s6s/vanderwaals.py: the size of the 6S+5S -> 4D+5S channel is not yet "
                 "estimated",
    ),

    ModelTerm(
        term_id="speed_dependent_collisional_shift",
        status_fitter_2025="not_implemented:speed-dependent-collisions",
        status_twin_2025="not_implemented:speed-dependent-collisions",
        status_mc_2025="not_implemented:speed-dependent-collisions",
        status_fitter_campaign="not_implemented:speed-dependent-collisions",
        status_twin_campaign="not_implemented:speed-dependent-collisions",
        status_mc_campaign="not_implemented:speed-dependent-collisions",
        physics="A collisional shift that depends on the colliding atom's own speed, in place of "
                "the single Voigt profile that every atom shares in the current model.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="-",
        evidence="Not implemented",
    ),

    ModelTerm(
        term_id="speed_dependent_collisional_width",
        status_fitter_2025="not_implemented:speed-dependent-collisions",
        status_twin_2025="not_implemented:speed-dependent-collisions",
        status_mc_2025="not_implemented:speed-dependent-collisions",
        status_fitter_campaign="not_implemented:speed-dependent-collisions",
        status_twin_campaign="not_implemented:speed-dependent-collisions",
        status_mc_campaign="not_implemented:speed-dependent-collisions",
        physics="A collisional width that depends on the speed of the colliding atom, correlated "
                "with the velocity selection by optical pumping (the beta_self exponent).",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="-",
        evidence="Not implemented",
    ),

    ModelTerm(
        term_id="resonant_exchange_by_line_share",
        status_fitter_2025="not_implemented:resonant-exchange-by-line",
        status_twin_2025="not_implemented:resonant-exchange-by-line",
        status_mc_2025="not_implemented:resonant-exchange-by-line",
        status_fitter_campaign="not_implemented:resonant-exchange-by-line",
        status_twin_campaign="not_implemented:resonant-exchange-by-line",
        status_mc_campaign="not_implemented:resonant-exchange-by-line",
        physics="The resonant-exchange contribution to self-broadening varies by which hyperfine "
                "line is driven. Appendix C uses one branch-averaged coefficient "
                "(0.985) for all four.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="-",
        evidence="rb5s6s/vanderwaals.py: branch_average treats the resonant term as an average "
                 "over the branches. The dependence on the line is not implemented",
    ),

    ModelTerm(
        term_id="pump_depletion",
        status_fitter_2025="not_implemented:pump-depletion-lineshape",
        status_twin_2025="not_implemented:pump-depletion-lineshape",
        status_mc_2025="not_implemented:pump-depletion-lineshape",
        status_fitter_campaign="not_implemented:pump-depletion-lineshape",
        status_twin_campaign="not_implemented:pump-depletion-lineshape",
        status_mc_campaign="not_implemented:pump-depletion-lineshape",
        physics="The effect of optical pumping on the fitted line center, distinct from the "
                "broadening by cascade depletion already included in the Monte Carlo.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="-",
        evidence="No script applies a correction of the line center for pump depletion.",
    ),

    ModelTerm(
        term_id="retro_focus_offset",
        status_fitter_2025="not_implemented:retro-waist", status_twin_2025="not_implemented:retro-waist",
        status_mc_2025="not_implemented:retro-waist",
        status_fitter_campaign="not_implemented:retro-waist",
        status_twin_campaign="not_implemented:retro-waist", status_mc_campaign="not_implemented:retro-waist",
        physics='The returning lens (lens 8, f = 150 mm) and its mirror, a distance d behind it, '
                'image the forward focus back onto itself only for a lens one focal length from '
                'the atoms and a mirror at its focal plane.',
        impl_fitter="-", impl_twin="rb5s6s.volume_line:ReturnBeam", impl_mc="-",
        param_keys="retro_focus_offset_m, lens8_displacement_m, mirror_behind_lens8_m",
        evidence="The kernel Monte Carlo applies it through a separate field for the return beam "
                 "(rb5s6s.volume_line.ReturnBeam). It has not been run yet.",
    ),

    ModelTerm(
        term_id="sweep_axis_curvature",
        status_fitter_2025="not_implemented:axis-curvature", status_twin_2025="not_implemented:axis-curvature",
        status_mc_2025="n/a",
        status_fitter_campaign="not_implemented:axis-curvature",
        status_twin_campaign="not_implemented:axis-curvature", status_mc_campaign="n/a",
        physics="The frequency axis of the traces is not exactly linear. The nonlinearity map of "
                "the frequency calibration shows a curvature in its interior bins, and a quadratic "
                "term in the axis turns an even moment of the line into a spurious odd one, "
                "degenerate at first order with the asymmetry of the ramp.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="axis_curvature_per_mhz",

        evidence="results/ruler_nlmap.csv: the two bins around the sweep times of the lines, which "
                 "would give the prior of this term. No fit includes a curvature term "
                 "(rb5s6s/linefit.py: fit_condition)",
    ),

    ModelTerm(
        term_id="amplitude_slope",
        status_fitter_2025="not_implemented:axis-curvature", status_twin_2025="not_implemented:axis-curvature",
        status_mc_2025="n/a",
        status_fitter_campaign="not_implemented:axis-curvature",
        status_twin_campaign="not_implemented:axis-curvature", status_mc_campaign="n/a",
        physics="A gain or drive power drifting linearly across the sweep multiplies the line by "
                "(1 + a delta), which moves the centroid by a mu2 and the third central moment by "
                "a (mu4 - 3 mu2^2), the excess fourth moment of the line, at first order: an odd moment made from "
                "the even ones, degenerate with the ramp's asymmetry exactly where alpha is read.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="amplitude_slope_per_mhz",

        evidence="the same frequency calibration and detection chain as sweep_axis_curvature. No "
                 "fit includes a slope term (rb5s6s/linefit.py: fit_condition)",
    ),

    ModelTerm(
        term_id="quadratic_zeeman",
        status_fitter_2025="not_implemented:quadratic-zeeman", status_twin_2025="not_implemented:quadratic-zeeman",
        status_mc_2025="n/a",
        status_fitter_campaign="not_implemented:quadratic-zeeman",
        status_twin_campaign="not_implemented:quadratic-zeeman", status_mc_campaign="n/a",
        physics='In a field B the m_F = 0 components shift by +-(g_J mu_B B)^2 (1/dE_6S - '
                '1/dE_5S)/4, positive on the F = I + 1/2 line and negative on the F = I - 1/2 '
                "line: 0.929 kHz for 87Rb and 2.091 kHz for 85Rb at 1 G, so each isotope's pair "
                'separates by 1.857 and 4.182 kHz per G^2.',
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="B_gauss",
        evidence="Second-order Zeeman shift of the m_F = 0 states, from the hyperfine intervals of "
                 "5S and 6S. Not implemented",
    ),

    ModelTerm(
        term_id="population_lens",
        status_fitter_2025="not_implemented:population-lens", status_twin_2025="not_implemented:population-lens",
        status_mc_2025="not_implemented:population-lens",
        status_fitter_campaign="not_implemented:population-lens", status_twin_campaign="not_implemented:population-lens",
        status_mc_campaign="not_implemented:population-lens",
        physics="A dispersive lensing effect of the population grating, caused by the spatial "
                "structure of the driven population. At the power and waist of the 2025 data it is "
                "about half the size of the dispersive Kerr peak.",
        impl_fitter="-", impl_twin="-", impl_mc="-",
        param_keys="-",
        evidence="Not implemented",
    ),

)

TERM_IDS: tuple[str, ...] = tuple(row.term_id for row in REGISTRY)

if len(TERM_IDS) != len(set(TERM_IDS)):
    dupes = sorted({t for t in TERM_IDS if TERM_IDS.count(t) > 1})
    raise ValueError(f"REGISTRY has duplicate term_id(s): {dupes}")

_BY_ID: dict = {row.term_id: row for row in REGISTRY}


# ---------------------------------------------------------------------------
# Digests
# ---------------------------------------------------------------------------

def executed_digest(term_ids: Iterable[str]) -> str:
    """First 16 hex digits of the sha256 of the sorted term ids, joined by newlines."""
    joined = "\n".join(sorted(set(term_ids)))
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]


def carried_term_ids(consumer: str, regime: str) -> tuple[str, ...]:
    """Every term_id whose `status_<consumer>_<regime>` kind is `carried`."""
    if consumer not in CONSUMERS:
        raise ValueError(f"unknown consumer {consumer!r}; expected one of {CONSUMERS}")
    if regime not in REGIMES:
        raise ValueError(f"unknown regime {regime!r}; expected one of {REGIMES}")
    attr = f"status_{consumer}_{regime}"
    return tuple(sorted(
        row.term_id for row in REGISTRY if kind_of(getattr(row, attr)) == "carried"))


def registry_digest() -> str:
    """`executed_digest` of the set of terms carried by the twin for the 2025 data."""
    return executed_digest(carried_term_ids("twin", "2025"))


def consumer_digest(consumer: str, regime: str) -> str:
    """`executed_digest` of the set of terms carried by one path in one regime."""
    return executed_digest(carried_term_ids(consumer, regime))


# ---------------------------------------------------------------------------
# Check of the terms that a computation executes
# ---------------------------------------------------------------------------

class ModelReduced(Exception):
    """The terms that a computation executes differ from the registry without a declaration."""


#: Terms carried by exactly one of the digital twin and the Monte Carlo, per regime. `preflight`
#: raises an error when a term outside this set divides the two paths.
PAIRING_BASELINE: dict = {
    "2025": frozenset({
        "companion_pull_reduction", "depletion_cascade", "hyperfine_pumping",
        "hyperfine_shares", "laser_kernel", "saturation", "self_broadening_vdw", "transit_chirp"}),
    "campaign": frozenset({
        "companion_pull_reduction", "hyperfine_pumping", "hyperfine_shares",
        "laser_kernel", "saturation", "self_broadening_vdw", "transit_chirp"}),
}

#: Terms that both paths carry through different code sites, per regime.
IMPL_BASELINE: dict = {
    "2025": frozenset({"ac_stark_ramp", "axial_collection_window", "beam_quality_m2", "natural_width",
                       "transit"}),
    "campaign": frozenset({"ac_stark_ramp", "axial_collection_window", "beam_quality_m2",
                           "natural_width", "transit"}),
}

#: Kinds of term that a declared study may add to a path. A term of kind `n/a` lies outside
#: the scope of the path and cannot be added.
_ADDABLE_KINDS = ("not_implemented", "neglected", "absorbed")


def pairing_gaps(regime: str) -> dict:
    """{term_id: (status_twin, status_mc)} for every term exactly one of the twin and the Monte
    Carlo carries at `regime`.
    """
    tw = set(carried_term_ids("twin", regime))
    mc = set(carried_term_ids("mc", regime))
    return {t: (getattr(_BY_ID[t], f"status_twin_{regime}"), getattr(_BY_ID[t], f"status_mc_{regime}"))
            for t in sorted(tw ^ mc)}


def impl_gaps(regime: str) -> dict:
    """{term_id: (impl_twin, impl_mc)} for every term that both paths carry at `regime` through
    different code sites.
    """
    both = set(carried_term_ids("twin", regime)) & set(carried_term_ids("mc", regime))
    return {t: (_BY_ID[t].impl_twin, _BY_ID[t].impl_mc) for t in sorted(both)
            if _BY_ID[t].impl_twin != _BY_ID[t].impl_mc}


def _pairing_errors(regime: str) -> list:
    bad = []
    gaps = pairing_gaps(regime)
    for t, (st_tw, st_mc) in gaps.items():
        other, st = ("mc", st_mc) if kind_of(st_tw) == "carried" else ("twin", st_tw)
        if kind_of(st) not in ("not_implemented", "n/a"):
            bad.append(f"pairing: {t} is carried by one path and {st!r} on the {other}, "
                       "neither not_implemented nor n/a")
    grown = sorted(set(gaps) - PAIRING_BASELINE[regime])
    if grown:
        bad.append(f"pairing: {', '.join(grown)} is carried by only one of the twin and the Monte "
                   f"Carlo at {regime} and is not in PAIRING_BASELINE")
    split = sorted(set(impl_gaps(regime)) - IMPL_BASELINE[regime])
    if split:
        bad.append(f"code sites: {', '.join(split)} runs through different code on the twin and "
                   f"the Monte Carlo at {regime} and is not in IMPL_BASELINE")
    return bad


def preflight(consumer: str, regime: str, executes: Iterable[str], *, scope: str = "result",
              gaps: Optional[dict] = None, extras: Optional[dict] = None) -> dict:
    """Check the terms that a fit, a twin or a Monte Carlo run is about to execute.

    `executes` is the set of registry term ids that the configured run will execute. With
    `scope="result"` it must equal `carried_term_ids(consumer, regime)`. With `scope="study"`, for
    a run that switches terms on purpose, every carried term that it drops is named in `gaps` and
    every term that it adds in `extras`, each with a reason of at least six words. An added term
    must be a registry term that the path does not carry and whose kind is not `n/a`. In both
    cases the pairing of the twin with the Monte Carlo must hold (`PAIRING_BASELINE`,
    `IMPL_BASELINE`). Raises `ModelReduced` otherwise. Returns the record of the check.
    """
    if consumer not in CONSUMERS:
        raise ValueError(f"unknown consumer {consumer!r}; expected one of {CONSUMERS}")
    if regime not in REGIMES:
        raise ValueError(f"unknown regime {regime!r}; expected one of {REGIMES}")
    if scope not in ("result", "study"):
        raise ValueError(f"unknown scope {scope!r}; expected 'result' or 'study'")
    gaps, extras = dict(gaps or {}), dict(extras or {})
    ex = set(executes)
    carried = set(carried_term_ids(consumer, regime))
    attr = f"status_{consumer}_{regime}"
    bad = []
    unknown = sorted(t for t in ex | set(gaps) | set(extras) if t not in _BY_ID)
    if unknown:
        bad.append(f"unknown term id(s): {', '.join(unknown)}")
    if scope == "result" and (gaps or extras):
        bad.append("a run with scope='result' declares no gaps and no extras; use scope='study'")
    for label, table in (("gap", gaps), ("extra", extras)):
        for t, why in table.items():
            if len(str(why).split()) < 6:
                bad.append(f"{label} {t!r}: its reason has fewer than six words")
    for t in gaps:
        if t in _BY_ID and t not in carried:
            bad.append(f"gap {t!r} is not carried by {consumer}/{regime}")
    for t in extras:
        if t in _BY_ID:
            k = kind_of(getattr(_BY_ID[t], attr))
            if t in carried:
                bad.append(f"extra {t!r} is already carried by {consumer}/{regime}")
            elif k not in _ADDABLE_KINDS:
                bad.append(f"extra {t!r} is {k!r} for {consumer}/{regime}, outside the scope of the path")
    missing = sorted(carried - ex - set(gaps))
    if missing:
        bad.append("carried term(s) that the run does not execute and does not declare: "
                   f"{', '.join(missing)}")
    beyond = sorted(t for t in ex - carried - set(extras) if t in _BY_ID)
    if beyond:
        bad.append(f"term(s) that the run executes, that {consumer}/{regime} does not carry and "
                   f"that the run does not declare: {', '.join(beyond)}")
    bad += _pairing_errors(regime)
    if bad:
        raise ModelReduced(f"preflight {consumer}/{regime} ({scope}): " + "; ".join(bad))
    return {"consumer": consumer, "regime": regime, "scope": scope, "executes": sorted(ex),
            "gaps": gaps, "extras": extras, "executed_digest": executed_digest(ex),
            "consumer_digest": consumer_digest(consumer, regime), "registry_digest": registry_digest()}


# ---------------------------------------------------------------------------
# CSV rendering (called by scripts/make_model_terms.py)
# ---------------------------------------------------------------------------

CSV_COLUMNS: tuple[str, ...] = tuple(f.name for f in fields(ModelTerm)) + ("registry_digest",)


def to_csv_rows() -> list:
    """Every registry row as a dictionary keyed by `CSV_COLUMNS`.

    The same `registry_digest` value is on every row, so that a reader can see whether the
    committed CSV was generated from the current version of the module.
    """
    digest = registry_digest()
    rows = []
    for row in REGISTRY:
        record = {f.name: getattr(row, f.name) for f in fields(ModelTerm)}
        record["registry_digest"] = digest
        rows.append(record)
    return rows
