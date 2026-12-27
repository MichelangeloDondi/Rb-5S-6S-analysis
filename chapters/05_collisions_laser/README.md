# 5. Collisions and laser

Collisions between the rubidium atoms add a Lorentzian width of <!--v:width at 130 °C-->0.12 MHz<!--/v--> at 130 °C, and the noise of the laser adds a Gaussian one. Both keep the line symmetric, and a series of temperatures separates them. A dense vapor also absorbs the light of its own decay, which is known as radiation trapping. At 130 °C and 225 mW it lowers the line by <!--v:height lost at 130 °C-->4.5%<!--/v-->, nearly as much as the saturation, and makes it <!--v:width added at 130 °C-->0.17 MHz<!--/v--> wider.

This chapter adds the collisions, the trapped light and the laser noise to the model.

<p align="center">
  <img src="images/common_broadening.png" width="100%" alt="Parts of the width against the density, factors of the Fourier transform, change of the line, and errors of the collisional coefficient and the laser noise">
</p>

**Fig. 5.1. Broadening that all atoms share.** *(a) Parts of the width at 225 mW against the density, between 60 and 160 °C. (b) Factor of the Fourier transform for the collisions at 130 °C and for a laser noise of 0.37 MHz. (c) Change of the line by each of them. (d) Errors of the coefficient β and of the laser noise, from 100 sweeps at 130 °C or at each of four temperatures.*

## Collisions

An atom that passes nearby disturbs the phase of the excitation, so the coherence decays faster. The width grows with the density $n$ of the vapor:

$$ \Gamma_{\text{coll}} = \beta n . $$

The [theory](../../rb5s6s/collisions.py) gives β = <!--v:coefficient-->3.5 ± 0.4 kHz<!--/v--> per 10¹² cm⁻³ at 130 °C, where the density is <!--v:density at 130 °C-->36 × 10¹² cm⁻³<!--/v-->. At 70 °C the density is 48 times smaller, and the width is only <!--v:width at 70 °C-->2 kHz<!--/v-->.

The collisions also move the line to lower frequency, by <!--v:shift at 130 °C-->45 kHz<!--/v--> at 130 °C. This shift does not depend on the power.

Helium from the air passes slowly through the glass of the cell ([chapter 15](../15_self_calibration/README.md)). Its width does not follow the density of rubidium. For the similar line 5S → 5D it would reach 0.2 MHz ([Zameroski et al. 2014](https://doi.org/10.1088/0953-4075/47/22/225205)).

## Trapped light

At 130 °C a photon of 780 nm from the decay travels only <!--v:path of a photon-->24 µm<!--/v--> before another atom absorbs it. This atom is away for 27 ns in 5P, and it may end in the other ground level. The infrared photon from the first step of the decay meets the other excited atoms and lets them decay earlier. The [appendix](APPENDIX.md) calculates both. At 100 °C the line loses only <!--v:height lost at 100 °C-->1.0%<!--/v--> of its height.

Along the beam the infrared light is even amplified. At 130 °C and 225 mW it adds <!--v:stimulated, 43 µm-->0.22%<!--/v--> to the decays, but for a focus of 25 µm it would add <!--v:stimulated, 25 µm-->3<!--/v--> times as many as the spontaneous ones. From chapter 8 on the simulated vapor therefore has 110 °C, and 95 °C in chapter 17.

The vapor also scatters the light that the detector counts. At 110 °C half of the photons seem to come from more than <!--v:seen from closer-->0.8 mm<!--/v--> away along the beam, so the detected length has soft ends.

## Laser

Slow changes of the laser frequency move the detuning for all atoms together. The line is then averaged over a Gaussian of the variance $\sigma^2$. Changes faster than the flight of an atom act like collisions.

Collisions and slow noise multiply the Fourier transform of the line by a real factor:

$$ \exp(-\pi \Gamma_{\text{coll}} t) \quad \text{and} \quad \exp(-2 \pi^2 \sigma^2 t^2) . $$

A real factor does not change the phase, which contains the light shift. One line hardly separates the two widths. Without foreign gas 100 sweeps at 130 °C give β to <!--v:error of the coefficient, 130 °C-->2.1%<!--/v-->, and 100 at each of four temperatures to <!--v:error of the coefficient, four temperatures-->1.6%<!--/v-->.

## Effect on the polarizability

None of these effects moves the center of the line, and all of them change its shape. At 130 °C an analysis of the shape that ignores the trapped light finds more than twice the true polarizability. Without the laser noise it is wrong by <!--v:laser, shape-->+74.0%<!--/v--> and without the collisions by <!--v:collisions, shape-->+10.4%<!--/v-->. The errors of the joint fit are about half as large ([figure of the overview](../README.md)).

## How to repeat

```bash
python chapters/05_collisions_laser/run.py photons   # follows the photons for Fig. A5.1, a minute
python chapters/05_collisions_laser/run.py           # figures and numbers, half a minute
python chapters/05_collisions_laser/checks.py        # checks, a minute
python -m rb5s6s.trapped                             # the table of the trapped light, half an hour
```
