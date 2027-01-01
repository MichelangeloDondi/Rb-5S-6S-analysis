# Modulation sidebands and the frequency axis

A phase modulator adds sidebands to the laser light at exact distances from the carrier. They convert the time axis of a sweep into a frequency axis. With two photons the replicas of a line are separated by only half of the modulation frequency on the axis of the laser frequency.

<p align="center">
  <img src="../../figures/wiki_sidebands.png" width="100%" alt="Sidebands of the light, pairs of photons with the same sum, and the replicas of the line on both frequency axes">
</p>

**Fig. 1. Sidebands of the light and replicas of the line.** *(a) Spectrum of the light for a modulation at 12.5 MHz. (b) Pairs of photons from the two beams. The area of a dot represents the amplitude of the pair. Pairs on the same diagonal have the same sum and form one replica of the line. (c) Calculated sweep, with the laser frequency below and the sum of the two photon frequencies above.*

## Intervals between the replicas

The modulator is driven at the frequency Ω = 12.5 MHz. The light then contains the frequencies f + mΩ with integer m (Fig. 1a). Two photons from the sidebands m and n are resonant if

$$ 2f + (m + n) \Omega = f_0 , $$

where f₀ is the frequency of the transition. The line appears once for every value of k = m + n. Between neighboring replicas

- the laser frequency changes by Ω/2 = 6.25 MHz,
- the sum of the two photon frequencies changes by Ω = 12.5 MHz.

The light has no component at 6.25 MHz from the carrier. The factor of two results from the scan, since a change of the laser frequency enters the sum twice. A pair from the sidebands +1 and −1 has the same sum as two photons of the carrier and contributes to the central replica.

## Heights of the replicas

The amplitude of the sideband m is the Bessel function $J_m(\beta)$, where β is the modulation index. All pairs of one replica interfere (Fig. 1b), and their sum is $J_k(2\beta)$. The height of the replica k is therefore proportional to $J_k(2\beta)^2$. These heights add up to one for every β, so the modulation distributes the signal over the replicas without loss.

The heights of 2025 deviate from this expression, because the half-wave plate before the modulator was rotated on purpose. Only a part of the light was then modulated. The two parts interfere in the excitation, which results in high first sidebands at a weak modulation. The frequency intervals remain exact.

## Calibration sweeps of 2025

The modulator was on in the 105 calibration sweeps of 2025. The time between neighboring replicas yields the sweep rate, about 85 MHz per second on the transition axis and half of this value for the laser. The heights of the replicas are free in the [fit](../../rb5s6s/calibration.py), because only one polarization component of the light was modulated. The [methods](../METHODS.md#calibrating-the-frequency-axis) state the rates and their uncertainties.

## Example

```python
import numpy as np
from scipy.special import jv

index = 0.85  # of the light
heights = jv(np.arange(-6, 7), 2 * index) ** 2
print(np.round(heights[4:9], 3), "sum", round(heights.sum(), 6))
```
