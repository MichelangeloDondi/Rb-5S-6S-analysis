# Result tables

Each table is written by one script of [`scripts/`](../scripts/README.md). Running the script writes the table again, and
the environment variable `RB5S6S_RESULTS_DIR` redirects the output to another directory. The input column names what
the script reads: the raw oscilloscope traces, which are not public ([data_raw/README.md](../data_raw/README.md)),
other tables of this directory, or nothing.

Most tables have a `status` column with the following values.

| Status | Meaning |
|---|---|
| `MEASURED` | value with an uncertainty, obtained from the data |
| `CALCULATED` | value computed from atomic theory and published data, with a propagated uncertainty |
| `BOUND` | one-sided limit |
| `NULL` | test for an effect that was not detected, at the stated sensitivity |
| `PRELIM` | fit result conditional on an input that the data do not determine, such as the beam waist |
| `CALIB` | instrument calibration |
| `ENVELOPE` | order-of-magnitude estimate, or a value at an assumed waist |
| `DIAGNOSTIC` | consistency check, count or auxiliary quantity |

The fits assume a beam waist of 43 ± 1 µm. The calculated focus of the beam clipped by the 3 mm aperture of the
modulator has a waist of about 42 µm. No beam profile was measured.

## Line fits and frequency calibration

| Table | Content | Script | Input |
|---|---|---|---|
| `qc_metrics.csv` | baseline, noise, height, position and width of every trace of the acquisition log, with its deviation from the other traces of its condition | `run_qc.py` | traces |
| `trim_report.csv` | every trimmed interval and every removed trace, with the reason | `run_trim_report.py` | tables |
| `noise_model.csv` | noise model σ(V) of each condition and the correlation time of its noise | `run_noise.py` | traces |
| `ruler_traces.csv` | fit of the sideband comb in each calibration trace | `run_ruler.py` | traces, tables |
| `ruler_blocks.csv` | sweep rate of each block of calibration traces | `run_ruler.py` | traces, tables |
| `ruler_nlmap.csv` | relative sweep rate as a function of the position in the sweep | `run_ruler.py` | traces, tables |
| `ruler_rate_model.csv` | sweep rate of each session and peak as a function of time | `run_ruler.py` | traces, tables |
| `ruler_campaign.csv` | sweep rate of the campaign and its uncertainty | `run_ruler.py` | traces, tables |
| `morning_ruler.csv` | frequency calibration of the session of 17 July 2025 from its own sideband traces | `run_morning_ruler.py` | traces, tables |
| `linefit_conditions.csv` | joint fit of the repeats of each of the 32 conditions: collisional width, laser width and total width | `run_linefit.py` | traces, tables |
| `linefit_traces.csv` | fits of the single traces of each condition | `run_linefit.py` | traces, tables |
| `linefit_pulls.csv` | scatter of the single-trace fits relative to their standard errors | `run_linefit.py` | traces, tables |
| `power_sweep.csv` | width, amplitude and residual skewness of each line at the five powers of the 130 °C series | `run_power_sweep.py` | traces, tables |
| `modelform.csv` | comparison of a Voigt profile with a cusped transit-time profile for each line at 70 °C | `run_modelform.py` | traces, tables |
| `wing_check.csv` | test for a one-sided wing of the line that grows with the vapor density | `run_wing_check.py` | traces, tables |
| `lorentzian_component.csv` | fits at a fixed transit width with an additional Lorentzian width that is free at each condition | `run_lorentzian_component.py` | traces, tables |
| `kernel_identifiability.csv` | correlation of the collisional and laser widths in the fit of one condition, for a Gaussian and a Lorentzian laser line shape | `run_kernel_identifiability.py` | tables |

In `linefit_conditions.csv` the fit separates the collisional width from the laser width only at high signal. In five of
the 32 conditions, at 25 mW or at 70 and 90 °C, the fitted laser width is zero within the resolution of the fit, and the
column `sigma_laser_edge` is `True`. The uncertainty that the curvature matrix returns for a width at this edge has no
meaning. In these rows the uncertainty of the total width is computed from the collisional width alone. The columns
`gamma_coll_at_bound` and `sigma_laser_at_bound` are `True` when a width equals its lower bound of zero, and
`noise_floor_limited` is `True` when the reduced χ² is below 0.8.

The cells of all tables hold the full precision of the computation. The README and the methods quote rounded values
with two significant digits of the uncertainty.

## Self-broadening

| Table | Content | Script | Input |
|---|---|---|---|
| `beta_self_theory.csv` | calculated self-broadening coefficient of the 5S → 6S line with its uncertainty budget | `run_beta_self_theory.py` | none |
| `beta_self.csv` | self-broadening coefficient of each hyperfine line from the fits of its conditions | `run_beta_self.py` | traces, tables |
| `noise_law_swap.csv` | the same coefficient with uniform weights in place of the measured noise model | `run_beta_self.py` | traces, tables |
| `beta_self_probe.csv` | slope of the total linewidth as a function of the density, for each line and pooled | `run_beta_self.py` | traces, tables |
| `beta_self_pooled_inputs.csv` | the sixteen condition widths of the pooled slope | `run_beta_self_width_stress.py` | traces, tables |
| `beta_self_width_stress.csv` | sensitivity of the pooled slope to the analysis choices | `run_beta_self_width_stress.py` | traces, tables |
| `global_dataset_fit.csv` | joint fit of all line traces of July 2025 with one self-broadening coefficient | `run_global_dataset_fit.py` | traces, tables |
| `beta_self_waist_scan.csv` | self-broadening coefficient of the joint fit at each assumed waist | `run_beta_self_waist_scan.py` | tables |
| `collisional_shift_bound.csv` | upper bound on the collisional shift of the line at each temperature | `run_collisional_shift_bound.py` | none |

In `beta_self_probe.csv` the column `single_line` is `yes` for the four rows of the single lines and `no` for the pooled
rows. All rows have the status `BOUND`, which refers to the one-sided upper value of each slope. The README quotes the
pooled slope with the standard error `syst_err`, estimated from the scatter of the widths about the line. The column
`formal_err` holds the smaller error propagated from the uncertainties of the widths. The slope, its standard error and
its upper value follow from `beta_self_pooled_inputs.csv`, as `tests/test_beta_self_width_stress.py` checks.

## Line model and its validation

| Table | Content | Script | Input |
|---|---|---|---|
| `model_terms.csv` | the terms of the line model and whether the fit, the simulation and the Monte Carlo include each of them | `make_model_terms.py` | none |
| `kernel_mc.csv` | Monte Carlo of atom trajectories through the beam, compared with the line model at each point of a grid of waist, power and temperature | `run_kernel_mc.py` | tables |
| `waist_scaling.csv` | dependence of each model term on the beam waist | `run_waist_scaling.py` | tables |
| `fringe_tail.csv` | change of the skewness of the line caused by the standing-wave fringes | `run_fringe_tail.py` | none |
| `transit_additivity.csv` | fraction of the transit width of a guided mode that adds to the observed width | `run_transit_additivity.py` | tables |
| `residual_resampling.csv` | variance and fourth moment of resampled fit residuals compared with Gaussian noise | `run_residual_resampling.py` | traces |
| `campaign_twin_forecast.csv` | fit uncertainty of the collisional and laser widths in simulated datasets of 5, 20 and 80 traces | `run_campaign_twin_forecast.py` | tables |

Each node of `kernel_mc.csv` is one set of waist, temperature and power, at M² = 1 and a retro-reflection ratio of 0.94.
The column `verdict` is `PASS` when the nine comparisons of the node lie within the tolerances of
[`rb5s6s/kernel_validation.py`](../rb5s6s/kernel_validation.py). A tolerance is the largest difference between the Monte
Carlo and the line model that is accepted before the model is used at a node. The eight nodes at 500 mW exceed one
tolerance and have the verdict `FAIL`: their line with depletion differs from the form used in the fit by 0.0021 to
0.0024 of the peak height, against a tolerance of 0.002. The 2025 data were recorded between 25 and 270 mW, where every
node passes.

## Atomic calculations

| Table | Content | Script | Input |
|---|---|---|---|
| `polarizability.csv` | dynamic polarizabilities of 5S and 6S and the magic wavelengths of the pair | `run_polarizability.py` | none |
| `polarizability_deep.csv` | differential polarizability at 993 nm, summed to 40P with the remainder, the continuum and the uncertainty of each contribution | `run_polarizability_deep.py` | none |
| `blackbody_channels.csv` | rates of the processes that blackbody radiation drives in the heated cell | `run_blackbody_channels.py` | tables |
| `trapping_channels.csv` | radiation trapping of the fluorescence and the branching of the 6S decay | `run_trapping_channels.py` | none |
| `cascade_branching.csv` | branching of the decay cascade into the undriven ground hyperfine level, computed on the Zeeman sublevels | `run_zeeman_depletion.py` | none |

## Instrument records

| Table | Content | Script | Input |
|---|---|---|---|
| `digitizer_scale.csv` | vertical step and range of the oscilloscope, recovered from the recorded voltages | `run_digitizer_scale.py` | traces |
| `quantization.csv` | quantization step of the digitizer compared with the analog noise | `run_quantization_check.py` | traces, tables |
| `cavity_scan_integrals.csv` | areas of the four peaks in the cavity-scan record of 12 June 2025 | `run_cavity_scan.py` | [digitized record](../docs/apparatus/README.md) |
| `wavemeter_reconstruction.csv` | drift of the wavemeter reading on 11 June 2025, digitized from a photograph of the screen | `run_wavemeter_reconstruction.py` | [photographs](../docs/apparatus/README.md) |
