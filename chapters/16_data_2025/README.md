# 16. The data of 2025

**Question.** What do the sweeps of 2025 say when the complete model reads them?

**Answer.** The model describes the shape of all lines within the noise, and they agree with the calculated waist. Collisions between rubidium atoms broaden the line by <!--v:beta-->5.5 ± 0.7<!--/v--> kHz (error of the fit) for a density of 10¹² cm⁻³. With the error of the density of 13% the difference to the theory, 3.5 ± 0.4, is 1.8 standard errors. The lines show less saturation than calculated, and these data cannot tell why. They give no polarizability.

**Adds.** Real sweeps, and simulated copies of them that anyone can analyze.

**Leaves out.** The light shift, which is held at zero in all fits.

<p align="center">
  <img src="images/data_2025.png" width="100%" alt="Collisional width against density for the four components, Lorentzian width against the power, seven explanations of its change, and coefficients found in simulated copies">
</p>

**Fig. 16.1. The complete model on real sweeps.** *(a) Width of the lines at 225 mW beyond the natural one, against the density. Black: joint fit of all sweeps at this power. Gray: theory. (b) The same width at 130 °C against the power. Black: mean of the four components. Dashed: collisions according to the theory. (c) How much seven explanations lower $\chi^2$ against one width for all powers, and the numbers that they add (white). (d) Coefficient found in simulated copies of the data (blue), with mean and scatter (black), in kHz for 10¹² cm⁻³.*

## What was recorded

The 159 sweeps cover 32 conditions. These are four components at five powers and 130 °C, and at three lower temperatures with 225 mW. Another 105 sweeps with the modulator give the frequency axis to 0.5 to 0.8% ([chapter 8](../08_recording/README.md)). The laser was recentered by hand, so the centers say nothing. The bore of the modulator cut the beam ([chapter 4](../04_beams/README.md)). With this beam a fit of the waist gives <!--v:waist-->43.0 ± 0.4 µm<!--/v-->, as calculated, for every assumed intensity.

## The self-broadening

The sweeps at 225 mW share one coefficient and one width at zero density, each condition with its own laser noise. The reduced $\chi^2$ is <!--v:chi2-->1.001<!--/v-->. One line (⁸⁵Rb F = 2, 70 °C) is <!--v:narrowest line-->3.6<!--/v--> of its errors narrower than this fit. All powers together give <!--v:beta, all powers-->6.6 ± 0.7<!--/v-->, a model without saturation <!--v:beta, weak drive-->5.5 ± 0.7<!--/v-->, and one with a detector that is not linear <!--v:beta, detector-->7.7 ± 0.7<!--/v-->.

The width at zero density is <!--v:width at no density-->−0.08 ± 0.02 MHz<!--/v-->. This is impossible, so the model broadens the lines too much at 225 mW.

## Less saturation than calculated

The remaining width should not depend on the power, but it falls from <!--v:width at 75 mW-->0.28 ± 0.04 MHz<!--/v--> at 75 mW to <!--v:width at 225 mW-->0.08 ± 0.02 MHz<!--/v--> at 225 mW (Fig. 16.1b). Four causes are possible (Fig. 16.1c).

- **Less light at the atoms.** One intensity for all powers lowers $\chi^2$ by <!--v:less light, better by-->192<!--/v-->. The best fit has no saturation at all. The power was read [behind the cell](../14_intensity/APPENDIX.md#where-to-read-the-power), so only a poor overlap of the beams or a wrong meter could cause it.
- **A detector that is not linear.** A gain that grows by <!--v:detector, growth-->15%<!--/v--> up to the strongest signal hides the saturation and lowers $\chi^2$ by <!--v:detector, better by-->184<!--/v-->.
- **Another laser noise.** The four lines were recorded one after the other. With free noise in every condition $\chi^2$ falls by <!--v:laser noise of each line, better by-->311<!--/v--> with 19 more numbers. Less light still lowers it by <!--v:less light, free laser noise-->31<!--/v-->, and must stay below <!--v:most light-->60%<!--/v--> of the calculated one.
- **A smaller focus at low power.** For three of the four lines the signal at 75 mW is only <!--v:signal at 75 mW-->74%<!--/v--> of what this would give.

Less light also explains the negative width, the detector does not. An error in the model would look the same. The heights drift by <!--v:drift of the heights-->17 to 28%<!--/v--> against the model from 225 to 25 mW, three down and one up. A new series needs a random order, a measured overlap and a gray filter.

The data give no polarizability. Without the direction of the sweeps the asymmetry has no sign either.

## A test on simulated copies

The raw traces are available on request. The script makes copies, and the analysis of <!--v:copies-->120<!--/v--> of them returns the coefficient without a bias (Fig. 16.1d), for <!--v:copies, inside-->60%<!--/v--> within one error bar.

## How to repeat

```bash
python chapters/16_data_2025/run.py copies    # simulated copies and their analysis, five minutes, no raw traces needed
python chapters/16_data_2025/run.py beam      # the lines of the beam that the bore cut, ten minutes
python chapters/16_data_2025/run.py           # figure and numbers, seconds
python chapters/16_data_2025/checks.py        # checks
python chapters/16_data_2025/run.py fit       # the measured sweeps, two minutes, needs the raw traces
```
