# Tests

Run `pytest -q`, or `pytest -q --runslow` for the high-statistics closure tests. Tests that need the raw traces skip.

| Module | Description |
|---|---|
| `test_amplitudes.py` | Closure tests for the peak-area / degeneracy-law module (rb5s6s/amplitudes.py). |
| `test_api_entry_point.py` | The supported entry point, called as a user of the installed package calls it. |
| `test_beam_field.py` | Closure tests for the clipped, focused beam field (rb5s6s/beam_field.py). |
| `test_beta.py` | Closure tests for the global beta_self fit (rb5s6s/beta.py). |
| `test_beta_self_waist_scan.py` | The table results/beta_self_waist_scan.csv lists beta_self for each assumed waist of the joint fit. |
| `test_beta_self_width_stress.py` | Reconstruction of the pooled slope, its standard error and its upper value from the sixteen condition widths, and of the sensitivity rows that depend on them alone. |
| `test_blackbody_boundary.py` | Blackbody radiation as a limit on the cell temperature of a campaign: occupation numbers, stimulated rates and the shift. |
| `test_blackbody_two_temperatures.py` | The radiation temperature is the wall temperature, kept separate from the temperature of the atoms. |
| `test_bloch_full.py` | Validation of `rb5s6s.bloch_full.full_line`. |
| `test_campaign_forecast.py` | The forecast table of the vapor-cell campaign and the script that writes it. |
| `test_cascade_invariants.py` | Invariants of the cascade population model. |
| `test_cavity_scan.py` | The digitized 2025-06-12 cavity-scan record: the ramp, the spike integrals and their ratios. |
| `test_collection_geometry.py` | The fluorescence collection window, and the one-sided bias it puts on a pure-transverse-ramp fit. |
| `test_comb_traces.py` | Simulated traces with modulation sidebands: each sideband takes the line shape and the depletion of its hyperfine component. |
| `test_conftest_companions.py` | The autouse fixture that puts `stark.COMPANIONS` back, tested with and without the fault. |
| `test_constants.py` | Tests of the physical constants and of the peak-identification cross-check. |
| `test_cooperative.py` | The two-atom two-photon channel, its satellites and its size. |
| `test_coulomb_approx.py` | The Coulomb-approximation radial integrals: the elements they reproduce and the documented range in which they fail. |
| `test_covariance_identity.py` | Numerical check of the identity μ₃ = μ₃(c) + 3 Cov(c, V) for a mixture of Gaussian kernels. |
| `test_coverage.py` | The injection-recovery coverage study (rb5s6s/coverage.py): the collisional estimator is unbiased, and its 95% Student-t bound covers the injected value in at least 95% of the datasets. |
| `test_delta_alpha_5d.py` | The differential polarizability of the 5D state anchored on the value of Hamilton et al., as two scripts use it. |
| `test_density.py` | Tests for the Rb vapor-density model (rb5s6s/density.py). |
| `test_detection.py` | The detection channel is an argument of the caller, and radiation trapping follows it. |
| `test_detection_channel_switch.py` | Both values of the detection-channel option. |
| `test_drive_waist.py` | The focused waist as a function of the drive wavelength. |
| `test_example_synthetic_recovery.py` | The injection-recovery example runs outside the repository and recovers the injected widths. |
| `test_fiber_free_clone.py` | The analysis imports and runs with the fiber modules deleted. |
| `test_fiber_mode.py` | The HE11 mode solution against values that it was not fitted to. |
| `test_fig4_magic_wavelengths.py` | Inputs of Fig. 4: the tabulated magic wavelengths and the zeros of the calculated difference of the polarizabilities. |
| `test_forecast.py` | Checks of the digital twin: generation of traces and forecasting. |
| `test_fringe_tail.py` | The single-block estimator reproduces a direct Monte Carlo at the reference draw, and pooling blocks gives a reproducible third moment. |
| `test_fullmodel.py` | The full model adds terms without changing the default path. |
| `test_fullmodel_volume.py` | The `volume_table` branch of `full_profile`: the joint trajectory-resolved line, with every other output unchanged. |
| `test_gamma_l_identity.py` | The mixed Gaussian and Lorentzian laser kernel: the default changes nothing, and the two limits are exact. |
| `test_global_fit.py` | Closure tests for the hierarchical fit (rb5s6s/global_fit.py). |
| `test_hyperpolarizability.py` | Reference values and regression values for rb5s6s/hyperpolarizability.py. |
| `test_identifiability.py` | The degeneracy stated by the analysis (why the transit width is fixed and sigma_laser is a bound) is present and quantified. |
| `test_identifiability_profile.py` | Consistency checks of the likelihood profile map of the identifiability study. |
| `test_info_criteria.py` | The shared helper for the information criteria. |
| `test_interval_sanity.py` | Each committed interval has a positive width, spans at least one grid step and contains its point estimate. |
| `test_intrascan_drift.py` | Closure test of the ramp method under a drift within one scan. |
| `test_joint_model_switch.py` | Both values of the joint-model option. |
| `test_kernel_validation.py` | Depletion factor of the transit kernel read from the table of the Monte Carlo (rb5s6s/kernel_validation.py). |
| `test_laser_kind_degeneracy.py` | The degeneracy structure of the `laser_kind` option, at both places where the model is assembled. |
| `test_lever_crosscheck.py` | Closure and invariant tests for the cross-check of beta_self over the density range (lever_crosscheck.py). |
| `test_lever_crosscheck_kernel_axis.py` | The third model-form axis reaches the cross-check of beta_self. |
| `test_linefit.py` | Closure tests for the joint condition fit (rb5s6s/linefit.py). |
| `test_lineshape.py` | Closure tests for the line-shape kernels (rb5s6s/lineshape.py). |
| `test_manifest.py` | Integrity tests of the 2025 dataset: the acquisition log and, where the raw traces are present, their checksums. |
| `test_model_compare.py` | Model comparison returns the evidence, and its interpretation is a separate step. |
| `test_model_grid_step.py` | The grid step of the model: the narrowest smooth kernel divided by the steps per kernel, with the shift included under `resolve_shift` and a lower limit. |
| `test_model_potential.py` | The model potential reproduces the tabulated matrix elements and its continuum joins the discrete series at threshold. |
| `test_model_registry.py` | Closure tests for the model-terms registry (rb5s6s/model_registry.py). |
| `test_modelform.py` | Closure tests for the model-form comparison (rb5s6s/modelform.py). |
| `test_moment_coords.py` | Tests for `rb5s6s.moment_coords` (the moment coordinates and their rules). |
| `test_moments.py` | `rb5s6s.moments`: the windowed self-centered moment with its convergence reported and the pedestal removed. |
| `test_morning_ruler.py` | Frequency calibration of the session of 17 July 2025. |
| `test_noise.py` | Closure tests for the noise model (rb5s6s/noise.py). |
| `test_orientation.py` | The latent sweep direction (rb5s6s/orientation.py): the limits of the mixture likelihood and its posterior. Assigning each trace the sign of its own asymmetry creates an asymmetry in symmetric data, and the mixture avoids this. |
| `test_package_surface.py` | The installable package: the exported names are stable, and the loaders name the cause when the repository data are absent. |
| `test_platforms.py` | The platform layer: guided lengths, detection modes, and the rate ceiling. |
| `test_polarizability.py` | Reference values of the polarizability model: static values, the measured tune-out wavelength, the magic wavelengths and the sign at 993 nm. |
| `test_polarizability_sign_divergence.py` | Sign of the differential polarizability at 993 nm and direction of the light shift, with the two readings of the published sign and a check of the definition on the 778 nm line. |
| `test_polarization.py` | The channels that an imperfect polarization opens. |
| `test_qc.py` | Closure tests for the quality-control metrics (rb5s6s/qc.py) and the trace loader. |
| `test_radiation_environment_csv.py` | The two scripts of the radiation environment and the columns of their tables. |
| `test_ramp_side_matches_the_polarizability.py` | The coded side of the light-shift distribution agrees with the sign of the adopted polarizability. |
| `test_ramp_sign_convention.py` | The distribution of light shifts lies on one side of the line, and the package states that side once. |
| `test_ramp_threading.py` | The two axial terms reach the trace generator through one mixture, and the default path is unchanged. |
| `test_ramp_transit.py` | Atoms crossing the beam reproduce the static ramp's mean and excess variance across the adiabaticity range, and the excess variance grows as the square of the shift. |
| `test_rate_model.py` | Tests for rb5s6s.rate_model, the time-resolved sweep-rate overlay. |
| `test_reference_point.py` | The 2025 reference point is read from the committed fit and the assumed waist. |
| `test_repository_guides.py` | The guides of results/, scripts/, tests/ and rb5s6s/ list exactly the files present, and each table names the script that writes it. |
| `test_resolving.py` | Closure tests: inject a known answer, check the module recovers it. |
| `test_ruler.py` | Closure tests for the frequency-ruler core (rb5s6s/ruler.py). |
| `test_saturated_ramp.py` | The saturated shift density: the weak-field limit is the triangular distribution, and the value at one node agrees with the Monte Carlo table. |
| `test_sharing_bic.py` | Closure for the sigma_laser sharing BIC (rb5s6s/sharing_bic.py). |
| `test_stark.py` | Tests for the AC-Stark power-sweep bound (rb5s6s/stark.py). |
| `test_transit_additivity.py` | The guided transit kernel enters the width at second order. |
| `test_transit_kind.py` | The `transit_kind` option in `linefit._shared_profile_grid`, tested for both values. |
| `test_transit_mc.py` | Closure tests for the transit-broadening Monte Carlo (rb5s6s/transit_mc.py). |
| `test_transit_photon_count.py` | The exponent of the transit kernel includes the two-photon count, checked numerically. |
| `test_transit_reference_units.py` | `transit_fwhm_at_T` raises an error when it receives a beam waist in place of a transit width. |
| `test_transit_zero_limit.py` | The limit of zero transit width of `composite_profile`. |
| `test_trim.py` | Closure tests for the residual-tail trimmer (rb5s6s/trim.py) and for the outlier rule within a group of repeats (rb5s6s/qc.py). |
| `test_twin.py` | The digital twin records what the named instrument would record. |
| `test_twin_bloch.py` | The twin's noiseless line equals the full-model line, cached with the inputs that produced it, and the twin adds its noise to it. |
| `test_twin_noise_correlation.py` | The twin injects the measured noise correlation. |
| `test_twin_volume.py` | Tests for `rb5s6s/twin_volume.py`, the traces of the digital twin from the joint per-path line. |
| `test_vanderwaals.py` | Closure tests: the pair coefficients, the impact prefactor and the anchor. |
| `test_volume_line.py` | The joint trajectory-resolved line (rb5s6s/volume_line.py). |
| `test_volume_line_retro.py` | The joint trajectory-resolved line with a returning beam: a matched return reproduces the single-field line. |
| `test_waist_ansatz.py` | The adopted waist band: its center and error, and the calculated clipped-beam waist inside it. |
| `test_waist_scaling.py` | Scan of the beam waist. |
| `test_wing_check.py` | The far-wing check: the committed table and its logic. |
| `test_simulation_fit_check.py` | Consistency check between the digital twin and its fit. A synthetic trace records the settings it was drawn from, the fit rejects settings it does not describe, and no twin script bypasses the check. |
