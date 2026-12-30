# Distribution of light shifts in a focused beam

The intensity of a focused beam varies with the position, so every atom has its own light shift. The line contains the complete distribution of these shifts. Their mean displaces the line, and the variation along the atomic trajectories makes it asymmetric.

<p align="center">
  <img src="../../figures/light_shift.png" width="100%" alt="Distribution of the light shift over the beam, the line for three light shifts, and the third central moment">
</p>

**Fig. 1. Effect of the light shift on the line.** *(a) Distribution of the light shift, weighted with the signal. (b) Line at 130 °C for three light shifts at the center of the focus. (c) Third central moment, a measure of the asymmetry. Points: model. Dashed: the same without the correlation between transit and light shift.*

## Linear distribution in a thin slice

The two-photon signal is proportional to the square of the intensity, so the center of the beam has the highest weight. In a thin slice of a Gaussian beam the area between two intensities I and I + dI is proportional to dI/I. The density of the light shifts s is the product of the two factors. It increases in proportion to s, from zero up to the largest shift S₀ at the center. This linear distribution has the mean 2S₀/3 and the variance S₀²/18.

The detected length of the beam is finite. Away from the focus the beam is wider and the intensity lower. This contribution adds signal at small shifts and changes the shape of the distribution (Fig. 1a).

## Correlation between excitation and light shift

The light shift of a moving atom is not constant. It increases and decreases with the intensity while the atom crosses the beam. The excitation is strongest while the shift is largest. This correlation causes an additional asymmetry of the line. For a thin slice the third central moment is

$$ \mu_3 = \frac{2}{9} S_0 \sigma^2 - \frac{S_0^3}{135} , $$

where σ² is the variance of the transit-time broadening. The second term is that of the linear distribution. The first term exists only because excitation and light shift follow the same trajectory. For a small light shift it is considerably larger than the second term and has the opposite sign.

## Application to a measurement of the light shift

The line center follows the light shift, but it also changes when the laser drifts. The asymmetry (Fig. 1c) is insensitive to slow drifts. It is small and therefore requires many sweeps. Its sign is known only if the direction of the frequency sweep is recorded, as planned for the [next campaign](../CAMPAIGN.md). The [methods](../METHODS.md#distribution-of-the-light-shift) describe the details for the beam of this experiment.

## Example

The following program calculates the mean, the variance and the third central moment of the linear distribution, in units of S₀:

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
