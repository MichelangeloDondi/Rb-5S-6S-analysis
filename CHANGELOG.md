# Changelog

## 7.0.2, 25 December 2026

[Chapter 17](chapters/17_new_campaign/README.md) tests the errors of its forecast with 200 simulated campaigns in place of 16. The values found scatter around the hidden ones as the fit predicts. For the polarizability the standard deviation is 1.01 ± 0.05 of the reported error, and the mean is −0.01 ± 0.07 of it. The figure of the chapter shows all campaigns.

## 7.0.1, 24 December 2026

A correction in [chapter 15](chapters/15_self_calibration/README.md). The page took neon as a gas that fills a glass cell within years. Measured permeation constants of borosilicate glass give centuries for neon, and 0.6 to 5 years at 130 °C for helium. The figure and the text now treat helium. The page also says that the day of recording needs no stable laser, and which errors its statistics do not contain.

## 7.0.0, 24 December 2026

The repository now answers one question: what can the shape of a two-photon line tell about the polarizability, and about the experiment itself? The self-broadening from the data of 2025 is that of 6.0.0.

- **Eighteen chapters.** They lead from one atom to the plan of a new measurement. Each page asks one question, checks its answer by hand and ends with the commands that repeat it.
- **Strong drive.** The optical Bloch equations are solved on every path. A table of one atom gives any line and its derivatives in a few milliseconds. The light of the decay that stays in a dense vapor is followed photon by photon.
- **Generalized moments.** The center and four moments of each line give nearly the same as a fit to its thousand samples, also in experiments for which they were not chosen. The shape of one sweep shows the sign of the light shift.
- **Joint fit.** Centers and shapes of all lines give the polarizability and the intensity at the atoms together. 400 simulated experiments test the errors.
- **Self-calibration.** A series of modulation depths makes the atoms a light meter. One day of sweeps fixes the waist, the temperature, the frequency axis and the detector.
- **Tests from outside.** A second program, written separately from the equations alone, gives the same lines within 5 × 10⁻⁶ of their height. Calculated lines of hydrogen by other authors return their light shift, intensity and waist within 1%. For 2609 published scans of hydrogen from the Max Planck Institute of Quantum Optics three odd moments of each line give the known asymmetry by the light force, with 1.04 ± 0.17 of its calculated size.
- **The data of 2025 with the complete model.** The lines agree with the calculated waist and show less saturation than calculated, for a reason not yet known. If the detector is the reason, the self-broadening coefficient rises to 7.7 ± 0.7. The laser also wandered by 55 kHz on average while a sweep crossed the line.
- **New campaign.** The plan runs on simulated records with hidden values, with the imperfections of a careful laboratory. It gives the polarizability to 0.8%, or to 1.5% if the laser drifts freely between the settings. 17 simulated campaigns test it.
- **For new readers.** [START_HERE](START_HERE.md), a wiki of eighteen pages, and a README in which every section answers one question.

## 6.1.0, 24 December 2026

The way into the repository. The analysis and its results are those of 6.0.0.

- **README.** It begins with why, what and how, and every section answers one question.
- **Start page.** [START_HERE](START_HERE.md) leads a new student through a first simulation, the code and the open questions.
- **Wiki.** Fourteen pages, one for each idea, each with a figure. The examples in the text run as part of the tests.
- **Two frequency axes.** The copies of the line are labeled with both distances, 6.25 MHz for the laser and 12.5 MHz for the sum of the two photons.
- **Next campaign.** The forecast also covers a calibrated thermometer in place of the absorption measurement.

## 6.0.0, 22 December 2026

A new analysis of the 2025 data in a shorter repository.

- **Line model.** The sum over the paths of the atoms is computed by quadrature, with the mass of each isotope. It replaces a table from 4000 random atoms, whose scatter was as large as the statistical error of the collisional width.
- **Self-broadening.** The joint fit has a free width at zero density, which separates the collisions from the unmeasured beam waist. The coefficient is 5.8 ± 1.1 kHz per 10¹² cm⁻³. Version 5.2.0 gave 5.1 without this offset.
- **Frequency axis and noise.** The scatter of the sweep rate from sweep to sweep enters the fit. The noise follows one shot-noise law in all conditions.
- **Digital twin.** Simulated campaigns go through the complete analysis. The forecast includes the frequency axis, the vapor density and the beam waist.
- **Folders.** Seven numbered analysis steps replace the earlier scripts. Every result is shown in a figure, with its script beside it.
