# Scripts

Each script writes the tables or the figure named in [results/README.md](../results/README.md) and in the README.
A script marked *traces* reads the raw oscilloscope traces, which are not public. The other scripts run from a clone.
The files that begin with an underscore are modules shared by several scripts.

## Reproducing the numbers of the README

```bash
python scripts/run_polarizability_deep.py
```

The run time is about 1 min. The script regenerates `results/polarizability_deep.csv` and prints its rows. The row
`delta_alpha` with the key `at_drive` is the Δα of the README:

```text
  delta_alpha                      at_drive              -1131.8     +- 5.9 a.u.
```

```bash
python scripts/run_polarizability.py
```

The run time is about 1 s. The script regenerates `results/polarizability.csv` and prints the three magic wavelengths:

```text
    magic wavelength:  1203.69 nm (alpha +547 a.u.)  [band 1202.83 .. 1204.51; 0 of 1500 draws left the window]
    magic wavelength:  1287.88 nm (alpha +501 a.u.)  [band 1287.72 .. 1288.04; 0 of 1500 draws left the window]
    magic wavelength:  1339.57 nm (alpha +480 a.u.)  [band 1339.51 .. 1339.63; 0 of 1500 draws left the window]
```

```bash
python scripts/run_campaign_twin_forecast.py
```

The run time is about 1 h on three cores, set by the datasets of 80 traces. The command
`pytest --runslow tests/test_campaign_forecast.py` recomputes the rows of 5 traces in about 2 min. The script
regenerates `results/campaign_twin_forecast.csv` from 200 simulated datasets at each of 5, 20 and 80 traces. The first
row that it prints is the uncertainty of the collisional width at 5 traces:

```text
  gamma_coll_5traces_err               0.01457 MHz
```

`python scripts/make_fig3_identifiability.py` draws Fig. 3 and `python scripts/make_fig4_magic_wavelengths.py` draws
Fig. 4. The tests run in about 5 min on four cores with `pytest -q -n 4` after `pip install pytest-xdist`. On the
computer used for this work each script reproduces its committed table exactly. With other versions of the numerical
libraries the last digits of some cells can differ.

## List of scripts

| Script | Content | Input |
|---|---|---|
| `make_fig1_spectrum.py` | Fig. 1 of the README: one condition of the 2025 data, its fit and its residuals. | traces |
| `make_fig3_identifiability.py` | Fig. 3 of the README: the parameters that each additional measurement would determine. |  |
| `make_fig4_magic_wavelengths.py` | Fig. 4 of the README: the scalar polarizabilities of 5S and 6S between 1050 and 1420 nm, their difference and the three magic wavelengths with their intervals. |  |
| `make_model_terms.py` | Table of the terms of the line model, written from the registry in `rb5s6s/model_registry.py`. |  |
| `run_beta_self.py` | Self-broadening coefficient of each hyperfine line, and the slope of the total linewidth as a function of the density. | traces |
| `run_beta_self_theory.py` | Calculated self-broadening coefficient of the 5S → 6S line with its uncertainty budget. |  |
| `run_beta_self_waist_scan.py` | Self-broadening coefficient at each assumed waist, taken from the table of the joint fit. |  |
| `run_beta_self_width_stress.py` | Sensitivity of the pooled linewidth slope: the sixteen condition widths, the smoothing window, omitted conditions, an offset of the 130 °C widths, the vapor-pressure law and a simulation of a constant line shape with noise. | traces |
| `run_blackbody_channels.py` | Rates of the processes that blackbody radiation drives in the heated cell. |  |
| `run_campaign_twin_forecast.py` | Fit uncertainty of the collisional width for a vapor-cell campaign of 5, 20 and 80 traces, from 200 simulated datasets at each number of traces. |  |
| `run_cavity_scan.py` | Areas of the eight peaks of the digitized cavity-scan record of 12 June 2025, the apex of the ramp and the two ratios of the upward sweep. |  |
| `run_collisional_shift_bound.py` | Upper bound and expected size of the collisional shift of the 5S → 6S line. |  |
| `run_digitizer_scale.py` | Vertical step and range of the oscilloscope, recovered from the recorded voltages. | traces |
| `run_fringe_tail.py` | Change of the skewness of the line caused by the standing-wave fringes. |  |
| `run_global_dataset_fit.py` | Joint fit of all line traces of July 2025 in one likelihood, with one self-broadening coefficient. | traces |
| `run_kernel_identifiability.py` | Correlation of the collisional and laser widths in the fit of one condition, for a Gaussian and a Lorentzian laser line shape. |  |
| `run_kernel_mc.py` | Monte Carlo of atom trajectories through the excitation beam, compared with the line model on a grid of waist, power and temperature. |  |
| `run_linefit.py` | Joint fit of the repeats of each condition recorded with the modulator off, with the measured noise model and the frequency calibration. | traces |
| `run_lorentzian_component.py` | Fits at a fixed transit width with an additional Lorentzian width that is free at each condition. | traces |
| `run_modelform.py` | Comparison of a Voigt profile with a cusped transit-time profile for each line at 70 °C. | traces |
| `run_morning_ruler.py` | Frequency calibration of the session of 17 July 2025 from its own sideband traces. | traces |
| `run_noise.py` | Noise model σ(V) of each condition recorded with the modulator off, and its test on simulated noise. | traces |
| `run_polarizability.py` | Dynamic polarizabilities of 5S and 6S, the differential polarizability at 993 nm and the magic wavelengths of the pair. |  |
| `run_polarizability_deep.py` | Differential polarizability at 993 nm: the sum to 40P, the remainder of the series and the continuum, bounds on the quadrupole and magnetic-dipole contributions, and the propagated uncertainty. |  |
| `run_power_sweep.py` | Width, amplitude and residual skewness of each line at the five powers of the 130 °C series. | traces |
| `run_qc.py` | Quality metrics of every trace of the acquisition log, with the deviation of each trace from the other traces of its condition. | traces |
| `run_quantization_check.py` | Comparison of the quantization step of the digitizer with the analog noise. | traces |
| `run_residual_resampling.py` | Variance and fourth moment of resampled fit residuals compared with Gaussian noise. | traces |
| `run_ruler.py` | Frequency calibration from every block of traces recorded with the modulator on. | traces |
| `run_transit_additivity.py` | Fraction of the transit width of a guided mode that adds to the observed linewidth. |  |
| `run_trapping_channels.py` | Radiation trapping of the fluorescence and the branching of the 6S decay. |  |
| `run_trim_report.py` | Every trimmed interval and every removed trace of the analysis, with the reason. |  |
| `run_waist_scaling.py` | Dependence of each model term on the beam waist. |  |
| `run_wavemeter_reconstruction.py` | Drift of the wavemeter reading on 11 June 2025, digitized from photographs of the screen. |  |
| `run_wing_check.py` | Test for a one-sided wing of the line that grows with the vapor density. | traces |
| `run_zeeman_depletion.py` | Branching of the decay cascade into the undriven ground hyperfine level, computed on the Zeeman sublevels. It needs sympy. |  |
| `simulate_campaign.py` | Simulated traces of a campaign, written as files with the format of the oscilloscope. |  |
| `_ramp_moments.py` | Moments of the light-shift distribution over the collected volume, with a saturated excitation weight. |  |
| `_script_lock.py` | Exclusive lock for a script that writes into `results/`. |  |
| `_sessions.py` | Loaders of the two sessions recorded before the campaign: the evening of 4 July 2025 and the morning of 17 July 2025. | traces |
