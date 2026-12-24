# All terms of the model

This page lists every effect that is known to change the line at 130 °C, 225 mW and a waist of 43 µm. The first table holds those that the model contains, the second those that it leaves out, with their size. An effect moves to the first table when it becomes larger than a tenth of the statistical error of a planned experiment.

## In the model

| effect | size | chapter |
|:--|:--|--:|
| natural width of 6S | 3.49 MHz | [1](01_transit/README.md) |
| time in the beam | 1.44 MHz | [1](01_transit/README.md) |
| light shift at the center of the focus | 0.80 MHz | [2](02_light_shift/README.md) |
| saturation and loss into the other ground level | line 6% lower, 0.14 MHz wider | [3](03_strong_drive/README.md) |
| detected length of the beam | mean light shift 9% smaller | [4](04_beams/README.md) |
| returning beam: power, size, place, polarization | up to 1% for small mismatches | [4](04_beams/README.md) |
| aperture of the modulator | center of the focus 9 to 14% darker | [4](04_beams/README.md) |
| tilt of the returning beam | 0.47 MHz for 1 mrad, symmetric | [4](04_beams/README.md) |
| collisions between rubidium atoms | 0.12 MHz, and a shift of 45 kHz | [5](05_collisions_laser/README.md) |
| light of the decay that stays in the vapor (radiation trapping) | line 1.1% lower | [5](05_collisions_laser/README.md) |
| foreign gas, mainly helium from the air | up to about 0.2 MHz, not known for this line | [5](05_collisions_laser/README.md) |
| noise of the laser frequency | 0.37 MHz (rms) | [5](05_collisions_laser/README.md) |
| copies behind the modulator, and their pull on each other | 8 kHz at 12.5 MHz | [6](06_modulator/README.md) |
| background of pairs from one beam | 0.4% of the height, 942 MHz wide | [7](07_background/README.md) |
| atoms that hardly move along the beam | 0.1% of the height | [7](07_background/README.md) |
| noise, detector, frequency axis | 1.4% of the height at the top | [8](08_recording/README.md) |

## Left out

| effect | size | why it is left out |
|:--|:--|:--|
| magnetic field of the Earth | <!--v:magnetic field-->0.5 kHz<!--/v--> | the linear shifts of 5S and 6S are equal, and only the quadratic ones remain |
| time dilation of the moving atoms | <!--v:second-order Doppler-->0.4 kHz<!--/v--> | common to all powers |
| heat radiation of the oven | 0.2 kHz | common to all powers |
| dependence of the collisions on the speed | fitted width <!--v:collisions by speed-->4%<!--/v--> smaller | the same share at all temperatures, so it stays in the self-broadening coefficient. The polarizability changes by less than 0.1% |
| force of the light on the atoms | <!--v:light force-->1 × 10⁻⁷<!--/v--> of their energy | the paths stay straight |
| recoil | none | the two photons come from opposite sides |
| ionization | none | one photon of 993 nm does not ionize 5P or 6S |
| infrared light amplified along the beam | exponent of the gain 13 | small below an exponent of 8, which the simulated experiments keep. In the data of 2025 the stimulated decays are at most 0.2% of the spontaneous ones |
| light taken from the beams by the excitation | <!--v:absorbed light-->0.04%<!--/v--> | lowers the line by a tenth of what the light held back by the vapor does, with the same shape |
| warming of the modulator by the beam | not known | shows as a waist that changes with the power |
| wander of the laser while a sweep crosses the line | 55 kHz on average in 2025 | makes every line lean to one side by chance ([chapter 8](08_recording/README.md)). The errors of 500 sweeps grow by a third ([chapter 11](11_shape/APPENDIX.md#other-experiments)). Sweeps that are ten times faster avoid it |

**The density.** Two terms grow with the density of the vapor and with the signal: the light that the vapor holds back, and the infrared gain. They look like a stronger saturation. This is why the simulated experiments from chapter 8 on have a vapor of 110 °C. A few comparisons go above this limit, with 130 °C or with more than 300 mW. The [appendix of chapter 5](05_collisions_laser/APPENDIX.md) calculates both.

```bash
python chapters/terms.py    # the numbers of the second table
```
