# Injection-recovery test

An injection-recovery test applies an analysis to simulated data with known parameters. A value is injected into a simulation, the simulated data pass the complete analysis, and the result is compared with the injected value.

<p align="center">
  <img src="../../figures/wiki_recovery.png" width="100%" alt="Deviations from the injected value in units of the reported uncertainty, coverage of the intervals, and the result of an incorrect assumption">
</p>

**Fig. 1. Injection-recovery test of the campaign fit.** *(a) Deviation of the self-broadening coefficient from the injected value, in units of the reported uncertainty. Line: normal distribution. (b) Fraction of the intervals that contain the injected value. (c) The same as (a) for a focus of 43 µm and fits that assume 41 or 45 µm, without the width at zero density.*

## Results of the test

The mean deviation quantifies a systematic error of the analysis. For the 240 campaigns of Fig. 1a it is 0.19 ± 0.07 of the reported uncertainty.

The deviations should have a standard deviation of one reported uncertainty. Here it is 1.06. The interval of one standard uncertainty contains the injected value in 67.5% of the campaigns and that of two in 92.9%. The normal distribution predicts 68.3 and 95.4%.

A fit with an incorrect waist and no width at zero density deviates from the injected value by 5 to 7 reported uncertainties (Fig. 1c). Its reported uncertainty does not indicate this error. The test thereby identifies the assumptions on which a result depends.

## Limits of the test

The simulation and the fit share the same line model. If both lack an effect, the test succeeds although the measured result is biased. The residuals of the measured profiles test the model. They show no structure beyond the noise ([methods](../METHODS.md#modeling-the-noise)).

The test has to include the complete analysis, with the estimate of the noise and the choice of the window. A test of a simplified version provides little information about the complete one.

## Implementation in this repository

[Step 4 of the analysis](../../analysis/4_twin_recovery.py) performs this test with the [digital twin](the-digital-twin.md). The [tutorial](../../examples/tutorial.ipynb) demonstrates it on a small campaign.

## Further reading

- S. R. Cook, A. Gelman and D. B. Rubin, "Validation of software for Bayesian models using posterior quantiles", [J. Comput. Graph. Stat. 15, 675](https://doi.org/10.1198/106186006X136976) (2006).
