# Designing an acquisition

Three rules set the speed of a sweep, its range and the number of samples.

<p align="center">
  <img src="../../figures/wiki_acquisition.png" width="100%" alt="Laser frequency against time for a slow sweep over one line and fast sweeps over all lines, and the error of the polarizability against the recording time">
</p>

**Fig. 1. Two ways to record.** *(a) Laser frequency in a slow sweep over one line (blue) and in fast sweeps over all four (orange). Gray: places of the lines. (b) Error of the polarizability by the noise alone, for three powers and a waist of 25 µm. The gray line is the size of the errors that an imperfect apparatus leaves.*

## Time on the line counts

The noise comes from the photons that the detector counts. What reduces it is the time that the laser spends on the lines. The number of samples does not matter, as long as a line has at least about ten of them across its width. Twice as many samples in the same time have more noise each, and together they contain the same information.

A slow sweep over 50 MHz spends its whole time on the line. A fast sweep over all four lines covers 8600 MHz and spends most of its time between them. For the same noise it needs about forty times longer (Fig. 1b).

## Slow errors need fast sweeps

The noise is not the only error. The laser drifts, the temperature drifts, and the sweep itself is not perfectly straight. Such errors do not average away if they repeat in every sweep. Fast sweeps up and down turn them into something that can be seen:

- a drift is the same for the sweep up and the sweep down,
- a delay of the detector moves the two in opposite directions,
- four lines at known distances show whether the frequency axis is straight.

The modulator helps twice. Its copies fill a part of the empty space between the lines, and each of them brings information (dashed line in Fig. 1b).

## A vapor that is not too hot

The signal grows with the density of the vapor, so a hot cell seems best. But a dense vapor traps its own light, and it amplifies the infrared light of the first decay. Both look like a stronger saturation. Between 90 and 130 °C the total error of the polarizability falls only from 3.6 to 3.0% ([chapter 14](../../chapters/14_intensity/APPENDIX.md#the-temperature)). The simulated experiments therefore have 110 °C, and the proposed campaign has 95 °C.

## Let the returning beam retrace the forward one

The two photons of an excitation come from two beams. If the returning beam misses the forward one, there is less light at the atoms than the power meter shows, and the shape of the line changes. Four numbers describe a small miss: the distance and the angle of the two axes, the difference of the widths and the distance of the two foci along the beam ([chapter 4](../../chapters/04_beams/APPENDIX.md#four-ways-to-miss-the-forward-beam)).

If the beam comes from a fiber, the light that returns into this fiber tests all four at once. It is largest when the two beams are equal. The mirror sets the distance and the angle, and the lens behind the cell sets the place of the focus. This lens belongs on a translation stage along the beam, because a lens that is out of place by δ moves the returning focus by 2δ.

## Mix the order

If the power goes from high to low during the day, everything that changes with the time looks like an effect of the power. This happened in 2025 ([chapter 16](../../chapters/16_data_2025/README.md)). A random order of the settings separates the two. Settings that change within a second, such as the power and the modulation, can even alternate from record to record. The drift of the laser then averages out, and the centers of the lines can be compared.

[Chapter 17](../../chapters/17_new_campaign/README.md) puts these rules into a plan and tests it on simulated recordings.

## Example

The error of the polarizability after one hour of slow sweeps at three powers:

```python
from rb5s6s.design import Run, errors, information
from rb5s6s.model import COMPLETE

sweeps = 3600 * 85 / 50 / 3  # at each power, for 50 MHz at 85 MHz per second
runs = [Run(COMPLETE.with_(power=p, waist=25e-6), sweeps) for p in (0.075, 0.15, 0.225)]
names, matrix = information(runs)
print(f"{100 * errors(matrix, names)['alpha']:.1f}%")
```
