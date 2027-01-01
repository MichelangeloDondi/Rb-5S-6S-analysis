# Terms of the model

This page lists all effects that are known to change the line at 130 °C, 225 mW and a waist of 43 µm. An effect is included in the model if it exceeds one tenth of the statistical uncertainty of a planned experiment.

<p align="center">
  <img src="../figures/sizes.png" width="80%" alt="Contributions of eight effects to the width of the line and of five effects to its displacement">
</p>

**Magnitude of the terms.** *Blue: contributions to the width. The natural width and the transit-time broadening are given alone, and every other value is the increase of the width when the term is added to a line with both. Orange: displacements of the line, with open symbols to lower frequency.*

## Terms included in the model

The natural width of 6S and the transit time of the atoms through the beam determine the basic line shape ([chapter 1](01_transit/README.md)). The light shift is 0.80 MHz at the center of the focus and displaces the line by two thirds of this value ([chapter 2](02_light_shift/README.md)). Saturation and optical pumping into the other hyperfine ground level reduce the height of the line by 6% ([chapter 3](03_strong_drive/README.md)).

Imperfect beams cause several effects ([chapter 4](04_beams/README.md)). The average over the detected length reduces the mean light shift by 9%, and diffraction at the modulator aperture reduces the intensity at the center of the focus by 9 to 14%. Small mismatches of the retroreflected beam in power, position, width or polarization change the ratio of light shift to Rabi frequency by up to 1%. A tilt or an axial displacement of the focus broadens the line in proportion to the [square of the mismatch](04_beams/APPENDIX.md#misalignment-of-the-retroreflected-beam). The [mode of a single-mode fiber](04_beams/APPENDIX.md#mode-of-a-single-mode-fiber) contains a higher-order Laguerre-Gaussian component with 6% of the field amplitude, which changes the intensity by up to 17%.

Collisions between rubidium atoms broaden and shift the line, and the frequency noise of the laser broadens it ([chapter 5](05_collisions_laser/README.md)). Foreign gas, mainly atmospheric helium, may contribute up to about 0.2 MHz. Radiation trapping shelves atoms in 5P, transfers some of them to the other hyperfine ground level and shortens the effective lifetime of 6S. This reduces the height of the line by [4.5%](05_collisions_laser/APPENDIX.md). The vapor also scatters the detected fluorescence, so the collection efficiency decreases [gradually](05_collisions_laser/APPENDIX.md#scattering-of-the-detected-fluorescence) at the ends of the detected length and the line is 6% lower.

Behind the modulator the replicas of the line shift each other by 8 kHz at 12.5 MHz ([chapter 6](06_modulator/README.md)). Atoms that are resonant with two replicas simultaneously reduce the height of the replicas by 0.03%. The absorption of two photons from one beam causes a background of 0.4% of the height, and the atoms with low axial velocity change the line by 0.1% of its height ([chapter 7](07_background/README.md)). The noise is 1.4% of the height at the maximum of the line ([chapter 8](08_recording/README.md)).

## Terms neglected in the model

Three shifts are independent of the power. The magnetic field of the Earth shifts the line by <!--v:magnetic field-->0.5 kHz<!--/v-->, because the linear Zeeman shifts of 5S and 6S are equal and only the quadratic shifts remain. The second-order Doppler effect contributes <!--v:second-order Doppler-->0.4 kHz<!--/v-->, and the blackbody radiation of the oven 0.2 kHz.

The dipole force changes the kinetic energy of the atoms by a relative amount of <!--v:light force-->1 × 10⁻⁷<!--/v-->, so the trajectories remain straight. The two counter-propagating photons transfer no net momentum to the atom. A single photon of 993 nm does not ionize 5P or 6S. The excitation absorbs <!--v:absorbed light-->0.04%<!--/v--> of the light in the beams, which reduces the height of the line by about the same fraction.

The collisional width is smaller for slow atoms than for fast ones, which reduces the fitted width by <!--v:collisions by speed-->4%<!--/v-->. This fraction is the same at all temperatures and is therefore absorbed by the self-broadening coefficient. The polarizability changes by less than 0.1%.

The infrared fluorescence of the decay is amplified along the beam, with a gain exponent of 13 at 130 °C. The effect is small below an exponent of 8, a limit that the simulated experiments observe. In the data of 2025 the stimulated decays amount to at most 0.2% of the spontaneous ones.

Neighboring replicas also drive an atom off resonance, which reduces the height of a replica by up to 0.2% at 25 µm, 225 mW and 40 MHz. This would change the polarizability by 0.9% in the campaign of [chapter 17](17_new_campaign/README.md#deviations-from-the-assumptions). In the simpler campaign of its [appendix](17_new_campaign/APPENDIX.md#verifying-the-line-with-a-three-dimensional-simulation) the polarizability would change by 0.15% and the intensity by 1.2%. The analysis of measured recordings has to include this effect.

Two effects of 2025 have no calculated magnitude. The beam may have heated the modulator, which would cause a power-dependent waist. The spectra also indicate a random walk of the laser frequency while a sweep crossed the line, by 55 kHz on average, which gives every line an asymmetry of random sign ([chapter 8](08_recording/README.md)). This increases the uncertainties of 500 sweeps by one third ([chapter 11](11_shape/APPENDIX.md#performance-under-other-conditions)). Sweeps that are ten times faster avoid the effect.

## Terms that depend on the vapor density

Radiation trapping and infrared gain increase with the vapor density and with the signal. Both resemble an increased saturation. The simulated experiments from chapter 8 on therefore have a vapor temperature of 110 °C, and most settings of the campaign of chapter 17 have 95 °C. Several comparisons exceed this limit, with 130 °C or with more than 300 mW. The [appendix of chapter 5](05_collisions_laser/APPENDIX.md) calculates both terms.

```bash
python chapters/terms.py    # magnitudes of the neglected effects
python figures/sizes.py     # figure
```
