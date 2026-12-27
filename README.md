# Rb 5S→6S two-photon spectroscopy and its digital twin

[![tests](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml) [![release](https://img.shields.io/github/v/release/MichelangeloDondi/Rb-5S-6S-analysis)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/releases) [![python](https://img.shields.io/badge/python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white)](pyproject.toml) [![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Light that excites or traps an atom also shifts its energy levels. This light shift limits the accuracy of optical clocks and disturbs atoms in optical traps and near nanofibers. In a focused beam every atom crosses the light on its own path. The light shift therefore differs from atom to atom, and the spectral line is a sum over very different atoms. This repository calculates such a line atom by atom. It uses the position and the shape of the line to find the polarizability of the atom, the intensity of the light and the calibration of the experiment.

I recorded the data at the Okinawa Institute of Science and Technology (OIST) with a rubidium vapor cell [spectrometer](docs/APPARATUS.md), which I built as a frequency reference for an optical nanofiber experiment at 993 nm. Two photons from opposite directions excite the 5S → 6S transition. Their Doppler shifts cancel, and lines only 5 MHz wide appear in a vapor at 130 °C. The data are 159 sweeps over these lines, at drive powers from 25 to 225 mW and cell temperatures from 70 to 130 °C.

The same model simulates the complete measurement, from the atoms to the noise of the detector. This [digital twin](docs/wiki/the-digital-twin.md) tests the analysis on sweeps whose parameters are known before the measured ones are analyzed. Eighteen [chapters](chapters/README.md) lead from one atom to the plan of a new measurement. [START_HERE](START_HERE.md) begins with a simulation that takes five minutes, and the [wiki](docs/wiki/README.md) explains each idea on one page.

<p align="center">
  <img src="figures/experiment.png" width="100%" alt="Optical setup, energy levels of the 5S-6S transition, and photographs of the setup and of the vapor cell">
</p>

**Fig. 1. Experiment.** *(a) The setup. The light of the laser is divided between the cell and an optical nanofiber experiment, for which the cell was the frequency reference. A mirror sends the focused beam back through the cell. An atom absorbs one photon from each direction, and the Doppler shift cancels. The modulator adds sidebands for the frequency calibration. (b) Two photons of 993 nm excite 6S, and the 795 nm fluorescence of the decay through 5P<sub>1/2</sub> is detected. (c) The setup at OIST from the front of the optical table, 29 July 2025. Red: path of the light. (d) The cell in its copper block before it was wrapped.*

## Measured lines

The laser is swept over one hyperfine component in about a second, and a detector records the light that the atoms emit. Each of the four components was recorded at 130 °C with five powers, and at three lower temperatures with 225 mW. This makes 32 conditions with five sweeps each, except one with four.

<p align="center">
  <img src="figures/spectra.png" width="100%" alt="Measured profiles of the four hyperfine components with the fitted lines and the residuals">
</p>

**Fig. 2. The four hyperfine components at 130 °C and 225 mW.** *Points: one of five sweeps. Lines: joint fit of the five sweeps, with its full width at half maximum (FWHM). Below: residuals divided by the measured noise. All detunings and widths are those of the two-photon transition, twice those of the laser.*

The model describes the line in all conditions within the noise, with a reduced χ² between 0.96 and 1.08. The collisional width and the laser linewidth are fitted for each condition. One model for all powers describes the lines less well, since they show [less saturation](chapters/16_data_2025/README.md) than calculated. The ⁸⁵Rb F = 3 → 3 component of Fig. 2a is 5.31 ± 0.03 MHz wide, with a collisional width of 0.22 ± 0.03 MHz.

## Width of the line

Most of the width comes from the short life of the 6S level and from the short time that an atom spends in the beam. Collisions and the noise of the laser add the rest.

<p align="center">
  <img src="figures/line_model.png" width="100%" alt="Paths of three atoms through the beam, the intensity that they see, their spectra, and the contributions to the width">
</p>

**Fig. 3. From the atoms to the line.** *(a) Three atoms cross the focus at different distances from the axis and with different speeds. The dashed circle marks the 1/e² radius of 43 µm. (b) Intensity seen by each atom. (c) Their spectra without the natural width, and the sum over the thermal vapor. The light shift of 3 MHz at the center of the focus is chosen large for clarity. (d) Width of the line of Fig. 2a after each step of the model. A step adds less than the width of the effect alone.*

The light excites an atom most strongly where it also shifts it most, since both follow the intensity along the path. The [model](docs/METHODS.md#line-model) contains this connection. It gives the line an [asymmetry](docs/METHODS.md#light-shift-distribution) of the opposite sign to that of a model that treats transit and light shift as independent.

## Position and shape

The light shift is the intensity times the difference of the polarizabilities of 6S and 5S, which is called the polarizability on these pages. The usual analysis follows the center of the line against the power. The shape of the line also contains the light shift, together with every other effect on the atoms.

<p align="center">
  <img src="figures/effects.png" width="100%" alt="Error of the polarizability for three analyses if one of twelve effects is ignored">
</p>

**Fig. 4. Effects that an analysis ignores.** *Error of the polarizability from 500 simulated sweeps for three analyses: center of the line against the power (gray), shape alone (orange), and joint fit of both (blue). The intensity and the waist are known here. Triangles: below 0.05%. The effects have the sizes of the simulations, and the collisional width is that of the theory at 130 °C. The [chapters](chapters/README.md) explain them.*

The center of the line depends mainly on the beam, and the shape on all effects. An analysis of the shape that ignores the saturation finds more than twice the true polarizability. The model therefore follows every atom through the [strong light](chapters/03_strong_drive/README.md), and the twin also contains the [detector](chapters/08_recording/README.md).

## Polarizability from a joint fit

The usual analysis gives only the product of polarizability and intensity, so the intensity must be measured separately. The light also saturates the line, and the strength of the two-photon excitation is known from theory. A joint fit of the centers and the shapes of all lines therefore gives the [polarizability and the intensity together](chapters/12_joint_fit/README.md), if the laser is stable to 0.1 MHz from sweep to sweep. One spectrum is not enough for this. The repository calculates which settings of the experiment separate [which quantities](chapters/09_identifiability/README.md).

<p align="center">
  <img src="chapters/12_joint_fit/images/joint_fit.png" width="100%" alt="Results of simulated experiments for four analyses, polarizability against intensity, and errors against the known intensity and the recording time">
</p>

**Fig. 5. Four analyses of the same simulated sweeps.** *(a) Polarizability from <!--n:12:experiments-->400<!--/n--> experiments with 500 sweeps each, with mean and scatter. (b) Polarizability and intensity from the joint fit. (c) Error against that of an intensity known from outside, for 500 sweeps (solid) and one hour (dashed). Blue: joint fit. Gray: usual analysis. (d) Error against the recording time, for an intensity known to 3.6% (solid) or 1.7% (dashed). The apparatus is perfect in this figure.*

After one hour the noise alone leaves an error of <!--n:12:one hour, joint-->1.1%<!--/n-->, and with an [imperfect apparatus](chapters/13_total_error/README.md) it is <!--n:13:fitted-->3.3%<!--/n-->. The center and four [generalized moments](chapters/11_shape/README.md) of each line give nearly the same precision as all samples. A [second program](chapters/13_total_error/blind/README.md) that was written separately from the equations gave lines with unknown values, and the fit found these values.

The method was also tested on [measured lines of other atoms](chapters/18_other_lines/README.md) from other groups. Three lines of ytterbium have light shifts up to 16 times their natural width. One joint fit of their shapes gives a polarizability of <!--n:18:ytterbium-->−0.31 ± 0.02<!--/n--> Hz/(V/cm)², and the authors found −0.312 ± 0.034. For positronium the program agrees with the simulation that ETH Zurich published within <!--n:18:positronium, ionized-->0.01%<!--/n-->. In hydrogen the force of the light makes the 2S-6P line slightly asymmetric. Three odd moments of each line give <!--n:18:light force, three moments-->1.04 ± 0.17<!--/n--> of the size that the authors calculated.

## Proposal for a new measurement

The [proposal](chapters/17_new_campaign/README.md) records all four components in every record, in both directions and with the modulator on. No experiment has tested this forecast yet.

<p align="center">
  <img src="chapters/17_new_campaign/images/new_campaign.png" width="100%" alt="A simulated record of five seconds with six passes over the four components, one component with its copies, deviations of the values found from the hidden ones in 200 simulated campaigns, and forecast of the error against the recording time">
</p>

**Fig. 6. A simulated campaign.** *(a) One record: signal (blue) and detuning (red). (b) The strongest component with its copies after half an hour, and the model (line). (c) Found minus true values over their errors, in <!--n:17:campaigns-->200<!--/n--> campaigns. Black: median and middle 68%. (d) Error of the polarizability against the recording time.*

The modulator adds copies of each line at exact distances. The copies have different drives at the same light shift, which gives the [intensity at the atoms](chapters/14_intensity/README.md), and every sweep has its own frequency scale. A focus of 25 µm in place of 43 µm triples the light shift. In <!--n:17:hours-->5.5<!--/n--> hours of simulated recording the fit then finds the polarizability to <!--n:17:polarizability-->1.2%<!--/n--> if the calculated size of the saturation is correct, and to <!--n:17:size, free-->3.3%<!--/n--> if this size is free. The usual analysis reaches <!--n:17:usual, very good-->3.4%<!--/n--> to <!--n:17:usual, average-->4.7%<!--/n--> with a stable laser. The same spectra also [calibrate](chapters/15_self_calibration/README.md) the beam waist, the temperature of the atoms and the frequency axis. The linearity of the detector needs a separate series with a neutral density filter.

The beam of a fiber is not exactly Gaussian, and the returning beam never meets it exactly. A fit that ignores this is wrong by <!--n:17:real beams, gaussian fit-->1.3%<!--/n--> for the polarizability and by <!--n:17:real beams, gaussian fit, intensity-->5.1%<!--/n--> for the intensity, and its χ² does not show it. The fit therefore describes the beams with [twelve parameters](chapters/04_beams/README.md#the-returning-beam).

The fit takes the intensity from the calculated saturation. If the real saturation were 10% weaker, the polarizability would be wrong by <!--n:17:size, wrong-->9.1%<!--/n-->, and χ² would hardly show it. The size of the saturation should therefore be free in the fit. The error of the polarizability is then <!--n:17:size, free-->3.3%<!--/n-->, or <!--n:17:size, measured intensity-->2.3%<!--/n--> if the intensity is also measured.

## Collisional broadening

Collisions between rubidium atoms broaden the line in proportion to the density of the vapor.

<p align="center">
  <img src="figures/self_broadening.png" width="100%" alt="Collisional width against vapor density, and the self-broadening coefficient against the assumed beam waist">
</p>

**Fig. 7. Collisions between rubidium atoms broaden the line in proportion to the density.** *(a) Collisional widths, averaged over the drive powers, and the joint fit of all profiles. Points of the same temperature are drawn side by side. (b) Self-broadening coefficient for different waists. Gray: theory.*

The fit of all sweeps in Fig. 7 takes the light as weak and gives 5.8 ± 1.1 kHz for a density of 10¹² atoms per cm³. The theory gives 3.5 ± 0.4 kHz. The beam waist was not measured, and a free offset absorbs the error of an assumed waist. The [uncertainty](docs/METHODS.md#self-broadening) comes in equal parts from the fit and from the vapor density.

The [complete model](chapters/16_data_2025/README.md) contains the saturation, and also the light that a dense vapor traps, which broadens the lines as collisions do. With it the coefficient depends on the [limits of the fit](chapters/16_data_2025/APPENDIX.md). It is <!--n:16:beta-->3.7 ± 0.7<!--/n--> if the width at zero density may be negative, and <!--n:16:beta, both limits-->1.5 ± 0.4<!--/n--> if it has to be positive. The model therefore broadens the lines too much. They also show less saturation than calculated, for a reason not yet known. If the detector is the reason, the coefficient is <!--n:16:beta, detector-->8.2 ± 0.7<!--/n-->. The sweeps show how the width grows with the density, but they do not fix the part of the collisions. The joint fit takes the intensity from the saturation, so these data give no polarizability. The [first day](chapters/17_new_campaign/README.md#the-first-day) of the proposed measurement is designed to find the reason.

## Sign of the light shift

The sum over states gives α(6S) − α(5S) = −1132 ± 6 atomic units at 993 nm, so the light shifts the line to higher frequency. Orson et al. (2021) calculate the same magnitude within 4 percent and the opposite sign. The [methods](docs/METHODS.md#sign-of-the-light-shift) compare the sign conventions and test the one used here on the measured light shift of the 5S → 5D line.

<p align="center">
  <img src="figures/polarizability.png" width="100%" alt="Polarizabilities of 5S and 6S against wavelength with the magic wavelengths, and the terms of their difference at 993 nm">
</p>

**Fig. 8. Calculated polarizabilities.** *(a) Scalar polarizabilities of 5S and 6S. Circles mark the magic wavelengths, where the light shifts both states equally. Crossings closer than 2 nm to a resonance are not marked. (b) Terms of the difference at the wavelength of the drive.*

The sign was checked on measured lines. Gokhroo et al. (2022) recorded this transition with cold atoms around a nanofiber, where a few milliwatts shift the atoms by tens of megahertz. A joint fit of their four powers describes them much better with the light shift calculated here than with that of Orson et al. ([chapter 18](chapters/18_other_lines/README.md)). These lines do not measure the light shift, because the power at the nanofiber is not known.

In a vapor cell a single sweep could show the sign, because the light shift makes the line asymmetric. In simulated sweeps at 225 mW the shape gives the right sign in <!--n:11:right sign, one sweep-->99%<!--/n--> of the cases, if the sweep is straight and its direction known. A laser that wanders during the sweep, as in 2025, lowers this to <!--n:11:right sign, laser wanders-->89%<!--/n--> ([chapter 11](chapters/11_shape/README.md)). The calculated magic wavelengths are 1203.6 ± 1.0, 1287.9 ± 0.2 and 1339.57 ± 0.06 nm.

## Installation and use

[START_HERE](START_HERE.md) explains the first steps. The [tutorial](examples/tutorial.ipynb) simulates a line, fits it and determines the self-broadening coefficient of a simulated campaign. It needs no data and runs in ten seconds in Jupyter (`pip install jupyterlab`). For the installation, with Python 3.12 or later:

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

M. Dondi, *Rb 5S→6S two-photon spectroscopy and its digital twin*, version 7.1.0 (2026),
https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.

## Acknowledgments

I thank Ezra Kassa of the Experimental Quantum Information Physics Unit of OIST, who lent the electro-optic modulator.

## Author

**Michelangelo Dondi.** Cooling, control and spectroscopy of atomic clouds through light-shift distributions. PhD candidate in AMO physics at the University of Bologna (project [CRYST³](https://www.cryst3.com)). Incoming research fellow at the University of Florence (project [TICTOCGRAV](https://cordis.europa.eu/project/id/772126)).

michelangelo.dondi@unibo.it · [ORCID 0009-0006-9050-2881](https://orcid.org/0009-0006-9050-2881) · [Teaching materials](https://github.com/MichelangeloDondi/Geometria_dal_piano_allo_spazio) · [Research profile](https://github.com/MichelangeloDondi)

I proposed, built and ran the experiment during a six-month visit to the unit of Professor Síle Nic Chormaic at OIST in 2025. This repository was developed with the assistance of Claude Code and ChatGPT for coding, documentation and workflow support. The experiment, the data analysis and the scientific decisions are my own.
