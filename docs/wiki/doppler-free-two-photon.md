# Doppler-free two-photon spectroscopy

An atom in a hot vapor sees the light of a laser shifted in frequency by its own motion. With two photons from opposite directions the two shifts cancel. A line of a few megahertz then appears in a vapor whose Doppler width is close to one gigahertz.

<p align="center">
  <img src="../../figures/wiki_doppler.png" width="100%" alt="An atom between two beams, and the calculated signal with its pedestal">
</p>

**Fig. 1. Cancellation of the Doppler shift.** *(a) An atom moves with the speed v along the beams. It sees one photon at a lower and the other at a higher frequency. (b) Calculated signal of one hyperfine component at 130 °C, on a logarithmic scale.*

## Two photons from opposite directions

The 5S and 6S states have the same parity, so the absorption of a single photon cannot connect them. Two photons of 993 nm can. A mirror sends the laser beam back on itself, and the atom absorbs one photon from each direction. The sum of the two frequencies that it sees is

$$ f\left(1 - \frac{v}{c}\right) + f\left(1 + \frac{v}{c}\right) = 2f $$

for every speed. All atoms of the vapor therefore contribute to the same narrow line. What remains is the second-order shift, 0.4 kHz at 130 °C, which is negligible here.

An atom can also absorb both photons from the same beam. These pairs keep twice the Doppler shift and form a broad pedestal. The pedestal holds a third of the signal, but it is so wide that its height is only 0.4 percent of that of the narrow line. A fit over a few linewidths treats it as a constant background.

## Two frequency axes

The laser runs at half the frequency of the transition. When the laser moves by 1 MHz, the sum of the two photons moves by 2 MHz. Every width and every detuning therefore has two values that differ by a factor of two, and a number is complete only with its axis. This repository quotes the transition axis, the sum of the two photon frequencies. The page on [modulation sidebands](modulation-sidebands.md) shows both axes in one figure.

The frequency noise of the laser counts twice as well, because both photons come from the same laser.

## Hyperfine components

Both states have an electronic angular momentum of 1/2. Two photons of equal frequency and equal linear polarization then leave the hyperfine quantum number unchanged, F → F. Each isotope of rubidium gives two lines, and the natural mixture gives the four lines of this experiment. A magnetic field shifts the two states almost equally. This makes the lines useful as a frequency reference at 993 nm (Nieddu et al. 2019).

## Example

The Doppler width of two photons from the same side, on the transition axis:

```python
from rb5s6s.constants import WAVELENGTH
from rb5s6s.line import thermal_speed

width = 2 * 2.355 * thermal_speed(130, 85) / WAVELENGTH
print(f"{1e-6 * width:.0f} MHz")
```

## Further reading

- F. Biraben, M. Bassini and B. Cagnac, J. Phys. (Paris) 40, 445 (1979), on the shape of Doppler-free two-photon lines.
- T. Nieddu, T. Ray, K. S. Rajasree, R. Roy and S. Nic Chormaic, [Opt. Express 27, 6528](https://doi.org/10.1364/OE.27.006528) (2019), on this transition as a frequency reference.
