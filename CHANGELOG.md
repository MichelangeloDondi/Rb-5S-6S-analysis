# Changelog

## 6.0.0, 22 December 2026

A new analysis of the 2025 data in a shorter repository.

- **Line model.** The sum over the paths of the atoms is computed by quadrature, with the mass of each isotope. It replaces a table from 4000 random atoms, whose scatter was as large as the statistical error of the collisional width.
- **Self-broadening.** The joint fit has a free width at zero density, which separates the collisions from the unmeasured beam waist. The coefficient is 5.8 ± 1.1 kHz per 10¹² cm⁻³. Version 5.2.0 gave 5.1 without this offset.
- **Frequency axis and noise.** The scatter of the sweep rate from sweep to sweep enters the fit. The noise follows one shot-noise law in all conditions.
- **Digital twin.** Simulated campaigns go through the complete analysis. The forecast includes the frequency axis, the vapor density and the beam waist.
- **Folders.** Seven numbered analysis steps replace the earlier scripts. Every result is shown in a figure, with its script beside it.
