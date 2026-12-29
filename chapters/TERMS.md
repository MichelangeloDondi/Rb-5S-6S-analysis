# All terms of the model

This page lists every effect that is known to change the line at 130 °C, 225 mW and a waist of 43 µm. An effect enters the model when it becomes larger than a tenth of the statistical error of a planned experiment.

<p align="center">
  <img src="../figures/sizes.png" width="80%" alt="Contributions of eight effects to the width of the line and of five effects to its displacement">
</p>

**Size of the terms.** *Blue: contributions to the width. The natural width and the transit are given alone, and every other value is the increase of the width if the term is added to a line with both. Orange: displacements of the line, with open symbols to lower frequency.*

## In the model

The line starts from the natural width of 6S and the time of the atoms in the beam ([chapter 1](01_transit/README.md)). The light shift is 0.80 MHz at the center of the focus and moves the line by two thirds of it ([chapter 2](02_light_shift/README.md)). Saturation and the loss of atoms into the other ground level make the line 6% lower ([chapter 3](03_strong_drive/README.md)).

Real beams have several effects ([chapter 4](04_beams/README.md)). The detected length makes the mean light shift 9% smaller, and the aperture of the modulator makes the center of the focus 9 to 14% darker. Small mismatches of the returning beam in power, distance, width or polarization change the light shift over the coupling by up to 1%. A wrong angle or a displaced focus broadens the line, by the [square of the difference](04_beams/APPENDIX.md#four-ways-to-miss-the-forward-beam). The [beam of a fiber](04_beams/APPENDIX.md#the-beam-of-a-fiber) holds 6% of a ring mode in the field, which changes the intensity by up to 17%.

Collisions between rubidium atoms add a width and a shift, and the noise of the laser adds a width ([chapter 5](05_collisions_laser/README.md)). Foreign gas, mainly helium from the air, may add up to about 0.2 MHz. The trapped light stores atoms in 5P, moves some of them to the other ground level and shortens the life of 6S. This makes the line [4.5% lower](05_collisions_laser/APPENDIX.md). The vapor also scatters the detected light, so the detected length has [soft ends](05_collisions_laser/APPENDIX.md#what-the-detector-sees) and the line is 6% lower.

Behind the modulator the copies of the line shift each other by 8 kHz at 12.5 MHz ([chapter 6](06_modulator/README.md)). Atoms that meet two copies at once make the copies 0.03% lower. Pairs of photons from one beam make a background of 0.4% of the height, and the atoms that hardly move along the beam change the line by 0.1% of its height ([chapter 7](07_background/README.md)). The noise is 1.4% of the height at the top of the line ([chapter 8](08_recording/README.md)).

## Left out

Three shifts are the same for all powers. The magnetic field of the Earth moves the line by <!--v:magnetic field-->0.5 kHz<!--/v-->, since the linear shifts of 5S and 6S are equal and only the quadratic ones remain. The time dilation of the moving atoms gives <!--v:second-order Doppler-->0.4 kHz<!--/v--> and the heat radiation of the oven 0.2 kHz.

The force of the light changes the energy of the atoms by <!--v:light force-->1 × 10⁻⁷<!--/v--> of its value, so the paths stay straight. The two photons come from opposite sides and give no recoil. One photon of 993 nm does not ionize 5P or 6S. The excitation takes <!--v:absorbed light-->0.04%<!--/v--> of the light from the beams, which lowers the line by about the same share.

Slow atoms have a smaller collisional width than fast ones, which makes the fitted width <!--v:collisions by speed-->4%<!--/v--> smaller. This share is the same at all temperatures, so it stays in the self-broadening coefficient. The polarizability changes by less than 0.1%.

The infrared light of the decay is amplified along the beam, with an exponent of the gain of 13 at 130 °C. Its effect is small below an exponent of 8, which the simulated experiments keep. In the data of 2025 the stimulated decays are at most 0.2% of the spontaneous ones.

Neighboring copies also drive an atom far from resonance, which makes a copy up to 0.2% lower at 25 µm, 225 mW and 40 MHz. This would move the polarizability of the campaign by 0.15% and the intensity by 1.2% ([chapter 17](17_new_campaign/APPENDIX.md#a-second-program)). A fit of real records must contain it.

Two effects of 2025 have no calculated size. The beam may have warmed the modulator, which would show as a waist that changes with the power. The laser wandered while a sweep crossed the line, by 55 kHz on average, so every line leans to one side by chance ([chapter 8](08_recording/README.md)). The errors of 500 sweeps grow by a third ([chapter 11](11_shape/APPENDIX.md#other-experiments)). Sweeps that are ten times faster avoid it.

## Density of the vapor

Two terms grow with the density of the vapor and with the signal, the trapped light and the infrared gain. They look like a stronger saturation. The simulated experiments from chapter 8 on therefore have a vapor of 110 °C, and most settings of the campaign of chapter 17 one of 95 °C. A few comparisons go above this limit, with 130 °C or with more than 300 mW. The [appendix of chapter 5](05_collisions_laser/APPENDIX.md) calculates both terms.

```bash
python chapters/terms.py    # the sizes of the effects that are left out
python figures/sizes.py     # the figure
```
