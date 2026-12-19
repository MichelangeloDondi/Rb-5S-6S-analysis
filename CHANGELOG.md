# Changelog

## 5.2.0, 18 December 2026

Every result table is written by a script of this repository, and the tables that depend on the beam waist are
recomputed.

- **Waist of the line fits.** In 5.1.1 the tables `linefit_conditions.csv`, `linefit_traces.csv`, `linefit_pulls.csv`,
  `global_dataset_fit.csv` and `beta_self_waist_scan.csv` had been computed at the calculated focus of the clipped
  beam, whereas the text and the other tables gave the assumed waist of 43 µm. They are recomputed at 43 µm. For the
  condition of Fig. 1 the collisional width changes from 0.226 ± 0.013 to 0.252 ± 0.013 MHz, and the total width from
  5.310 ± 0.021 to 5.314 ± 0.021 MHz. The tables that read them are recomputed as well: `beta_self_width_stress.csv`
  (rows of the simulation of a constant line shape), `kernel_identifiability.csv`, `campaign_twin_forecast.csv` and
  `waist_scaling.csv`. The example of Fig. 2 injects widths of 0.25 and 0.57 MHz.
- **Joint fit.** At the assumed waist of 43 µm the self-broadening coefficient is 5.06 kHz per 10¹² cm⁻³, with a 95
  percent interval of 4.85 to 5.29 conditional on the waist. Version 5.1.1 gave 4.30 at the calculated focus. The
  table has no rows for the light-shift coefficient, which the 2025 data do not determine. The scan of the assumed
  waist covers 41, 42, 43, 45, 50 and 56 µm.
- **Scripts of the tables.** The scripts of 17 further tables are added, among them `run_kernel_mc.py`,
  `run_modelform.py`, `run_power_sweep.py`, `run_wing_check.py`, `run_residual_resampling.py` and
  `run_lorentzian_component.py`. Each script writes the `status` column of its table.
  `tests/test_repository_guides.py` checks that the guides list the files present and that each table names its
  script.
- **Removed.** Nine tables that had no script here (a window check of the moments, `kernel_budget`, `kernel_inhomogeneity`,
  `moment_power_map`, `power_time_sign_test`, `prediction_band`, `stark_sweep`, `twin_term_census`, `window_surface`),
  the modules `kernel_gate`, `ladder_gate`, `model_ladder`, `scenario` and `twin_bias` with their tests,
  `scripts/run_stark_joint.py` and `docs/FULL_STUDY_FILES.md`. No test is skipped for an absent file.
- **Forecast table.** `campaign_twin_forecast.csv` also gives the standard deviation of the fitted collisional width
  across the 200 simulated datasets. It is 78 to 89 percent of the uncertainty that the fit reports. The simulated
  line is that of Fig. 1, and the column `arm` is removed.
- **Monte Carlo of the line model.** The nodes of `kernel_mc.csv` lie on a grid of round waists from 41 to 58 µm.
- **Drawings of the apparatus.** In `figures/optical_path.svg` the returning beam follows the forward path through the
  lens and the power meter. The schematic in `docs/apparatus/` marks the scan ramp as not saved and the waist as
  assumed.
- **Fig. 3.** The light-shift column reads "not identified" for the 2025 data, which contain no measurement of the
  light shift.
- **Acquisition log.** The exclusion reasons and the notes on the drive power in `data_raw/MANIFEST.csv` are
  rewritten. No other cell of the log changes.
- **Simulation interface.** A simulated trace now records its settings in the attribute `simulation`, and the
  functions are `build_simulated_trace`, `check_simulation_fit`, `fit_simulated` and `fit_simulated_beta`, with the
  class `SimulatedTrace` and the exception `SimulationFitterMismatch`. One test listed its sources with `git ls-files`
  and failed in a tree without a git directory. It now reads the folders.
- **Reference condition.** `rb5s6s.reference_point` reads the line of Fig. 1 (⁸⁵Rb F = 3 → F′ = 3, 130 °C, 225 mW). It
  read the F = 2 line before, while the forecast script named the F = 3 line.
- **Tests.** Six assertions that could not fail now check the wording of the messages they concern.
- **Quantization table.** The growth of the baseline noise with power is computed for each line, and the summary is
  one boolean row.
- **Printed output.** The output of `run_polarizability.py` and of the example is reworded, and the README quotes it
  as printed.
- **Names.** American spelling in file names and identifiers (`fiber.py`, `polarization.py`, `digitizer_scale.csv`,
  `quantization.csv`). The figures are numbered as in the README (`fig1_spectrum.png` to
  `fig4_magic_wavelengths.png`). `kernel_k3.csv` is now `lorentzian_component.csv` and `waist_ladder.csv` is now
  `waist_scaling.csv`. Renamed columns: `headline` to `single_line` in `beta_self_probe.csv`, `beta_m1_law` to
  `beta_measured_law` in `noise_law_swap.csv`, `tau_carried` to `tau_noise_model` in `linefit_conditions.csv`. The
  separable line is selected with `model="separable"`, the name of the option for every fitter and generator, and its
  validity check is `fullmodel.separability_check`. In the registry of model terms the state `todo` is now
  `not_implemented`. The constant `TRANSIT_FWHM_PLACEHOLDER_MHZ` is now `TRANSIT_FWHM_ASSUMED_MHZ`.
- **Notes of the tables.** The notes of `beta_self_theory.csv`, `beta_self_probe.csv`, `polarizability_deep.csv`,
  `wavemeter_reconstruction.csv`, `morning_ruler.csv`, `quantization.csv`, `digitizer_scale.csv` and the tables of the
  line fits are rewritten. The numerical cells of these tables are unchanged, except for the line fits.

## 5.1.1, 18 December 2026

- The comparison with the published light shift of Orson et al. (2021) in `docs/METHODS.md`, the README and
  `docs/wiki/ac-stark-shift.md`, with the isotope shift and the pressure shift of that paper and with Ayachitula et
  al. (2024).

## 5.0.1 to 5.1.0, 10 to 18 December 2026

- The trajectory-resolved line model, the digital twin with the measured noise model and the injection-recovery
  example.
- The differential polarizability at 993 nm from a sum over states, the magic wavelengths of the 5S and 6S pair and
  the section on the sign of the differential polarizability.
- The forecast of the vapor-cell campaign from 200 simulated datasets at each of 5, 20 and 80 traces.
- The experimental design for the next campaign (`docs/CAMPAIGN.md`), the sensitivity of the linewidth slope
  (`results/beta_self_width_stress.csv`) and the concept pages in `docs/wiki/`.
