# Rb 5S→6S two-photon spectroscopy and its digital twin

[![tests](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml) [![release](https://img.shields.io/github/v/release/MichelangeloDondi/Rb-5S-6S-analysis)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/releases) [![python](https://img.shields.io/badge/python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white)](pyproject.toml) [![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Light that drives or traps an atom shifts its energy levels. This light shift, or AC Stark shift, limits the accuracy of [optical clocks](https://doi.org/10.1103/PhysRevApplied.14.024001) and perturbs atoms in optical traps and near nanofibers. It is proportional to the light intensity and to the differential polarizability of the two levels. The position of a spectral line therefore determines the polarizability only as accurately as the intensity at the atoms is known. With uncertainties of 3% in the power and 1% in the beam waist this limit is [3.6%](chapters/10_usual_analysis/README.md). This repository examines whether the spectral line itself determines both quantities.

In a focused beam every atom follows its own trajectory through the intensity profile. The light shift differs from atom to atom, which makes the line slightly asymmetric. In theory the same light also saturates the transition, by an amount that follows from the intensity and a calculated matrix element. I calculate the two-photon line of rubidium from the optical Bloch equations on the trajectories of a thermal vapor, and I fit the centers and the shapes of many lines jointly. In <!--n:17:measurements-->100<!--/n--> [simulated measurements](chapters/17_new_campaign/README.md) of <!--n:17:hours-->5.5<!--/n--> hours the joint fit recovers the polarizability with a root mean square error of <!--n:17:deviation-->3.0%<!--/n-->, without a separate measurement of the intensity. An experimental test has not been performed yet. In the simulations the same spectra also calibrate the beam waist, the atomic temperature and the frequency axis.

I recorded the spectra at the Okinawa Institute of Science and Technology (OIST) with a rubidium vapor-cell [spectrometer](docs/APPARATUS.md) that I proposed, built and operated. The cell also served as the frequency reference of an optical nanofiber experiment at 993 nm. [Nieddu et al. (2019)](https://doi.org/10.1364/OE.27.006528) of the same unit had proposed these lines as a reference. Two counter-propagating photons excite the 5S → 6S transition. Their first-order Doppler shifts cancel, and the lines of a vapor at 130 °C are only 5 MHz wide. The data set consists of 159 frequency sweeps, recorded at drive powers between 25 and 225 mW and at cell temperatures between 70 and 130 °C.

The same model simulates the complete measurement, from the atomic trajectories to the detector noise. This [digital twin](docs/wiki/the-digital-twin.md) tests the analysis on simulated sweeps with known parameters before the analysis is applied to measured ones. Eighteen [chapters](chapters/README.md) develop the line model, the analysis and the proposed measurement. [START_HERE](START_HERE.md) begins with a simulation that takes five minutes, and the [wiki](docs/wiki/README.md) explains each concept on one page.

<p align="center">
  <img src="figures/experiment.png" width="100%" alt="Optical setup, energy levels of the 5S-6S transition, and photographs of the setup and of the vapor cell">
</p>

**Fig. 1. Two-photon spectrometer for the 5S → 6S transition of rubidium.** *(a) Optical setup. A polarizing beam splitter divides the laser light between the vapor cell and an optical nanofiber experiment, for which the cell was the frequency reference. A mirror retroreflects the focused beam. An atom absorbs one photon from each direction, which cancels the first-order Doppler shift. The modulator adds sidebands for the frequency calibration. (b) Energy levels. Two photons of 993 nm excite 6S, and the 795 nm fluorescence of the decay through 5P<sub>1/2</sub> is detected. (c) Setup at OIST from the front of the optical table, 29 July 2025. Red: beam path. (d) Vapor cell in its copper block, before the block was wrapped in foil.*

## Spectra of the four hyperfine components

The laser frequency is swept over one hyperfine component in about one second while a photomultiplier records the fluorescence (Fig. 1). Each of the four components was recorded at 130 °C with five powers, and at three lower temperatures with 225 mW. The data comprise 32 conditions with five sweeps each, except for one condition with four.

<p align="center">
  <img src="figures/spectra.png" width="100%" alt="Measured profiles of the four hyperfine components with the fitted lines and the residuals">
</p>

**Fig. 2. Measured spectra and joint fit of the four hyperfine components.** *Temperature 130 °C, power 225 mW. Points: one of five sweeps. Lines: joint fit of the five sweeps, with its full width at half maximum (FWHM). Below: residuals divided by the measured noise. All detunings and widths refer to the frequency of the two-photon transition, which is twice the laser frequency.*

With a free collisional width and a free laser linewidth for each condition the model describes all lines within the noise, with a reduced χ² between 0.96 and 1.08. A single model for all powers describes the lines less well, because it predicts a [power broadening](chapters/16_data_2025/README.md#scale-factor-of-saturation-and-radiation-trapping) that is absent in the data. The ⁸⁵Rb F = 3 → 3 component of Fig. 2a has a width of 5.31 ± 0.03 MHz and a collisional width of 0.22 ± 0.03 MHz.

## Contributions to the linewidth

The natural width of 6S and the finite transit time of the atoms through the beam dominate the linewidth. Collisions and the frequency noise of the laser contribute the remainder.

<p align="center">
  <img src="figures/line_model.png" width="100%" alt="Trajectories of three atoms through the beam, the intensity along them, their spectra, and the contributions to the width">
</p>

**Fig. 3. Line shape as a sum over atomic trajectories.** *(a) Three atoms cross the focus at different distances from the axis and with different speeds. The dashed circle marks the 1/e² radius of 43 µm. (b) Intensity along each trajectory. (c) Spectra of the three atoms without the natural width, and the sum over the thermal vapor. The light shift of 3 MHz at the center of the focus is exaggerated for clarity. (d) Width of the line of Fig. 2a after each step of the model. Each step adds less than the width of the effect alone.*

The excitation rate and the light shift both follow the intensity along the trajectory (Fig. 3b). An atom is therefore excited most strongly where its transition is shifted most. The [model](docs/METHODS.md#line-model) contains this correlation, which gives the line an [asymmetry](docs/METHODS.md#distribution-of-the-light-shift) of the opposite sign to that of a model with independent transit broadening and light shift.

## Bias from neglected effects

The light shift is proportional to the intensity and to the differential polarizability Δα = α(6S) − α(5S), called the polarizability on these pages. The line-center analysis is the conventional method, a linear regression of the fitted line centers against the power. The line shape also contains the light shift, together with all other effects on the atoms.

<p align="center">
  <img src="figures/effects.png" width="100%" alt="Bias of the polarizability in three analyses if one of twelve effects is neglected">
</p>

**Fig. 4. Bias of the polarizability if one effect is neglected.** *Simulation of 500 sweeps for three analyses: line center against power (gray), line shape alone (orange), and joint fit of both (blue). Intensity and waist are known in this comparison. Triangles: below 0.05%. The effects have the magnitudes of the simulations, with the theoretical collisional width at 130 °C. The [chapters](chapters/README.md) derive them.*

The line center depends mainly on the beam profile, whereas the line shape depends on all effects. A line-shape analysis without saturation yields more than twice the true polarizability (Fig. 4). The model therefore includes [saturation and optical pumping](chapters/03_strong_drive/README.md) on every trajectory, and the digital twin also includes the [detector response](chapters/08_recording/README.md).

## Polarizability and intensity from a joint fit

The line-center analysis yields only the product of polarizability and intensity, so the intensity has to be measured separately. In theory the light also saturates the line, by an amount that depends on the intensity through a calculated two-photon matrix element. A joint fit of the centers and shapes of all lines therefore determines the [polarizability and the intensity simultaneously](chapters/12_joint_fit/README.md), provided that the laser frequency is stable to 0.1 MHz from sweep to sweep. A single spectrum is insufficient for this purpose. An [identifiability analysis](chapters/09_identifiability/README.md) shows which experimental settings separate which parameters.

<p align="center">
  <img src="chapters/12_joint_fit/images/joint_fit.png" width="100%" alt="Results of simulated experiments for four analyses, polarizability against intensity, and uncertainties against the intensity uncertainty and the recording time">
</p>

**Fig. 5. Joint fit of line centers and line shapes.** *Four analyses of the same simulated sweeps. (a) Polarizability from <!--n:12:experiments-->400<!--/n--> simulated experiments with 500 sweeps each, with mean and standard deviation. (b) Polarizability and intensity from the joint fit. (c) Uncertainty of the polarizability against that of an external intensity measurement, for 500 sweeps (solid) and one hour (dashed). Blue: joint fit. Gray: line-center analysis. (d) Uncertainty against the recording time, for an intensity known to 3.6% (solid) or 1.7% (dashed). Instrumental imperfections are excluded.*

The statistical uncertainty after one hour is <!--n:12:one hour, joint-->1.1%<!--/n--> (Fig. 5d), and [instrumental imperfections](chapters/13_total_error/README.md) increase the total uncertainty to <!--n:13:fitted-->3.3%<!--/n-->. The center and four [generalized moments](chapters/11_shape/README.md) of each line yield nearly the same precision as the complete set of samples. In a [blind test](chapters/13_total_error/blind/README.md) a second program, written separately from the equations alone, generated lines with undisclosed parameters, and the joint fit recovered these parameters.

The method was also tested on [measured lines of other atoms](chapters/18_other_lines/README.md) from other groups. Stalnaker et al. (2006) measured a line of ytterbium with light shifts up to 16 times its natural width. A joint fit of the shapes of three spectra yields a polarizability of <!--n:18:ytterbium-->−0.31 ± 0.02<!--/n--> Hz/(V/cm)², compared with −0.312 ± 0.034 reported by the authors from all their spectra. For positronium the comparison concerns two calculations. The line calculated here agrees with that of de Sousa Borges et al. (2026) within <!--n:18:positronium, line-->0.5%<!--/n--> of its height. In hydrogen the light force makes the 2S-6P line slightly asymmetric. Three odd moments of each line yield <!--n:18:light force, three moments-->1.04 ± 0.17<!--/n--> times the asymmetry calculated by the authors.

## Measuring the polarizability in a new campaign

<p align="center">
  <img src="chapters/17_new_campaign/images/principle.png" width="100%" alt="The strongest component without and with phase modulation, light shift, loss of height and displacement of its replicas, and the plane of intensity and polarizability with the uncertainties of three stages of the measurement">
</p>

**Fig. 6. Principle of the proposed measurement.** *(a) Calculated strongest component without and with phase modulation. (b to d) Light shift, loss of height by the strong excitation and displacement by the other replicas, for each replica. Gray: without modulation. (e) Intensity at the atoms, the geometric mean of both beams, and polarizability. Ellipses: calculated uncertainties for one setting, for one setting with modulation and for all settings. Bands: light shift and intensity as determined by all settings. Dots: 100 simulated measurements, divided by the true values.*

The light shift determines only the product of the polarizability and the intensity (Fig. 6e). The [proposed measurement](chapters/17_new_campaign/README.md) uses a phase modulator that generates replicas of each line at exactly known frequency intervals. The replicas have different two-photon Rabi frequencies at the same light shift. Their saturation therefore determines the [intensity at the atoms](chapters/14_intensity/README.md), and their common asymmetry determines the light shift (Fig. 6b and c). A reduction of the waist from 43 to 25 µm triples the light shift.

<p align="center">
  <img src="chapters/17_new_campaign/images/new_campaign.png" width="100%" alt="A simulated recording of five seconds with 32 lines, the strongest component with and without modulation, deviation of the fitted polarizability from the true one in 100 simulated measurements, and normalized deviations of ten parameters">
</p>

**Fig. 7. Simulated measurements of the polarizability.** *(a) One recording of 5 s with 32 lines. Shaded: sweeps with the modulator on. (b) Strongest component without and with modulation. (c) Deviation of the fitted polarizability from the true one in <!--n:17:measurements-->100<!--/n--> measurements. (d) Deviations of ten parameters divided by their uncertainties, with their means (diamonds).*

I simulated <!--n:17:measurements-->100<!--/n--> measurements recording by recording, with the detector noise of 2025 and with a nonlinear and drifting frequency sweep. The analysis does not use the true parameters, and the intensity and the scale factor of the saturation are free in the fit. The fitted polarizability deviates from the true one by <!--n:17:deviation-->3.0%<!--/n--> (root mean square, Fig. 7c). The line-center analysis would reach <!--n:17:usual, very good-->3.4%<!--/n--> to <!--n:17:usual, average-->4.7%<!--/n--> in the same time for an intensity measured to 1.7% or 3.6%. The joint fit requires no such measurement.

These values apply to the noise and the imperfections contained in the simulation. The noise of the stabilized laser is an assumption, and the mismatch of the two beams is assumed to be known to about 1% of the power. The calculated uncertainty is <!--n:17:calculated-->1.5%<!--/n--> for the calculated saturation and <!--n:17:no saturation-->2.5%<!--/n--> for lines without saturation, which the data of 2025 do not exclude. The scale factor of the saturation varies between zero and 1.1 in the simulated measurements, and the deviations are <!--n:17:scatter-->1.18 ± 0.08<!--/n--> times the uncertainties of the fit. A modulator that absorbs 1% of the power would change the result by <!--n:17:fault, modulator-->2.0%<!--/n--> without detection, so the power has to be measured with and without modulation. The [chapter](chapters/17_new_campaign/README.md#deviations-from-the-assumptions) lists these limits and the first steps in the laboratory.

The calculated polarizability has an uncertainty of 0.5%, which the proposed measurement does not reach. However, two calculations disagree about its [sign](#sign-of-the-light-shift), and the direction in which the line moves with increasing power distinguishes between them.

In simulations the same spectra also [calibrate](chapters/15_self_calibration/README.md) the experiment. With the field of a coil of 20 G they determine an unknown magnetic field to <!--n:15:field, 20 G-->18 mG<!--/n--> in one hour.

## Self-broadening coefficient

Collisions between rubidium atoms broaden the line in proportion to the vapor density.

<p align="center">
  <img src="figures/self_broadening.png" width="100%" alt="Collisional width against vapor density, and the self-broadening coefficient against the assumed beam waist">
</p>

**Fig. 8. Self-broadening of the 5S → 6S line.** *(a) Collisional widths, averaged over the drive powers, and joint fit of all spectra. Points of the same temperature are drawn side by side. (b) Self-broadening coefficient for different waists. Gray: theory.*

The joint fit of Fig. 8 assumes the weak-field limit and yields 5.8 ± 1.1 kHz for a density of 10¹² atoms per cm³. The theoretical value is 3.5 ± 0.4 kHz. The beam waist was not measured. With the calculated beam profile a fit of the lines yields the calculated waist of 43 µm within 1 µm ([chapter 16](chapters/16_data_2025/README.md)). In the fit of Fig. 8 a free offset absorbs the error of the assumed waist. The [uncertainty](docs/METHODS.md#self-broadening-coefficient) comes in equal parts from the fit and from the vapor density.

The [complete model](chapters/16_data_2025/README.md) contains saturation and radiation trapping, which broadens the lines in the same way as collisions. Its coefficient depends on the [constraints of the fit](chapters/16_data_2025/APPENDIX.md). It is <!--n:16:beta-->3.7 ± 0.7<!--/n--> if the width at zero density may be negative, and <!--n:16:beta, both limits-->1.5 ± 0.4<!--/n--> if this width is constrained to positive values. The model therefore overestimates the broadening. The lines also show no power broadening. A common scale factor of saturation and radiation trapping is fitted as <!--n:16:size-->−0.07 ± 0.18<!--/n--> of the calculated effect, for a reason not yet known. If the detector is the reason, the coefficient is <!--n:16:beta, detector-->8.2 ± 0.7<!--/n-->. The spectra determine how the width increases with the density, but the contribution of the collisions depends on the model. The joint fit derives the intensity from the saturation, so these data yield no polarizability. The [first day](chapters/17_new_campaign/README.md#planning-the-first-day) of the proposed measurement is designed to identify the reason.

## Sign of the light shift

The sum over states gives α(6S) − α(5S) = −1132 ± 6 atomic units at 993 nm, so the light shifts the line to higher frequency. Orson et al. (2021) calculate the same magnitude within 4% and the opposite sign. The [methods](docs/METHODS.md#sign-of-the-light-shift) compare the sign conventions and test the convention used here on the measured light shift of the 5S → 5D line.

<p align="center">
  <img src="figures/polarizability.png" width="100%" alt="Polarizabilities of 5S and 6S against wavelength with the magic wavelengths, and the terms of their difference at 993 nm">
</p>

**Fig. 9. Calculated polarizabilities of 5S and 6S.** *(a) Scalar polarizabilities of both states. Circles mark the magic wavelengths, at which the light shifts both states equally. Crossings closer than 2 nm to a resonance are not marked. (b) Contributions to the difference at the wavelength of the drive.*

Published spectra agree better with this sign. Gokhroo et al. (2022) recorded the transition with cold atoms around a nanofiber, where a few milliwatts shift the atoms by tens of megahertz. A joint fit of their four spectra describes the data considerably better with the light shift calculated here than with that of Orson et al. ([chapter 18](chapters/18_other_lines/README.md)). These spectra do not determine the magnitude of the light shift, because the power at the nanofiber is unknown.

In a vapor cell the asymmetry of a single sweep could determine the sign. In simulated sweeps at 225 mW the line shape yields the correct sign in <!--n:11:right sign, one sweep-->99%<!--/n--> of the cases, provided that the sweep is linear and its direction is known. A random walk of the laser frequency during the sweep, as inferred from the spectra of 2025, reduces this fraction to <!--n:11:right sign, laser wanders-->89%<!--/n--> ([chapter 11](chapters/11_shape/README.md)). The spectra of 2025 do not determine the sign, because the direction of the sweep was not recorded. The calculated magic wavelengths are 1203.6 ± 1.0, 1287.9 ± 0.2 and 1339.57 ± 0.06 nm.

## Installing and using the package

[START_HERE](START_HERE.md) explains the first steps. Every chapter ends with the commands that reproduce its figures and numbers, and `pytest` runs the checks of all chapters. The [tutorial](examples/tutorial.ipynb) simulates a line, fits it and determines the self-broadening coefficient of a simulated campaign. It requires no data and runs in ten seconds in Jupyter (`pip install jupyterlab`). The installation requires Python 3.12 or later:

```bash
git clone https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.git
cd Rb-5S-6S-analysis
pip install -e ".[dev]"
pytest
```

- [`chapters/`](chapters/README.md): the line model, the analysis and the proposed measurement in eighteen steps, each with the checks that verify it
- [`analysis/`](analysis): seven numbered steps, from the frequency calibration to the collision theory
- [`rb5s6s/`](rb5s6s): the library with the line model, the fit, the digital twin and the atomic data
- [`results/`](results): the tables written by the analysis steps
- [`figures/`](figures): the figures, each with its script
- [`docs/`](docs): the [methods](docs/METHODS.md), the [apparatus](docs/APPARATUS.md), the [proposed density campaign](docs/CAMPAIGN.md) and the [wiki](docs/wiki/README.md)
- [`data/`](data): the acquisition log of 2025, and [published spectra](data/published/README.md) used in the tests
- [`examples/`](examples) and [`tests/`](tests)

The raw oscilloscope traces are not public. They are available from me on request. Steps 1 to 3 require them, and steps 4 to 7 run without them.

## Related work

- [A design for EIT cooling of ⁸⁷Rb to the axial ground state in a hollow-core fiber](https://github.com/MichelangeloDondi/Rb87-D1-clock-EIT-infiber-cooling): in Bologna I designed and built a 1064 nm optical conveyor belt to transport ⁸⁷Rb atoms into a hollow-core fiber. I designed EIT cooling for the atoms once they are inside the fiber, modeled how the guided intensity profile affects it and proposed a Raman sideband measurement to test the prediction.
- [Twinfit](https://github.com/MichelangeloDondi/twinfit): I developed a Python package that automates joint fitting, residual diagnostics and tests of proposed physical corrections. It grew out of the difficulty of separating broadening mechanisms in rubidium spectra.

## Citation

M. Dondi, *Rb 5S→6S two-photon spectroscopy and its digital twin*, version 7.2.1 (2026),
https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.

## Acknowledgments

I thank Ezra Kassa of the Experimental Quantum Information Physics Unit of OIST, who lent the electro-optic modulator.

## Author

**Michelangelo Dondi.** Cooling, control and spectroscopy of atomic clouds through light-shift distributions. PhD candidate in AMO physics at the University of Bologna (project [CRYST³](https://www.cryst3.com)). Incoming research fellow at the University of Florence (project [TICTOCGRAV](https://cordis.europa.eu/project/id/772126)).

michelangelo.dondi@unibo.it · [ORCID 0009-0006-9050-2881](https://orcid.org/0009-0006-9050-2881) · [Teaching materials](https://github.com/MichelangeloDondi/Geometria_dal_piano_allo_spazio) · [Research profile](https://github.com/MichelangeloDondi)

I proposed, built and ran the experiment during a six-month visit to the unit of Professor Síle Nic Chormaic at OIST in 2025. This repository was developed with the assistance of Claude Code and ChatGPT for coding, documentation and workflow support. The experiment, the data analysis and the scientific decisions are my own.
