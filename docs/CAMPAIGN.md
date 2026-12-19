# Experimental design for the next rubidium 5S → 6S campaign

[Experiment and results](../README.md) · [2025 apparatus](APPARATUS.md) · [Line model](METHODS.md) · [Digital twin](wiki/the-digital-twin.md)

## Measurement objective

I developed the digital twin to plan the next measurement campaign. The proposed experiment combines an independent measurement of the beam waist with a frequency reference recorded during each scan. The aim is to separate density broadening from transit broadening and laser noise.

## Acquisition constraints from the 4 July 2025 session

On 4 July 2025 the LeCroy recorded 50 traces of 500,001 samples each at 10 µs intervals. The session covered all four hyperfine components across separate records. The absence of a simultaneous modulation comb and an independent record of the piezo amplitude left the frequency scale uncertain. The same temporal width could reflect either a slower scan or a broader line. The [apparatus record](APPARATUS.md) documents the trigger timing. These files are not in this repository.

The proposed campaign combines the demonstrated record depth with repeated sweeps of all four components in each acquisition. Each record should store the piezo amplitude and offset and the trigger time. It should also store the optical power and the modulation settings.

## Optical mode and frequency calibration

| Proposed change | Observable and control |
|---|---|
| Place a single-mode fiber after the electro-optic modulator and collimate its output before focusing into the vapor cell. | Measure the output profile, transmitted power and waist at the cell. Repeat the waist measurement after realignment. Spatial filtering alone does not determine the intensity seen by the atoms. |
| Acquire repeated triangular sweeps across all four hyperfine components in one record of approximately 500,000 samples at fixed vertical gain. | Save the fluorescence and the scan ramp on a common time base. Compare peak areas and relative amplitudes within each sweep. Repeat whole records to estimate variation between acquisitions. |
| Calibrate forward and reverse sweeps separately. | Use known hyperfine intervals for the large frequency span and electro-optic sidebands for the local scale. Compare the two frequency maps at each peak to quantify hysteresis. |
| Record a sequence of sweeps at fixed settings before changing power or temperature. | Estimate slow drift from successive line centers and short-term jitter from the remaining scatter. Retain the acquisition order and estimate correlations within each record. |

The distinction between frequency axes matters. For degenerate two-photon excitation, a change in laser frequency produces twice that change in the two-photon detuning. The 12.5 MHz modulation used in 2025 produced replicas spaced by 6.25 MHz on the laser-frequency axis. Use the transition intervals appropriate to each isotope and propagate their uncertainties. Reserve independent intervals or sweeps to check the calibration. A line center used to constrain the frequency map cannot serve as an independent measurement of that same interval.

For the sideband assignment, derive the modulation orders from the spacings and from the expected tooth heights at the measured modulation depth. At the 2025 depth no second-order tooth exceeds a first-order one, while the carrier height varied from 0.36 to 1.19 times a first-order tooth. Ranking the three strongest teeth alone can therefore accept a misnumbered comb. The [frequency calibration tests](../tests/test_ruler.py) include this failure mode.

## Sampling and resolution

For a uniform sweep spanning B in laser frequency, with N samples per monotonic pass, the nominal frequency step is B/(N − 1). The 500,000 samples cover the entire record. Multiple sweeps, turning points and time outside the fitting range reduce N. Before fixing the sweep rate, compare the samples per linewidth and per sideband spacing with the measured detector response. Compare the fitted widths at two sweep rates. Test for clipping and for changes in peak ratios with detector gain.

### Sampling budget for a triangular scan

Three complete triangles give six passes per record. For illustration, a 6 GHz span **on the two-photon frequency axis** corresponds to a 3 GHz laser scan. With 500,000 sampling intervals distributed uniformly over six passes, the nominal step is 72 kHz on the two-photon axis. A 5.4 MHz line then spans about 75 intervals. At 10 µs per interval the line crossing takes about 0.75 ms. The detector bandwidth and temporal correlations determine how many independent samples this provides.

Fit each direction separately before combining it with the other direction. Compare records with the modulator drive on and off to quantify the influence of the sidebands on peak areas. Retain narrow scans of individual lines for a resolution check. If the required span is 6 GHz **on the laser axis**, the same sample budget gives only about 38 intervals across that linewidth.

## Power-dependent residuals in the 2025 spectra

An exploratory [Twinfit analysis of the measured spectra](https://github.com/MichelangeloDondi/twinfit/blob/main/twinfit/RUBIDIUM.md) found a power dependence in the line wings. A simulation with a different effective Gaussian width for each condition also produced a power-dependent residual when the fit assumed a common width. This ambiguity motivates three controls.

- Randomize the power sequence and repeat a reference setting to estimate drift independently of power.
- Record a synchronous frequency reference to test for scan-dependent laser noise.
- Repeat the power series at a second measured waist. Compare the signed residuals on opposite sides of the line and the fitted peak areas at fixed power and at matched peak intensity.

A signed asymmetry can constrain a light-shift model. Symmetric changes in the wings can constrain broadening. Neither pattern by itself identifies a mechanism. Test the competing models on a separate sequence of sweeps.

## Simulated uncertainty and parameter correlation

The [forecast table](../results/campaign_twin_forecast.csv) summarizes 200 simulated datasets at each trace count and is written by [`run_campaign_twin_forecast.py`](../scripts/run_campaign_twin_forecast.py). Each simulated trace has 2000 samples over 120 MHz and a noise of 0.4% of the peak per sample. The errors below are medians of the standard errors reported by the fit. The scatter is the standard deviation of the fitted collisional width across the 200 datasets.

| Traces | Collisional width error (kHz) | Scatter of the fitted collisional width (kHz) | Residual Gaussian width error (kHz) | Width correlation |
|---:|---:|---:|---:|---:|
| 5 | 14.57 | 11.34 | 71.98 | −0.9348 |
| 20 | 7.28 | 6.12 | 35.97 | −0.9348 |
| 80 | 3.64 | 3.25 | 18.02 | −0.9348 |

The scatter is 78 to 89% of the reported error, so the reported error does not understate the scatter. The error falls approximately as the inverse square root of the trace count, while the correlation of the two widths stays the same. The campaign therefore varies the experimental conditions and measures the laser linewidth independently.

## Proposed schedules

The schedules below assume eight laboratory days for the vapor cell. The three campaign durations below are alternatives for allocating time around that sequence. Access to the apparatus and the settling time of the temperature determine the available laboratory days.

| Laboratory days | Measurements | Analysis objective |
|---|---|---|
| 1 | Characterize the lock, beam waist, reflected power and frequency scale. | Establish calibration uncertainties and select the scan protocol. |
| 2 and 3 | Run the temperature series in ascending and descending order. Interleave reference spectra. | Estimate the density dependence of the width and test for drift or incomplete thermal equilibration. |
| 4 and 5 | Randomize the power sequence. Repeat at a second waist and vary the modulation depth. | Compare changes in the line center, width and asymmetry with the intensity model. |
| 6 and 7 | Compare low-power spectra at two waists. Check an intermediate focus and wavemeter linearity. | Test transit broadening and the frequency calibration. |
| 8 | Repeat acquisitions that failed the calibration checks. | Estimate repeatability independently of the initial measurements. |

**One week.** Prioritize calibration and the temperature series. Add the first power series if time permits. The shorter schedule may leave the waist dependence unresolved.

**Two weeks.** Target the eight-day cell protocol, including the second focus and independent checks of scan direction and line shape.

**One month.** Repeat the sequence after independent realignments. Reserve a complete dataset for validation and repeat linewidth measurements across days. Estimate the variance between sessions separately from the variance between sweeps.

## Full-campaign simulation protocol

1. Measure the acquisition time per record, temperature settling time, alignment overhead and fraction of unusable traces. Deduct calibration and setup time from each schedule.
2. Generate timestamped synthetic records for every planned setting. Include the scan direction and the nonlinearity of the frequency axis. Include also a drift common to all records, the detector noise and the uncertainty of the waist. Fit the records with the analysis intended for the experiment.
3. For each schedule, compare recovered parameters with their simulated inputs. Report the bias, the interval coverage and the uncertainty of each parameter. Report also the parameter correlations and the fraction of failed fits. Repeat with plausible errors in the line model.
4. Allocate additional time to measurements that reduce the dominant uncertainty. Keep a separate set of traces for testing the selected model.

The [trace generator](../scripts/simulate_campaign.py) and [recovery example](../examples/synthetic_recovery.py) implement parts of this analysis.
