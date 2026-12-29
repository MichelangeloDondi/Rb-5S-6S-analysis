# Rb 5S→6S two-photon spectroscopy and its digital twin

[![tests](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml) [![release](https://img.shields.io/github/v/release/MichelangeloDondi/Rb-5S-6S-analysis)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/releases) [![python](https://img.shields.io/badge/python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white)](pyproject.toml) [![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Light that excites or traps an atom also shifts its energy levels. This light shift limits the accuracy of [optical clocks](https://doi.org/10.1103/PhysRevApplied.14.024001) and disturbs atoms in optical traps and near nanofibers. It is proportional to the polarizability of the atom and to the intensity of the light. If the power is known to 3% and the radius of the focus to 1%, the intensity at the atoms is known to [3.6%](chapters/10_usual_analysis/README.md). The position of a spectral line then gives the polarizability no better than that. The question here is whether the line itself contains both quantities.

In a focused beam every atom crosses the light on its own path. The light shift differs from atom to atom and makes the line slightly asymmetric. In theory the same light also saturates the transition, by an amount that follows from the intensity and a calculated matrix element. Here I calculate a two-photon line of rubidium atom by atom and fit the position and the shape of many lines together. In <!--n:17:measurements-->100<!--/n--> [simulated measurements](chapters/17_new_campaign/README.md) of <!--n:17:hours-->5.5<!--/n--> hours the fit finds hidden values of the polarizability to <!--n:17:deviation-->3.0%<!--/n-->, without a separate measurement of the intensity. No experiment has tested this yet. In the simulations the same spectra also calibrate the beam waist, the temperature of the atoms and the frequency axis.

I recorded the data at the Okinawa Institute of Science and Technology (OIST) with a rubidium vapor cell [spectrometer](docs/APPARATUS.md) that I proposed, built and ran. The cell was also the frequency reference of an optical nanofiber experiment at 993 nm. [Nieddu et al. (2019)](https://doi.org/10.1364/OE.27.006528) from the same unit had proposed these lines as a reference. Two photons from opposite directions excite the 5S → 6S transition. Their Doppler shifts cancel, and lines only 5 MHz wide appear in a vapor at 130 °C. The data are 159 sweeps over these lines, at drive powers from 25 to 225 mW and cell temperatures from 70 to 130 °C.

The same model simulates the complete measurement, from the atoms to the noise of the detector. This [digital twin](docs/wiki/the-digital-twin.md) tests the analysis on sweeps whose parameters are known before the measured ones are analyzed. Eighteen [chapters](chapters/README.md) lead from one atom to the plan of a new measurement. [START_HERE](START_HERE.md) begins with a simulation that takes five minutes, and the [wiki](docs/wiki/README.md) explains each idea on one page.

<p align="center">
  <img src="figures/experiment.png" width="100%" alt="Optical setup, energy levels of the 5S-6S transition, and photographs of the setup and of the vapor cell">
</p>

**Fig. 1. The spectrometer detects a two-photon transition of rubidium by its fluorescence.** *(a) The setup. The light of the laser is divided between the cell and an optical nanofiber experiment, for which the cell was the frequency reference. A mirror sends the focused beam back through the cell. An atom absorbs one photon from each direction, and the Doppler shift cancels. The modulator adds sidebands for the frequency calibration. (b) Two photons of 993 nm excite 6S, and the 795 nm fluorescence of the decay through 5P<sub>1/2</sub> is detected. (c) The setup at OIST from the front of the optical table, 29 July 2025. Red: path of the light. (d) The cell in its copper block before it was wrapped.*

## Measured lines

The laser is swept over one hyperfine component in about a second, and a detector records the light that the atoms emit. Each of the four components was recorded at 130 °C with five powers, and at three lower temperatures with 225 mW. This makes 32 conditions with five sweeps each, except one with four.

<p align="center">
  <img src="figures/spectra.png" width="100%" alt="Measured profiles of the four hyperfine components with the fitted lines and the residuals">
</p>

**Fig. 2. The model describes the four measured lines within the noise.** *Hyperfine components at 130 °C and 225 mW. Points: one of five sweeps. Lines: joint fit of the five sweeps, with its full width at half maximum (FWHM). Below: residuals divided by the measured noise. All detunings and widths are those of the two-photon transition, twice those of the laser.*

The model describes the line in all conditions within the noise, with a reduced χ² between 0.96 and 1.08. The collisional width and the laser linewidth are fitted for each condition. One model for all powers describes the lines less well, since they show [no saturation](chapters/16_data_2025/README.md#size-of-the-saturation-and-of-the-trapped-light) although the model expects it. The ⁸⁵Rb F = 3 → 3 component of Fig. 2a is 5.31 ± 0.03 MHz wide, with a collisional width of 0.22 ± 0.03 MHz.

## Width of the line

Most of the width comes from the short life of the 6S level and from the short time that an atom spends in the beam. Collisions and the noise of the laser add the rest.

<p align="center">
  <img src="figures/line_model.png" width="100%" alt="Paths of three atoms through the beam, the intensity that they see, their spectra, and the contributions to the width">
</p>

**Fig. 3. The line is a sum over atoms on different paths.** *(a) Three atoms cross the focus at different distances from the axis and with different speeds. The dashed circle marks the 1/e² radius of 43 µm. (b) Intensity seen by each atom. (c) Their spectra without the natural width, and the sum over the thermal vapor. The light shift of 3 MHz at the center of the focus is chosen large for clarity. (d) Width of the line of Fig. 2a after each step of the model. A step adds less than the width of the effect alone.*

The light excites an atom most strongly where it also shifts it most, since both follow the intensity along the path. The [model](docs/METHODS.md#line-model) contains this connection. It gives the line an [asymmetry](docs/METHODS.md#light-shift-distribution) of the opposite sign to that of a model that treats transit and light shift as independent.

## Position and shape

The light shift is the intensity times the difference of the polarizabilities of 6S and 5S, which is called the polarizability on these pages. The usual analysis follows the center of the line against the power. The shape of the line also contains the light shift, together with every other effect on the atoms.

<p align="center">
  <img src="figures/effects.png" width="100%" alt="Error of the polarizability for three analyses if one of twelve effects is ignored">
</p>

**Fig. 4. Ignored effects change the polarizability that an analysis finds.** *Error from 500 simulated sweeps for three analyses: center of the line against the power (gray), shape alone (orange), and joint fit of both (blue). The intensity and the waist are known here. Triangles: below 0.05%. The effects have the sizes of the simulations, and the collisional width is that of the theory at 130 °C. The [chapters](chapters/README.md) explain them.*

The center of the line depends mainly on the beam, and the shape on all effects. An analysis of the shape that ignores the saturation finds more than twice the true polarizability. The model therefore follows every atom through the [strong light](chapters/03_strong_drive/README.md), and the twin also contains the [detector](chapters/08_recording/README.md).

## Polarizability from a joint fit

The usual analysis gives only the product of polarizability and intensity, so the intensity must be measured separately. In theory the light also saturates the line, and the strength of the two-photon excitation can be calculated. A joint fit of the centers and the shapes of all lines therefore gives the [polarizability and the intensity together](chapters/12_joint_fit/README.md), if the laser is stable to 0.1 MHz from sweep to sweep. One spectrum is not enough for this. The repository calculates which settings of the experiment separate [which quantities](chapters/09_identifiability/README.md).

<p align="center">
  <img src="chapters/12_joint_fit/images/joint_fit.png" width="100%" alt="Results of simulated experiments for four analyses, polarizability against intensity, and errors against the known intensity and the recording time">
</p>

**Fig. 5. A joint fit of position and shape finds the polarizability and the intensity together.** *Four analyses of the same simulated sweeps. (a) Polarizability from <!--n:12:experiments-->400<!--/n--> experiments with 500 sweeps each, with mean and scatter. (b) Polarizability and intensity from the joint fit. (c) Error against that of an intensity known from outside, for 500 sweeps (solid) and one hour (dashed). Blue: joint fit. Gray: usual analysis. (d) Error against the recording time, for an intensity known to 3.6% (solid) or 1.7% (dashed). The apparatus is perfect in this figure.*

After one hour the noise alone leaves an error of <!--n:12:one hour, joint-->1.1%<!--/n-->, and with an [imperfect apparatus](chapters/13_total_error/README.md) it is <!--n:13:fitted-->3.3%<!--/n-->. The center and four [generalized moments](chapters/11_shape/README.md) of each line give nearly the same precision as all samples. A [second program](chapters/13_total_error/blind/README.md) that was written separately from the equations gave lines with unknown values, and the fit found these values.

The method was also tested on [measured lines of other atoms](chapters/18_other_lines/README.md) from other groups. One line of ytterbium was measured by Stalnaker et al. (2006) with light shifts up to 16 times its natural width. One joint fit of the shapes of three spectra gives a polarizability of <!--n:18:ytterbium-->−0.31 ± 0.02<!--/n--> Hz/(V/cm)², and the authors found −0.312 ± 0.034 from all their spectra. For positronium the test compares two calculations. The line calculated here agrees with that of de Sousa Borges et al. (2026) within <!--n:18:positronium, line-->0.5%<!--/n--> of its height. In hydrogen the force of the light makes the 2S-6P line slightly asymmetric. Three odd moments of each line give <!--n:18:light force, three moments-->1.04 ± 0.17<!--/n--> of the size that the authors calculated.

## Proposal for a new measurement

The [proposal](chapters/17_new_campaign/README.md) uses a phase modulator that gives each line copies at exact distances. The copies have different drives at the same light shift. Their saturation therefore shows the [intensity at the atoms](chapters/14_intensity/README.md), and their common asymmetry shows the light shift. A focus of 25 µm in place of 43 µm triples the light shift.

<p align="center">
  <img src="chapters/17_new_campaign/images/new_campaign.png" width="100%" alt="A simulated recording of five seconds with 32 lines, the strongest component with and without modulation, deviation of the polarizability found from the hidden one in 100 simulated measurements, and deviations of ten parameters over their errors">
</p>

**Fig. 6. Simulated measurements return the hidden polarizability.** *(a) One recording of 5 s with 32 lines. Shaded: sweeps with the modulator on. (b) Strongest component without and with modulation. (c) Deviation of the polarizability found from the hidden one in <!--n:17:measurements-->100<!--/n--> measurements. (d) Deviations of ten parameters over their errors, with their means (diamonds).*

I simulated <!--n:17:measurements-->100<!--/n--> measurements recording by recording, with the noise of the detector of 2025 and with a sweep that is neither straight nor stable. All parameters are hidden from the analysis, and the intensity and the size of the saturation are free in the fit. The polarizability found deviates from the hidden one by <!--n:17:deviation-->3.0%<!--/n--> (root mean square). The usual analysis would reach <!--n:17:usual, very good-->3.4%<!--/n--> to <!--n:17:usual, average-->4.7%<!--/n--> in the same time, if the intensity is measured to 1.7% or 3.6%.

These numbers hold for the noise and the imperfections that the simulation contains. The noise of the locked laser is assumed, and the differences between the two beams are taken as known to about 1% of the light. The calculated error is <!--n:17:calculated-->1.5%<!--/n--> with the calculated saturation and <!--n:17:no saturation-->2.5%<!--/n--> if the lines show none, as in 2025. The simulated measurements contain sizes of the saturation from zero to 1.1 of the calculated one, and their deviations are <!--n:17:scatter-->1.18 ± 0.08<!--/n--> times the errors of the fit. A modulator that takes 1% of the power would change the result by <!--n:17:fault, modulator-->2.0%<!--/n--> unnoticed, so the power has to be measured with and without modulation. The [chapter](chapters/17_new_campaign/README.md#faults-and-limits) lists these limits and the first steps in the laboratory.

The calculated polarizability has an error of 0.5%, which the measurement does not reach. But two calculations disagree about its [sign](#sign-of-the-light-shift), and the direction in which the line moves with the power decides between them.

In simulations the same spectra also [calibrate](chapters/15_self_calibration/README.md) the experiment. With a coil of 20 G they give an unknown magnetic field to <!--n:15:field, 20 G-->18 mG<!--/n--> in one hour.

## Collisional broadening

Collisions between rubidium atoms broaden the line in proportion to the density of the vapor.

<p align="center">
  <img src="figures/self_broadening.png" width="100%" alt="Collisional width against vapor density, and the self-broadening coefficient against the assumed beam waist">
</p>

**Fig. 7. Collisions between rubidium atoms broaden the line in proportion to the density.** *(a) Collisional widths, averaged over the drive powers, and the joint fit of all profiles. Points of the same temperature are drawn side by side. (b) Self-broadening coefficient for different waists. Gray: theory.*

The fit of all sweeps in Fig. 7 takes the light as weak and gives 5.8 ± 1.1 kHz for a density of 10¹² atoms per cm³. The theory gives 3.5 ± 0.4 kHz. The beam waist was not measured. With the calculated shape of the beam, a fit of the lines returns the calculated waist of 43 µm within 1 µm ([chapter 16](chapters/16_data_2025/README.md)). In the fit of Fig. 7 a free offset absorbs the error of an assumed waist. The [uncertainty](docs/METHODS.md#self-broadening) comes in equal parts from the fit and from the vapor density.

The [complete model](chapters/16_data_2025/README.md) contains the saturation, and also the light that a dense vapor traps, which broadens the lines as collisions do. With it the coefficient depends on the [limits of the fit](chapters/16_data_2025/APPENDIX.md). It is <!--n:16:beta-->3.7 ± 0.7<!--/n--> if the width at zero density may be negative, and <!--n:16:beta, both limits-->1.5 ± 0.4<!--/n--> if it has to be positive. The model therefore broadens the lines too much. They also show no saturation. One common size of the saturation and of the trapped light would be <!--n:16:size-->−0.07 ± 0.18<!--/n--> of the calculated one, for a reason not yet known. If the detector is the reason, the coefficient is <!--n:16:beta, detector-->8.2 ± 0.7<!--/n-->. The sweeps show how the width grows with the density, but they do not fix the part of the collisions. The joint fit takes the intensity from the saturation, so these data give no polarizability. The [first day](chapters/17_new_campaign/README.md#the-first-day) of the proposed measurement is designed to find the reason.

## Sign of the light shift

The sum over states gives α(6S) − α(5S) = −1132 ± 6 atomic units at 993 nm, so the light shifts the line to higher frequency. Orson et al. (2021) calculate the same magnitude within 4 percent and the opposite sign. The [methods](docs/METHODS.md#sign-of-the-light-shift) compare the sign conventions and test the one used here on the measured light shift of the 5S → 5D line.

<p align="center">
  <img src="figures/polarizability.png" width="100%" alt="Polarizabilities of 5S and 6S against wavelength with the magic wavelengths, and the terms of their difference at 993 nm">
</p>

**Fig. 8. At 993 nm the polarizability of 6S lies below that of 5S.** *(a) Calculated scalar polarizabilities of both states. Circles mark the magic wavelengths, where the light shifts both states equally. Crossings closer than 2 nm to a resonance are not marked. (b) Terms of the difference at the wavelength of the drive.*

Published lines agree better with this sign. Gokhroo et al. (2022) recorded this transition with cold atoms around a nanofiber, where a few milliwatts shift the atoms by tens of megahertz. A joint fit of their four powers describes them much better with the light shift calculated here than with that of Orson et al. ([chapter 18](chapters/18_other_lines/README.md)). These lines do not measure the light shift, because the power at the nanofiber is not known.

In a vapor cell a single sweep could show the sign, because the light shift makes the line asymmetric. In simulated sweeps at 225 mW the shape gives the right sign in <!--n:11:right sign, one sweep-->99%<!--/n--> of the cases, if the sweep is straight and its direction known. A laser that wanders during the sweep, as in 2025, lowers this to <!--n:11:right sign, laser wanders-->89%<!--/n--> ([chapter 11](chapters/11_shape/README.md)). The sweeps of 2025 do not decide the sign, because the direction of the sweep was not stored. The calculated magic wavelengths are 1203.6 ± 1.0, 1287.9 ± 0.2 and 1339.57 ± 0.06 nm.

## Installation and use

[START_HERE](START_HERE.md) explains the first steps. Every chapter ends with the commands that make its figures and numbers again, and `pytest` runs the checks of all chapters. The [tutorial](examples/tutorial.ipynb) simulates a line, fits it and determines the self-broadening coefficient of a simulated campaign. It needs no data and runs in ten seconds in Jupyter (`pip install jupyterlab`). For the installation, with Python 3.12 or later:

```bash
git clone https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.git
cd Rb-5S-6S-analysis
pip install -e ".[dev]"
pytest
```

- [`chapters/`](chapters/README.md): from one atom to a new measurement, one step in each chapter, with the checks that repeat it
- [`analysis/`](analysis): seven numbered steps, from the frequency calibration to the collision theory
- [`rb5s6s/`](rb5s6s): the library: line model, fit, digital twin and atomic data
- [`results/`](results): the tables that the steps write
- [`figures/`](figures): the figures, each beside its script
- [`docs/`](docs): the [methods](docs/METHODS.md), the [apparatus](docs/APPARATUS.md), the [next campaign](docs/CAMPAIGN.md) and the [wiki](docs/wiki/README.md)
- [`data/`](data): the acquisition log of 2025, and [published lines](data/published/README.md) used as tests
- [`examples/`](examples) and [`tests/`](tests)

The raw oscilloscope traces are not public. They are available from me on request. Steps 1 to 3 need them, and steps 4 to 7 run without them.

## Related work

- [A design for EIT cooling of ⁸⁷Rb to the axial ground state in a hollow-core fiber](https://github.com/MichelangeloDondi/Rb87-D1-clock-EIT-infiber-cooling): in Bologna I designed and built a 1064 nm optical conveyor belt to transport ⁸⁷Rb atoms into a hollow-core fiber. I designed EIT cooling for the atoms once they are inside the fiber, modeled how the guided intensity profile affects it and proposed a Raman sideband measurement to test the prediction.
- [Twinfit](https://github.com/MichelangeloDondi/twinfit): I developed a Python package that automates joint fitting, residual diagnostics and tests of proposed physical corrections. It grew out of the difficulty of separating broadening mechanisms in rubidium spectra.

## Citation

M. Dondi, *Rb 5S→6S two-photon spectroscopy and its digital twin*, version 7.2.0 (2026),
https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.

## Acknowledgments

I thank Ezra Kassa of the Experimental Quantum Information Physics Unit of OIST, who lent the electro-optic modulator.

## Author

**Michelangelo Dondi.** Cooling, control and spectroscopy of atomic clouds through light-shift distributions. PhD candidate in AMO physics at the University of Bologna (project [CRYST³](https://www.cryst3.com)). Incoming research fellow at the University of Florence (project [TICTOCGRAV](https://cordis.europa.eu/project/id/772126)).

michelangelo.dondi@unibo.it · [ORCID 0009-0006-9050-2881](https://orcid.org/0009-0006-9050-2881) · [Teaching materials](https://github.com/MichelangeloDondi/Geometria_dal_piano_allo_spazio) · [Research profile](https://github.com/MichelangeloDondi)

I proposed, built and ran the experiment during a six-month visit to the unit of Professor Síle Nic Chormaic at OIST in 2025. This repository was developed with the assistance of Claude Code and ChatGPT for coding, documentation and workflow support. The experiment, the data analysis and the scientific decisions are my own.
