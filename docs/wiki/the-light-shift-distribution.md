# Distribution of light shifts in a focused beam

In a focused beam the intensity changes from place to place, so every atom has its own light shift. The line contains the whole distribution of these shifts. Their mean moves the line, and the paths of the atoms make it asymmetric.

<p align="center">
  <img src="../../figures/light_shift.png" width="100%" alt="Distribution of the light shift over the beam, the line for three light shifts, and the third central moment">
</p>

**Fig. 1. The light shift in the line.** *(a) Distribution of the light shift, weighted with the signal. (b) The line at 130 °C for three light shifts at the center of the focus. (c) Third central moment, a measure of the asymmetry. Points: model. Dashed: the same without the correlation between transit and light shift.*

## Weight of the signal

The two-photon signal grows with the square of the intensity, so the bright center of the beam counts most. In a thin slice of a Gaussian beam the area between two intensities I and I + dI is proportional to dI/I. The density of the light shifts s is the product of the two factors. It rises in proportion to s, from zero up to the largest shift S₀ at the center. This ramp has the mean 2S₀/3 and the variance S₀²/18.

The detector sees a finite length of the beam. Away from the focus the beam is wider and the intensity lower. This adds signal at small shifts and changes the shape of the distribution (Fig. 1a).

## Motion of the atoms

An atom does not keep one light shift. It enters the beam, passes the region of highest intensity and leaves again, and its light shift rises and falls with the intensity. The atom is excited most strongly while its shift is largest. This correlation gives the line an asymmetry of its own. For a thin slice the third central moment is

$$ \mu_3 = \frac{2}{9} S_0 \sigma^2 - \frac{S_0^3}{135} , $$

where σ² is the variance of the transit broadening. The second term is that of the ramp. The first one exists only because excitation and light shift follow the same path. For a small light shift it is much the larger of the two and has the opposite sign.

## Use in a measurement

The center of the line moves with the light shift, but it also moves when the laser drifts. The asymmetry does not depend on slow drifts. It is small, so it needs many sweeps. Its sign is known only if the direction of the frequency sweep is recorded, which the [next campaign](../CAMPAIGN.md) does. The [methods](../METHODS.md#light-shift-distribution) give the details for the beam of this experiment.

## Example

The mean, the variance and the third central moment of the ramp, in units of S₀:

```python
import numpy as np
from rb5s6s.beam import GaussianBeam
from rb5s6s.line import shift_distribution

edges = np.linspace(0, 1, 201)
s = 0.5 * (edges[1:] + edges[:-1])
weight = shift_distribution(GaussianBeam(), edges, half_length=0.0) * np.diff(edges)
mean = s @ weight
print(round(mean, 3), round((s - mean) ** 2 @ weight, 4), round((s - mean) ** 3 @ weight, 5))
```
