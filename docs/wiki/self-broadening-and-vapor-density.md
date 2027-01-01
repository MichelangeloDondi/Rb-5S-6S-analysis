# Self-broadening and vapor density

Collisions between rubidium atoms perturb the excitation and broaden the line in proportion to the density of the vapor. A variation of the cell temperature therefore separates this contribution from all other widths.

<p align="center">
  <img src="../../figures/wiki_density.png" width="100%" alt="Density of the vapor against the temperature, and the width that each effect contributes">
</p>

**Fig. 1. Vapor density and contributions to the width.** *(a) Density of saturated rubidium vapor from two vapor-pressure laws. Points: temperatures of 2025. (b) Width of the line for each effect alone, with the calculated coefficient for the collisions.*

## Van der Waals interaction

Two atoms attract each other with the van der Waals energy −C₆/R⁶. The coefficient C₆ is larger if one of them is excited to 6S. A collision therefore changes the transition frequency for a short time and shifts the phase of the atomic coherence. Below a distance of about 2.6 nm the phase shift exceeds one radian, and the coherence is lost.

Such collisions are rare and short. At 130 °C the mean distance between the atoms is 300 nm. The line keeps its Lorentzian shape, and its width increases as

$$ \Gamma_{\text{coll}} = \beta n , $$

with the density n and the self-broadening coefficient β.

## Vapor density

The cell contains solid or liquid rubidium in equilibrium with its vapor. The vapor pressure depends only on the temperature of the coldest point of the cell. The density increases by 5.5% per degree at 130 °C, and by a factor of 48 from 70 to 130 °C (Fig. 1a). An error of 2 °C in the temperature therefore causes an error of 11% in β.

## Coefficient of the 5S-6S line

At 130 °C the collisions contribute about 0.2 MHz to a linewidth of 5.3 MHz. The coefficient follows from the change of the width with the density, in a [joint fit](joint-fit.md) of all profiles. In the weak-field limit it is 5.8 ± 1.1 kHz per 10¹² cm⁻³ ([README](../../README.md#self-broadening-coefficient)). The [theory](../../rb5s6s/collisions.py) gives 3.5 ± 0.4. It starts from the measured broadening of the 5S → 7S line and scales it with the C₆ coefficients.

[Radiation trapping](../../chapters/05_collisions_laser/README.md#radiation-trapping) in a dense vapor broadens the line in the same way as collisions. The complete model of [chapter 16](../../chapters/16_data_2025/README.md) contains both effects. It yields <!--n:16:beta-->3.7 ± 0.7<!--/n--> for the calculated magnitude of the trapping, and <!--n:16:one coefficient-->6 ± 2<!--/n--> if saturation and trapping each have a magnitude between zero and the calculated one.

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
