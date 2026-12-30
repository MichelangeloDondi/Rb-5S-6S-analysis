# Appendix 17A. Line shape at a waist of 25 µm

The campaign of [chapter 17](README.md) has a small waist, for which the calculated uncertainty is smallest. Saturation, optical pumping, beam divergence and line asymmetry increase as well. This page calculates these corrections at 25 µm and tests the model under these conditions. A second program that follows the atoms through the complete fields of both beams agrees with the library within <!--v:flight, 225 mW-->0.03%<!--/v--> of the height. The joint fits of this page are those of a simpler campaign that is based on [averaged sweeps](AVERAGES.md). It determines the polarizability to <!--v:error-->1.2%<!--/v--> if the calculated magnitude of the saturation is correct.

## Magnitude of the corrections

At 225 mW the light shift at the center of the focus is <!--v:shift-->2.4 MHz<!--/v-->, and the Rabi frequency is <!--v:coupling-->2.9 MHz<!--/v-->. Both are close to the natural width of 3.5 MHz and three times those at 43 µm. All values of this page refer to 95 °C.

An atom with the most probable speed on a trajectory through the center of the focus is excited <!--v:excited, 25 µm-->0.54<!--/v--> times on average, compared with <!--v:excited, 43 µm-->0.17<!--/v--> times at 43 µm. The line loses <!--v:height, 25 µm-->16%<!--/v--> of its height by the saturation (Fig. A17.2b). The two-photon excitation conserves the hyperfine quantum number F, but the decay through 5P can change it. One of four decays from F = 3 ends in F = 2. Of the atoms on this trajectory <!--v:lost, most probable speed-->13%<!--/v--> are pumped into F = 2, and <!--v:lost, slow-->25%<!--/v--> of those with half of this speed (Fig. A17.2a).

The Rayleigh length of 2.0 mm is shorter than the detected length of 3.4 mm on each side of the focus. Light shift and Rabi frequency decrease by a factor of four over this distance. Radiation trapping reduces the height of the line by a further <!--v:vapor, 25 µm-->1.1%<!--/v-->. At 110 °C this reduction would be 2.7%, which is the reason for the temperature of 95 °C.

<p align="center">
  <img src="images/small_focus.png" width="100%" alt="Lines at 43 and 25 µm, residuals of the best symmetric profile, largest odd part against the power, and result of the line-center analysis against the power">
</p>

**Fig. A17.1. Line asymmetry at a small waist.** *(a) Lines divided by their height. (b) Residuals of the best symmetric profile. (c) Largest odd part of the line at 25 µm, with the effects added successively. Dashed: complete line at 43 µm. (d) Polarizability from the center of a symmetric profile against the power, relative to the true one, if the center is identified with two thirds of the light shift.*

## Origin of the asymmetry

The best symmetric profile deviates from the line by <!--v:symmetric, 25 µm, 225 mW-->2.5%<!--/v--> of its height at 225 mW and by <!--v:symmetric, 25 µm, 450 mW-->5.5%<!--/v--> at 450 mW, compared with <!--v:symmetric, 43 µm, 225 mW-->0.5%<!--/v--> at 43 µm. Figure A17.1c shows the contributions to the largest odd part about the center. At 225 mW it is <!--v:odd part, in the focus-->1.2%<!--/v--> in the focal plane, where the transition frequency of an atom changes during its excitation ([chapter 2](../02_light_shift/README.md)). The average over the detected length increases it to <!--v:odd part, along the beam-->2.5%<!--/v-->, since the atoms far from the focus have a small light shift. Saturation and optical pumping reduce the signal at the positions of the largest light shift and increase it to <!--v:odd part, saturation, loss-->3.2%<!--/v-->. The atoms of low axial velocity and the radiation trapping increase it to <!--v:odd part, all-->3.5%<!--/v-->.

For the line-center analysis this is a large correction. It yields only <!--v:usual, 25 µm-->0.64<!--/v--> of the polarizability, and the factor changes with the power (Fig. A17.1d). For the joint fit the asymmetry is a signal, and it determines the light shift even if the laser frequency drifts. In the simulated campaign the odd parts of all lines together are <!--v:odd over noise, 25 µm-->370<!--/v--> times their noise, compared with <!--v:odd over noise, 43 µm-->190<!--/v--> times at 43 µm.

## Verifying the line with a three-dimensional simulation

[`flight.c`](flight/flight.c) shares only the constants with the library. The atoms move in three dimensions through the sum of two complex Gaussian fields, with the standing wave, the curvature of the wavefronts and the phase of the modulator. All hyperfine levels of 5P have their own lifetimes, and the branching ratios follow from the Clebsch-Gordan coefficients of all magnetic sublevels. No quantity is averaged in advance.

The largest difference between the two programs is <!--v:flight, 225 mW-->0.03%<!--/v--> of the height at 225 mW and <!--v:flight, 450 mW-->0.03%<!--/v--> at 450 mW, with a numerical error of <!--v:error of the flight, 225 mW-->0.01%<!--/v-->. Radiation trapping is verified separately in chapter 5.

In light that is modulated at 40 MHz the central replica differs by <!--v:flight, modulated-->0.16%<!--/v-->, five times the numerical error of <!--v:error of the flight, modulated-->0.03%<!--/v-->. The neighboring replicas drive the atom off resonance, which weakens a replica by approximately the square of the ratio of Rabi frequency and modulation frequency. The library neglects this effect. In the simpler campaign of this page it would change the polarizability by 0.15% and the intensity by 1.2%, and in the campaign of [chapter 17](README.md#deviations-from-the-assumptions) the polarizability by more. The analysis of measured recordings has to include it.

<p align="center">
  <img src="images/corrections.png" width="100%" alt="Fraction of the atoms pumped into the other hyperfine level against the distance of their trajectory from the axis, loss of height against the waist, bias of the polarizability if an effect is omitted, and uncertainty of the campaign against the waist">
</p>

**Fig. A17.2. Magnitude of the corrections.** *(a) Atoms of ⁸⁵Rb F = 3 that are pumped into F = 2 at 25 µm and 225 mW, against the distance of their trajectory from the axis, for three speeds. (b) Loss of height of the line. (c) Bias of the polarizability of the campaign if the fit omits one effect, at 25 µm (blue) and 43 µm (gray). (d) Uncertainty of the complete campaign against the waist. Dashed: free branching ratios of the decay to the driven level.*

## Bias from omitted effects

Figure A17.2c repeats the joint fit of the campaign with models that omit one effect. Such a fit has several minima, so it starts from two sets of initial values and the lowest minimum is used. The bias of the polarizability is <!--v:without loss into the other F, 25 µm-->−11%<!--/v--> without optical pumping into the other hyperfine level, <!--v:without beam grows along z, 25 µm-->+11%<!--/v--> without the divergence of the beam and <!--v:without laser noise, 25 µm-->+5.5%<!--/v--> without the laser noise. Without the collisions it is <!--v:without collisions, 25 µm-->−1.8%<!--/v-->. The atoms of low axial velocity and the radiation trapping change it by less than 0.5%, since the vapor is colder than in 2025. The scattering of the detected fluorescence and the atoms resonant with two replicas are negligible.

A model without strong excitation contains neither saturation nor optical pumping nor radiation trapping. Its bias is <!--v:without strong drive, 25 µm-->+41%<!--/v-->, even if the intensity is known to 1%.

The omission of the beam divergence is detected, since $\chi^2$ increases by <!--v:chi2 without beam grows along z-->1254<!--/v-->, three times its standard deviation of 440. Two other omissions do not affect the quality of the fit noticeably. $\chi^2$ increases by only <!--v:chi2 without loss into the other F-->136<!--/v--> without the optical pumping and by <!--v:chi2 without laser noise-->210<!--/v--> without the laser noise. A fit with a free magnitude of one of these effects would reveal the omission, but it requires a hypothesis about the missing effect. The standard fit yields an intensity that deviates by <!--v:intensity without loss into the other F-->+19%<!--/v--> and by <!--v:intensity without laser noise-->−9.5%<!--/v-->. A measurement of the power and of the waist at the atoms, which determines the intensity to 1.7%, reveals both.

This intensity has to be compared with that of the fit. If it is only included in the fit, the polarizability retains a bias of <!--v:without loss into the other F, measured intensity-->−7.9%<!--/v--> and <!--v:without laser noise, measured intensity-->+4.1%<!--/v-->. It depends only weakly on the intensity in this fit, so a bias of 3 and 2% remains even for an exact value. [Chapter 13](../13_total_error/APPENDIX.md) treats this question for a single line.

## Choosing the waist

Light shift and saturation increase with decreasing waist, and both carry the information. The uncertainty of the campaign decreases from <!--v:error, 43 µm-->2.8%<!--/v--> at 43 µm to <!--v:error-->1.2%<!--/v--> at 25 µm (Fig. A17.2d).

The spectra also test the model. The branching ratios of the decay to the driven level are calculated for the four components, between 0.63 and 0.78. If all four are free parameters, the fit determines each of them to ±<!--v:share-->0.07<!--/v-->, and the polarizability still to <!--v:error, shares free-->2.7%<!--/v-->. At 43 µm the same freedom would increase this uncertainty to <!--v:error, shares free, 43 µm-->13%<!--/v-->, because the optical pumping and the saturation are then nearly degenerate.

A smaller waist would reduce the calculated uncertainty further. However, the two foci would then have to coincide within less than 0.2 mm along the beam.

## Reproducing the results

```bash
python chapters/17_new_campaign/focus.py            # figures and numbers of this page, one minute
python chapters/17_new_campaign/focus.py choice     # uncertainty against the waist, two minutes
python chapters/17_new_campaign/focus.py ignored    # fits that omit one effect, half an hour, longer in the first run
python chapters/17_new_campaign/flight/flight.py    # second program, requires a C compiler, twenty minutes
```
