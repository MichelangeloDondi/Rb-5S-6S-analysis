# Designing an acquisition

The speed of a sweep, its range and the order of the settings determine both the statistical and the systematic uncertainty of a measurement.

<p align="center">
  <img src="../../figures/wiki_acquisition.png" width="100%" alt="Laser frequency against time for a slow sweep over one line and fast sweeps over all lines, and the uncertainty of the polarizability against the recording time">
</p>

**Fig. 1. Slow and fast sweeps.** *(a) Laser frequency in a slow sweep over one line (blue) and in fast sweeps over all four (orange). Gray: positions of the lines. (b) Statistical uncertainty of the polarizability, for three powers and a waist of 25 µm. The gray line is the contribution of the instrumental imperfections.*

## Maximizing the time on resonance

The noise originates from the number of detected photons. The statistical uncertainty is therefore determined by the time that the laser spends on the lines. The number of samples is irrelevant as long as a line contains at least about ten of them across its width. Twice as many samples in the same time have a higher noise each and contain the same information.

A slow sweep over 50 MHz spends its entire time on the line. A fast sweep over all four lines covers 8600 MHz and spends most of its time between them. For the same statistical uncertainty it requires about forty times more time (Fig. 1b).

## Detecting drifts with fast sweeps

The noise is not the only source of uncertainty. The laser frequency and the temperature drift, and the sweep itself is not perfectly linear. Such errors do not average out if they repeat in every sweep. Fast upward and downward sweeps make them observable:

- a drift is the same for the upward and the downward sweep,
- a delay of the detector displaces the two in opposite directions,
- four lines at known intervals test the linearity of the frequency axis.

The modulator provides two advantages. Its replicas fill a part of the empty range between the lines, and each of them contributes information (dashed line in Fig. 1b).

## Choosing the vapor temperature

The signal increases with the density of the vapor, which favors a hot cell. However, a dense vapor reabsorbs its fluorescence (radiation trapping), and it amplifies the infrared fluorescence of the first decay. Both effects resemble a stronger saturation. Between 90 and 130 °C the total uncertainty of the polarizability decreases only from 3.6 to 3.0% ([chapter 14](../../chapters/14_intensity/APPENDIX.md#vapor-temperature)). The simulated experiments therefore have 110 °C, and the proposed campaign has 95 °C.

## Aligning the retroreflected beam

The two photons of an excitation originate from two beams. If the retroreflected beam does not coincide with the forward beam, the intensity at the atoms is lower than the power meter indicates, and the line shape changes. Four parameters describe a small misalignment: the lateral displacement and the tilt of the axis, the difference of the waists and the axial distance of the foci ([chapter 4](../../chapters/04_beams/APPENDIX.md#misalignment-of-the-retroreflected-beam)).

If a single-mode fiber delivers the beam, the light that is coupled back into this fiber tests all four parameters simultaneously. It is maximal for two equal beams. The mirror adjusts the displacement and the tilt, and the lens behind the cell adjusts the axial position of the focus. This lens should be mounted on a translation stage along the beam, because a displacement of the lens by δ moves the focus of the retroreflected beam by 2δ.

## Randomizing the order of the settings

If the power decreases from high to low values during the day, any change with time is indistinguishable from an effect of the power. The data of 2025 were recorded in this order ([chapter 16](../../chapters/16_data_2025/README.md)). A random order of the settings separates the two. Settings that change within a second, such as the power and the modulation, can even alternate from recording to recording. The drift of the laser then averages out, and the line centers can be compared.

[Chapter 17](../../chapters/17_new_campaign/README.md) combines these rules in a proposed schedule and tests it on simulated recordings.

## Example

The following program calculates the uncertainty of the polarizability after one hour of slow sweeps at three powers:

```python
from rb5s6s.design import Run, errors, information
from rb5s6s.model import COMPLETE

sweeps = 3600 * 85 / 50 / 3  # at each power, for 50 MHz at 85 MHz per second
runs = [Run(COMPLETE.with_(power=p, waist=25e-6), sweeps) for p in (0.075, 0.15, 0.225)]
names, matrix = information(runs)
print(f"{100 * errors(matrix, names)['alpha']:.1f}%")
```
