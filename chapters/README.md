# From one atom to a new measurement

Eighteen chapters answer one question: what can the shape of a two-photon line tell about the polarizability of the atom, and about the experiment itself? Each chapter takes one step, checks it by hand and ends with the commands that repeat it. The program behind all of them is the library [`rb5s6s`](../rb5s6s).

One number runs through the chapters: the error of the polarizability from 500 sweeps with the powers and the noise of 2025. The polarizability is here always the difference between those of 6S and 5S, which sets the light shift of the line. The error is calculated for three analyses. The usual one follows the center of the line against the power. The second uses only the shape of the line. The third fits centers and shapes together.

<p align="center">
  <img src="../figures/effects.png" width="100%" alt="Error of the polarizability for three analyses if one of twelve effects is ignored">
</p>

**What each effect does to the polarizability if an analysis ignores it.** *Gray: center against power. Orange: shape alone. Blue: joint fit. Open triangles: below 0.05%. The shape depends on all of these effects, so its analysis needs a complete model.*

## The line

| | chapter | question | answer |
|--:|:--|:--|:--|
| 1 | [Transit](01_transit/README.md) | How wide is the line of atoms that fly through a focused beam? | 5.1 MHz, of which 1.4 MHz come from the short time in the beam |
| 2 | [Light shift](02_light_shift/README.md) | What does the light shift do to the line? | It moves the line by two thirds of the shift at the center of the focus and makes it asymmetric |
| 3 | [Strong drive](03_strong_drive/README.md) | What changes when the light is strong? | For two equal beams the light shift is 0.80 times the coupling at any power, so saturation cannot be left out |
| 4 | [Beams](04_beams/README.md) | Which properties of real beams change the line? | Its shape depends on the profile of the beam much more than its center does |
| 5 | [Collisions and laser](05_collisions_laser/README.md) | What broadens all atoms alike? | Collisions and laser noise. Only the collisions grow with the density. A dense vapor also traps its own light |
| 6 | [Modulator](06_modulator/README.md) | What does a phase modulator add? | Copies of the line with different drives at the same light shift |
| 7 | [Background](07_background/README.md) | What do two photons from the same beam do? | A wide background that tells how well the beams match, and a small change of the line by slow atoms |
| 8 | [Recording](08_recording/README.md) | What happens between the atoms and the file? | One noise law holds for all sweeps of 2025. Small errors that repeat are worse than noise |

All effects with their sizes are in the [table of terms](TERMS.md).

## The polarizability in three analyses

| | chapter | question | answer |
|--:|:--|:--|:--|
| 9 | [Identifiability](09_identifiability/README.md) | Which quantities can a set of sweeps tell apart? | A series of powers separates the polarizability from the intensity |
| 10 | [Usual analysis](10_usual_analysis/README.md) | How well does the center measure the polarizability? | As well as the intensity is known. A model must correct the result, which is <!--n:10:factor at 225 mW-->0.90<!--/n--> of the true value |
| 11 | [Shape](11_shape/README.md) | Which numbers describe the shape well enough? | Four moments of each line beside its center. Many families of numbers reveal a missing term that the fit does not show |
| 12 | [Joint fit](12_joint_fit/README.md) | What do centers and shapes give together? | The polarizability without a known intensity, to <!--n:12:one hour, joint-->1.0%<!--/n--> after an hour if only the noise counts. Five numbers for each line do nearly the same |
| 13 | [Total error](13_total_error/README.md) | What remains when the apparatus is not perfect? | <!--n:13:fitted-->3.1%<!--/n--> after an hour. The detector limits the result, and a second program confirms the fit |

## The experiment calibrates itself

| | chapter | question | answer |
|--:|:--|:--|:--|
| 14 | [Intensity](14_intensity/README.md) | Can the atoms measure the intensity? | Yes, from the saturation of the line. The transit is a second ruler if the power is known |
| 15 | [Self-calibration](15_self_calibration/README.md) | What else does the experiment calibrate itself? | Waist, temperature, frequency axis, detector and match of the beams, in one day |

## Use

| | chapter | question | answer |
|--:|:--|:--|:--|
| 16 | [Data of 2025](16_data_2025/README.md) | What do the sweeps of 2025 say? | A self-broadening that agrees with the theory within two errors, and no polarizability |
| 17 | [New campaign](17_new_campaign/README.md) | What should a new campaign record? | A simulated campaign of <!--n:17:hours-->5.5<!--/n--> hours finds the polarizability to <!--n:17:polarizability-->0.8%<!--/n--> |
| 18 | [Other lines](18_other_lines/README.md) | Where else does the method help? | Wherever the light shift is comparable with the width. Published lines of hydrogen, calculated and measured, test the method |

```bash
pytest tests/test_chapters.py    # repeats all checks, a few minutes
```
