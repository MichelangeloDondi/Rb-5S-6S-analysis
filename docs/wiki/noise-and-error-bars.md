# Noise, weights and uncertainties

Every sample of a sweep contains noise. The noise determines the weight of each sample in the fit and the uncertainty of the fitted parameters.

<p align="center">
  <img src="../../figures/wiki_noise.png" width="100%" alt="Difference between a simulated sweep and the line with the standard deviation of the noise, and chi-squared against the collisional width">
</p>

**Fig. 1. Noise of the samples and uncertainty of a parameter.** *(a) A simulated sweep minus its line, with the standard deviation of the noise. (b) χ² of five sweeps against the collisional width. Orange: all other parameters are fixed at their best values. Blue: they are fitted again for every width. The points mark one standard uncertainty.*

## Shot noise and constant noise

The detector counts photons, whose number fluctuates statistically. The variance of this shot noise is proportional to the light power. At the maximum of the line the noise is therefore larger than in the wings (Fig. 1a). The electronics and the background contribute a constant part, which results in the noise model σ² = a² + bV for the signal V. The [methods](../METHODS.md#modeling-the-noise) describe the measurement of both parts.

## Weights of the samples

A fit minimizes the distance between the line and all samples. A distance of 50 mV is small compared with the noise at the maximum and large compared with the noise in the wings. Each distance is therefore divided by the noise of its sample, and the sum of the squares is

$$ \chi^2 = \sum_i \frac{(V_i - L_i)^2}{\sigma_i^2} . $$

The best line L has the smallest χ². For a correct model and a correct noise estimate, χ² is close to the number of samples minus the number of fitted parameters. The ratio of the two, the reduced χ², is then close to one.

## Uncertainty of a fitted parameter

The uncertainty of a parameter is the change that increases χ² by one. Its value depends on the treatment of the other parameters. If they are fixed, the curve is steep and the uncertainty is small. In a measurement they are unknown, so they have to be fitted again for every value (Fig. 1b). For the collisional width this procedure increases the uncertainty by almost a factor of three, because the laser linewidth can compensate a part of the change. This correlation is a question of [identifiability](identifiability.md).

The uncertainty covers the noise and the parameters contained in the fit. It does not cover an incorrect assumption, such as an incorrect beam waist. The [injection-recovery test](injection-recovery.md) reveals such errors.

## Example

The following program calculates the uncertainty of the collisional width in one condition, from the fit of a simulated measurement:

```python
import numpy as np
from rb5s6s.campaign import fit_campaign
from rb5s6s.twin import Truth, settings_2025, simulate

key = ("4192", 130, 225)  # component, temperature in °C, power in mW
truth = Truth()
sweeps = simulate([s for s in settings_2025() if s.key == key], truth, np.random.default_rng(4))
fit = fit_campaign(sweeps, truth.lines)
print(f"{fit['collisional', key]:.3f} ± {fit.error(('collisional', key)):.3f} MHz, reduced χ² {fit.chi2 / fit.dof:.2f}")
```
