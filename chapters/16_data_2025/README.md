# 16. Analyzing the spectra of 2025

With free widths the complete model fits every line of 2025 within the noise, but it does not reproduce the power dependence of the width. The spectra determine how the width increases with the density, whereas the contribution of the collisions depends on the model. If saturation and radiation trapping each have a magnitude between zero and the calculated one, the 159 sweeps yield a self-broadening coefficient of <!--v:one coefficient-->6 ± 2<!--/v--> kHz per 10¹² cm⁻³. The theoretical value is 3.5 ± 0.4. The lines do not show the power broadening that saturation and radiation trapping cause in the model. A common scale factor of both effects is fitted as <!--v:size-->−0.07 ± 0.18<!--/v--> of the calculated magnitude. These spectra do not determine the polarizability.

The light shift is fixed at zero in all fits of this chapter, because the direction of the sweeps was not recorded.

<p align="center">
  <img src="images/data_2025.png" width="100%" alt="Collisional width against density for the four components, Lorentzian width against the power, eight explanations of its change, and coefficients recovered in simulated data sets">
</p>

**Fig. 16.1. Complete model and measured spectra.** *(a) Lorentzian width of the lines at 225 mW beyond the natural width, against the density. Black: joint fit of all sweeps. Gray: theory. (b) The same width at 130 °C against the power. Black: mean of the four components. Dashed: collisions according to the theory. (c) Decrease of χ² by eight explanations relative to a single width for all powers, and the numbers of additional parameters (white). Blue: explanations with a lower intensity at the atoms. (d) Coefficient recovered in simulated data sets (blue), with mean and standard deviation (black, displaced to the right).*

## Data set and experimental conditions

The 159 sweeps cover the four components at five powers and 130 °C, and at three lower temperatures with 225 mW. The frequency axis is known to 0.5 to 0.8% ([chapter 8](../08_recording/README.md)). The laser was recentered manually, so the line centers contain no information. With the beam profile clipped by the [bore of the modulator](../04_beams/README.md), a fit of the waist yields <!--v:waist, calculated light-->43.7 ± 0.4 µm<!--/v--> at the calculated intensity and <!--v:waist-->42.7 ± 0.4 µm<!--/v--> at the intensity that describes the lines best. Both values are close to the assumed 43 µm.

Several conditions of 2025 were not controlled. The waist and the power of the retroreflected beam were not measured, and the coaxial alignment of the two beams was not verified. The lock to the reference cavity did not maintain the frequency of the laser. Several hours passed between the groups of sweeps, and the settings of the oscilloscope changed. Each component was recorded from 225 down to 25 mW, so any change during this time is indistinguishable from an effect of the power. Each sweep contains one component and therefore lacks the known intervals between the four lines and the Doppler background. These spectra cannot determine whether a disagreement originates from the apparatus or from the model. [Chapter 18](../18_other_lines/README.md) tests the model on lines that were measured under known conditions.

## Self-broadening coefficient

<p align="center">
  <img src="images/models.png" width="95%" alt="Self-broadening coefficient from joint fits of the same sweeps, as one value and for six models, and the width at zero density of the complete model at five powers">
</p>

**Fig. 16.2. Coefficient from the same 159 sweeps with different models.** *(a) Self-broadening coefficient at 130 °C. Black: both effects between zero and their calculated magnitude. Blue: single models. The first three of them have a width at zero density for each power, the others have a common one. Open circles: no limit on the parameters. Full circles: positive variance of the laser noise. Squares: positive variance and positive width at zero density. The simplified model assumes weak excitation in a Gaussian beam. Gray: theory. (b) Width at zero density of the complete model for each power, with a positive variance of the laser noise.*

In the joint fit all sweeps share one coefficient, each power has its own width at zero density, and each condition has its own laser noise. The reduced $\chi^2$ is <!--v:chi2-->1.002<!--/v-->. The vapor density contributes a relative uncertainty of 13% to the coefficient.

The coefficient depends on the magnitudes of saturation and radiation trapping, which broaden the lines as collisions do. If every pair of magnitudes between zero and the calculated ones is weighted according to the $\chi^2$ of its joint fit, the coefficient is <!--v:one coefficient, two digits-->5.8 ± 1.6<!--/v-->, or <!--v:one coefficient, each width-->5.4 ± 1.7<!--/v--> with a width at zero density for each power. The errors of the fits are doubled, because the four components scatter by twice their errors.

The complete model with the calculated magnitudes yields <!--v:beta-->3.7 ± 0.7<!--/v--> if the width at zero density may be negative, and <!--v:beta, both limits-->1.5 ± 0.4<!--/v--> otherwise.

The width at zero density should be the same at every power, but it decreases from <!--v:width at no density, 75 mW-->0.11 ± 0.03 MHz<!--/v--> at 75 mW to <!--v:width at no density-->−0.07 ± 0.02 MHz<!--/v--> at 225 mW (Fig. 16.2b). A negative width is unphysical, so the model overestimates the broadening at high power. With one such width for all powers the coefficient (Fig. 16.2a) becomes <!--v:beta, one width-->5.7 ± 0.7<!--/v--> and $\chi^2$ increases by <!--v:each power, better by-->74<!--/v-->. The lower powers were recorded at 130 °C only, so an error in the modeled power dependence is indistinguishable from an increase with the density.

A model without saturation and radiation trapping attributes the broadening by [radiation trapping](../05_collisions_laser/README.md#radiation-trapping) to the collisions. It yields <!--v:beta, weak drive-->5.6 ± 0.7<!--/v--> with one width for all powers, and its $\chi^2$ is lower by <!--v:weak drive, better by-->73<!--/v-->. A nonlinear detector yields <!--v:beta, detector-->8.2 ± 0.7<!--/v-->, and the sweeps at 225 mW alone yield <!--v:beta, 225 mW-->3.9 ± 0.7<!--/v-->.

The laser noise, the radiation trapping, the aperture and the width at zero density are relevant for the coefficient ([appendix](APPENDIX.md)).

## Power dependence of the width

At 130 °C the width beyond the natural width decreases from <!--v:width at 75 mW-->0.30 ± 0.04 MHz<!--/v--> at 75 mW to <!--v:width at 225 mW-->0.05 ± 0.04 MHz<!--/v--> at 225 mW (Fig. 16.1b). Figure 16.1c compares possible causes.

The intensity at the atoms may have been lower than calculated. A common intensity factor for all powers reduces $\chi^2$ by <!--v:less light, better by-->478<!--/v-->, and $\chi^2$ decreases down to the lowest intensity considered, a tenth of the calculated one. The power was measured [behind the cell](../14_intensity/APPENDIX.md#measuring-the-power-behind-the-cell), which excludes a loss at the windows. A misaligned retroreflected beam also [broadens the lines](../04_beams/APPENDIX.md#defocus-of-the-retroreflected-beam), so the measured widths limit the misalignment. At the assumed waist the displacement of the lens behind the cell is at most <!--v:lens, at most-->3.5 mm<!--/v-->, or the separation of the beams at most <!--v:beams apart, at most-->10 µm<!--/v-->. At least <!--v:light left, at least-->87%<!--/v--> of the intensity then remains, so a misalignment does not explain the missing power broadening. A distorted beam, an incorrect power meter or an elliptical polarization remain possible.

Another beam profile with the measured power could also reduce the intensity. Joint fits of all sweeps test this explanation (`results/beams.csv`). They contain the calculated saturation and radiation trapping and allow a random walk of the laser frequency in every sweep. Their $\chi^2$ is compared with that of a fit without the two effects. It is larger by <!--v:focus of 60 µm, worse by-->591<!--/v--> for a waist of 60 µm, and by at least <!--v:clipped beams, worse by at least-->65<!--/v--> for clipped beams with input radii of 0.8 to 3 mm that are aligned or up to 77 µm apart. For two Gaussian beams 56 µm apart it is larger by only <!--v:Gaussian beams 56 µm apart, worse by-->7<!--/v-->, but the aperture of the modulator clips such beams. With the assumed beam profile the sweeps agree with the calculated effects if the Rabi frequency at the atoms was at most half of the calculated one. At this limit $\chi^2$ is larger by <!--v:half the coupling, worse by-->3<!--/v-->.

The linearity of the detector was not measured. A gain that increases by <!--v:detector, growth-->24%<!--/v--> up to the strongest signal compensates the saturation and reduces $\chi^2$ by <!--v:detector, better by-->359<!--/v-->.

The laser noise may also have changed. With a free laser noise in every condition $\chi^2$ decreases by <!--v:laser noise of each line, better by-->466<!--/v--> with 19 additional parameters. A lower intensity reduces it by a further <!--v:less light, free laser noise-->164<!--/v-->, if less than <!--v:most light-->47%<!--/v--> of the intensity remains. A misaligned retroreflected beam accounts for <!--v:returning beam, better by-->64<!--/v--> of this reduction, but only with a waist of <!--v:returning beam, waist-->57 µm<!--/v-->. A smaller focus at low power also explains the widths, but for three of the four lines the signal at 75 mW is only <!--v:signal at 75 mW-->72%<!--/v--> of the value expected in this case.

A lower intensity also explains the negative width, whereas the detector does not. An error of the model would have the same signature. The heights drift by <!--v:drift of the heights-->17 to 29%<!--/v--> relative to the model from 225 to 25 mW.

## Scale factor of saturation and radiation trapping

<p align="center">
  <img src="images/sizes.png" width="55%" alt="Square root of the increase of chi squared against the scale factor of the saturation and of the radiation trapping, for both together and for each one alone">
</p>

**Fig. 16.3. Scale factor of saturation and radiation trapping.** *Square root of the increase of χ² in the joint fit if the scale factor of both effects, or of only one of them, is fixed at a given value. Dashed: 95% confidence. A negative scale factor (gray) has no physical meaning.*

The magnitude of the two effects can also be a free parameter of the joint fit, as a scale factor relative to the calculated magnitude. A common scale factor is fitted as <!--v:size-->−0.07 ± 0.18<!--/v--> from all 159 sweeps (Fig. 16.3). At half the calculated magnitude $\chi^2$ is larger by <!--v:half the size, worse by-->19<!--/v--> and at the full magnitude by <!--v:full size, worse by-->146<!--/v-->. The uncertainty does not include the random walk of the laser frequency during a sweep ([chapter 8](../08_recording/README.md)), which would increase it.

With separate scale factors the fit yields <!--v:size of the saturation-->0.0 ± 0.4<!--/v--> for the saturation and <!--v:size of the trapped light-->−0.2 ± 0.7<!--/v--> for the radiation trapping. The spectra therefore do not separate the two effects. In the fit with a common scale factor the laser noise is free in every condition and decreases with the power, from <!--v:laser noise, 25 mW-->0.46 MHz<!--/v--> at 25 mW to <!--v:laser noise, 225 mW-->0.31 MHz<!--/v--> at 225 mW. The power is adjusted behind the laser and should not change its noise. A laser that became noisier while the power was lowered would cause the same trend. With the same noise in all conditions the common scale factor would be <!--v:size, one laser noise-->−0.6 ± 0.1<!--/v-->, since the lines become narrower at high power, and $\chi^2$ is larger by <!--v:one laser noise, worse by-->122<!--/v-->.

## Testing on simulated data sets

The joint fit of <!--v:copies-->120<!--/v--> simulated data sets yields the coefficient without a bias (Fig. 16.1d), for <!--v:copies, inside-->61%<!--/v--> of them within one standard uncertainty.

## Reproducing the results

```bash
python chapters/16_data_2025/run.py effects   # fits that omit one effect, five minutes, requires the raw traces
python chapters/16_data_2025/run.py coefficient   # coefficient for given magnitudes of the effects, two minutes, the same
python chapters/16_data_2025/run.py beams     # fits with other beams, five minutes, the same
python chapters/16_data_2025/run.py joint     # joint fits alone, half a minute, requires the raw traces
python chapters/16_data_2025/run.py sizes     # free scale factors of the two effects, three minutes, requires the raw traces
python chapters/16_data_2025/run.py copies    # simulated data sets and their analysis, five minutes, without raw traces
python chapters/16_data_2025/run.py beam      # lines of the beam clipped by the bore, ten minutes
python chapters/16_data_2025/run.py optics    # the same for a misaligned retroreflected beam, ten minutes
python chapters/16_data_2025/run.py           # figure and numbers, seconds
python chapters/16_data_2025/checks.py        # checks
python chapters/16_data_2025/run.py fit       # fits of the measured sweeps, two minutes, requires the raw traces
```
