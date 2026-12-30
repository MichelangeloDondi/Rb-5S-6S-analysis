# Digital twin

The digital twin is a simulation of the complete measurement, from the atoms to the samples of the oscilloscope. Its sweeps have the format of the measured ones (Fig. 1) and are processed by the same analysis.

<p align="center">
  <img src="../../figures/wiki_twin.png" width="100%" alt="The experiment and the digital twin yield sweeps that are processed by the same noise model and joint fit">
</p>

**Fig. 1. Experiment and digital twin.** *Above, a measured sweep of the ⁸⁵Rb F = 3 → 3 line at 130 °C and 225 mW. Below, a simulated one for the same condition.*

## Contents of the simulation

- The line is the sum over the thermal trajectories through the calculated beam, with the natural width, the collisions and the laser linewidth.
- The noise of the detector follows the measured noise model, with a constant part and the shot noise of the light.
- The sweep rate has the measured variation from sweep to sweep and the uncertainty of the calibration.
- The conditions, the heights of the lines and the number of sweeps are those of 2025, or those of a proposed campaign.

## Applications

The twin tests the analysis. The fit must recover the injected value within the reported uncertainty. This procedure is the [injection-recovery test](injection-recovery.md).

The twin also quantifies the effect of an assumption, for example if the simulation and the fit use different beam waists.

The uncertainty of a new campaign can be calculated before the measurement. The twin shows that more sweeps alone would improve the self-broadening coefficient only slightly, and it identifies the calibrations that would improve it (Fig. C2c of the [campaign page](../CAMPAIGN.md#forecast-of-the-uncertainty)).

A second twin simulates a proposed measurement of the polarizability recording by recording, with a nonlinear and drifting frequency sweep. Its analysis does not use the injected values and recovers them within the reported uncertainties ([chapter 17](../../chapters/17_new_campaign/README.md#results-of-100-simulated-measurements)).

## Limitations

The twin contains only the physics of its model. An effect that is absent from both the twin and the fit remains undetected, so their agreement tests the analysis alone. The residuals of the measured sweeps test the model.

## Example

The following program calculates the uncertainty of a campaign from simulated sweeps without noise. Their fit yields the average uncertainty directly and requires no repetition:

```python
from rb5s6s.campaign import fit_campaign
from rb5s6s.twin import Truth, settings_2025, simulate

truth = Truth()
campaign = simulate(settings_2025(), truth, None)
fit = fit_campaign(campaign, truth.lines, density_law=True)
print(f"error of beta: {1e3 * fit.error('beta'):.2f} kHz per 1e12 atoms per cm^3")
```
