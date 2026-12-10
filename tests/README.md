# Tests

Run `pytest -q`, or `pytest -q --runslow` for the high-statistics closure tests. Tests that need the raw traces skip.

| module | what it does |
|---|---|
| `test_amplitudes.py` | Closure tests for the peak-area / degeneracy-law module (rb5s6s/amplitudes.py). |
| `test_api_entry_point.py` | The supported entry point, tested as a stranger would meet it. |
| `test_beam_field.py` | Closure tests for the clipped, focused beam field (rb5s6s/beam_field.py). |
| `test_beta.py` | Closure tests for the global beta_self fit (rb5s6s/beta.py). |
| `test_beta_self_waist_scan.py` | Results/beta_self_waist_scan.csv re-files beta_self per assumed waist from the err cells of the joint fit's `w0_scan` rows (scripts/run_beta_self_waist_scan.py). |
| `test_blackbody_boundary.py` | Blackbody as a campaign boundary: physical limits and the ceiling family. |
| `test_blackbody_two_temperatures.py` | The radiation temperature is the walls', not the atoms'. |
| `test_bloch_full.py` | Validation of `rb5s6s.bloch_full.full_line`. |
| `test_campaign_twin_reproduction.py` | The twin example must keep reprinting its five checks under its seeds. |
| `test_cascade_invariants.py` | Invariants of the cascade population model, checked, not assumed. |
| `test_cavity_scan.py` | The digitized 2025-06-12 cavity-scan record: the ramp, the spike integrals and their ratios. |
| `test_centre_stark.py` | The center-channel Stark coefficient from held-lock epochs. |
| `test_collection_geometry.py` | The fluorescence collection window, and the one-sided bias it puts on a pure-transverse-ramp fit. |
| `test_conftest_companions.py` | The autouse fixture that puts `stark.COMPANIONS` back, tested with and without the fault. |
| `test_constants.py` | Tests of the physical constants and of the peak-identification cross-check. |
| `test_cooperative.py` | The two-atom two-photon channel, its satellites and its size. |
| `test_coulomb_approx.py` | The Coulomb-approximation radial integrals: what they reproduce, where they fail, and that the failure is documented, not silent. |
| `test_covariance_identity.py` | The covariance identity, checked in the limit where it is exact. |
| `test_coverage.py` | The injection-recovery coverage study (rb5s6s/coverage.py) must show the shipped collisional estimator is unbiased and that its Student-t 95% bound covers the truth at >= 95%, the empirical validation of the t-quantile coverage correction (a bound that does not cover is worthless). |
| `test_cross_arm_ratios_producer.py` | The cross-arm file carries every ratio with its bar and its three-waist prediction, and the producer's estimator refuses what its two grids dispute. |
| `test_delta_alpha_5d.py` | The Hamilton-anchored 5D differential, which two producers now share. |
| `test_density.py` | Tests for the Rb vapor-density model (rb5s6s/density.py). |
| `test_density_laws_producer.py` | The density-law rows say what the laws are and what the 2025 data cannot tell. |
| `test_detection.py` | The detection channel is chosen by the caller, and trapping follows it. |
| `test_detection_channel_switch.py` | The detection channel switch, thrown. |
| `test_drive_waist.py` | The focused waist is a function of the drive wavelength, and the ceilings that forgot it. |
| `test_example_synthetic_recovery.py` | The package's own self-validation example must keep working. |
| `test_far_wing_producer.py` | The far-wing file carries every condition with its bar and its prediction, and the producer's estimator reads a known line correctly. |
| `test_fibre_diameter_provenance.py` | A producer may not read a guided quantity solved at another diameter. |
| `test_fibre_free_clone.py` | The published analysis must import and run with the fiber layer deleted. |
| `test_fibre_mode.py` | The HE11 mode solve: does it reproduce numbers it was not fitted to? |
| `test_forecast.py` | The digital twin's guards: generation, forecasting, and the no-data rule. |
| `test_four_peak_contrasts_producer.py` | The four-peak design's rows carry the contrasts the 2025 data can read. |
| `test_fringe_tail.py` | The single-block estimator at the reference draw reproduces the earlier direct Monte Carlo to the digit, and pooling blocks tames the third-moment noise into a stable, byte-reproducible fact. |
| `test_fullmodel.py` | The full model adds terms without moving the default path. |
| `test_fullmodel_volume.py` | `full_profile`'s `volume_table` branch: wiring in the joint line built atom by atom, and the byte-identity of everything else. |
| `test_gamma_l_identity.py` | The mixed G+L laser kernel: its default is inert, its submodels are exact. |
| `test_global_fit.py` | Closure tests for the hierarchical fit (rb5s6s/global_fit.py). |
| `test_hyperpolarizability.py` | Anchors and regression pins for rb5s6s/hyperpolarizability.py. |
| `test_identifiability.py` | This is the check that the degeneracy the analysis *claims* (why transit is fixed and sigma_laser is a bound) is really present and really quantified. |
| `test_identifiability_profile.py` | A profile map that failed any of these would be worse than no map: it would lend false global authority to the local picture. |
| `test_info_criteria.py` | The shared information-criterion helper, validated before it is used. |
| `test_interval_sanity.py` | Committed intervals must actually be intervals. |
| `test_intrascan_drift.py` | Intra-scan (within-scan) drift closure test for the drift-immune ramp method. |
| `test_joint_model_switch.py` | Joint model switch. |
| `test_kernel_gate.py` | The check of the kernel against its Monte Carlo: a node of the full model is used only after its Monte Carlo agrees with it. |
| `test_laser_history.py` | The reconstructed laser frequency history, and the test that it is a measurement and not per-trace scatter drawn as a curve. |
| `test_laser_kernel.py` | The laser kernel as a model-form systematic, as a guard on its result. |
| `test_laser_kind_degeneracy.py` | The laser_kind knob's degeneracy structure, pinned at both assembly sites. |
| `test_lever_crosscheck.py` | Closure + invariant tests for the lever cross-check for beta_self (lever_crosscheck.py). |
| `test_lever_crosscheck_kernel_axis.py` | The third model-form axis is wired, not merely declared. |
| `test_linefit.py` | Closure tests for the joint condition fit (rb5s6s/linefit.py). |
| `test_lineshape.py` | Closure tests for the line-shape kernels (rb5s6s/lineshape.py). |
| `test_manifest.py` | Integrity tests of the frozen dataset (data_raw/ + MANIFEST.csv). |
| `test_model_compare.py` | Model comparison returns evidence, and only the interpreter judges. |
| `test_model_grid_step.py` | The rule, from its docstring: the narrowest smooth kernel over the steps per kernel, the shift joining the candidates only under resolve_shift, floored at the module floor. |
| `test_model_ladder.py` | Validation of the nested model ladder (rb5s6s/model_ladder.py), in both directions. |
| `test_model_potential.py` | The model potential reproduces the tabulated matrix elements and its continuum joins the discrete series at threshold. |
| `test_model_registry.py` | Closure tests for the model-terms registry (rb5s6s/model_registry.py). |
| `test_modelform.py` | Closure tests for the model-form comparison (rb5s6s/modelform.py). |
| `test_moment_coords.py` | Tests for `rb5s6s.moment_coords` (the moment coordinates and their rules). |
| `test_moment_power_map_producer.py` | Moment power map producer. |
| `test_moments.py` | `rb5s6s.moments`: the windowed self-centered moment with its convergence reported and the pedestal removed. |
| `test_morning_ruler.py` | The pilot day's own ruler. |
| `test_noise.py` | Closure tests for the noise model (rb5s6s/noise.py). |
| `test_noise_floor_scaling.py` | The noise floor's density exponents are read from the file, not retyped. |
| `test_orientation.py` | The latent sweep direction (rb5s6s.orientation): the mixture likelihood's limits, its posterior, and the reason it exists, that picking each trace's sign from its own asymmetry manufactures an asymmetry from none, which the mixture does not. |
| `test_package_surface.py` | The installable surface: what a wheel promises, checked in-process. |
| `test_platforms.py` | The platform layer: guided lengths, detection modes, and the rate ceiling. |
| `test_polarisation.py` | What an imperfect polarization opens, and what it does not. |
| `test_polarizability.py` | A model that misses any of these anchors has a data-entry or formula error and must not ship its magic wavelengths. |
| `test_polarizability_sign_divergence.py` | The package carries this analysis's polarizability, and the cited one stays named. |
| `test_qc.py` | Closure tests for the quality-control metrics (rb5s6s/qc.py) and the trace loader. |
| `test_radiation_environment_csv.py` | The two radiation-environment producers, and the contract they carry. |
| `test_ramp_side_matches_the_polarizability.py` | The ramp's coded side and the adopted polarizability must agree. |
| `test_ramp_sign_convention.py` | The AC-Stark ramp sits on one side of the line, and the package states that side once. |
| `test_ramp_threading.py` | The two axial terms reach the world builder through one mixture, and the default path is untouched. |
| `test_ramp_transit.py` | Atoms crossing the beam reproduce the static ramp's mean and excess variance across the adiabaticity range, and the excess variance grows as the square of the shift. |
| `test_rate_model.py` | Tests for rb5s6s.rate_model, the time-resolved sweep-rate overlay. |
| `test_reference_point.py` | The 2025 reference point is read from the committed fit and the waist, never typed. |
| `test_resolving.py` | Closure tests: inject a known answer, check the module recovers it. |
| `test_ruler.py` | Closure tests for the frequency-ruler core (rb5s6s/ruler.py). |
| `test_saturated_ramp.py` | The saturated shift density: the weak limit is the triangle, and the band's node agrees with its Monte Carlo through the axial mixture. |
| `test_scenario.py` | The scenario layer: presets load, spans stay spans, nonsense refuses. |
| `test_sharing_bic.py` | Closure for the sigma_laser sharing BIC (rb5s6s/sharing_bic.py). |
| `test_stark.py` | Tests for the AC-Stark power-sweep bound (rb5s6s/stark.py). |
| `test_stark_centres.py` | The center channel is a NULL, and the null must stay stated. |
| `test_stark_joint_families.py` | Stark joint families. |
| `test_stark_joint_preconditions.py` | The joint fit refuses a session tree that exists and is empty. |
| `test_stark_joint_units.py` | Checks for the chain-level checkpoints of `scripts/run_stark_joint.py`. |
| `test_taxonomy_rung_placement.py` | A trace is placed by its own recorded power, and a clash is refused. |
| `test_three_channel_forecast_producer.py` | Three channel forecast producer. |
| `test_transit_additivity.py` | The guided transit kernel enters the width at second order, and stays so. |
| `test_transit_kind.py` | The transit_kind knob in linefit._shared_profile_grid, pinned both ways. |
| `test_transit_mc.py` | Closure tests for the transit-broadening Monte Carlo (rb5s6s/transit_mc.py). |
| `test_transit_photon_count.py` | The transit kernel's exponent carries the TWO-photon count, checked numerically. |
| `test_transit_reference_units.py` | `transit_fwhm_at_T` refuses a beam waist where it wants a transit width. |
| `test_transit_zero_limit.py` | The transit -> 0 limit of composite_profile must be reachable and correct. |
| `test_trim.py` | Closure tests for the residual-tail trimmer (rb5s6s/trim.py) and for the group outlier rule that lands with it (rb5s6s/qc.py). |
| `test_twin.py` | The digital twin: does it record what the instrument would record. |
| `test_twin_bias.py` | The twin-bias reader recovers an injected bias exactly and refuses every cell it does not hold. |
| `test_twin_bloch.py` | The twin's clean line from the full-model line: the same line, cached honestly, with the twin's own noise. |
| `test_twin_noise_correlation.py` | The twin injects the measured noise correlation, which the charter requires. |
| `test_twin_volume.py` | Tests for `rb5s6s/twin_volume.py`, the digital twin's world on the joint per-path line. |
| `test_twin_world_fit_door.py` | The twin's world/fitter door: a synthetic trace carries the world it was drawn from, the twin's fitter refuses a world it does not describe, and no twin harness calls the fitter around the door. |
| `test_vanderwaals.py` | Closure tests: the pair coefficients, the impact prefactor and the anchor. |
| `test_volume_line.py` | Volume line. |
| `test_volume_line_retro.py` | Volume line retro. |
| `test_waist_ansatz.py` | The adopted waist band: its center and error, and the calculated clipped-beam waist inside it. |
| `test_waist_is_a_convention.py` | The 2025 waist is a convention, and no reader surface calls it measured. |
| `test_waist_ladder.py` | Waist ladder. |
| `test_window_laws_producer.py` | The window-laws producer's rows carry the ordering the estimator rests on. |
| `test_wing_check.py` | The far-wing check: the committed closure table and its logic. |
