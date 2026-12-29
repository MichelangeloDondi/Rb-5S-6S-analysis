# Appendix of chapter 17: the line at 25 µm

The campaign of [chapter 17](README.md) has a small focus, because its forecast is then the best. The saturation, the loss of atoms, the growth of the beam and the asymmetry of the line grow with it as well. This page calculates these corrections at 25 µm and tests the model there. A second program that follows the atoms through the complete fields of both beams agrees with the library within <!--v:flight, 225 mW-->0.03%<!--/v--> of the height. The joint fits of this page are those of a simpler campaign that starts from [averaged sweeps](AVERAGES.md). It gives the polarizability to <!--v:error-->1.2%<!--/v--> if the calculated size of the saturation is correct.

## Size of the corrections

At 225 mW the light shift in the middle of the focus is <!--v:shift-->2.4 MHz<!--/v-->, and the coupling is <!--v:coupling-->2.9 MHz<!--/v-->. Both are close to the natural width of 3.5 MHz and three times those at 43 µm. All numbers of this page belong to 95 °C.

An atom with the most probable speed on a path through the middle of the focus is excited <!--v:excited, 25 µm-->0.54<!--/v--> times, compared with <!--v:excited, 43 µm-->0.17<!--/v--> times at 43 µm. The line loses <!--v:height, 25 µm-->16%<!--/v--> of its height by the saturation (Fig. A17.2b). The two photons keep the hyperfine level F, but the decay through 5P can change it. One of four decays from F = 3 ends in F = 2. Of the atoms on this path <!--v:lost, most probable speed-->13%<!--/v--> are lost, and <!--v:lost, slow-->25%<!--/v--> of those with half of this speed (Fig. A17.2a).

The Rayleigh length of 2.0 mm is shorter than the 3.4 mm that the detector sees on each side of the focus. Light shift and coupling fall by a factor of four on this way. The trapped light lowers the line by another <!--v:vapor, 25 µm-->1.1%<!--/v-->. At 110 °C it would be 2.7%, which is why the campaign runs at 95 °C.

<p align="center">
  <img src="images/small_focus.png" width="100%" alt="Lines at 43 and 25 µm, what the best symmetric profile leaves of them, largest odd part against the power, and result of the usual analysis against the power">
</p>

**Fig. A17.1. The asymmetry at a small focus.** *(a) Lines over their height. (b) What the best symmetric profile leaves. (c) Largest odd part of the line at 25 µm, with the effects added one after the other. Dashed: complete line at 43 µm. (d) Polarizability from the center of a symmetric profile against the power, over the true one, if the center is taken as two thirds of the light shift.*

## Origin of the asymmetry

The best symmetric profile misses the line by <!--v:symmetric, 25 µm, 225 mW-->2.5%<!--/v--> of its height at 225 mW and by <!--v:symmetric, 25 µm, 450 mW-->5.5%<!--/v--> at 450 mW, against <!--v:symmetric, 43 µm, 225 mW-->0.5%<!--/v--> at 43 µm. Fig. A17.1c shows how the largest odd part about the center builds up. At 225 mW it is <!--v:odd part, in the focus-->1.2%<!--/v--> in the plane of the focus, where the transition frequency of an atom changes while it is excited ([chapter 2](../02_light_shift/README.md)). With the detected length it grows to <!--v:odd part, along the beam-->2.5%<!--/v-->, since the atoms far from the focus have a small shift. Saturation and loss take signal from the places with the largest shift and raise it to <!--v:odd part, saturation, loss-->3.2%<!--/v-->. The slow atoms and the trapped light bring it to <!--v:odd part, all-->3.5%<!--/v-->.

For the usual analysis this is a large correction. It finds only <!--v:usual, 25 µm-->0.64<!--/v--> of the polarizability, and the factor changes with the power (Fig. A17.1d). For the joint fit the asymmetry is a signal, and it gives the light shift even if the laser drifts. In the simulated campaign the odd parts of all lines together are <!--v:odd over noise, 25 µm-->370<!--/v--> times their noise, against <!--v:odd over noise, 43 µm-->190<!--/v--> at 43 µm.

## A second program

[`flight.c`](flight/flight.c) shares only the constants with the library. The atoms fly in three dimensions through the sum of two complex Gaussian fields, with the standing wave, the curvature of the wave fronts and the phase of the modulator. All hyperfine levels of 5P have their own lifetimes, and the shares of the decays come from Clebsch-Gordan coefficients of all magnetic levels. Nothing is averaged beforehand.

The largest difference between the two programs is <!--v:flight, 225 mW-->0.03%<!--/v--> of the height at 225 mW and <!--v:flight, 450 mW-->0.03%<!--/v--> at 450 mW, with a numerical error of <!--v:error of the flight, 225 mW-->0.01%<!--/v-->. The trapped light has checks of its own in chapter 5.

In light that is modulated at 40 MHz the central copy differs by <!--v:flight, modulated-->0.16%<!--/v-->, five times the numerical error of <!--v:error of the flight, modulated-->0.03%<!--/v-->. The neighboring copies drive the atom far from resonance, which weakens a copy by about the square of the coupling over the modulation frequency. The library leaves this out. In the campaign it would move the polarizability by 0.15% and the intensity by 1.2%, so a fit of real records has to contain it.

<p align="center">
  <img src="images/corrections.png" width="100%" alt="Share of the atoms lost against the distance of their path from the axis, height lost against the focus, error of the polarizability if an effect is left out, and error of the campaign against the focus">
</p>

**Fig. A17.2. Size of the corrections.** *(a) Atoms of ⁸⁵Rb F = 3 that end in F = 2 at 25 µm and 225 mW, against the distance of their path from the axis, for three speeds. (b) Height that the line loses. (c) Error of the polarizability of the campaign if the fit leaves out one effect, at 25 µm (blue) and 43 µm (gray). (d) Error of the complete campaign against the focus. Dashed: the shares of the decays that return are free quantities.*

## If a model lacks an effect

Figure A17.2c repeats the joint fit of the campaign with models that lack one part. Such a fit has several minima, so it starts from two sets of values and the lowest one counts. Without the loss into the other F the polarizability is wrong by <!--v:without loss into the other F, 25 µm-->−11%<!--/v-->, without the growth of the beam by <!--v:without beam grows along z, 25 µm-->+11%<!--/v--> and without the laser noise by <!--v:without laser noise, 25 µm-->+5.5%<!--/v-->. The collisions change it by <!--v:without collisions, 25 µm-->−1.8%<!--/v-->. The slow atoms and the light of the vapor change it by less than 0.5%, since the vapor is colder than in 2025. The soft ends of the detected length and the atoms that meet two copies do not matter.

A model without the strong drive has neither saturation nor loss of atoms nor light of the vapor. It is wrong by <!--v:without strong drive, 25 µm-->+41%<!--/v-->, even if the intensity is known to 1%.

The growth of the beam cannot be forgotten, since $\chi^2$ rises by <!--v:chi2 without beam grows along z-->1254<!--/v--> without it, three times its scatter of 440. Two other effects do not show in the quality of the fit. $\chi^2$ rises by only <!--v:chi2 without loss into the other F-->136<!--/v--> without the loss into the other F and by <!--v:chi2 without laser noise-->210<!--/v--> without the laser noise. A fit in which the size of one of these effects is free would find the fault, but it needs an idea of what is missing. The usual fit finds an intensity that is wrong by <!--v:intensity without loss into the other F-->+19%<!--/v--> and by <!--v:intensity without laser noise-->−9.5%<!--/v-->. A measurement of the power and of the waist at the atoms, which gives the intensity to 1.7%, reveals both.

This intensity has to be compared with that of the fit. If it only enters the fit, the polarizability stays wrong by <!--v:without loss into the other F, measured intensity-->−7.9%<!--/v--> and <!--v:without laser noise, measured intensity-->+4.1%<!--/v-->. It follows the intensity only weakly in this fit, so an error of 3 and 2% remains even with an exact value. [Chapter 13](../13_total_error/APPENDIX.md) treats this question for a single line.

## Choice of the focus

The light shift and the saturation become larger with a smaller focus, and both carry the information. The error of the campaign falls from <!--v:error, 43 µm-->2.8%<!--/v--> at 43 µm to <!--v:error-->1.2%<!--/v--> at 25 µm (Fig. A17.2d).

The spectra also test the model. The shares of the decays that return to the driven level are calculated for the four components, between 0.63 and 0.78. If all four are free quantities, the fit finds each of them to ±<!--v:share-->0.07<!--/v-->, and the polarizability still to <!--v:error, shares free-->2.7%<!--/v-->. At 43 µm the same freedom would raise this error to <!--v:error, shares free, 43 µm-->13%<!--/v-->, because there the loss can hardly be told from the saturation.

A still smaller focus would do better in the forecast. But the returning beam must then meet the forward one within less than 0.2 mm along the beam.

## How to repeat

```bash
python chapters/17_new_campaign/focus.py            # figures and numbers of this page, a minute
python chapters/17_new_campaign/focus.py choice     # error against the focus, two minutes
python chapters/17_new_campaign/focus.py ignored    # fits without one effect, half an hour, the first time longer
python chapters/17_new_campaign/flight/flight.py    # the second program, needs a C compiler, twenty minutes
```
