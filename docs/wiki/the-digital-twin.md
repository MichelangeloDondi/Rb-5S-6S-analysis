# Digital twin of the measurement

[Experimental design for the next campaign](../CAMPAIGN.md)

## Forward simulation and parameter recovery

The digital twin generates spectra under specified optical and detector conditions. The analysis uses the same fitting procedure for simulated and measured traces.

1. Choose the linewidths, light shift and populations.
2. Specify the optical and thermal conditions (power and cell temperature) and the acquisition (scan span, sampling interval and detector noise).
3. Simulate the recorded traces and fit them with the proposed analysis.
4. Compare the estimates with the input parameters. Repeat over noise realizations to estimate bias, uncertainty and interval coverage.

## Correlation between fitted widths

In a local Gaussian approximation, an exact independent constraint on one width reduces the standard error of the other to a fraction √(1 − ρ²) of its joint value. Here ρ is their fitted correlation. A measurement with finite uncertainty provides a smaller reduction.

At ρ = −0.9348, the conditional error is about 36% of the joint error. Additional independent traces can improve precision even if the correlation stays high. The [campaign forecast](../CAMPAIGN.md) compares these two approaches.

## Simulation and detector response

The line. Each atom crosses the focused beam on a straight path, and both its excitation and its light shift follow the
intensity along that path ([methods](../METHODS.md#trajectory-resolved-line-shape)). [`twin_volume.py`](../../rb5s6s/twin_volume.py)
draws synthetic traces from an atom-sampled version of this line. The fit uses a tabulated form, so it is tested on traces generated independently of that form. The module [`forecast.py`](../../rb5s6s/forecast.py) holds the generators `synthetic_traces` and `build_simulated_trace`. It also holds `forecast_precision`, which repeats generation and fit and returns the median uncertainties at a design.

The noise. Each sample has noise drawn from the noise model $\sigma(V)^2 = a^2 + bV + cV^2$, measured on each condition of the
2025 traces, with the correlation time of the fit residuals ([`noise.py`](../../rb5s6s/noise.py)). The traces can be
quantized as the digitizer did ([methods](../METHODS.md#digital-twin-of-the-measurement)).

The instrument. [`instruments.py`](../../rb5s6s/instruments.py) describes each oscilloscope by its record length,
its effective bits in each resolution mode and its channel count. Asking for a record longer than an instrument stores
raises an error, because a design that cannot be run should not pass in a twin. The resolution modes are kept apart. A
disjoint boxcar average leaves neighboring samples independent, while a finite-impulse-response filter across stored
samples correlates them, and an analysis would later read that correlation as physics.

The bookkeeping. Each synthetic trace records the settings it was drawn at. The fit of the twin rejects a trace whose settings it does not describe, unless the mismatch is declared with a reason
([`forecast.check_simulation_fit`](../../rb5s6s/forecast.py)). The table [`results/model_terms.csv`](../../results/model_terms.csv) lists every term of the forward model and whether the fit, the twin and the Monte Carlo of atom trajectories each include it.

## Synthetic width recovery

[`examples/synthetic_recovery.py`](../../examples/synthetic_recovery.py) draws five repeats of one 2025 condition (130 °C and 225 mW) from the trajectory-resolved line with the noise model of that condition. It fits the same line model to them.
Over twelve sets the fitted collisional and laser widths scatter about the injected values as their standard errors predict, with
rms pulls of 0.87 and 1.04 at a mean reduced χ² of 1.025 ([README](../../README.md#trajectory-resolved-line-model-and-digital-twin)). The twin assumes the waist, which was not measured in 2025, so the example demonstrates the method.

![A simulated repeat of the trajectory-resolved line, its fit and its residuals normalized by the measured noise](../../figures/fig2_twin_recovery.png)

**Fig. 1.** One synthetic repeat from the example, the same line fitted to it, and the residuals normalized by the
noise measured on the bench.

## Limitations

A twin does not validate the physics it was given. It draws data from a model and fits them with the same model, so agreement shows that the code is consistent with itself. The model is tested
against real data by other means: residual structure, nested model comparison, and residual statistics compared between
real and synthetic traces.

A twin cannot see a systematic that nobody modeled. A trace generator and an estimator that share an omission recover
what they inject, whatever the omitted term does to real data.

A twin's noise is only as good as its noise model. Independent Gaussian samples are optimistic, and a forecast made
under them is a lower bound on the uncertainty. The wing residuals of the 2025 traces have heavier tails than a Gaussian, so
Gaussian samples understate the scatter of the sample variance and of the fourth moment of the noise
([`results/residual_resampling.csv`](../../results/residual_resampling.csv)). Noise resampled in blocks from the measured
residuals carries their tails and their correlation into the twin.

Estimator dependence. Another estimator might extract more, so a forecast describes the pipeline that will analyze the data. A twin also adds no information to the data. It cannot make a
dataset sensitive to an effect that none of its channels couple to.

## Failure modes

- Running only the injected scenario. Detecting an injected effect shows that a design responds to a signal. A run without the effect shows that it stays quiet. A null scenario runs beside every injected one, and both are reported.
- Letting the twin read the committed results. A twin that loads the analysis output and agrees with it proves
  nothing. Its constants are its own, each with a source.
- Layers that cannot be switched off. If the twin cannot switch off depletion, saturation and the light shift one at a time, the contribution of each cannot be isolated. An error in one layer can then hide in a correct total.
- A twin that cannot contradict its author. Each layer states its source, and the twin reports the outcome of
  each check, including the failed ones.

## Further reading

- [Injection-recovery testing](injection-recovery.md), the closure test a twin extends.
- [Identifiability](identifiability.md), the property a twin is most useful for reporting.
- The twin's method as a general package for any fitted model:
  twinfit, [doi:10.5281/zenodo.24731495](https://doi.org/10.5281/zenodo.24731495).
