# Line model, analysis and proposed measurement

These eighteen chapters show how the center and the shape of a two-photon line determine the polarizability of an atom, and how the same line calibrates the experiment. Each chapter adds one step, verifies it independently and ends with the commands that reproduce it. All chapters use the library [`rb5s6s`](../rb5s6s).

The chapters compare the bias and the uncertainty of the polarizability for 500 sweeps with the powers and the noise of 2025. The polarizability is always the differential polarizability of 6S and 5S, which determines the light shift of the line. Three analyses are compared. The line-center analysis is a linear regression of the line center against the power. The line-shape analysis uses only the shape of the line. The joint fit combines centers and shapes.

<p align="center">
  <img src="../figures/effects.png" width="100%" alt="Bias of the polarizability in three analyses if one of twelve effects is neglected">
</p>

**Bias of the polarizability if one effect is neglected.** *Gray: line center against power. Orange: line shape alone. Blue: joint fit. Vertical band: statistical uncertainty of 500 sweeps. Intensity and waist are known in this comparison. Open triangles: below 0.05%. The line shape depends on all of these effects, so its analysis requires a complete model.*

The [terms of the model](TERMS.md) are listed with their magnitudes, including the terms that the model neglects.

## Line model

1. [Transit-time broadening](01_transit/README.md): line of atoms that cross a focused beam in 0.3 µs, with a width of 5.1 MHz.
2. [Light shift and line asymmetry](02_light_shift/README.md): displacement of the line by two thirds of the light shift at the center of the focus, and the resulting asymmetry.
3. [Saturation and optical pumping](03_strong_drive/README.md): optical Bloch equations on every trajectory. For two equal beams the light shift is 0.80 times the two-photon Rabi frequency at any power.
4. [Beam overlap and beam profile](04_beams/README.md): mismatch of the retroreflected beam, diffraction at the modulator aperture, and the detected length.
5. [Collisions, radiation trapping and laser noise](05_collisions_laser/README.md): broadening mechanisms common to all atoms, and the reabsorption of fluorescence in a dense vapor.
6. [Phase modulation](06_modulator/README.md): replicas of the line with different Rabi frequencies at the same light shift.
7. [Doppler background and standing wave](07_background/README.md): absorption of two photons from one beam, and atoms with low axial velocity.
8. [Noise, detector response and frequency axis](08_recording/README.md): one noise model for all sweeps of 2025, and the systematic errors of detector and sweep.

## Polarizability from three analyses

9. [Identifiability of the parameters](09_identifiability/README.md): series of settings that separate the parameters. A power series separates the polarizability from the intensity.
10. [Line-center analysis](10_usual_analysis/README.md): regression of the line center against the power. Without corrections it yields <!--n:10:factor at 225 mW-->0.87<!--/n--> of the true value, and it requires a known intensity.
11. [Generalized moments of the line shape](11_shape/README.md): four moments of each line in addition to its center, and a test for missing model terms.
12. [Joint fit of centers and shapes](12_joint_fit/README.md): polarizability without a known intensity. After one hour the statistical uncertainty is <!--n:12:one hour, joint-->1.1%<!--/n-->.
13. [Uncertainty with instrumental imperfections](13_total_error/README.md): <!--n:13:fitted-->3.3%<!--/n--> after one hour, and a blind test with a second program.

## Calibration and applications

14. [Measuring the intensity with the atoms](14_intensity/README.md): intensity at the position of the atoms from the saturation of the line.
15. [Calibrating the experiment with its own spectra](15_self_calibration/README.md): waist, temperature, frequency axis, detector and beam overlap from one simulated day of recording.
16. [Analyzing the spectra of 2025](16_data_2025/README.md): a self-broadening coefficient of <!--n:16:one coefficient-->6 ± 2<!--/n--> kHz per 10¹² cm⁻³, lines without power broadening, and no polarizability.
17. [Measuring the polarizability in a new campaign](17_new_campaign/README.md): a proposal of <!--n:17:hours-->5.5<!--/n--> hours. In simulated measurements the joint fit recovers the polarizability with a root mean square error of <!--n:17:deviation-->3.0%<!--/n-->, with free intensity and free scale factor of the saturation.
18. [Testing the model on other transitions](18_other_lines/README.md): sign of the light shift from spectra near a nanofiber, and published lines of ytterbium, positronium and hydrogen.

```bash
pytest tests/test_chapters.py    # runs all checks, several minutes
```
