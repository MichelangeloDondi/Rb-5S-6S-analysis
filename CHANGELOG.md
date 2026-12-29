# Changelog

## 7.2.0, 29 December 2026

The proposal of a new campaign is now simulated recording by recording. Its analysis finds hidden values of the polarizability to 3.0%, with the intensity and the size of the saturation free. One sweep of 2025 had been read on the wrong line, which is corrected.

- The campaign of [chapter 17](chapters/17_new_campaign/README.md) has twelve settings in place of ten, and half of its recordings cross only the strongest line. 100 measurements with 3960 recordings each were simulated sample by sample, with a sweep that has a hysteresis, a creep and a lag, and with a saturation between zero and the calculated one. The analysis was completed on earlier simulations. The simpler campaign of 7.1.0 is now a [second appendix](chapters/17_new_campaign/AVERAGES.md). It gave the polarizability to 1.2% for the calculated size of the saturation and to 3.3% for a free one.
- One of the 159 sweeps of 2025 (⁸⁷Rb F = 2, 130 °C, 25 mW, the fifth) ends on the flank of a second line. The program took this flank for the line, because the last points were a little higher. The search for the line now needs a whole window on both sides (`around_line` in [`noise.py`](rb5s6s/noise.py)), and all fits of the sweeps were repeated. The self-broadening coefficient of [chapter 16](chapters/16_data_2025/README.md) stays 3.7 ± 0.7 kHz per 10¹² cm⁻³. Only the width of this line at 25 mW changes, from 0.35 ± 0.09 to 0.32 ± 0.08 MHz.
- A joint fit of all sweeps of 2025 with a free common size of the saturation and of the trapped light gives −0.07 ± 0.18 of the calculated one ([chapter 16](chapters/16_data_2025/README.md#size-of-the-saturation-and-of-the-trapped-light)). The earlier versions said that the lines show less saturation than calculated.
- With a coil whose current is reversed the line measures an unknown magnetic field, to 18 mG in one hour with 20 G ([chapter 15](chapters/15_self_calibration/README.md#the-magnetic-field-with-a-coil)).
- The measured points near a nanofiber are no longer in the repository. The program of [chapter 18](chapters/18_other_lines/README.md) reads them from the figure of the paper. It finds 143 points in place of 144, and the numbers of the page change by up to 4%.
- For positronium all pages now give the agreement of the whole line with the published simulation, 0.5% of its height. The first page had given that of the ionization alone, 0.01%. It had also called the three measured spectra of ytterbium three lines, but they belong to one line.
- The drawing of the [proposal](docs/CAMPAIGN.md) shows a telescope before the modulator and the lenses at the ends of the fiber. The camera now stands in the focal plane of the first lens, and the polarizer is left out. Chapter 17 names the lenses for its smaller focus and the modulator that it needs. The page on the [waist](docs/wiki/beam-waist-and-clipping.md) explains why different fits of the lines give slightly different values.
- A condition of the joint fit can now follow any law between its quantities and the shared parameters (`links` in [`joint.py`](rb5s6s/joint.py)), and the laser noise may differ from sweep to sweep.
- A joint fit can now take exact derivatives of the small changes by real beams ([`two_beams.py`](rb5s6s/two_beams.py)). With derivatives at rounded values it could stop beside its minimum if the intensity and the size of the saturation are both free. Its errors can also contain a slow noise of the laser, which moves the copies of a line against each other (`slow` in [`joint.py`](rb5s6s/joint.py)).

## 7.1.0, 27 December 2026

The model now contains the trapped light of the vapor in full, and the simulated campaign has beams as in a laboratory. The figures of the setup are corrected. The numbers of the chapters 5 and 8 to 17 change.

- The versions 7.0.0 to 7.0.2 counted an atom that absorbs light of the decay only if it ended in the other ground level. This atom is also away for 27 ns in 5P, and the infrared light of the other atoms shortens the life of 6S. At 130 °C and 225 mW this makes the line 4.5% lower, in place of 1.1% ([chapter 5](chapters/05_collisions_laser/APPENDIX.md)).
- With this light one joint fit of all sweeps of 2025 gives a self-broadening of 3.7 ± 0.7 kHz per 10¹² cm⁻³, in place of 5.5 ± 0.7. Each power has its own width at zero density. At 225 mW this width is negative, and with positive widths the coefficient is 1.5 ± 0.4. The model therefore broadens the lines too much ([chapter 16](chapters/16_data_2025/README.md)). A new [appendix](chapters/16_data_2025/APPENDIX.md) shows which effects matter for this coefficient.
- The drawings of the [setup](docs/APPARATUS.md) had the parts in a wrong order. The optical isolator follows the laser. A half-wave plate and a beam splitter then divide the light between the cell and the nanofiber experiment, and a second half-wave plate stands before the modulator. The next setup has a cat's eye behind the cell and a second lens before the detector ([proposal](docs/CAMPAIGN.md)).
- The returning beam can miss the forward one ([chapter 4](chapters/04_beams/README.md)), and the beam of a fiber is not exactly Gaussian. A new module, [`two_beams.py`](rb5s6s/two_beams.py), describes the beams of the campaign with twelve parameters.
- The vapor scatters the light that the detector counts, so the detected length has soft ends. Behind the modulator some atoms meet two copies of the line at once ([chapter 7](chapters/07_background/README.md)).
- The campaign of [chapter 17](chapters/17_new_campaign/README.md) runs at 95 °C, where the vapor traps little light. The old forecast counted the strongest line twice. The new one gives the polarizability to 1.2% in place of 0.8%, and 200 simulated campaigns test it. A new [appendix](chapters/17_new_campaign/APPENDIX.md) shows the corrections at a focus of 25 µm and compares the library with a second program.
- A new appendix of [chapter 13](chapters/13_total_error/APPENDIX.md) shows how far the polarizability moves if the model lacks an effect. The loss of atoms into the other ground level then hides behind a wrong intensity, so a new measurement needs the power and the waist at the atoms.
- The joint fit takes the intensity from the calculated saturation, and the sweeps hardly show an error of this calculation. The size of the saturation can now be free in the fit (`Sized` in [`model.py`](rb5s6s/model.py)). The campaign of chapter 17 then gives the polarizability to 3.3%, or to 2.3% with a measured intensity.
- Behind the modulator every copy of the line shifts the others. The derivatives of this shift are now exact. A fit whose model lacks an effect needs them, since it ends far from the first values. The new function `lowest` in [`joint.py`](rb5s6s/joint.py) starts such a fit from several values and keeps the lowest end.
- In the figure of [chapter 9](chapters/09_identifiability/README.md) the saturation followed the square of the coupling. The height that the line loses goes with $P^2/w_0^3$, because an atom needs longer to cross a wide beam.
- Lines that a group at OIST [measured near a nanofiber](chapters/18_other_lines/README.md) are a check of the sign of the light shift. They agree better with the sign used here than with the opposite sign of another calculation, but they do not measure the light shift. The new module [`nanofiber.py`](rb5s6s/nanofiber.py) calculates the guided light.
- The model is also tested on published lines of other atoms. Three measured lines of ytterbium give the published polarizability in one joint fit, also without the measured power. For positronium the program agrees with a simulation of ETH Zurich. [Chapter 16](chapters/16_data_2025/README.md) lists what was not controlled in 2025.
- The pages show results in figures and text in place of tables.

## 7.0.2, 25 December 2026

[Chapter 17](chapters/17_new_campaign/README.md) tests the errors of its forecast with 200 simulated campaigns in place of 16. The values found scatter around the hidden ones as the fit predicts. For the polarizability the standard deviation is 1.01 ± 0.05 of the reported error, and the mean is −0.01 ± 0.07 of it. The figure of the chapter shows all campaigns.

## 7.0.1, 24 December 2026

A correction in [chapter 15](chapters/15_self_calibration/README.md). The page took neon as a gas that fills a glass cell within years. Measured permeation constants of borosilicate glass give centuries for neon, and 0.6 to 5 years at 130 °C for helium. The figure and the text now treat helium. The page also says that the day of recording needs no stable laser, and which errors its statistics do not contain.

## 7.0.0, 24 December 2026

The repository now treats the information that the shape of a two-photon line contains on the polarizability and on the experiment itself. The self-broadening from the data of 2025 is that of 6.0.0.

- Eighteen chapters lead from one atom to the plan of a new measurement. Each page has a check by hand and ends with the commands that repeat it.
- The optical Bloch equations are solved on every path. A table of one atom gives any line and its derivatives in a few milliseconds. The light of the decay that stays in a dense vapor is followed photon by photon.
- The center and four generalized moments of each line give nearly the same precision as a fit to its thousand samples, also in experiments for which they were not chosen. The shape of one sweep shows the sign of the light shift.
- A joint fit of the centers and shapes of all lines gives the polarizability and the intensity at the atoms together. 400 simulated experiments test its errors.
- With a series of modulation depths the atoms measure the light. One day of sweeps gives the waist and the temperature, and it calibrates the frequency axis and the detector.
- A second program was written separately from the equations alone and gives the same lines within 5 × 10⁻⁶ of their height. Calculated lines of hydrogen by other authors return their light shift, intensity and waist within 1%. In 2609 published scans of hydrogen from the Max Planck Institute of Quantum Optics three odd moments of each line give the known asymmetry by the light force, with 1.04 ± 0.17 of its calculated size.
- The complete model agrees with the lines of 2025 for the calculated waist. The lines show less saturation than calculated, for a reason not yet known. If the detector is the reason, the self-broadening coefficient rises to 7.7 ± 0.7. The laser also wandered by 55 kHz on average while a sweep crossed the line.
- The plan of a new campaign is tested on simulated records with hidden values and with the imperfections of a careful laboratory. It gives the polarizability to 0.8%, or to 1.5% if the laser drifts freely between the settings. 17 simulated campaigns test it.
- [START_HERE](START_HERE.md) is written for new readers, and the wiki has eighteen pages.

## 6.1.0, 24 December 2026

This version adds pages for new readers. The analysis and its results are those of 6.0.0.

- [START_HERE](START_HERE.md) leads a new student through a first simulation, the code and the open questions.
- The wiki has fourteen pages, one for each idea and each with a figure. The examples in the text run as part of the tests.
- The copies of the line are labeled with both distances, 6.25 MHz for the laser and 12.5 MHz for the sum of the two photons.
- The forecast of the next campaign also covers a calibrated thermometer in place of the absorption measurement.

## 6.0.0, 22 December 2026

A new analysis of the 2025 data in a shorter repository.

- The sum over the paths of the atoms is computed by quadrature, with the mass of each isotope. It replaces a table from 4000 random atoms, whose scatter was as large as the statistical error of the collisional width.
- The joint fit has a free width at zero density, which separates the collisions from the unmeasured beam waist. The coefficient is 5.8 ± 1.1 kHz per 10¹² cm⁻³. Version 5.2.0 gave 5.1 without this offset.
- The scatter of the sweep rate from sweep to sweep enters the fit. The noise follows one shot-noise law in all conditions.
- Simulated campaigns go through the complete analysis. The forecast includes the frequency axis, the vapor density and the beam waist.
- Seven numbered analysis steps replace the earlier scripts. Every result is shown in a figure, with its script beside it.
