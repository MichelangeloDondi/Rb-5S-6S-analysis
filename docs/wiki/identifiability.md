# Identifiability

Two broadening mechanisms can produce nearly identical changes in a measured line. The correlation of their fitted widths quantifies the local ambiguity for a given experimental design.

## Definition

A parameter is identifiable if the data could, in principle, distinguish its true value from every other. This is a property of the model and the experiment together, independent of the fitting routine, and it can be decided before any data are taken.

Structural non-identifiability. The model contains only a combination of parameters. If a prediction depends on
the product $ab$ alone, then $a$ and $b$ are separately unknowable. A fit still returns both, and their apparent
precision is an artifact of where the optimizer started.

Practical non-identifiability. The parameters are distinguishable in principle, but only through a feature that the
data do not resolve at the available signal-to-noise ratio. The likelihood has a long, shallow valley, and estimates slide along it.

Three diagnostics apply to both:

- The parameter covariance. Its near-unit correlations name the degenerate pairs.
- The condition number of the sensitivity matrix. It says how close to singular the problem is.
- The profile likelihood. It maps the valley directly and avoids an ellipse approximation at one point.

The remedy is a change to the experiment: a measurement that moves one parameter independently of the other, or the report of the combination that the data determine.

## Motivation

It decides whether a number should be published: whether the data determine the quantity itself or only something
the quantity is part of. Asked early, it turns an unfalsifiable result into a measurement or a stated bound.

## Linewidth contributions

The collisional width, the laser width and the transit width all broaden the same line, so one line constrains their sum
far better than their split. At one temperature, a wider transit width and a narrower laser width give nearly the same
line ([methods](../METHODS.md#self-broadening-of-the-5s-6s-line)).

When the collisional and laser widths are both Lorentzian, they add exactly and only their sum appears in the line.
[`results/kernel_identifiability.csv`](../../results/kernel_identifiability.csv) shows the difference between the exact
and the practical case. With a Lorentzian laser kernel, a move that keeps the sum of the two widths fixed changes the line
by less than $10^{-15}$ of its peak, zero to machine precision. A move that changes the sum gives $1.67\times10^{-2}$.
With a Gaussian laser kernel the same move changes the line by $7.76\times10^{-3}$ of its peak against
$1.05\times10^{-2}$, so the degeneracy is approximate. A foreign gas that permeates the cell adds another
constant Lorentzian width, exactly degenerate with a Lorentzian laser width at one temperature.

No fit breaks an exact degeneracy. A change of the experiment does. The collisional width scales with the vapor density
and the laser width does not, so a series of temperatures separates them. Across the temperature series of 2025 the density
rises about 48-fold while the transit width changes by about 8 percent ([methods](../METHODS.md#doppler-free-spectroscopy)).
[`tests/test_gamma_l_identity.py`](../../tests/test_gamma_l_identity.py) checks both halves: at one condition only the sum
of the Lorentzian widths is recovered, and a series of temperatures recovers each of them.

![A matrix of four quantities of the line against the 2025 data and four added measurements, each cell the status the quantity reaches](../../figures/fig3_identifiability.png)

**Fig. 1.** What each added measurement would identify. Columns are four quantities of the line, rows the 2025 data and
four configurations, each adding one measurement to the 2025 data. The fill is the status a quantity reaches and the
hatch marks a status that needs new data. Only the first row is a result: the others are an assessment of
what each configuration would reach under the line model. None of them has been run.

## Parameter uncertainty and degeneracy

Conditioning a multivariate normal on one member of a pair correlated at $\rho$ reduces the other's variance to
$(1-\rho^2)$ of its joint value. An independent measurement of one member therefore reduces the other's uncertainty by
the factor $\sqrt{1-\rho^2}$, whatever the number of traces. The gain $1/\sqrt{1-\rho^2}$ grows without bound as $|\rho|$
approaches one. In this case more data barely help and an external constraint helps most.
[`forecast.external_constraint_gain`](../../rb5s6s/forecast.py) computes it.

## Independent beam-waist calibration

The terms of the line depend on the beam waist $w_0$ with different powers. The transit width goes as $w_0^{-1}$, the
peak light shift $S_0$ and the two-photon Rabi frequency as $w_0^{-2}$, and the excitation rate at the focus as
$w_0^{-4}$ at fixed power ([`results/waist_scaling.csv`](../../results/waist_scaling.csv)). Different powers of one
parameter are the structure that lets a scan of that parameter separate the terms. In 2025 the waist was neither
varied nor measured, so it enters every absolute width as an input. Between 41 and 45 µm the self-broadening estimate
runs from 2.5 to 7.3 kHz per 10¹² cm⁻³ ([methods](../METHODS.md#self-broadening-of-the-5s-6s-line)).

For a Gaussian beam the transit width goes as $\sqrt{T}/w_0$ and the peak shift as $\Delta\alpha(1+\rho)P/w_0^2$, with
$\rho$ the retro-reflected power ratio, so

$$\frac{S_0}{(\text{transit width})^2} \propto \frac{\Delta\alpha(1+\rho)P}{T},$$

and the waist cancels. Combinations of this kind return a physical quantity without the waist, provided the other
factors are known, and they are natural coordinates for a joint fit while the waist is open.

## Moments as observables

The shape of the line enters a fit through its central moments $\mu_n$, taken in a window about the line center
([`moments.py`](../../rb5s6s/moments.py)). Treating them as statistics has several consequences.

A moment used in a fit is a statistic. An estimator must converge to a parameter. A statistic in a fit only has
to be computed the same way on both sides: the model predicts the windowed moment under the same window and noise model
that produced the measured one. A vector of measured moments $\hat s$ contributes

$$\chi^2 = \left(\hat s - s(\theta) - b(\theta)\right)^T C^{-1} \left(\hat s - s(\theta) - b(\theta)\right),$$

with $s(\theta)$ the forward model's prediction, $b$ the bias measured on the twin and $C$ the covariance of the twin's
replicas. Because $C$ is estimated from a finite number of replicas, the likelihood takes a multivariate Student form
(Sellentin and Heavens 2016), as in [`moment_coords.moment_block_nll`](../../rb5s6s/moment_coords.py).

A function of members already in the vector adds nothing. If $\mu_2$ and $\mu_4$ are in the vector, $\mu_4/\mu_2^2$ is
an exact function of them. The Fisher information is unchanged, and the covariance becomes singular in the linear limit,
so its inverse weights noise directions. The same holds for a difference between two windows already in the vector. Coordinates are selected individually.

A rotation changes the conditioning and leaves the information unchanged. Replacing $(\mu_3, \mu_5)$ by $(\mu_3, \mu_5/\mu_3)$ keeps the
dimension and is invertible, so the likelihood is unchanged once the covariance is transformed with it, and a nuisance
can be confined to one coordinate. Projecting the trace onto the window's Legendre polynomials is another rotation
([`moment_coords.legendre_window_moments`](../../rb5s6s/moment_coords.py)), whose projections are uncorrelated under
white noise of constant variance.

A ratio is a monitor. Errors such as truncation, centering, beam quality and collection geometry move several moments together. In a ratio the common part divides out. A ratio that stays fixed between two acquisitions while its
members move localizes a drift without any calibration. Which ratios are free of $S_0$ and which depend on it is measured on the twin at each window.

The choice of coordinates depends on the bias as well as on the information. With a twin, a known bias can be subtracted, and a small but unpredictable one
cannot. A coordinate is kept if three conditions hold ([`moment_coords.select_coordinates`](../../rb5s6s/moment_coords.py)). Its bias is measured precisely and can be forecast across the parameter space. It lies above its numerical floor. It responds to the parameter.

The budget is finite. A trace of half-width $W$ carries about $2Wt_c$ independent numbers. Here
$t_c = \ln(\mathrm{SNR})/(\pi\Gamma)$ is the time at which the Fourier transform of a Lorentzian of full width $\Gamma$
falls to $1/\mathrm{SNR}$ of its peak ([`moment_coords.shannon_coordinate_budget`](../../rb5s6s/moment_coords.py)). Further
moments add no information beyond this number.

## Failure modes

- Mistaking a converged fit for a determined parameter. An optimizer always returns a point and a covariance matrix
  always returns error bars. Neither shows that the data chose the answer.
- Trusting a local covariance globally. It is a quadratic approximation at one point. If the likelihood has a second
  minimum, the covariance at the first says nothing about it.
- Code that imitates a degeneracy: a parameter stuck at a bound, a mis-scaled Jacobian, a poor finite-difference
  step.
- Overstating a resolution. A parameter that goes from unmeasurable to poorly measured is still not a measurement.
- Checking one side of the loop. An identifiability statement concerns a pair, the simulated model and the estimator. A test run
  through one shared list of terms shows only that the optimizer can invert the function it was given.

## Further reading

- A. Raue et al., "Structural and practical identifiability analysis of partially observed dynamical models by
  exploiting the profile likelihood", [Bioinformatics 25, 1923 (2009)](https://doi.org/10.1093/bioinformatics/btp358).
- E. Sellentin and A. F. Heavens, "Parameter inference with estimated covariance matrices",
  [Mon. Not. R. Astron. Soc. 456, L132 (2016)](https://doi.org/10.1093/mnrasl/slv190).
- [Digital twin of the measurement](the-digital-twin.md) and [injection-recovery testing](injection-recovery.md).
