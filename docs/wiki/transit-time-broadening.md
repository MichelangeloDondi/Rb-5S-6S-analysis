# Transit-time broadening

An atom crosses the focused beam in a fraction of a microsecond. A short interaction has a broad spectrum, so the size of the beam gives the line a width.

<p align="center">
  <img src="../../figures/wiki_transit.png" width="100%" alt="Intensity seen by three atoms, their spectra, and the transit width against the waist">
</p>

**Fig. 1. From the crossing of an atom to the width of the line.** *(a) Intensity seen by atoms that cross the axis of a beam with a waist of 43 µm. (b) Spectra of these atoms, and the line of a thermal vapor at 130 °C in black. (c) Width of the thermal line against the waist. Points: sum over the atomic paths. Lines: formula below.*

## From one atom to a vapor

An atom with the speed v across the beam sees a pulse of light that lasts about w₀/v. Its excitation spectrum is the squared Fourier transform of this pulse. A slow atom has a narrow spectrum and a fast atom a broad one.

A thermal vapor contains all speeds. The slow atoms give the line a sharp tip and the fast atoms give it wide wings. For a thin slice of a Gaussian beam the sum over the atoms is a two-sided exponential (Biraben et al. 1979) with the full width at half maximum

$$ \Delta\nu = \frac{\ln 2}{\pi w_0} \sqrt{\frac{2 k_B T}{m}} . $$

For ⁸⁵Rb at 130 °C and a waist of 43 µm this is 1.44 MHz on the transition axis.

## Consequences for the measurement

- The width is proportional to 1/w₀. An error of 1 µm in the waist changes it by 33 kHz, as much as the statistical error of a collisional width.
- It grows only with the square root of the temperature, by 8 percent from 70 to 130 °C. The [density of the vapor](self-broadening-and-vapor-density.md) grows by a factor of 48 at the same time, which separates the collisions from the transit.
- The shape is not a Gaussian. A Gaussian in its place would pass the difference on to the laser linewidth.
- The light shift of an atom follows the same path through the beam. The [line model](../METHODS.md#line-model) therefore calculates both together for every path.

## Example

```python
from rb5s6s.constants import transit_fwhm

for waist in (30e-6, 43e-6, 60e-6):
    print(f"{1e6 * waist:.0f} µm: {transit_fwhm(waist, 130, 85):.2f} MHz")
```

## Further reading

- F. Biraben, M. Bassini and B. Cagnac, "Line-shapes in Doppler-free two-photon spectroscopy. The effect of finite transit time", J. Phys. (Paris) 40, 445 (1979).
