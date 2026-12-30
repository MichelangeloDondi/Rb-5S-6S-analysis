# Improving the self-broadening coefficient

This page concerns one result of a new campaign, the collisional broadening of the line. The complete campaign, with the polarizability as its main result, is described in [chapter 17](../chapters/17_new_campaign/README.md).

A fit of the data of 2025 in the weak-field limit determines the self-broadening coefficient with an uncertainty of 1.1 kHz per 10¹² cm⁻³. The complete model shows that the value also depends on assumptions that these data cannot test ([chapter 16](../chapters/16_data_2025/README.md)). The digital twin identifies the contributions that limit the uncertainty and the measures that reduce them. The proposal below is a separate campaign for this coefficient. It retains the apparatus and the conditions of 2025 and changes the calibrations.

<p align="center">
  <img src="../figures/campaign.png" width="100%" alt="Proposed layout, one simulated record of the frequency scan, and the schedule of eight days">
</p>

**Fig. C1. Proposed campaign.** *(a) Layout, with the additional components in blue. (b) Simulated fast sweep across the four components in both directions, without the Doppler-broadened background. The inset shows a slow sweep of one component with its [sidebands](wiki/modulation-sidebands.md). (c) Schedule in days in the laboratory.*

## Modifying the apparatus

### Calibrating the frequency scale in every sweep

In 2025 the modulator was on only in separate calibration sweeps, and the sweep rate changed between them and the measurement. With the modulator always on, each sweep contains its own scale (Fig. C1b). For the strongest line the sidebands of a single sweep determine this scale to 0.07%, and to 0.2% for a typical condition. The uncertainty of the collisional width increases by only 10%. Before and after each condition, fast sweeps across all four components add the known hyperfine intervals as a scale of several gigahertz. The ramp is recorded with the signal, which determines the direction of every sweep and reveals the hysteresis between the two directions.

### Filtering and measuring the beam profile

In 2025 the aperture of the modulator clipped the beam. A telescope now reduces the beam diameter below the aperture, and a single-mode fiber after the modulator provides a clean profile. The polarizer of 2025 is omitted, because the beam splitter already polarizes the light.

The lens after the fiber and the first lens before the cell image the end face of the fiber onto the focus. The waist is the radius of the fiber mode times the ratio of the two focal lengths, so another lens after the fiber provides a second waist. A mirror on a flip mount after the first lens directs the beam to a camera in its focal plane. The waist is then known to 1%. The transit-time broadening changes with the waist and the collisional broadening is constant, which tests the separation of the two. The light that is coupled back into the fiber quantifies the overlap of both beams ([chapter 4](../chapters/04_beams/README.md#mismatch-of-the-retroreflected-beam)).

The mirror of 2025 was flat. A tilt of the mirror by 0.1 mrad displaces the focus of the retroreflected beam by 30 µm, and at a waist of 43 µm the signal decreases to 64%. A cat's eye behind the cell avoids this sensitivity. It consists of a lens with the mirror in its focal plane. A tilt of the mirror then leaves the position of the retroreflected focus unchanged and affects only the angle of the beam. The distance between this lens and the mirror determines the axial position of the retroreflected focus.

### Increasing the collection efficiency

The 18 mm lens is moved to its focal distance from the atoms and then collects 2.3% of the fluorescence, compared with 1.0% in 2025. The filter is placed in the collimated light behind it. A second lens images the beam on a slit before the photomultiplier, and the slit defines the detected length.

### Measuring the vapor density

At present the density is derived from the temperature of the cell and has an uncertainty of 13%, the largest contribution to the uncertainty of the coefficient. The thermocouples are in contact with the copper block, whereas the coldest point of the glass determines the density. The absorption of light measures the density directly, in the same way as absorption imaging determines the number of cold atoms. A weak beam at 780 nm, resonant with rubidium, passes through the cell beside the drive beam. A photodiode records the fraction of the light that the vapor absorbs, which determines the number of atoms along the path.

At 130 °C the vapor absorbs all light at the center of the line. The 780 nm laser is therefore swept over several gigahertz, and the density follows from the wings of the line. Measured and calculated absorption agree within 0.2% for this line at room temperature ([Siddons et al. 2008](https://doi.org/10.1088/0953-4075/41/15/155004)). At the densities considered here the calculation also requires the self-broadening of the line. With it the agreement is 0.1% for the neighboring line at 795 nm up to 170 °C ([Weller et al. 2011](https://doi.org/10.1088/0953-4075/44/19/195006)). The forecast assumes 2%. The 795 nm filter of the detector blocks the 780 nm light.

## Forecast of the uncertainty

<p align="center">
  <img src="../figures/twin.png" width="100%" alt="Recovery of injected coefficients, effect of an incorrect waist, and forecast of the uncertainty of a new campaign">
</p>

**Fig. C2. Tests of the analysis with the digital twin and forecast of the next campaign.** *(a) Coefficients recovered from 60 simulated campaigns for each injected value, with their mean and standard deviation. The means exceed the injected values by 0.2 standard uncertainties. (b) The same for a focus of 43 µm and fits that assume different waists. (c) Forecast of the uncertainty for more sweeps and improved calibrations.*

Figure C2c shows the uncertainty predicted by the twin. With the calibrations of 2025 it decreases only from 1.0 to 0.8 kHz per 10¹² cm⁻³ when the number of sweeps increases a hundredfold. With the proposed changes it falls below the uncertainty of the theory of 0.37 with fewer than 20 sweeps per condition, and reaches 0.18 with 100. A thermometer calibrated to 0.5 °C without the absorption measurement would yield 0.36 with 100 sweeps, limited by the vapor-pressure law. The [forecast](../analysis/5_campaign_forecast.py) uses the noise of 2025 and the frequency scale determined by the sidebands of each sweep.

One hundred slow sweeps of one second in each of the 32 conditions take one hour of recording. The duration of the campaign is determined by the cell temperature, which requires hours to settle, and by the calibrations.

## Schedule

The first day is assigned to the lock of the laser, the beam profile and the frequency scale. The temperature series is then recorded once upward and once downward, so that a drift appears as a difference between the two. The power series is recorded in random order and at two waists. The spectra at low power, where the light shift is smallest, test the transit-time broadening alone. The last day is reserved for conditions that failed a check.

The power series can also measure the light shift, if sweeps at low and at high power alternate faster than the laser drifts. The line center and the [asymmetry](METHODS.md#distribution-of-the-light-shift) change with the power, and the recorded sweep direction determines the sign. This measurement distinguishes between the two calculated values of the [differential polarizability](METHODS.md#sign-of-the-light-shift).

## Preparing the campaign

The twin can simulate the slow sweeps of any list of conditions and process them with the [analysis](../analysis/4_twin_recovery.py). For this purpose the proposed conditions replace the [settings](../rb5s6s/twin.py) of 2025. The forecast includes the sidebands. Their simulation in the sweeps, the ramp and the absorption measurement remain to be added.
