# 5. Collisions and laser

**Question.** What do the density of the vapor and the noise of the laser do to the line?

**Answer.** Collisions between the rubidium atoms add a Lorentzian width of <!--v:width at 130 °C-->0.12 MHz<!--/v--> at 130 °C, and the noise of the laser adds a Gaussian one. Both keep the line symmetric, and a series of temperatures tells them apart. A dense vapor also absorbs the light of its own decay. This radiation trapping takes <!--v:height lost at 130 °C-->1.1%<!--/v--> of the height of the line at 130 °C and 225 mW, which looks like a stronger saturation. An analysis of the shape that ignores it is wrong by <!--v:trapped, shape-->+15.8%<!--/v-->.

**Adds.** Self-broadening, foreign gas in the cell, light that stays in the vapor, and the noise of the laser.

**Leaves out.** The modulator (chapter 6), the background of the line (7), noise and detector (8).

<p align="center">
  <img src="images/common_broadening.png" width="100%" alt="Parts of the width against the density, factors of the Fourier transform, change of the line, and errors of the collisional coefficient and the laser noise">
</p>

**Fig. 5.1. Broadening that all atoms share.** *(a) Parts of the width at 225 mW against the density, between 60 and 160 °C. (b) Factor of the Fourier transform for the collisions at 130 °C and for a laser noise of 0.37 MHz. (c) Change of the line by each of them. (d) Range of one standard error for the coefficient β and the variance of the laser, from 100 sweeps at 130 °C or at each of four temperatures.*

## Collisions

An atom that passes nearby disturbs the phase of the excitation. In the equations of chapter 3 the coherence then decays faster, and the populations stay as they are. The width grows with the density $n$ of the vapor:

$$ \Gamma_{\text{coll}} = \beta n . $$

The [theory](../../rb5s6s/collisions.py) gives β = <!--v:coefficient-->3.5 ± 0.4 kHz<!--/v--> per 10¹² cm⁻³ at 130 °C, where the density is <!--v:density at 130 °C-->36 × 10¹² cm⁻³<!--/v-->. At 70 °C the density is 48 times smaller, and the width is only <!--v:width at 70 °C-->2 kHz<!--/v-->.

The collisions also move the line to lower frequency, by <!--v:shift at 130 °C-->45 kHz<!--/v--> at 130 °C. This shift does not depend on the power, so it leaves the polarizability alone.

Helium from the air passes slowly through the glass of the cell ([chapter 15](../15_self_calibration/README.md)). It adds a width that does not follow the density of rubidium. For the similar line 5S → 5D its pressure in the air would give 0.2 MHz ([Zameroski et al. 2014](https://doi.org/10.1088/0953-4075/47/22/225205)).

## Radiation trapping

At 130 °C a photon of 780 nm from the decay travels only <!--v:path of a photon-->24 µm<!--/v--> before another atom absorbs it. This atom may end in the other ground level. Around the beam the driven level loses atoms. The [appendix](APPENDIX.md) follows the photons one by one. At 100 °C the loss of height falls to <!--v:height lost at 100 °C-->0.4%<!--/v-->.

The excited atoms also amplify infrared light, because 6S lives longer than 5P. At 130 °C and 225 mW the exponent of this gain is <!--v:gain, 43 µm-->13<!--/v-->, and <!--v:gain, 25 µm-->22<!--/v--> for a focus of 25 µm. The stimulated decays are <!--v:stimulated, 43 µm-->0.22%<!--/v--> of the spontaneous ones, but <!--v:stimulated, 25 µm-->3<!--/v--> times as many for 25 µm ([appendix](APPENDIX.md#the-infrared-gain)). From chapter 8 on the simulated vapor therefore has 110 °C.

## Laser

Slow changes of the laser frequency move the detuning for all atoms together. The line is then averaged over a Gaussian of the variance $\sigma^2$. Changes faster than the flight of an atom act like collisions.

Collisions and slow noise multiply the Fourier transform of the line by a real factor:

$$ \exp(-\pi \Gamma_{\text{coll}} t) \quad \text{and} \quad \exp(-2 \pi^2 \sigma^2 t^2) . $$

A real factor leaves the phase, and the phase holds the light shift. One line hardly separates the two. Without foreign gas 100 sweeps at 130 °C give β with a statistical error of <!--v:error of the coefficient, 130 °C-->2.1%<!--/v-->, and 100 at each of four temperatures <!--v:error of the coefficient, four temperatures-->1.6%<!--/v-->.

## The polarizability

| ignored effect | (a) usual | (b) shape | (c) joint |
|:--|--:|--:|--:|
| collisions | <!--v:collisions, usual-->+0.0%<!--/v--> | <!--v:collisions, shape-->+10.4%<!--/v--> | <!--v:collisions, joint-->+5.3%<!--/v--> |
| laser noise | <!--v:laser, usual-->+0.0%<!--/v--> | <!--v:laser, shape-->+74.0%<!--/v--> | <!--v:laser, joint-->+43.2%<!--/v--> |
| light that stays in the vapor | <!--v:trapped, usual-->−0.0%<!--/v--> | <!--v:trapped, shape-->+15.8%<!--/v--> | <!--v:trapped, joint-->+8.0%<!--/v--> |
| nothing, statistical error | <!--v:error, usual-->3.1%<!--/v--> | <!--v:error, shape-->2.9%<!--/v--> | <!--v:error, joint-->2.1%<!--/v--> |

None of them moves the center, and all of them change the shape. From chapter 8 on every model contains all three.

## How to repeat

```bash
python chapters/05_collisions_laser/run.py photons   # follows the photons for Fig. A5.1, a minute
python chapters/05_collisions_laser/run.py           # figures and numbers, half a minute
python chapters/05_collisions_laser/checks.py        # checks, a minute
python -m rb5s6s.trapped                             # the table of the trapped light, half an hour
```
