# From one atom to a new measurement

These eighteen chapters show how the polarizability of an atom can be found from the position and the shape of a two-photon line, and how the same line calibrates the experiment. Each chapter takes one step, checks it by hand and ends with the commands that repeat it. The program behind all of them is the library [`rb5s6s`](../rb5s6s).

The chapters compare the error of the polarizability from 500 sweeps with the powers and the noise of 2025. The polarizability is here always the difference between those of 6S and 5S, which sets the light shift of the line. The error is calculated for three analyses. The usual one follows the center of the line against the power. The second uses only the shape of the line. The third fits centers and shapes together.

<p align="center">
  <img src="../figures/effects.png" width="100%" alt="Error of the polarizability for three analyses if one of twelve effects is ignored">
</p>

**What each effect does to the polarizability if an analysis ignores it.** *Gray: center against power. Orange: shape alone. Blue: joint fit. The intensity and the waist are known here. Open triangles: below 0.05%. The shape depends on all of these effects, so its analysis needs a complete model.*

The [page of all terms](TERMS.md) lists the effects with their sizes, also those that the model leaves out.

## The line

1. [Transit](01_transit/README.md): the line of atoms that cross a focused beam in 0.3 µs, 5.1 MHz wide.
2. [Light shift](02_light_shift/README.md): it moves the line by two thirds of the shift at the center of the focus and makes it asymmetric.
3. [Strong drive](03_strong_drive/README.md): saturation, and the loss of atoms into the other ground level. For two equal beams the light shift is 0.80 times the coupling at any power.
4. [Beams](04_beams/README.md): a returning beam that misses the forward one, the aperture of the modulator, and the length that the detector sees.
5. [Collisions and laser](05_collisions_laser/README.md): the broadening that all atoms share, and the light that a dense vapor traps.
6. [Modulator](06_modulator/README.md): copies of the line with different drives at the same light shift.
7. [Background](07_background/README.md): pairs of photons from one beam, and slow atoms in the standing wave.
8. [Recording](08_recording/README.md): one noise law for all sweeps of 2025, and the small errors of detector and sweep.

## The polarizability in three analyses

9. [Identifiability](09_identifiability/README.md): which series of settings separates which quantities. A series of powers separates the polarizability from the intensity.
10. [Usual analysis](10_usual_analysis/README.md): the center of the line against the power. Without a correction it finds <!--n:10:factor at 225 mW-->0.87<!--/n--> of the true value, and it needs a known intensity.
11. [Shape](11_shape/README.md): four moments of each line beside its center, and a test for terms that the model lacks.
12. [Joint fit](12_joint_fit/README.md): centers and shapes together, without a known intensity. After an hour the noise alone leaves an error of <!--n:12:one hour, joint-->1.1%<!--/n-->.
13. [Total error](13_total_error/README.md): the same with an imperfect apparatus, <!--n:13:fitted-->3.3%<!--/n--> after an hour, and a blind test with a second program.

## Calibration and use

14. [Intensity](14_intensity/README.md): the saturation of the line measures the light at the place of the atoms.
15. [Self-calibration](15_self_calibration/README.md): waist, temperature, frequency axis, detector and match of the beams from one day of recording.
16. [Data of 2025](16_data_2025/README.md): a self-broadening that depends on the model, less saturation than calculated, and no polarizability.
17. [New campaign](17_new_campaign/README.md): a proposal of <!--n:17:hours-->5.5<!--/n--> hours, which finds the polarizability to <!--n:17:polarizability-->1.2%<!--/n--> on simulated records, or to <!--n:17:size, free-->3.3%<!--/n--> with a free size of the saturation.
18. [Other lines](18_other_lines/README.md): a check of the sign of the light shift on lines near a nanofiber, and the model on published lines of ytterbium, positronium and hydrogen.

```bash
pytest tests/test_chapters.py    # repeats all checks, a few minutes
```
