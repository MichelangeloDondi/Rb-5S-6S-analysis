# 5. Collisions, radiation trapping and laser noise

Collisions between rubidium atoms contribute a Lorentzian width of <!--v:width at 130 °C-->0.12 MHz<!--/v--> at 130 °C, and the frequency noise of the laser contributes a Gaussian width. Both leave the line symmetric, and a temperature series separates them. A dense vapor also reabsorbs its own fluorescence, which is known as radiation trapping. At 130 °C and 225 mW it reduces the height of the line by <!--v:height lost at 130 °C-->4.5%<!--/v-->, nearly as much as the saturation, and increases its width by <!--v:width added at 130 °C-->0.17 MHz<!--/v-->.

This chapter adds collisions, radiation trapping and laser noise to the model.

<p align="center">
  <img src="images/common_broadening.png" width="100%" alt="Contributions to the width against the density, factors of the Fourier transform, change of the line, and uncertainties of the collisional coefficient and the laser noise">
</p>

**Fig. 5.1. Broadening by collisions, radiation trapping and laser noise.** *(a) Contributions to the width at 225 mW against the density, between 60 and 145 °C. The transit is added to the natural width, and every other mechanism to the line with these two. (b) Factor of the Fourier transform for the collisions at 130 °C and for a laser noise of 0.37 MHz (rms). (c) Change of the line by the collisions and by the laser noise. (d) Coefficient β and variance of the laser noise from 100 sweeps at 130 °C (dashed) or at each of four temperatures (solid). Ellipses: one standard uncertainty.*

## Self-broadening

A collision with another rubidium atom perturbs the phase of the atomic coherence, which increases its decay rate. The collisional width is proportional to the density $n$ of the vapor:

$$ \Gamma_{\text{coll}} = \beta n . $$

The [theory](../../rb5s6s/collisions.py) gives β = <!--v:coefficient-->3.5 ± 0.4 kHz<!--/v--> per 10¹² cm⁻³ at 130 °C, where the density is <!--v:density at 130 °C-->36 × 10¹² cm⁻³<!--/v-->. At 70 °C (Fig. 5.1a) the density is 48 times lower, and the width is only <!--v:width at 70 °C-->2 kHz<!--/v-->.

The collisions also shift the line to lower frequency, by <!--v:shift at 130 °C-->45 kHz<!--/v--> at 130 °C. This shift is independent of the power.

Atmospheric helium permeates slowly through the glass of the cell ([chapter 15](../15_self_calibration/README.md)). Its collisional width is independent of the rubidium density. For the similar 5S → 5D line it would reach 0.2 MHz ([Zameroski et al. 2014](https://doi.org/10.1088/0953-4075/47/22/225205)).

## Radiation trapping

At 130 °C a fluorescence photon of 780 nm travels only <!--v:path of a photon-->24 µm<!--/v--> before another atom absorbs it. This atom remains in 5P for 27 ns, and it may decay to the other hyperfine ground level. The infrared photon from the first step of the decay causes stimulated emission from other excited atoms, which shortens their lifetime. The [appendix](APPENDIX.md) calculates both effects. Their contribution to the width increases with the density, as that of the collisions does (Fig. 5.1a). At 100 °C the line loses only <!--v:height lost at 100 °C-->1.0%<!--/v--> of its height.

Along the beam axis the infrared fluorescence is amplified. At 130 °C and 225 mW the stimulated decays along the beam amount to <!--v:stimulated, 43 µm-->0.22%<!--/v--> of the spontaneous ones. For a waist of 25 µm they would be <!--v:stimulated, 25 µm-->3<!--/v--> times as frequent as the spontaneous decays. From chapter 8 on the simulated vapor therefore has a temperature of 110 °C, and of 95 °C in chapter 17.

The vapor also scatters the fluorescence on its path to the detector. At 110 °C half of the detected photons appear to originate from positions that are displaced by more than <!--v:seen from closer-->0.8 mm<!--/v--> along the beam. The collection efficiency therefore decreases gradually at the ends of the detected length.

## Laser frequency noise

Slow fluctuations of the laser frequency shift the detuning of all atoms equally. The recorded line is then an average over a Gaussian distribution of detunings with the variance $\sigma^2$. Fluctuations that are faster than the transit of an atom have the same effect as collisions.

Collisions and slow noise multiply the Fourier transform of the line by real factors:

$$ \exp(-\pi \Gamma_{\text{coll}} t) \quad \text{and} \quad \exp(-2 \pi^2 \sigma^2 t^2) . $$

A real factor does not change the phase, which contains the light shift. The two factors have different shapes (Fig. 5.1b and c), so a fit separates the two widths partially. If the cell contains no foreign gas, 100 sweeps at 130 °C determine β to <!--v:error of the coefficient, 130 °C-->2.1%<!--/v-->, and 400 sweeps, 100 at each of four temperatures, determine it to <!--v:error of the coefficient, four temperatures-->1.6%<!--/v--> (Fig. 5.1d). The temperature series is necessary because a foreign gas broadens the line independently of the rubidium density.

## Bias of the polarizability

The line center is insensitive to these effects, whereas the line shape depends on all of them. At 130 °C a line-shape analysis without radiation trapping yields more than twice the true polarizability. Its bias is <!--v:laser, shape-->+74.0%<!--/v--> without the laser noise and <!--v:collisions, shape-->+10.4%<!--/v--> without the collisions. The biases of the joint fit are about half as large ([overview](../README.md)).

## Reproducing the results

```bash
python chapters/05_collisions_laser/run.py photons   # Monte Carlo simulation of the photons for Fig. A5.1, one minute
python chapters/05_collisions_laser/run.py           # figures and numbers, half a minute
python chapters/05_collisions_laser/checks.py        # checks, one minute
python -m rb5s6s.trapped                             # table of the radiation trapping, half an hour
```
