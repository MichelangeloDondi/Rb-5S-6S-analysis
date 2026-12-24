# Noise, weights and error bars

Every sample of a sweep has noise. The noise decides how much each sample counts in the fit, and how far the fitted numbers can be trusted.

<p align="center">
  <img src="../../figures/wiki_noise.png" width="100%" alt="Difference between a simulated sweep and the line with the standard deviation of the noise, and chi-squared against the collisional width">
</p>

**Fig. 1. From the noise to the error bar.** *(a) A simulated sweep minus its line, with the standard deviation of the noise. (b) χ² of five sweeps against the collisional width. Orange: all other parameters keep their best values. Blue: they are fitted again for every width. The points mark one standard error.*

## Noise of the detector

The detector counts photons, and counts fluctuate. The variance of this shot noise is proportional to the light. At the peak of the line the noise is therefore larger than in the wings (Fig. 1a). A constant part from the electronics and the background adds to it, which gives the law σ² = a² + bV for the signal V. The [methods](../METHODS.md#noise) show the measurement of both parts.

## Weights

A fit asks for the line that is closest to all samples. A distance of 50 mV means little at the peak and much in the wings. Each distance is therefore divided by the noise of its sample, and the sum of the squares is

$$ \chi^2 = \sum_i \frac{(V_i - L_i)^2}{\sigma_i^2} . $$

The best line L has the smallest χ². If the model is right and the noise is known, χ² is close to the number of samples minus the number of fitted parameters. Their ratio, the reduced χ², is then close to one.

## Error bars

The error bar of a parameter follows from the change that raises χ² by one. The way to find it matters. If all other parameters stay fixed, the curve is steep and the error bar small. In the measurement they are not known, so they have to be fitted again for every value (Fig. 1b). For the collisional width this makes the error bar almost three times larger, because the laser linewidth can take over a part of the change. This is a question of [identifiability](identifiability.md).

An error bar covers the noise and what the fit contains as a parameter. An assumption that is wrong, such as the size of the beam, is not in it. The [injection-recovery test](injection-recovery.md) shows such errors.

## Example

The error bar of the collisional width in one condition, from the fit of a simulated measurement:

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
