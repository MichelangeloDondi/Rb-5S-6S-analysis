# Injection-recovery testing

Synthetic spectra with known input parameters provide a direct test of estimator bias and uncertainty coverage under the assumed signal and noise models.

## Definition

Choose true parameter values $\theta_\mathrm{true}$ and generate synthetic data from them with realistic noise. Run the entire analysis unchanged and compare the estimate $\hat\theta$ with the truth. Repeat with independent noise. Three
diagnostics come out of it.

- The bias, the mean of $\hat\theta - \theta_\mathrm{true}$, says whether the estimator misses systematically.
- The coverage, the fraction of realizations whose quoted interval contains the truth, should equal the nominal
  confidence level. Coverage below nominal means the error bars are too small, and coverage above nominal means they
  are inflated. Both are failures for an interval. For a one-sided bound only the first invalidates it, and the second
  makes it loose.
- The pull, $(\hat\theta - \theta_\mathrm{true})/\sigma$ with $\sigma$ the quoted error, should follow a standard
  normal distribution. An rms pull above one means the uncertainties are understated, and an rms pull below one means
  they are overstated.

The test must run the actual analysis with its windows, weights, starting values and automated cuts. A test of a
simplified pipeline validates the simplification.

## Motivation

Every analysis assumes that its estimator is unbiased and that its error bars are right. An injection-recovery test checks both and requires only computer time. It is also the only practical way to calibrate a bound, since a bound means
what its coverage says it means.

## Scope of injection and recovery tests

Recovering an injected truth validates the implementation under the simulated model: the estimator is unbiased, the
optimizer converges, the intervals cover and the degeneracies behave as expected. It does not validate the model. The
test cannot ask whether the line shape is right, whether a mechanism is missing or whether the real noise resembles the
simulated noise model, because one set of assumptions both generated and analyzed the data.

The sharpest case is a shared omission. If the trace generator and the estimator both lack a term, the test recovers what it injected to any precision. The same estimator then fails on real data, where the term is present. Nothing inside the
test can see this. It is found by comparing the trace generator with the derivation of each term. In this repository
[`results/model_terms.csv`](../../results/model_terms.csv) lists every term of the forward model and whether the fit, the
twin and the Monte Carlo of atom trajectories each include it.

Evidence that the model is right needs other tests. They are a nested model comparison that lets the data reject a
component, a noise model measured on the data, and residual audits that look for structure no fitted component absorbs.

## Noise levels

The noise analysis is first tested on simulated traces without noise, then at 0.3 times the measured noise and at the
measured noise. It reads the measured traces only after the three tests pass
(`check_on_simulated_noise` in [`run_noise.py`](../../scripts/run_noise.py)).

The test without noise has two purposes. A failure there points to an arithmetic error or an inconsistent convention.
The test also tells a parameter that the model cannot determine from one that the noise hides. The first is lost even
without noise. The second is recovered without noise and lost when the noise is added.

The sequence of noise levels also shows how a bias grows. The finite-sample bias of a maximum-likelihood estimator vanishes as the noise
falls, at leading order as the square of the noise amplitude. A bias that follows this scaling can be measured on the twin
and subtracted. A bias present at zero noise comes from the model, the generator
or the code, and so does a bias that grows in some other way. Its cause is then found and corrected.

A bias is reported together with its standard error and the coverage of the error bars behind it.
[`report.py`](../../rb5s6s/report.py) prints a bias only with both.

## Coverage of upper limits

A null result needs its own injection: insert the hypothesized signal into synthetic data and show that the analysis
detects it, before reading its absence in real data as absence in nature. An instrument that could not have responded
returns a null whatever nature does.

The same holds for an exclusion. A fit covariance describes the sampling distribution near the fitted value, and the
spread can be very different at a hypothesis far from it. The hypothesis being excluded is therefore injected and
refitted, and its exclusion is read from that distribution.

## Application in this repository

[`examples/synthetic_recovery.py`](../../examples/synthetic_recovery.py) is the short version. It states its assumptions
and draws five repeats of one 2025 condition from the trajectory-resolved line with the noise model measured on the bench. It fits them
with the same function the analysis uses and reports the pull of each width, its deviation from the truth in units of its fit error. Over twelve sets the
rms pulls are 0.87 and 1.04 for the collisional and laser widths, at a mean reduced χ² of 1.025
([README](../../README.md#trajectory-resolved-line-model-and-digital-twin)). The same line generates and fits, so this checks the estimator and its error bars.

![A simulated repeat of the trajectory-resolved line, its fit and its residuals normalized by the measured noise](../../figures/fig2_twin_recovery.png)

**Fig. 1.** One synthetic repeat from the example, the fitted line, and the residuals normalized by the measured noise. The
residuals carry no structure, as expected when the generator and the fitted line are the same.

[`coverage.py`](../../rb5s6s/coverage.py) runs the coverage study of the collisional estimator.
[`tests/test_coverage.py`](../../tests/test_coverage.py) requires that estimator to be unbiased and its one-sided
Student-t 95 percent bound to cover the truth in at least 95 percent of trials, the condition that keeps a bound valid.

## Failure modes

- Reporting a closure test as evidence that the physics is right. A passing test on a wrong model passes exactly as
  well as one on a right model.
- Quoting a coverage without its trial count. A coverage $p$ estimated from $N$ trials carries a binomial standard
  error $\sqrt{p(1-p)/N}$, which is several percent for a few dozen trials.
- Circular inputs. Synthetic noise that shares a seed with part of the analysis, or a truth copied from the real
  data's own fitted values, makes the test pass more easily than it should.
- A synthetic that omits a feature of the real data, such as an uneven sweep, a baseline slope or an occasional bad
  trace. The pipeline then meets that feature for the first time on real data.

## Further reading

- S. R. Cook, A. Gelman and D. B. Rubin, "Validation of software for Bayesian models using posterior quantiles",
  [J. Comput. Graph. Stat. 15, 675 (2006)](https://doi.org/10.1198/106186006X136976).
- [Digital twin of the measurement](the-digital-twin.md), which turns the test into a design tool.
- [Identifiability](identifiability.md), for a recovery that fails because the parameter is undetermined.
