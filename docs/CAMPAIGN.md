# A better self-broadening coefficient

This page is about one result of a new campaign, the broadening of the line by collisions. The plan of the whole campaign, with the polarizability as its main result, is in [chapter 17](../chapters/17_new_campaign/README.md).

A fit of the data of 2025 that takes the light as weak gives the self-broadening coefficient with an error of 1.1 kHz per 10¹² cm⁻³. The complete model shows that the value also depends on assumptions that these data cannot test ([chapter 16](../chapters/16_data_2025/README.md)). The digital twin shows what limits the error and what would improve it. The proposal below is a campaign of its own for this coefficient. It keeps the apparatus and the conditions of 2025 and changes the calibrations.

<p align="center">
  <img src="../figures/campaign.png" width="100%" alt="Proposed layout, one simulated record of the frequency scan, and the schedule of eight days">
</p>

**Fig. C1. Proposal.** *(a) Layout, with the parts to add in blue. (b) Simulated fast sweep across the four components in both directions, without the Doppler-broadened background. The inset shows a slow sweep of one component with its [sidebands](wiki/modulation-sidebands.md). (c) Schedule in days in the laboratory.*

## Changes

### Frequency scale in every sweep

In 2025 the modulator was on only in separate calibration sweeps, and the sweep rate changed between them and the measurement. With the modulator always on, each sweep carries its own scale. For the strongest line the sidebands of a single sweep give this scale to 0.07 percent, and to 0.2 percent for a typical condition. The error of the collisional width grows by only 10 percent. Before and after each condition, fast sweeps across all four components add the known hyperfine intervals as a scale of several gigahertz. The ramp is recorded with the signal, which gives the direction of every sweep and shows the hysteresis between the two directions.

### Clean and measured beam

In 2025 the aperture of the modulator cut the edge of the beam. A telescope now makes the beam small enough to pass, and a single-mode fiber after the modulator gives it a clean profile. The polarizer of 2025 is left out, because the beam splitter already polarizes the light.

The lens after the fiber and the first lens before the cell form an image of the end of the fiber at the focus. The waist is the radius of the fiber mode times the ratio of the two focal lengths, so another lens after the fiber gives a second waist. A mirror on a flip mount after the first lens sends the beam to a camera in its focal plane. The waist is then known to one percent. The transit broadening changes with the waist and the collisional broadening does not, which tests the separation of the two. The light that returns into the fiber shows when both beams are equal ([chapter 4](../chapters/04_beams/README.md#the-returning-beam)).

The mirror of 2025 was flat. If it tilts by 0.1 mrad, the returning focus moves by 30 µm, and at a waist of 43 µm the signal falls to 64 percent. A cat's eye behind the cell avoids this. It is a lens with the mirror in its focus. A tilt of the mirror then leaves the returning focus at its place and changes only the angle of the beam. The distance between this lens and the mirror sets the place of the returning focus along the beam.

### More light on the detector

The 18 mm lens moves to its focal distance from the atoms and then collects 2.3 percent of the light in place of 1.0 percent. The filter stands in the parallel light behind it. A second lens images the beam on a slit before the photomultiplier, and the slit sets the length of the beam that the detector sees.

### Measured vapor density

The density now follows from the temperature of the cell and has an uncertainty of 13 percent, the largest contribution to the error of the coefficient. The thermocouples touch the copper block, while the coldest point of the glass sets the density. The absorption of light measures the density directly, in the same way as absorption imaging counts cold atoms. A weak beam at 780 nm, resonant with rubidium, passes through the cell beside the drive beam. A photodiode records how much of it the vapor absorbs, and this fraction gives the number of atoms along the path.

At 130 °C the vapor absorbs all light at the center of the line. The 780 nm laser is therefore swept over several gigahertz, and the density follows from the wings of the line. Measured and calculated absorption agree within 0.2 percent for this line at room temperature ([Siddons et al. 2008](https://doi.org/10.1088/0953-4075/41/15/155004)). At the densities used here the calculation also needs the self-broadening of the line. With it the agreement is 0.1 percent for the neighboring line at 795 nm up to 170 °C ([Weller et al. 2011](https://doi.org/10.1088/0953-4075/44/19/195006)). The forecast assumes 2 percent. The 795 nm filter of the detector blocks the 780 nm light.

## Forecast

<p align="center">
  <img src="../figures/twin.png" width="100%" alt="Recovery of injected coefficients, effect of a wrong waist, and forecast of the uncertainty of a new campaign">
</p>

**Fig. C2. The digital twin tests the analysis and forecasts the next campaign.** *(a) Coefficients recovered from 60 simulated campaigns for each injected value, with their mean and standard deviation. The means lie 0.2 standard errors too high. (b) The same for a focus of 43 µm and fits that assume different waists. (c) Forecast of the uncertainty for more sweeps and better calibrations.*

Figure C2c shows the uncertainty that the twin predicts. With the calibrations of 2025 it falls only from 1.0 to 0.8 kHz per 10¹² cm⁻³ when the number of sweeps grows a hundredfold. With these changes it falls below the uncertainty of the theory of 0.37 before 20 sweeps per condition, and reaches 0.18 after 100. A thermometer calibrated to 0.5 °C in place of the absorption measurement would give 0.36 after 100 sweeps, limited by the vapor-pressure law. The [forecast](../analysis/5_campaign_forecast.py) uses the noise of 2025 and the frequency scale that the sidebands of each sweep give.

A hundred slow sweeps of one second in each of the 32 conditions take one hour of recording. The time of the campaign goes into the temperature of the cell, which needs hours to settle, and into the calibrations.

## Schedule

The first day serves the lock of the laser, the beam profile and the frequency scale. The temperature series then runs once upward and once downward, so that a drift appears as a difference between the two. The power series runs in random order and at two waists. The spectra at low power, where the light shift is smallest, test the transit broadening alone. The last day is reserved for conditions that failed a check.

The power series can also measure the light shift, if sweeps at low and at high power alternate faster than the laser drifts. The center of the line and its [asymmetry](METHODS.md#light-shift-distribution) change with the power, and the recorded sweep direction gives the sign. This decides between the two calculated values of the [differential polarizability](METHODS.md#sign-of-the-light-shift).

## Before the campaign

The twin can simulate the slow sweeps of any list of conditions and send them through the [analysis](../analysis/4_twin_recovery.py). The proposed conditions replace the [settings](../rb5s6s/twin.py) of 2025 for this purpose. The sidebands are part of the forecast but not yet of the simulated sweeps. The ramp and the absorption measurement are still to be added.
