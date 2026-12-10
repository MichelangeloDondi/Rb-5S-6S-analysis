# The digital twin

This page answers how to learn what an experiment would measure, and how precisely, before it is run.

## Definition

A digital twin is the forward model of a measurement run to generate data, which are then fitted with the same
machinery that real data meet.

1. State the truth: the widths, the light shift, the populations, every term the physics contains.
2. State the design: power, temperature, span, samples per trace, repeats, vertical range, and the noise the detector
   produces.
3. Generate the traces that the apparatus would record under that truth.
4. Fit them with the production fitter, unchanged.
5. Read the achievable uncertainties, the correlations between parameters and the rate of false detections, then change
   the design and repeat.

Steps 1 to 4 are an [injection-recovery test](injection-recovery.md). Step 5 makes it a twin: the object under study is
no longer the analysis but the experiment.

## The problem it addresses

A measurement is designed by choosing among options that all sound reasonable: more power, a wider span, more repeats,
a hotter cell, a tighter focus. Each can be defended by a scaling argument, and such arguments are often wrong. What
matters is the uncertainty of a parameter after a fit in which other parameters are also free, not the signal-to-noise
ratio of one trace. A twin replaces the argument with a computation at the design in question.

A twin also makes a projection falsifiable: a claimed gain is backed by the simulation that produced it, or not at all.

## The first number to read is a correlation

When two parameters are correlated at $\rho$ in a fit, fixing one of them by an independent measurement reduces the
variance of the other to $(1-\rho^2)$ of its joint value. Its uncertainty falls by the factor $\sqrt{1-\rho^2}$, which is
set by $\rho$ alone and not by the number of traces.

If $|\rho|$ is small, more data is the better investment. If $|\rho|$ is close to one, more data barely separates the
pair, and an external constraint is worth a large factor. A design study that reports only uncertainties always shows
an improvement, because more data always shrinks an error bar, and it never shows that a pair stays degenerate.
[`forecast.external_constraint_gain`](../../rb5s6s/forecast.py) returns the factor, and
[identifiability](identifiability.md) applies it to the widths of this line.

## How this repository builds it

**The line.** Each atom crosses the focused beam on its own path, and both its excitation and its light shift follow the
intensity along that path ([methods](../METHODS.md#the-line-model)). [`twin_volume.py`](../../rb5s6s/twin_volume.py)
draws synthetic traces from an atom-sampled version of this line, so that the fitter, which uses a tabulated form, meets
a world built independently of its own construction. [`forecast.py`](../../rb5s6s/forecast.py) holds the generators
`synthetic_traces` and `build_world_trace`, and `forecast_precision`, which repeats generation and fit and returns the
median uncertainties at a design.

**The noise.** Each sample carries noise from the law $\sigma(V)^2 = a^2 + bV + cV^2$, measured on each condition of the
2025 traces, with the correlation time of the fit residuals ([`noise.py`](../../rb5s6s/noise.py)). The traces can be
quantized as the digitizer did ([methods](../METHODS.md#the-digital-twin)).

**The instrument.** [`instruments.py`](../../rb5s6s/instruments.py) describes each oscilloscope by its record length,
its effective bits in each resolution mode and its channel count. Asking for a record longer than an instrument stores
raises an error, because a design that cannot be run should not pass in a twin. The resolution modes are kept apart. A
disjoint boxcar average leaves neighboring samples independent, while a finite-impulse-response filter across stored
samples correlates them, and an analysis would later read that correlation as physics.

**The bookkeeping.** Each synthetic trace carries the settings it was drawn at, and the twin's fitter refuses a trace
whose settings it does not describe unless the mismatch is declared with a reason
([`forecast.check_world_fit`](../../rb5s6s/forecast.py)). [`results/twin_term_census.csv`](../../results/twin_term_census.csv)
lists every term of the forward model and whether the twin and the fitter each carry it.

## A worked example

[`examples/synthetic_recovery.py`](../../examples/synthetic_recovery.py) draws five repeats of one 2025 condition, at
130 °C and 225 mW, from the line built atom by atom with that condition's noise law, and fits the same line to them.
Over twelve sets the fitted collisional and laser widths scatter about the truth as their standard errors predict, with
rms pulls of 0.90 and 1.06 at a mean reduced χ² of 1.03 ([README](../../README.md#what-is-here)). The twin knows the waist, which
was not measured in 2025, so this shows that the method works, not that the 2025 data determine both widths.

![A synthetic repeat of the line built atom by atom, its fit and its residuals in units of the bench noise law](../../figures/twin_recovery.png)

**Fig. 1.** One synthetic repeat from the example, the same line fitted to it, and the residuals in units of the
bench's noise law.

## Limits

**A twin never validates the physics it was given.** It draws data from a model and fits them with the same model, so
agreement shows that the code is consistent with itself, not that the model describes the atoms. The model is tested
against real data by other means: residual structure, nested model comparison, and residual statistics compared between
real and synthetic traces.

**A twin cannot see a systematic that nobody modeled.** A world builder and an estimator that share an omission recover
what they inject, whatever the omitted term does to real data.

**A twin's noise is only as good as its noise law.** Independent Gaussian samples are optimistic, and a forecast made
under them is a lower bound on the uncertainty. The residuals of the 2025 fits have heavier tails than a Gaussian, so a
twin that draws Gaussian samples understates the scatter of the higher moments of the line
([`results/residual_resampling.csv`](../../results/residual_resampling.csv)). Noise resampled in blocks from the measured
residuals carries their tails and their correlation into the twin.

**A twin reports what its fitter can do.** Another estimator might extract more, so a forecast describes the pipeline
that will analyze the data, not an information bound. And a twin adds no information to the data: it cannot make a
dataset sensitive to an effect that none of its channels couple to.

## Failure modes

- **Running only the injected world.** Detecting an injected effect shows that a design responds to a signal, not that
  it stays quiet without one. A null world runs beside every injected one, and both are reported.
- **Letting the twin read the committed results.** A twin that loads the analysis output and agrees with it proves
  nothing. Its constants are its own, each with a source.
- **Layers that cannot be switched off.** If depletion, saturation and the light shift are welded together, nobody can
  find what each contributes, and a wrong layer hides inside a right total.
- **A twin that cannot contradict its author.** Each layer is a claim with a source, and the twin prints a verdict per
  claim, including the claims that fail.

## Further reading

- [Injection-recovery testing](injection-recovery.md), the closure test a twin extends.
- [Identifiability](identifiability.md), the property a twin is most useful for reporting.
- The twin's method as a general package for any fitted model:
  twinfit, [doi:10.5281/zenodo.24731495](https://doi.org/10.5281/zenodo.24731495).
