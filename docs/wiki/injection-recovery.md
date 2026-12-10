# Injection-recovery testing

This page answers whether an analysis can recover a truth it was given in advance, and what passing that test proves.

## Definition

Choose true parameter values $\theta_\mathrm{true}$, generate synthetic data from them with realistic noise, run the
entire analysis unchanged, and compare the estimate $\hat\theta$ with the truth. Repeat with independent noise. Three
diagnostics come out of it.

- **The bias**, the mean of $\hat\theta - \theta_\mathrm{true}$, says whether the estimator misses systematically.
- **The coverage**, the fraction of realizations whose quoted interval contains the truth, should equal the nominal
  confidence level. Coverage below nominal means the error bars are too small, and coverage above nominal means they
  are inflated. Both are failures for an interval. For a one-sided bound only the first invalidates it, and the second
  makes it loose.
- **The pull**, $(\hat\theta - \theta_\mathrm{true})/\sigma$ with $\sigma$ the quoted error, should follow a standard
  normal distribution. An rms pull above one means the uncertainties are understated, and an rms pull below one means
  they are overstated.

The test must run the actual analysis, with its windows, weights, starting values and automated cuts. A test of a
simplified pipeline validates the simplification.

## The problem it addresses

Every analysis assumes that its estimator is unbiased and that its error bars are right. An injection-recovery test
checks both at the cost of computer time. It is also the only practical way to calibrate a bound, since a bound means
what its coverage says it means.

## What it validates and what it cannot

Recovering an injected truth validates the implementation under the simulated model: the estimator is unbiased, the
optimizer converges, the intervals cover and the degeneracies behave as expected. It does not validate the model. The
test cannot ask whether the line shape is right, whether a mechanism is missing or whether the real noise resembles the
simulated law, because one set of assumptions both generated and analyzed the data.

The sharpest case is a shared omission. If the world builder and the estimator both lack a term, the test recovers what
it injected to any precision, and the same estimator misses on real data, where the term is present. Nothing inside the
test can see this. It is found by reading the world builder against the derivation of each term. In this repository
[`results/twin_term_census.csv`](../../results/twin_term_census.csv) lists every term of the forward model and whether the
twin and the fitter each carry it. One of the twin's generators draws its lines from an atom-sampled construction that
the fitter does not use ([`twin_volume.py`](../../rb5s6s/twin_volume.py)).

Evidence that the model is right needs other tests. They are a nested model comparison that lets the data reject a
component, a noise law measured on the data, and residual audits that look for structure no fitted component absorbs.

## The noise ladder

A test is climbed in order of noise: first on noiseless synthetic traces, then at a fraction of the measured noise law,
then at the law itself, and only then on real traces. [`ladder_gate.py`](../../rb5s6s/ladder_gate.py) holds the rungs,
noiseless, 0.3 times the law and the law, and refuses to open the real traces of an analysis until each rung has been
recorded as passed.

The noiseless rung does two jobs. A failure there is arithmetic or a convention, and nothing further is worth running.
It also separates two results that look alike on data. If the model carries no information about a parameter, the
recovery fails even without noise, while a parameter that only the noise hides is recovered without noise and lost with
it.

The ladder also shows how a bias grows. The finite-sample bias of a maximum-likelihood estimator vanishes as the noise
falls, at leading order as the square of the noise amplitude. A bias that follows this law can be measured on the twin
and subtracted. A bias present at zero noise, or one that grows in some other way, belongs to the model, the generator
or the code. It is diagnosed, not subtracted.

A bias is reported together with its standard error and the coverage of the error bars behind it, and
[`report.py`](../../rb5s6s/report.py) refuses to print one without both.

## Null results need the same closure

A null result needs its own injection: insert the hypothesized signal into synthetic data and show that the analysis
detects it, before reading its absence in real data as absence in nature. An instrument that could not have responded
returns a null whatever nature does.

The same holds for an exclusion. A fit covariance describes the sampling distribution near the fitted value, and the
spread can be very different at a hypothesis far from it. The hypothesis being excluded is therefore injected and
refitted, and its exclusion is read from that distribution.

## Application in this repository

[`examples/synthetic_recovery.py`](../../examples/synthetic_recovery.py) is the short version. It states its assumptions
and draws five repeats of one 2025 condition from the line built atom by atom with the bench's noise law. It fits them
with the same function the analysis uses and reports each width's pull against its own fit error. Over twelve sets the
rms pulls are 0.90 and 1.06 for the collisional and laser widths, at a mean reduced χ² of 1.03
([README](../../README.md#what-is-here)). The same line generates and fits, so this checks the estimator and its error
bars, not the line.

![A synthetic repeat of the line built atom by atom, its fit and its residuals in units of the bench noise law](../../figures/twin_recovery.png)

**Fig. 1.** One synthetic repeat from the example, the fitted line, and the residuals in units of the noise law. The
residuals carry no structure, as expected when the generator and the fitted line are the same.

[`coverage.py`](../../rb5s6s/coverage.py) runs the coverage study of the collisional estimator.
[`tests/test_coverage.py`](../../tests/test_coverage.py) requires that estimator to be unbiased and its one-sided
Student-t 95 percent bound to cover the truth in at least 95 percent of trials, the condition that keeps a bound valid.

## Failure modes

- **Reporting a closure test as evidence that the physics is right.** A passing test on a wrong model passes exactly as
  well as one on a right model.
- **Quoting a coverage without its trial count.** A coverage $p$ estimated from $N$ trials carries a binomial standard
  error $\sqrt{p(1-p)/N}$, which is several percent for a few dozen trials.
- **Circular inputs.** Synthetic noise that shares a seed with part of the analysis, or a truth copied from the real
  data's own fitted values, makes the test pass more easily than it should.
- **A synthetic that omits a feature of the real data**, such as an uneven sweep, a baseline slope or an occasional bad
  trace. The pipeline then meets that feature for the first time on real data.

## Further reading

- S. R. Cook, A. Gelman and D. B. Rubin, "Validation of software for Bayesian models using posterior quantiles",
  [J. Comput. Graph. Stat. 15, 675 (2006)](https://doi.org/10.1198/106186006X136976).
- [The digital twin](the-digital-twin.md), which turns the test into a design tool.
- [Identifiability](identifiability.md), for a recovery that fails because the parameter was never determined, not
  because the code is wrong.
