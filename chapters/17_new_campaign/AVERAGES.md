# Appendix 17B. Simulating a campaign with averaged sweeps

The versions 7.0 and 7.1 proposed a simpler campaign than that of [chapter 17](README.md), also with <!--v:hours-->5.5<!--/v--> hours but with <!--v:settings-->10<!--/v--> settings. Its simulation begins with the averaged sweeps of every setting, on a frequency axis that is already known to several parts in a thousand. A joint fit then takes one minute. This page uses the campaign to examine the influence of single perturbations on the result.

The simulated campaign determines the polarizability to <!--v:polarizability-->1.2%<!--/v--> and the intensity at the atoms to <!--v:intensity-->2.1%<!--/v-->, if the calculated magnitude of the saturation is correct. With a free scale factor of the saturation the polarizability is determined to <!--v:size, free-->3.3%<!--/v-->. The line-center analysis reaches <!--v:usual, average-->4.7%<!--/v--> with a typical intensity calibration and <!--v:usual, very good-->3.4%<!--/v--> with a precise one.

<p align="center">
  <img src="images/averages.png" width="100%" alt="A simulated record of five seconds with six passes over the four components, one component with its replicas, normalized deviations of the fitted parameters in 200 simulated campaigns, and forecast of the uncertainty against the recording time">
</p>

**Fig. A17.3. Simulated campaign with averaged sweeps.** *(a) One recording of 500,000 samples in 5 s: signal (blue) and detuning (red). (b) Strongest component with its replicas after half an hour, with the model (line). (c) Fitted minus true values divided by their uncertainties in 200 campaigns, with median and central 68% (black). (d) Uncertainty of the polarizability against the recording time.*

## Choosing the settings

All recordings are wide ones. The laser sweeps six times over all four components in 5 s. The waist is 25 µm, and the vapor temperature is 95 °C in the first two series.

<p align="center">
  <img src="images/averages_settings.png" width="62%" alt="The ten settings in the plane of power and Rabi frequency of the central replica">
</p>

**Fig. A17.4. Settings of the campaign.** *Rabi frequency of the central replica at the center of the focus against the power. Blue: five modulation depths at 225 mW. Orange: three powers at a constant Rabi frequency of the central replica. The setting with the open symbol is repeated at 110 and 125 °C.*

The series of the modulation depth (Fig. A17.4) changes the Rabi frequency at constant light shift, and the series with a constant carrier changes the light shift at constant Rabi frequency. The two higher temperatures separate collisions and radiation trapping from all other effects. The setting without modulation has the strongest excitation and takes one hour.

Every other setting takes half an hour. The first two series alternate from recording to recording, and their order is reversed after every cycle, so a linear drift of the laser cancels. The forecast assumes a residual drift of 3 kHz. A setting that is recorded twice in every cycle tests this assumption.

## Results of the simulation

The simulated recordings contain <!--v:quantities-->95<!--/v--> unknown parameters, with all imperfections of [chapter 13](../13_total_error/README.md). In <!--v:campaigns-->200<!--/v--> campaigns <!--v:inside-->70%<!--/v--> of the main parameters lie within one standard uncertainty, as expected. The deviations of the polarizability divided by its uncertainty (Fig. A17.3c) have the mean <!--v:mean deviation-->−0.01 ± 0.07<!--/v--> and the standard deviation <!--v:scatter-->0.96 ± 0.05<!--/v-->, so the reported uncertainty is correct.

The statistical contribution is <!--v:noise-->0.6%<!--/v-->. The mismatch of the beams adds <!--v:share, beams-->0.7%<!--/v-->, the drift of the laser <!--v:share, laser-->0.5%<!--/v-->, the power meter <!--v:share, meter-->0.3%<!--/v--> and the ripples of the sweep <!--v:share, ripples-->0.1%<!--/v-->. The calculated matrix element adds 0.2%. A drift of 10 kHz between the settings increases the uncertainty to <!--v:drift of 10 kHz-->1.6%<!--/v-->, one of 30 kHz to <!--v:drift of 30 kHz-->2.2%<!--/v--> and an unconstrained drift to <!--v:free laser-->2.4%<!--/v-->.

The calculated magnitude of saturation, optical pumping and radiation trapping is the most important assumption. If all three were 10% weaker, the polarizability would have a bias of <!--v:size, wrong-->9.1%<!--/v--> and $\chi^2$ would increase by only <!--v:size, chi2-->6<!--/v-->. Without the setting of the strongest excitation the result changes by <!--v:size, moved-->1.5%<!--/v-->, only slightly more than its standard deviation of <!--v:size, scatter-->1.1%<!--/v-->. The scale factor of these effects should therefore be a free parameter of the fit. The fit then determines the scale factor to <!--v:size, error-->4%<!--/v--> and the polarizability to <!--v:size, free-->3.3%<!--/v-->, or to <!--v:size, measured intensity-->2.3%<!--/v--> with an intensity measured to 1.7%.

A laser with a higher noise at low power, as possible in [2025](../16_data_2025/README.md), changes the polarizability by <!--v:noisier laser-->7.3%<!--/v-->. A smaller waist at low power changes it by <!--v:smaller focus-->3.5%<!--/v-->. With individual widths, waists and intensities for every setting $\chi^2$ decreases by <!--v:noisier laser, chi2-->694<!--/v--> and <!--v:smaller focus, chi2-->1463<!--/v-->, so the sweeps reveal both perturbations. The fit is then unbiased for the laser noise and has a bias of <!--v:smaller focus, fitted-->1.8%<!--/v--> for the waist, with an uncertainty of <!--v:unsteady-->2.8%<!--/v-->.

## Influence of imperfect beams

The mode of a fiber is not exactly Gaussian, and the retroreflected beam never coincides exactly with the forward beam ([chapter 4](../04_beams/README.md)). A separate program calculates the trajectories of the atoms through the fields of two such beams.

<p align="center">
  <img src="images/real_beams.png" width="100%" alt="Profile of the beam of a fiber and of a Gaussian beam, residuals of two fits, and polarizability from the two fits for imperfect beams">
</p>

**Fig. A17.5. Fits to the lines of imperfect beams.** *(a) Intensity in the focal plane for a fiber mode (blue) and a Gaussian beam (gray). (b) Residuals of two fits of the strongest line, divided by the noise. (c) Polarizability from the two fits, relative to the true one.*

A fit that assumes equal Gaussian beams (Fig. A17.5c) has a bias of up to <!--v:real beams, gaussian fit-->1.3%<!--/v--> for the polarizability and <!--v:real beams, gaussian fit, intensity-->5.1%<!--/v--> for the intensity. The spectra do not reveal this bias, since $\chi^2$ increases by only <!--v:real beams, chi2-->31<!--/v-->. With twelve parameters for the deviations the polarizability is accurate to <!--v:real beams, full fit-->0.4%<!--/v-->. The forecast assumes that these parameters are known to about 1% of the light. If they are known five times less accurately, the uncertainty increases to <!--v:share, poor beams-->2.0%<!--/v-->.

## Reproducing the results

```bash
python chapters/17_new_campaign/averages.py          # figures and numbers of this page, two minutes
python chapters/17_new_campaign/averages.py blind    # 201 simulated campaigns and their joint fits, an hour
python chapters/17_new_campaign/averages.py blind 16 # first 17 of these campaigns, five minutes
python chapters/17_new_campaign/averages.py anomaly  # power-dependent lines as in 2025, half an hour
python chapters/17_new_campaign/averages.py beams    # fits of imperfect beams, five minutes
python chapters/17_new_campaign/averages.py size     # strong excitation weaker than calculated, two minutes
python chapters/17_new_campaign/real_beams.py        # lines of imperfect beams on every trajectory, half an hour
```
