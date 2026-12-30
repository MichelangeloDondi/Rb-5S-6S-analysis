# Doppler-free two-photon spectroscopy

An atom in a thermal vapor experiences a Doppler shift of the laser frequency. For two photons from opposite directions the first-order Doppler shifts cancel. A line with a width of several megahertz then appears in a vapor whose Doppler width is close to one gigahertz.

<p align="center">
  <img src="../../figures/wiki_doppler.png" width="100%" alt="An atom between two beams, and the calculated signal with its Doppler background">
</p>

**Fig. 1. Cancellation of the Doppler shift.** *(a) An atom moves with the speed v along the beams. One photon has a lower and the other a higher frequency in its rest frame. (b) Calculated signal of one hyperfine component at 130 °C, on a logarithmic scale.*

## Cancellation of the first-order Doppler shift

The 5S and 6S states have the same parity, so an electric dipole transition with a single photon is forbidden. Two photons of 993 nm excite the transition. A mirror retroreflects the laser beam, and the atom absorbs one photon from each direction (Fig. 1a). The sum of the two frequencies in the rest frame of the atom is

$$ f\left(1 - \frac{v}{c}\right) + f\left(1 + \frac{v}{c}\right) = 2f $$

for every speed. All atoms of the vapor therefore contribute to the same narrow line. The remaining second-order Doppler shift is 0.4 kHz at 130 °C, which is negligible here.

An atom can also absorb both photons from the same beam. These pairs retain twice the Doppler shift and form a broad background. The background contains a third of the signal, but its large width reduces its height to 0.4% of that of the narrow line. A fit over several linewidths treats it as a constant background.

## Laser axis and transition axis

The laser operates at half of the transition frequency. If the laser frequency changes by 1 MHz, the sum of the two photon frequencies changes by 2 MHz. Every width and every detuning therefore has two values that differ by a factor of two, and a value is complete only together with its axis. This repository quotes the transition axis, the sum of the two photon frequencies. The page on [modulation sidebands](modulation-sidebands.md) shows both axes in one figure.

The frequency noise of the laser is also doubled on this axis, because both photons originate from the same laser.

## Hyperfine components

Both states have an electronic angular momentum of 1/2. Two photons of equal frequency and equal linear polarization then conserve the hyperfine quantum number, F → F. Each isotope of rubidium contributes two lines, and the natural mixture results in the four lines of this experiment. A magnetic field shifts the two states almost equally. This property makes the lines suitable as a frequency reference at 993 nm (Nieddu et al. 2019).

## Example

The following program calculates the Doppler width for two photons from the same direction, on the transition axis:

```python
from rb5s6s.constants import WAVELENGTH
from rb5s6s.line import thermal_speed

width = 2 * 2.355 * thermal_speed(130, 85) / WAVELENGTH
print(f"{1e-6 * width:.0f} MHz")
```

## Further reading

- F. Biraben, M. Bassini and B. Cagnac, J. Phys. (Paris) 40, 445 (1979), on the shape of Doppler-free two-photon lines.
- T. Nieddu, T. Ray, K. S. Rajasree, R. Roy and S. Nic Chormaic, [Opt. Express 27, 6528](https://doi.org/10.1364/OE.27.006528) (2019), on this transition as a frequency reference.
