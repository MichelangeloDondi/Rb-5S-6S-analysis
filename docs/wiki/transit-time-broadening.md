# Transit-time broadening

An atom crosses the focused beam in a fraction of a microsecond. The finite interaction time limits the frequency resolution, so the waist of the beam determines a contribution to the linewidth.

<p align="center">
  <img src="../../figures/wiki_transit.png" width="100%" alt="Intensity along the trajectories of three atoms, their spectra, and the transit width against the waist">
</p>

**Fig. 1. Transit time and linewidth.** *(a) Intensity experienced by atoms that cross the axis of a beam with a waist of 43 µm. (b) Spectra of these atoms, and the line of a thermal vapor at 130 °C in black. (c) Width of the thermal line against the waist. Points: sum over the atomic trajectories. Lines: formula below.*

## Average over the thermal velocities

An atom with the speed v across the beam experiences a light pulse with a duration of about w₀/v (Fig. 1a). Its excitation spectrum is the squared Fourier transform of this pulse. A slow atom has a narrow spectrum and a fast atom a broad one (Fig. 1b).

A thermal vapor contains all speeds. The slow atoms contribute a sharp maximum and the fast atoms contribute broad wings. For a thin slice of a Gaussian beam the sum over the atoms is a two-sided exponential (Biraben et al. 1979) with the full width at half maximum

$$ \Delta\nu = \frac{\ln 2}{\pi w_0} \sqrt{\frac{2 k_B T}{m}} . $$

For ⁸⁵Rb at 130 °C and a waist of 43 µm this width is 1.44 MHz on the transition axis.

## Consequences for the measurement

- The width is proportional to 1/w₀ (Fig. 1c). An error of 1 µm in the waist changes it by 33 kHz, as much as the statistical uncertainty of a collisional width.
- The width increases only with the square root of the temperature, by 8% from 70 to 130 °C. The [density of the vapor](self-broadening-and-vapor-density.md) increases by a factor of 48 over the same range, which separates the collisions from the transit.
- The line shape differs from a Gaussian. A Gaussian approximation would transfer the difference to the laser linewidth.
- The light shift of an atom follows the same trajectory through the beam. The [line model](../METHODS.md#line-model) therefore calculates both effects together for every trajectory.

## Example

```python
from rb5s6s.constants import transit_fwhm

for waist in (30e-6, 43e-6, 60e-6):
    print(f"{1e6 * waist:.0f} µm: {transit_fwhm(waist, 130, 85):.2f} MHz")
```

## Further reading

- F. Biraben, M. Bassini and B. Cagnac, "Line-shapes in Doppler-free two-photon spectroscopy. The effect of finite transit time", J. Phys. (Paris) 40, 445 (1979).
