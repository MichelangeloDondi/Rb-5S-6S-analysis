# Rb 5S→6S two-photon spectroscopy and its digital twin

[![tests](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml) [![release](https://img.shields.io/github/v/release/MichelangeloDondi/Rb-5S-6S-analysis)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/releases) [![python](https://img.shields.io/badge/python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white)](pyproject.toml) [![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

At the Okinawa Institute of Science and Technology (OIST), I built a rubidium vapor cell [spectrometer](docs/APPARATUS.md) as a frequency reference for a 993 nm optical nanofiber experiment. With it I recorded 159 Doppler-free profiles of the four hyperfine components of the 5S → 6S two-photon transition, at five drive powers and four cell temperatures.

In a focused beam each atom follows its own path through the intensity profile, so it has its own transit time and its own light shift. I model the line as the sum over these paths. I also developed a digital twin that simulates the measurement from the atoms to the detector noise. It tests the analysis, shows which parameters the spectra constrain and helps to design the [next measurement](docs/CAMPAIGN.md).

<p align="center">
  <img src="figures/fig1_experiment.png" width="100%" alt="Energy levels of the 5S-6S transition, optical layout and photograph of the apparatus">
</p>

**Fig. 1. Experiment.** *(a) Two photons of 993 nm excite 6S, and the 795 nm fluorescence of the decay through 5P<sub>1/2</sub> is detected. (b) A mirror sends the focused beam back through the vapor cell. An atom absorbs one photon from each direction, and the Doppler shift cancels. The modulator adds sidebands for the frequency calibration. (c) The apparatus at OIST on 18 July 2025.*

## Spectra

<p align="center">
  <img src="figures/fig2_spectra.png" width="100%" alt="Measured profiles of the four hyperfine components with the fitted lines and the residuals">
</p>

**Fig. 2. The four hyperfine components at 130 °C and 225 mW.** *Points: one of five sweeps. Lines: joint fit of the five sweeps, with its full width at half maximum (FWHM). Below: residuals divided by the measured noise.*

The model describes the line in all 32 conditions within the noise, with a reduced χ² between 0.96 and 1.08. The ⁸⁵Rb F = 3 → 3 component of Fig. 2a is 5.31 ± 0.03 MHz wide, with a collisional width of 0.22 ± 0.03 MHz.

## Line model

<p align="center">
  <img src="figures/fig3_line_model.png" width="100%" alt="Paths of three atoms through the beam, the intensity that they see, their spectra, and the contributions to the width">
</p>

**Fig. 3. From the atoms to the line.** *(a) Three atoms cross the focus at different distances from the axis and with different speeds. The dashed circle marks the 1/e² radius of 43 µm. (b) Intensity seen by each atom. (c) Their spectra and the sum over the thermal vapor. The light shift of 3 MHz at the center of the focus is chosen large for clarity. (d) Width of the line of Fig. 2a after each step of the model.*

An atom that crosses the center sees a large light shift, and a slow atom has a narrow spectrum. The [model](docs/METHODS.md#line-model) keeps these correlations. They give the line an [asymmetry](docs/METHODS.md#light-shift-distribution) of opposite sign to that of a model with independent transit broadening and light shift.

## Parameter identifiability

<p align="center">
  <img src="figures/fig4_identifiability.png" width="100%" alt="Change of the line with four parameters, and chi-squared of the joint fit against the beam waist">
</p>

**Fig. 4. What the spectra constrain.** *(a) Change of the line for a smaller beam waist, more collisions, a broader laser and a light shift of 1 MHz. The height, center and background are fitted again, since they are free in every sweep. (b) Joint fit of all 159 profiles for different waists, with the collisional width at zero density (offset) free or held at zero.*

One spectrum cannot separate the four parameters, because they change the line in nearly the same way. The scans separate them. Only the collisions grow with the vapor density, and only the light shift grows with the power. The direction of the frequency sweep was not recorded in 2025, so the fits leave the light shift out. All profiles together prefer a waist of 43.4 ± 0.3 µm for the calculated beam shape, in agreement with the assumed 43 ± 1 µm.

## Self-broadening

<p align="center">
  <img src="figures/fig5_self_broadening.png" width="100%" alt="Collisional width against vapor density, and the self-broadening coefficient against the assumed beam waist">
</p>

**Fig. 5. Collisions between rubidium atoms broaden the line in proportion to the density.** *(a) Collisional widths, averaged over the drive powers, and the joint fit of all profiles. Points of the same temperature are drawn side by side. (b) Self-broadening coefficient for different waists. Gray: theory.*

The beam waist was not measured, and a wrong waist changes the fitted width at every density. A free offset absorbs this change. The self-broadening coefficient is then 5.8 ± 1.1 kHz per 10¹² cm⁻³, two standard errors above the calculated 3.5 ± 0.4 kHz per 10¹² cm⁻³. The [uncertainty](docs/METHODS.md#self-broadening) comes in equal parts from the fit and from the vapor density.

## Digital twin and next measurement

<p align="center">
  <img src="figures/fig6_twin.png" width="100%" alt="Recovery of injected coefficients, effect of a wrong waist, and forecast of the uncertainty of a new campaign">
</p>

**Fig. 6. The digital twin tests the analysis and forecasts the next campaign.** *(a) Coefficients recovered from 60 simulated campaigns for each injected value, with their mean and standard deviation. (b) The same for a focus of 43 µm and fits that assume another waist. (c) Forecast of the uncertainty for more sweeps and better calibrations.*

More sweeps alone would hardly help, because the frequency axis and the vapor density limit the result. A frequency scale in every sweep, a measured waist and an absorption measurement of the density would bring the uncertainty below that of the theory. The [next campaign](docs/CAMPAIGN.md) is designed around these three changes.

## Polarizabilities and magic wavelengths

<p align="center">
  <img src="figures/fig7_polarizability.png" width="100%" alt="Polarizabilities of 5S and 6S against wavelength with the magic wavelengths, and the terms of their difference at 993 nm">
</p>

**Fig. 7. Calculated polarizabilities.** *(a) Scalar polarizabilities of 5S and 6S. Circles mark the magic wavelengths, where the light shifts both states equally. Crossings closer than 2 nm to a resonance are not marked. (b) Terms of the difference at the wavelength of the drive.*

The sum over states gives α(6S) − α(5S) = −1132 ± 6 atomic units at 993 nm, so the drive shifts the line to higher frequency. Orson et al. (2021) calculate the same magnitude within 4 percent and the opposite sign. The [methods](docs/METHODS.md#sign-of-the-light-shift) compare the sign conventions and test the one used here on the measured light shift of the 5S → 5D line. The magic wavelengths are 1203.6 ± 1.0, 1287.9 ± 0.2 and 1339.57 ± 0.06 nm.

## Installation and use

The [tutorial](examples/tutorial.ipynb) simulates a line, fits it and determines the self-broadening coefficient of a simulated campaign. It needs no data and runs in ten seconds with Jupyter. For the installation, with Python 3.12 or later:

```bash
git clone https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.git
cd Rb-5S-6S-analysis
pip install -e ".[dev]"
pytest
```

- [`analysis/`](analysis): seven numbered steps, from the frequency calibration to the collision theory
- [`rb5s6s/`](rb5s6s): the library: line model, fit, digital twin and atomic data
- [`results/`](results): the tables that the steps write
- [`figures/`](figures): the figures, each beside its script
- [`docs/`](docs): the [methods](docs/METHODS.md), the [apparatus](docs/APPARATUS.md) and the [next campaign](docs/CAMPAIGN.md)
- [`data/`](data): the acquisition log of 2025
- [`examples/`](examples) and [`tests/`](tests)

The raw oscilloscope traces are not public. They are available from me on request. Steps 1 to 3 need them, and steps 4 to 7 run without them.

## Related work

- [A design for EIT cooling of ⁸⁷Rb to the axial ground state in a hollow-core fiber](https://github.com/MichelangeloDondi/Rb87-D1-clock-EIT-infiber-cooling): in Bologna I designed and built a 1064 nm optical conveyor belt to transport ⁸⁷Rb atoms into a hollow-core fiber. I designed EIT cooling for the atoms once they are inside the fiber, modeled how the guided intensity profile affects it and proposed a Raman sideband measurement to test the prediction.
- [Twinfit](https://github.com/MichelangeloDondi/twinfit): I developed a Python package that automates joint fitting, residual diagnostics and tests of proposed physical corrections. It grew out of the difficulty of separating broadening mechanisms in rubidium spectra.

## Citation

M. Dondi, *Rb 5S→6S two-photon spectroscopy and its digital twin*, version 6.0.0 (2026),
https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.

## Author

**Michelangelo Dondi.** Cooling, control and spectroscopy of atomic clouds through light-shift distributions. PhD candidate in AMO physics at the University of Bologna (project [CRYST³](https://www.cryst3.com)). Incoming research fellow at the University of Florence (project [TICTOCGRAV](https://cordis.europa.eu/project/id/772126)).

michelangelo.dondi@unibo.it · [ORCID 0009-0006-9050-2881](https://orcid.org/0009-0006-9050-2881) · [Teaching materials](https://github.com/MichelangeloDondi/Geometria_dal_piano_allo_spazio) · [Research profile](https://github.com/MichelangeloDondi)

I proposed, built and ran the experiment during a six-month visit to the unit of Professor Síle Nic Chormaic at OIST in 2025. This repository was developed with the assistance of Claude Code and ChatGPT for coding, documentation and workflow support. The experiment, the data analysis and the scientific decisions are my own.
