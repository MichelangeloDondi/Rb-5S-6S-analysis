# Changelog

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
