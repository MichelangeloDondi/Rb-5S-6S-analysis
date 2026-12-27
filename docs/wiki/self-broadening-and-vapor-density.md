# Self-broadening and vapor density

Collisions between the rubidium atoms disturb the excitation and broaden the line. The broadening is proportional to the density of the vapor. The temperature of the cell therefore separates it from every other width.

<p align="center">
  <img src="../../figures/wiki_density.png" width="100%" alt="Density of the vapor against the temperature, and the width that each effect gives">
</p>

**Fig. 1. Density and width.** *(a) Density of saturated rubidium vapor from two vapor-pressure laws. Points: temperatures of 2025. (b) Width that each effect alone would give the line, with the calculated coefficient for the collisions.*

## A collision

Two atoms attract each other with the van der Waals energy −C₆/R⁶. The coefficient C₆ is larger when one of them is excited to 6S. A passing atom therefore changes the frequency of the transition for a moment and shifts the phase of the excitation. Below a distance of about 2.6 nm the phase changes by more than one radian, and the interaction with the laser starts anew.

Such encounters are rare and short. At 130 °C the atoms are 300 nm apart on average. The line keeps its Lorentzian shape, and its width grows as

$$ \Gamma_{\text{coll}} = \beta n , $$

with the density n and the self-broadening coefficient β.

## Density of the vapor

The cell contains solid or liquid rubidium in equilibrium with its vapor. The vapor pressure depends only on the temperature, and the coldest point of the cell counts. The density grows by 5.5 percent per degree at 130 °C, and by a factor of 48 from 70 to 130 °C. An error of 2 °C in the temperature is therefore an error of 11 percent in β.

## In this repository

At 130 °C the collisions add about 0.2 MHz to a line of 5.3 MHz. The coefficient comes from the change of the width with the density, in a [joint fit](joint-fit.md) of all profiles. It is 5.8 ± 1.1 kHz per 10¹² cm⁻³ ([README](../../README.md#collisional-broadening)). The [theory](../../rb5s6s/collisions.py) gives 3.5 ± 0.4. It starts from the measured broadening of the 5S → 7S line and scales it with the C₆ coefficients.

A dense vapor also [traps its own light](../../chapters/05_collisions_laser/README.md#trapped-light), which broadens the line as collisions do. The complete model of [chapter 16](../../chapters/16_data_2025/README.md) separates the two and finds <!--n:16:beta-->3.7 ± 0.7<!--/n-->.

## Example

```python
from rb5s6s.collisions import self_broadening
from rb5s6s.density import density

beta = self_broadening()["value"]  # kHz per 1e12 atoms per cm^3
for temperature in (70, 90, 110, 130):
    n = density(temperature)
    print(f"{temperature} °C: {n:5.2f}e12 per cm³, collisional width {beta * n:5.1f} kHz")
```

## Further reading

- N. D. Zameroski, G. D. Hager, C. J. Erickson and J. H. Burke, [J. Phys. B 47, 225205](https://doi.org/10.1088/0953-4075/47/22/225205) (2014), on the measured broadening of the 5S → 7S line.
