# 17. Measuring the polarizability in a new campaign

The displacement of a line in a focused beam yields only the product of the polarizability and the intensity at the atoms. The line shape also contains the saturation, which follows from the intensity and a calculated matrix element. This chapter proposes a measurement of <!--v:hours-->5.5<!--/v--> hours that uses both, and simulates it recording by recording. The intensity, the scale factor of the saturation and the divergence of the beams are free parameters of the joint fit.

<p align="center">
  <img src="images/new_campaign.png" width="100%" alt="A simulated recording of five seconds with 32 lines, the strongest component with and without modulation, deviation of the fitted polarizability from the true one in 100 simulated measurements, and normalized deviations of ten parameters">
</p>

**Fig. 17.1. Simulated measurements of the polarizability.** *(a) One wide recording of 5 s. Shaded: sweeps with the modulator on. Gray: voltage of the sweep (arbitrary scale). (b) Strongest component without and with modulation. (c) Deviation of the fitted polarizability from the true one in <!--v:measurements-->100<!--/v--> measurements. The true values were drawn at random. (d) Deviations of ten parameters divided by their uncertainties, with their means (diamonds). Shaded: one and two uncertainties. M² is the beam quality factor.*

In <!--v:measurements-->100<!--/v--> simulated measurements with randomly drawn parameters the fitted polarizability deviates from the true one by <!--v:deviation-->3.0%<!--/v--> (root mean square, Fig. 17.1c). The statistical uncertainty of this value is <!--v:deviation, error-->0.3%<!--/v-->. The line-center analysis of the same hours would reach <!--v:usual, very good-->3.4%<!--/v--> if the intensity is measured to 1.7%, and <!--v:usual, average-->4.7%<!--/v--> if it is measured to 3.6%. The joint fit is therefore about as precise as the line-center analysis with an intensity measured to 1.7%, and it does not require this measurement. No experiment has tested this forecast yet.

## Separating the polarizability from the intensity

<p align="center">
  <img src="images/principle.png" width="100%" alt="The strongest component without and with phase modulation, light shift, loss of height and displacement of its replicas, and the plane of intensity and polarizability with the uncertainties of three stages of the measurement">
</p>

**Fig. 17.2. Principle of the measurement.** *(a) Calculated strongest component without and with phase modulation, at 225 mW with a waist of 25 µm and a modulation at 40 MHz. (b) Light shift at the center of the focus, (c) loss of height by saturation and optical pumping and (d) displacement by the other replicas, for each replica. Gray: without modulation. (e) Intensity at the atoms, the geometric mean of both beams, and polarizability. Ellipses: one standard uncertainty for the calculated saturation, for one setting, for one setting with modulation in half of the sweeps and for all settings. Bands: light shift and intensity as determined by all settings. Dots: the 100 simulated measurements divided by the true values, with scale factors of the saturation between zero and 1.1.*

The light shift determines the product of the polarizability and the intensity, which is a falling curve in Fig. 17.2e. With one setting any point near this curve describes the line, and the polarizability is determined only to <!--v:one setting-->18%<!--/v-->.

A phase modulation separates the two quantities. The replicas have different Rabi frequencies at the same light shift ([chapter 6](../06_modulator/README.md)). Their loss of height by saturation therefore determines the intensity, and their common asymmetry determines the light shift. The ratio of the two yields the polarizability with a two-photon matrix element that is calculated to 0.2%.

The saturation alone determines only the product of its scale factor and the square of the intensity. The light that is resonant with the other replicas displaces each replica (Fig. 17.2d). This displacement depends on the intensity alone, so it separates the two. In the simulated measurements the errors of the intensity and of the polarizability compensate each other. The intensity scatters by <!--v:scatter of the intensity-->2.9%<!--/v--> and the light shift by <!--v:scatter of the light shift-->1.0%<!--/v-->.

## Recording wide and narrow sweeps

Each recording contains 500,000 samples in 5 s. In a wide recording the laser sweeps over the four components four times in each direction, which yields 32 lines (Fig. 17.1a). In a narrow recording it crosses only the strongest component, 200 times at the same speed. A phase modulator at 40 MHz is on in half of the sweeps, except at 125 °C, where it is always on. The two states alternate in an order that cancels a linear or quadratic drift of the laser in the mean of both directions. The modulator of 2025 operated at 12.5 MHz, where the replicas of the line overlap.

The waist is 25 µm. It results from a fiber mode with a radius of 3.3 µm, a lens of 20 mm after the fiber and the lens of 150 mm before the cell. The [appendix](APPENDIX.md) shows how such a small waist affects the line. Most recordings are taken at 95 °C, since radiation trapping increases with the temperature ([chapter 5](../05_collisions_laser/README.md)).

## Choosing the settings

<p align="center">
  <img src="images/settings.png" width="100%" alt="Calculated uncertainties of seven parameters while the settings of the campaign are added successively">
</p>

**Fig. 17.3. Separation of the parameters by the groups of settings.** *Calculated uncertainties of seven free parameters while the settings are added from left to right, always for <!--v:hours-->5.5<!--/v--> hours of recording. The intensity is that of the forward beam for the calculated waist. The prior uncertainty is 4% for the power ratio of the beams and 20% for the radiation trapping. M² is the beam quality factor, which determines the divergence of the beam. The uncertainty of the self-broadening is given relative to 3.5 kHz per 10¹² cm⁻³. Uncertainties above 60% are omitted.*

Figure 17.3 shows the uncertainties while the settings are added. A single setting without modulation cannot separate the parameters, because a lower intensity with a larger scale factor of the saturation and a higher polarizability yields nearly the same line. The modulation reduces the uncertainty of the polarizability to <!--v:modulator-->4.5%<!--/v-->. Four modulation depths and four powers from 75 to 225 mW provide little further improvement, but they test the model.

The temperatures of 110 and 125 °C determine the collisions and the radiation trapping, because both increase with the density. At 125 °C the modulator is on in all sweeps. Without modulation the excited atoms would [amplify](../05_collisions_laser/APPENDIX.md#gain-along-the-beam-axis) the infrared fluorescence of the decay, which the model does not contain. A filter that attenuates the retroreflected beam to one quarter determines the power ratio of the two beams. With a waist of 43 µm, or with half of the magnification, the detector images another part of the diverging beam.

In a wide recording the laser frequency is within 145 MHz of the strongest line for 3% of the time, and in a narrow one for 84%. If every second recording is narrow, the uncertainty of the polarizability decreases from <!--v:wide recordings-->3.3%<!--/v--> to <!--v:calculated-->1.5%<!--/v-->. The scale factor of the saturation is then determined to <!--v:calculated, size-->1.7%<!--/v--> and does not have to be assumed.

## Calibrating the frequency axis

<p align="center">
  <img src="images/calibration.png" width="100%" alt="The first 0.2 seconds of a narrow recording, and the error of the frequency axis of the wide recordings before and after the calibration">
</p>

**Fig. 17.4. Calibration of the frequency axis of each recording.** *(a) First 0.2 s of a narrow recording. Shaded: sweeps with the modulator on. Gray: voltage of the sweep (arbitrary scale). (b) Root mean square error of the axis of the wide recordings, for upward (solid) and downward sweeps (dashed). Dotted: the four components.*

In the simulation the laser frequency follows the voltage of the sweep with a hysteresis of about 2%, a creep after each turning point and a lag of 0.3 ms. A linear axis would have errors of up to <!--v:axis, linear-->170 MHz<!--/v-->. The replicas of a line are separated by 40 MHz and determine the local sweep rate. The intervals between the four components, assumed to be known to 0.1 MHz, determine the scale. After the calibration (Fig. 17.4b) the root mean square error of the axis is <!--v:axis, near-->0.2 MHz<!--/v--> at the lines and <!--v:axis, between-->0.5 MHz<!--/v--> over the whole range between them.

## Results of 100 simulated measurements

The true parameters of each measurement are drawn at random, and the analysis does not use them. The polarizability lies between 0.7 and 1.4 of the calculated one, for example, and the scale factor of the saturation between 0 and 1.1. The sign is that of the [calculation](../../README.md#sign-of-the-light-shift), and a [further test](#determining-the-sign) draws it at random. A measurement consists of <!--v:recordings-->3960<!--/v--> recordings, which yield 240 mean spectra for one joint fit. Before them, 52 recordings calibrate the sweep in four minutes. This time and the time to change the settings and to heat the cell are not included in the <!--v:hours-->5.5<!--/v--> hours.

The analysis was completed on earlier simulations, before the measurements shown here were simulated. In one of the fits the first stage converged to a secondary minimum, with almost four times the expected χ². In such a case the program restarts from other initial values. The uncertainties of the fit include the slow frequency noise of the laser, which displaces the replicas of a line relative to each other during a sweep. The fit estimates the magnitude of this noise from the scatter of the lines.

I had planned 50 measurements. After 46 of them the deviations of the polarizability were 1.28 times the uncertainty (root mean square), above the limit of 1.25 that I had set in advance, so I simulated 50 more. This factor is <!--v:scatter, first half-->1.26 ± 0.13<!--/v--> for the first 50 measurements, <!--v:scatter, second half-->1.10 ± 0.11<!--/v--> for the second 50 and <!--v:scatter-->1.18 ± 0.08<!--/v--> for all of them. The fit therefore underestimates its uncertainties by about this factor.

The fitted polarizability agrees with the true one within one uncertainty in <!--v:within one-->61<!--/v--> measurements and within two in <!--v:within two-->92<!--/v-->, where <!--v:expected within one-->68<!--/v--> and <!--v:expected within two-->95<!--/v--> are expected. The uncertainty depends on the true parameters and has a median of <!--v:error-->2.2%<!--/v-->. The deviation is below 3% in <!--v:within 3%-->78<!--/v--> measurements, and the largest one is <!--v:largest deviation-->13%<!--/v-->. The mean deviation of the polarizability is <!--v:mean deviation-->+0.05 ± 0.12<!--/v--> of its uncertainty. Among the other nine parameters in Fig. 17.1d the most significant mean deviation is that of the <!--v:most significant-->width at zero density<!--/v-->, with <!--v:its mean deviation-->+0.28 ± 0.10<!--/v-->.

The light shift at the center of the focus is determined to <!--v:light shift-->0.9%<!--/v--> (median). The polarizability is therefore limited by its separation from the intensity (Fig. 17.2e, [chapter 9](../09_identifiability/README.md)).

## Determining the sign

<p align="center">
  <img src="images/signs.png" width="85%" alt="Calculated lines at 75 and 225 mW for both signs of the light shift, and the fitted against the true polarizability in 20 simulated measurements">
</p>

**Fig. 17.5. Sign of the polarizability.** *(a) Calculated strongest component at 75 mW (dashed) and 225 mW (solid) for both signs of the light shift. (b) Fitted against true polarizability in <!--v:random signs-->20<!--/v--> simulated measurements with a random sign, with uncertainties of 0.01 to 0.05. Gray line: equal values.*

The sign of the light shift is the direction in which the line moves with the power (Fig. 17.5a). In <!--v:random signs-->20<!--/v--> further simulated measurements it was drawn at random. The analysis fits each of them from initial values with either sign and accepts the fit with the lower χ². The accepted fit has the true sign in all of them (Fig. 17.5b). Of the 20 fits that start from the wrong sign, <!--v:wrong starts that end-->6<!--/v--> reach a minimum, with a χ² that exceeds that of the accepted fit by at least <!--v:wrong sign, worse by at least-->21,000<!--/v--> for <!--v:sign, degrees of freedom-->406,000<!--/v--> degrees of freedom.

## Deviations from the assumptions

The joint fit was repeated with <!--v:faults-->10<!--/v--> deviations from its assumptions. A saturation that is 40% weaker is recovered, because its scale factor is a free parameter. Four other deviations concern parameters far outside of their assumed uncertainty, such as a halo with 5% of the power. Five are absent from the model, such as a power-dependent focus. Nine of the ten change the polarizability by at most <!--v:other faults-->0.9%<!--/v-->.

The largest effect is that of a modulator that absorbs 1% of the power. It changes the polarizability by <!--v:fault, modulator-->2.0%<!--/v--> without a noticeable increase of χ². The power behind the modulator therefore has to be recorded in every sweep together with the state of the modulator, and the power of the retroreflected beam has to be measured as well.

These results apply to the noise and the imperfections contained in the simulation. The noise of the stabilized laser is an assumption, with a flicker noise of 0.14 to 0.37 MHz and a drift of 0.06 MHz from one recording to the next. The mismatch of the two beams is assumed to be known to about 1% of the light that is coupled back into the fiber. If it is known five times less accurately, the calculated uncertainty increases from <!--v:calculated-->1.5%<!--/v--> to <!--v:poor beams-->1.8%<!--/v-->.

The lines of 2025 do not broaden with the power, for a reason not yet known ([chapter 16](../16_data_2025/README.md#scale-factor-of-saturation-and-radiation-trapping)). Even if the new lines showed no saturation, the replicas would determine the intensity, because each of them is slightly shifted by the light that is resonant with the others. The calculated uncertainty is <!--v:no saturation-->2.5%<!--/v--> in this case, and the simulated measurements contain scale factors down to zero.

The simulation and the fit use the same equations for the atoms. A [second program](APPENDIX.md#verifying-the-line-with-a-three-dimensional-simulation) that follows the atoms in three dimensions agrees within 0.03% of the height. With modulation its central replica is lower by 0.16%. If measured lines followed the second program, the polarizability would change by <!--v:second program-->0.9%<!--/v-->, so the analysis of measured recordings has to include this effect. A [second appendix](AVERAGES.md) examines a drift of the laser, imperfect beams and another scale factor of the saturation on a simpler campaign.

The [measurement of the vapor density](../../docs/CAMPAIGN.md) for the self-broadening coefficient is described on a separate page.

## Planning the first day

1. Test the fast sweep over 8.6 GHz in 0.6 s, and record its ramp on the second channel.
2. Translate the lens behind the cell along the beam until the light coupled back into the fiber is maximal. Image both foci, and measure the power of both beams at the cell. A known intensity reveals the effects that are [degenerate with it](../13_total_error/APPENDIX.md#effects-degenerate-with-the-intensity).
3. Record one power series in random order, with and without a neutral density filter before the detector.
4. Rotate one polarization by 90°. Only the Doppler background must remain.

## Reproducing the results

```bash
python chapters/17_new_campaign/run.py              # figures and numbers, one minute
python chapters/17_new_campaign/checks.py           # checks
python chapters/17_new_campaign/run.py measure 251 254 # four simulated measurements and their joint fits, half an hour
python chapters/17_new_campaign/run.py signs 401 403 # three measurements with a random sign, fitted from either sign, one to two hours
python chapters/17_new_campaign/run.py settings     # calculated uncertainties of all settings, two minutes
python chapters/17_new_campaign/run.py faults       # fits with instrumental imperfections, half an hour
python chapters/17_new_campaign/run.py axis         # error of the frequency axis, two minutes
```

The program has four parts. The [plan](plan.py) contains the settings and the true parameters. The [recordings](recordings.py) are generated from it, and the [calibration](calibration.py) converts them into mean spectra for the [joint fit](fit.py).
