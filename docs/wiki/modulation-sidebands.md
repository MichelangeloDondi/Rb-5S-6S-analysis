# Modulation sidebands and the frequency axis

A phase modulator adds sidebands to the laser light at exact distances from the carrier. They turn the time axis of a sweep into a frequency axis. With two photons the copies of a line are only half as far apart in laser frequency as the sidebands themselves.

<p align="center">
  <img src="../../figures/wiki_sidebands.png" width="100%" alt="Sidebands of the light, pairs of photons with the same sum, and the copies of the line on both frequency axes">
</p>

**Fig. 1. From the sidebands to the copies of the line.** *(a) Spectrum of the light for a modulation at 12.5 MHz. (b) Pairs of photons from the two beams. The area of a dot shows the amplitude of the pair. Pairs on the same diagonal have the same sum and form one copy of the line. (c) Calculated sweep, with the frequency of the laser below and the sum of the two photons above.*

## Distance between the copies

The modulator is driven at the frequency Ω = 12.5 MHz. The light then contains the frequencies f + mΩ with integer m. Two photons from the sidebands m and n are resonant when

$$ 2f + (m + n) \Omega = f_0 , $$

where f₀ is the frequency of the transition. The line appears once for every value of k = m + n. From one copy to the next

- the laser moves by Ω/2 = 6.25 MHz,
- the sum of the two photons moves by Ω = 12.5 MHz.

The light has no component at 6.25 MHz from the carrier. The factor of two comes from the scan, since a step of the laser counts twice in the sum. A pair from the sidebands +1 and −1 has the same sum as two photons of the carrier and belongs to the central copy.

## Height of the copies

The amplitude of the sideband m is the Bessel function $J_m(\beta)$, where β is the modulation index. All pairs of one copy interfere, and their sum is $J_k(2\beta)$. The height of the copy k therefore follows $J_k(2\beta)^2$. These heights add up to one for every β. The modulation distributes the signal over the copies and loses none of it.

The heights of 2025 differ from this law, because the half-wave plate before the modulator was turned on purpose. Only a part of the light was then modulated. The two parts interfere in the excitation, and the first sidebands stand high at a weak modulation. The distances stay exact.

## In this repository

The modulator was on in the 105 calibration sweeps of 2025. The time between neighboring copies gives the rate of the sweep, about 85 MHz per second on the transition axis and half of this for the laser. The heights of the copies are free in the [fit](../../rb5s6s/calibration.py), because the light was also modulated in amplitude. The [methods](../METHODS.md#frequency-axis) give the rates and their errors.

## Example

```python
import numpy as np
from scipy.special import jv

index = 0.85  # of the light
heights = jv(np.arange(-6, 7), 2 * index) ** 2
print(np.round(heights[4:9], 3), "sum", round(heights.sum(), 6))
```
