# 16. The data of 2025

With free widths the complete model fits every line of 2025 within the noise, but it does not reproduce the change of the width with the power. The sweeps show how the width grows with the density, but the part of the collisions depends on the model. One joint fit of all 159 sweeps gives a coefficient of <!--v:beta-->3.7 ± 0.7<!--/v--> kHz for a density of 10¹² cm⁻³ if the width at zero density may be negative, and <!--v:beta, both limits-->1.5 ± 0.4<!--/v--> otherwise. The theory gives 3.5 ± 0.4. The sweeps show neither the saturation nor the trapped light of the model. A common size of the two that is free in the fit becomes <!--v:size-->−0.07 ± 0.18<!--/v--> of the calculated one. These sweeps give no polarizability.

The light shift is held at zero in all fits of this chapter, because the direction of the sweeps was not recorded.

<p align="center">
  <img src="images/data_2025.png" width="100%" alt="Collisional width against density for the four components, Lorentzian width against the power, eight explanations of its change, and coefficients found in simulated copies">
</p>

**Fig. 16.1. The complete model on real sweeps.** *(a) Width of the lines at 225 mW beyond the natural one, against the density. Black: joint fit of all sweeps. Gray: theory. (b) The same width at 130 °C against the power. Black: mean of the four components. Dashed: collisions according to the theory. (c) How much eight explanations lower χ² against one width for all powers, and the numbers that they add (white). (d) Coefficient found in simulated copies of the data (blue), with mean and scatter (black), in kHz for 10¹² cm⁻³.*

## Data

The 159 sweeps cover the four components at five powers and 130 °C, and at three lower temperatures with 225 mW. The frequency axis is known to 0.5 to 0.8% ([chapter 8](../08_recording/README.md)). The laser was recentered by hand, so the centers hold no information. With the beam that the [bore of the modulator](../04_beams/README.md) cut, a fit of the waist gives <!--v:waist, calculated light-->43.7 ± 0.4 µm<!--/v--> at the calculated intensity and <!--v:waist-->42.7 ± 0.4 µm<!--/v--> at the one that describes the lines best. Both are close to the calculated 43 µm.

Several conditions of 2025 were not controlled. The waist and the power of the returning beam were not measured, and nobody checked that the two beams were perfectly coaxial. The lock to the reference cavity did not hold the frequency of the laser. Some hours passed between the groups of sweeps, and the settings of the oscilloscope changed. Each sweep holds one component, so it lacks the known distances of the four lines and the Doppler background between them. These sweeps therefore cannot decide whether a disagreement comes from the apparatus or from the model. [Chapter 18](../18_other_lines/README.md) tests the model on lines that were measured under known conditions.

## Self-broadening

All sweeps share one coefficient. Each power has its own width at zero density and each condition its own laser noise. The reduced $\chi^2$ is <!--v:chi2-->1.002<!--/v-->. The density adds an error of 13%.

The width at zero density should be the same at every power, but it falls from <!--v:width at no density, 75 mW-->0.11 ± 0.03 MHz<!--/v--> at 75 mW to <!--v:width at no density-->−0.07 ± 0.02 MHz<!--/v--> at 225 mW. A negative width is unphysical, so the model broadens the lines too much at high power. With one such width for all powers the coefficient becomes <!--v:beta, one width-->5.7 ± 0.7<!--/v--> and $\chi^2$ grows by <!--v:each power, better by-->74<!--/v-->. The lower powers were recorded at 130 °C only, so an error in the change with the power looks like a growth with the density.

A model without saturation takes the [trapped light](../05_collisions_laser/README.md#trapped-light) for collisions. It gives <!--v:beta, weak drive-->5.6 ± 0.7<!--/v--> with one width for all powers, and its $\chi^2$ is lower by <!--v:weak drive, better by-->73<!--/v-->. A nonlinear detector gives <!--v:beta, detector-->8.2 ± 0.7<!--/v-->, and the sweeps at 225 mW alone <!--v:beta, 225 mW-->3.9 ± 0.7<!--/v-->.

The laser noise, the trapped light, the aperture and the width at zero density matter for the coefficient ([appendix](APPENDIX.md)).

## Less saturation than calculated

At 130 °C the width beyond the natural one falls from <!--v:width at 75 mW-->0.30 ± 0.04 MHz<!--/v--> at 75 mW to <!--v:width at 225 mW-->0.05 ± 0.04 MHz<!--/v--> at 225 mW (Fig. 16.1b). Fig. 16.1c compares possible causes.

The intensity at the atoms may have been lower than calculated. One intensity for all powers lowers $\chi^2$ by <!--v:less light, better by-->478<!--/v-->, and $\chi^2$ falls down to the lowest intensity that was tried, a tenth of the calculated one. The power was read [behind the cell](../14_intensity/APPENDIX.md#where-to-read-the-power), which excludes a loss at the windows. A returning beam out of place [broadens the lines](../04_beams/APPENDIX.md#a-lens-far-out-of-place) as well. With the calculated waist, the lens behind the cell was at most <!--v:lens, at most-->3.5 mm<!--/v--> off or the beams <!--v:beams apart, at most-->10 µm<!--/v--> apart, which leaves <!--v:light left, at least-->87%<!--/v--> of the light. A distorted beam, a wrong meter or an elliptical polarization remain possible.

The detector may not have been linear. A gain that grows by <!--v:detector, growth-->24%<!--/v--> up to the strongest signal hides the saturation and lowers $\chi^2$ by <!--v:detector, better by-->359<!--/v-->.

The noise of the laser may also have changed. With free noise in every condition $\chi^2$ falls by <!--v:laser noise of each line, better by-->466<!--/v--> with 19 more parameters. A lower intensity still lowers it by <!--v:less light, free laser noise-->164<!--/v-->, if less than <!--v:most light-->47%<!--/v--> of the light is left. A returning beam out of place reaches <!--v:returning beam, better by-->64<!--/v--> of this, but only with a waist of <!--v:returning beam, waist-->57 µm<!--/v-->. A smaller focus at low power explains the widths too, but for three of the four lines the signal at 75 mW is only <!--v:signal at 75 mW-->72%<!--/v--> of what this would give.

A lower intensity also explains the negative width, while the detector does not. An error in the model would look the same. The heights drift by <!--v:drift of the heights-->17 to 29%<!--/v--> against the model from 225 to 25 mW.

## Size of the saturation and of the trapped light

The joint fit can also leave the size of the two effects free, in units of the calculated one. With a common size all 159 sweeps give <!--v:size-->−0.07 ± 0.18<!--/v--> (Fig. 16.2). At half the calculated size $\chi^2$ is larger by <!--v:half the size, worse by-->19<!--/v--> and at the full size by <!--v:full size, worse by-->146<!--/v-->. The error does not contain the slow wander of the laser during a sweep ([chapter 8](../08_recording/README.md)), which would increase it.

<p align="center">
  <img src="images/sizes.png" width="55%" alt="Root of the increase of chi squared against the size of the saturation and of the trapped light, for both together and for each one alone">
</p>

**Fig. 16.2. Size of the two effects.** *Root of the increase of chi squared in the joint fit if both effects, or only one of them, have a given size. A negative size (gray) has no physical meaning.*

With a size for each effect the fit gives <!--v:size of the saturation-->0.0 ± 0.4<!--/v--> for the saturation and <!--v:size of the trapped light-->−0.2 ± 0.7<!--/v--> for the trapped light. In the fit with a common size the laser noise is free in every condition and falls with the power, from <!--v:laser noise, 25 mW-->0.46 MHz<!--/v--> at 25 mW to <!--v:laser noise, 225 mW-->0.31 MHz<!--/v--> at 225 mW. With the same noise in all conditions the common size would be <!--v:size, one laser noise-->−0.6 ± 0.1<!--/v-->, since the lines become narrower at high power, and $\chi^2$ is larger by <!--v:one laser noise, worse by-->122<!--/v-->.

## Test on simulated copies

The joint fit of <!--v:copies-->120<!--/v--> simulated copies of all sweeps returns the coefficient without a bias (Fig. 16.1d), for <!--v:copies, inside-->61%<!--/v--> within one error bar.

## How to repeat

```bash
python chapters/16_data_2025/run.py effects   # the fit without each effect, five minutes, needs the raw traces
python chapters/16_data_2025/run.py joint     # the joint fits alone, half a minute, needs the raw traces
python chapters/16_data_2025/run.py sizes     # free sizes of the two effects, three minutes, needs the raw traces
python chapters/16_data_2025/run.py copies    # simulated copies and their analysis, five minutes, no raw traces needed
python chapters/16_data_2025/run.py beam      # the lines of the beam that the bore cut, ten minutes
python chapters/16_data_2025/run.py optics    # the same for a returning beam out of place, ten minutes
python chapters/16_data_2025/run.py           # figure and numbers, seconds
python chapters/16_data_2025/checks.py        # checks
python chapters/16_data_2025/run.py fit       # the measured sweeps, two minutes, needs the raw traces
```
