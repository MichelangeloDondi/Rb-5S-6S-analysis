# Injection-recovery test

An analysis can be tested on data with a known answer. A value is put into a simulation, the simulated data go through the complete analysis, and the result is compared with the value.

<p align="center">
  <img src="../../figures/wiki_recovery.png" width="100%" alt="Deviations from the injected value in units of the reported error, coverage of the intervals, and the result of a wrong assumption">
</p>

**Fig. 1. Test of the campaign fit.** *(a) Deviation of the self-broadening coefficient from the injected value, in units of the reported error. Line: normal distribution. (b) Fraction of the intervals that contain the injected value. (c) The same as (a) for a focus of 43 µm and fits that assume 41 or 45 µm, without the width at zero density.*

## What to look at

- **Bias.** The mean deviation shows whether the analysis misses the value systematically. For the 240 campaigns of Fig. 1a it is 0.19 ± 0.07 of the reported error.
- **Errors.** The deviations should scatter by one reported error. Here they scatter by 1.06. The interval of one standard error contains the injected value in 67.5 percent of the campaigns and that of two in 92.9 percent. The normal distribution gives 68.3 and 95.4 percent.
- **Assumptions.** A fit with a wrong waist and no width at zero density misses the value by 5 to 7 reported errors (Fig. 1c). Its error does not show this. The test reveals on which assumptions a result depends.

## What the test cannot show

The simulation and the fit share the same line model. If an effect is missing in both, the test succeeds and the measurement is still wrong. The residuals of the measured profiles are the test of the model. They show no structure beyond the noise ([methods](../METHODS.md#noise)).

The whole analysis has to run in the test, including the estimate of the noise and the choice of the window. A test of a simplified version says little about the real one.

## In this repository

[Step 4 of the analysis](../../analysis/4_twin_recovery.py) makes this test with the [digital twin](the-digital-twin.md). The [tutorial](../../examples/tutorial.ipynb) shows it on a small campaign.

## Further reading

- S. R. Cook, A. Gelman and D. B. Rubin, "Validation of software for Bayesian models using posterior quantiles", [J. Comput. Graph. Stat. 15, 675](https://doi.org/10.1198/106186006X136976) (2006).
