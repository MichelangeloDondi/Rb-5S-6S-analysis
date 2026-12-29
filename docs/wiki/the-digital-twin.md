# Digital twin

The digital twin is a simulation of the complete measurement, from the atoms to the samples of the oscilloscope. Its sweeps have the format of the measured ones and go through the same analysis.

<p align="center">
  <img src="../../figures/wiki_twin.png" width="100%" alt="The experiment and the digital twin give sweeps that go through the same noise model and joint fit">
</p>

**Fig. 1. Experiment and digital twin.** *Above, a measured sweep of the ⁸⁵Rb F = 3 → 3 line at 130 °C and 225 mW. Below, a simulated one for the same condition.*

## Contents of the simulation

- The line is the sum over the thermal paths through the calculated beam, with the natural width, the collisions and the laser linewidth.
- The noise of the detector follows the measured law, with a constant part and the shot noise of the light.
- The sweep rate has the measured scatter from sweep to sweep and the error of the calibration.
- The conditions, the heights of the lines and the number of sweeps are those of 2025, or those of a new plan.

## Use

The twin tests the analysis. The value that was put in must come out, within the reported error. This is the [injection-recovery test](injection-recovery.md).

The twin also shows the effect of an assumption, for example if it has one beam waist and the fit another.

The uncertainty of a new campaign can be calculated before it is run. The twin shows that more sweeps alone would hardly improve the self-broadening coefficient, and which calibrations would (Fig. C2c of the [campaign page](../CAMPAIGN.md#forecast)).

A second twin follows a proposed measurement of the polarizability recording by recording, with a sweep that is neither straight nor stable. Its analysis does not know the values that were put in, and they come out within the reported errors ([chapter 17](../../chapters/17_new_campaign/README.md#100-simulated-measurements)).

## Limits

The twin contains the physics that was put into it. An effect that is missing in the twin and in the fit stays unnoticed, so their agreement tests the analysis alone. The residuals of the measured sweeps test the model.

## Example

The error that a campaign would reach, from simulated sweeps without noise. Their fit gives the average error directly and needs no repetition:

```python
from rb5s6s.campaign import fit_campaign
from rb5s6s.twin import Truth, settings_2025, simulate

truth = Truth()
campaign = simulate(settings_2025(), truth, None)
fit = fit_campaign(campaign, truth.lines, density_law=True)
print(f"error of beta: {1e3 * fit.error('beta'):.2f} kHz per 1e12 atoms per cm^3")
```
