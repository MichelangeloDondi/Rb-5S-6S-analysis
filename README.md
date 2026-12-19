# Rb 5S→6S two-photon spectroscopy and its digital twin

[![tests](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml) [![release](https://img.shields.io/github/v/release/MichelangeloDondi/Rb-5S-6S-analysis)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/releases) [![python](https://img.shields.io/badge/python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white)](pyproject.toml) [![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

At the Okinawa Institute of Science and Technology (OIST), I built a rubidium vapor cell [spectrometer](docs/APPARATUS.md) as a frequency reference for a 993 nm optical nanofiber experiment. With it I recorded 159 Doppler-free profiles of the four hyperfine components of the 5S → 6S two-photon transition, at five drive powers and four cell temperatures.

In a focused beam each atom follows its own path through the intensity profile, so it has its own transit time and its own light shift. I model the line as a sum over atomic trajectories. I also developed a digital twin, which simulates the recorded traces from the line shape to the detector noise. The twin tests the fit, shows which parameters the spectra determine and designs the [next measurement](docs/CAMPAIGN.md).

The total linewidth of the ⁸⁵Rb F = 3 → F′ = 3 component at 130 °C and 225 mW is 5.314 ± 0.021 MHz (Fig. 1). At an assumed beam waist of 43 µm its collisional part is 0.252 ± 0.013 MHz. The waist was not measured in 2025, and a change of a few micrometers moves this value by several standard errors.

<p align="center">
  <img src="figures/fig1_spectrum.png" width="720" alt="One of the four hyperfine-resolved 5S-6S lines at 130 °C and 225 mW, with the fitted line and its residuals">
</p>

**Fig. 1. Doppler-free ⁸⁵Rb F = 3 → F′ = 3 spectrum at 130 °C and 225 mW.** *One of five repeats fitted jointly (reduced χ² = 1.04). The lower panel shows the residuals normalized by the measured noise.*

## Trajectory-resolved line model and digital twin

The [line model](docs/METHODS.md) follows atoms through the focused beam. The local intensity sets both the two-photon excitation rate and the light shift along each trajectory. The natural, collisional and laser broadening are common to all atoms. The fits of Fig. 1 set the light shift to zero, because the 2025 traces do not determine it (Fig. 3).

In the [injection-recovery test](examples/synthetic_recovery.py) the twin generates twelve datasets of five spectra at the conditions of Fig. 1, with known widths and the measured noise model. The same model fits them, so the test checks the estimator and its uncertainties under that model.

<p align="center">
  <img src="figures/fig2_twin_recovery.png" width="640" alt="A simulated repeat of the trajectory-resolved line, its fit and its residuals normalized by the measured noise">
</p>

**Fig. 2. Recovery of collisional and laser widths from simulated spectra.** *One of five repeats. The pull of a width is its deviation from the injected value in units of its fit uncertainty. Across twelve simulated datasets the rms pulls are 0.87 for the collisional width and 1.04 for the laser width, both consistent with 1 within the expected 0.20. The mean reduced χ² is 1.025.*

## Parameter identifiability

I used [higher moments of the line profile](rb5s6s/moments.py) to study the distribution of light shifts across the beam. The [identifiability analysis](rb5s6s/identifiability.py) tests which parameters the spectra constrain and which require an independent measurement. In 2025 the oscilloscope was not triggered by the scan ([apparatus](docs/APPARATUS.md#42-ramp-monitor-channel)), so the frequency origin of each trace is arbitrary and the line position does not give the light shift.

<p align="center">
  <img src="figures/fig3_identifiability.png" width="720" alt="Identifiability of four line parameters for the 2025 data and for four configurations with one added measurement">
</p>

**Fig. 3. Parameter identifiability under alternative acquisition protocols.** *The first row summarizes the 2025 measurements. Each later row is my assessment of the status that one added measurement would reach under the line model. Hatching indicates where additional data are required. These configurations have not been measured.*

## Experimental design for the next campaign

The twin [forecasts](results/campaign_twin_forecast.csv) the fit of a vapor cell campaign, with traces of 2000 samples and a noise of 0.4 percent of the peak per sample. From 5 to 80 traces the uncertainty of the collisional width falls from 14.6 to 3.6 kHz. Its correlation with the Gaussian width, which includes the laser linewidth, stays at −0.93. The [next campaign](docs/CAMPAIGN.md) therefore measures the beam waist and the laser linewidth independently.

I propose to filter the beam with a single-mode fiber and to record repeated sweeps across all four peaks in both directions. The hyperfine intervals and the modulation sidebands give a frequency scale within each sweep, and the two scan directions test for hysteresis.

## Differential polarizability and self-broadening

| quantity | value | method | table |
|---|---|---|---|
| Δα = α(6S) − α(5S) at 993 nm, sum over states | −1131.8 ± 5.9 atomic units (a.u.) | calculation | [polarizability_deep](results/polarizability_deep.csv) |
| magic wavelengths of the 5S and 6S pair | 1203.69 (+0.82, −0.86), 1287.88 ± 0.16 and 1339.57 ± 0.06 nm | calculation | [polarizability](results/polarizability.csv) |
| self-broadening of the 5S → 6S line, theory, at 130 °C | 3.50 ± 0.37 kHz per 10¹² cm⁻³ | calculation | [beta_self_theory](results/beta_self_theory.csv) |
| self-broadening, 2025 data, at an assumed waist of 43 µm | 5.1 kHz per 10¹² cm⁻³ (95 percent interval 4.9 to 5.3) | preliminary joint fit of all line traces with the [separable line model](docs/wiki/the-light-shift-distribution.md#single-atom-spectral-response) | [joint fit](results/global_dataset_fit.csv), [waist scan](results/beta_self_waist_scan.csv) |
| density dependence of the total linewidth, 2025 data, 70 to 130 °C | 10.2 ± 3.5 kHz per 10¹² cm⁻³ (95 percent interval −5 to 25) | linear fit of the widths measured at four temperatures | [pooled slope](results/beta_self_probe.csv), [widths](results/beta_self_pooled_inputs.csv) |

The joint fit separates the collisional width from the transit width at a given waist. Between 41 and 45 µm its value rises from 2.5 to 7.3 kHz per 10¹² cm⁻³, a range that contains the calculated value. The slope of the total linewidth also includes the temperature dependence of the transit width, about 3.5 kHz per 10¹² cm⁻³ in a noiseless simulation ([systematic uncertainties](docs/METHODS.md#systematic-uncertainties-of-the-linewidth-slope)).

The calculated Δα is negative, so the 993 nm drive shifts the line to higher frequency, by +0.68 MHz at 0.8 W and a 63 µm waist. Orson et al. (2021) print −0.66 MHz at these conditions, from the same expression ½[α(5S) − α(6S)]E²/h. The magnitudes agree within 3.6 percent and the signs are opposite. The published sign follows from the polarizability formula of Martin et al. (2019), which Orson et al. cite and which carries a leading minus sign relative to the definition used here. The measured light shift of the 5S → 5D line at 778 nm agrees with this definition, and the other signed values of Orson et al. that I checked have the usual signs ([methods](docs/METHODS.md#sign-of-the-differential-polarizability)). A measurement of the shift as a function of power would test the predicted direction.

## Dynamic polarizabilities and magic wavelengths

I calculated the dynamic polarizabilities of both states by summing contributions through 40P and estimating the remaining Rydberg and continuum contributions. The 6S matrix elements from 9P to 40P come from a Coulomb approximation calibrated on the tabulated 6S-8P elements ([methods](docs/METHODS.md#differential-polarizability)). The intersections in Fig. 4 give the [magic wavelengths](docs/wiki/ac-stark-shift.md#magic-wavelengths-and-optical-trapping).

<p align="center">
  <img src="figures/fig4_magic_wavelengths.png" width="720" alt="The 5S and 6S polarizabilities between 1050 and 1420 nm and the three wavelengths where they cross">
</p>

**Fig. 4. Magic wavelengths of the 5S → 6S transition.** *Upper panel, difference of the scalar polarizabilities of the two states. Lower panel, the two polarizabilities. Dashed lines mark the three magic wavelengths, labeled with their 16 to 84 percent intervals. The dotted gray line marks a fourth crossing at 1297.53 nm, which lies 0.75 nm from the 6S → 7P₁/₂ resonance.*

## Optical apparatus at OIST

<p align="center">
  <img src="docs/apparatus/2025-07-18_detection_region_overview.jpg" width="48%" alt="Optical table with the rubidium cell and fluorescence collection optics">
  <img src="docs/apparatus/2025-07-15_eom_comb_five_teeth.jpg" width="48%" alt="Oscilloscope trace of the carrier and four modulation sidebands">
</p>

![Excitation, retroreflection and fluorescence detection at OIST](figures/optical_path.svg)

**Fig. 5. Rubidium two-photon spectroscopy at OIST.** *Upper left, vapor cell and collection optics. Upper right, the carrier and modulation sidebands used for frequency calibration. Below, the 993 nm excitation path and the detection of 795 nm fluorescence at right angles to the beam. The [apparatus notes](docs/APPARATUS.md) give the alignment and calibration procedures.*

## Installation and reproduction

Python 3.12 or later:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
python examples/synthetic_recovery.py
```

The tests take about 15 min on one core and end with `1038 passed, 52 skipped`. The skipped tests are the high-statistics tests, which run with the option `--runslow`, and the tests that read the raw traces. The example runs in about 25 s, prints the pulls of Fig. 2 and ends with `Result: PASS`. The [scripts guide](scripts/README.md) gives the commands that reproduce the tables and Figs. 3 and 4, with their run times and expected output. Fig. 1 requires the raw traces.

## Repository structure

| folder | contents |
|---|---|
| [rb5s6s/](rb5s6s/README.md) | the library: atomic data, line model, noise model, fits and digital twin |
| [scripts/](scripts/README.md) | the scripts that write the result tables and draw Figs. 1, 3 and 4 |
| [examples/](examples/README.md) | the injection-recovery example of Fig. 2 |
| [results/](results/README.md) | the result tables, with the status of each row |
| [docs/](docs/METHODS.md) | the [methods](docs/METHODS.md), the [apparatus](docs/APPARATUS.md) with photographs, the [campaign design](docs/CAMPAIGN.md) and the [concept pages](docs/wiki/README.md) |
| [data_raw/](data_raw/README.md) | the acquisition log of 2025, without the traces |
| [tests/](tests/README.md) | the tests |

The [2025 acquisition log](data_raw/MANIFEST.csv) lists 159 line profiles, 105 frequency calibration records and 33 excluded files. The raw oscilloscope traces are not public. They are available from me on request. Each of the 42 result tables is written by a script of this repository, named in the [results guide](results/README.md).

A first reading follows the methods, the concept pages in the order of their [index](docs/wiki/README.md), the injection-recovery example and the [module guide](rb5s6s/README.md) of the library.

## Related work

- [A design for EIT cooling of ⁸⁷Rb to the axial ground state in a hollow-core fiber](https://github.com/MichelangeloDondi/Rb87-D1-clock-EIT-infiber-cooling): in Bologna I designed and built a 1064 nm optical conveyor belt to transport ⁸⁷Rb atoms into a hollow-core fiber. I designed EIT cooling for the atoms once they are inside the fiber, modeled how the guided intensity profile affects it and proposed a Raman sideband measurement to test the prediction.
- [Twinfit](https://github.com/MichelangeloDondi/twinfit): I developed a Python package that automates joint fitting, residual diagnostics and tests of proposed physical corrections. It grew out of the difficulty of separating broadening mechanisms in rubidium spectra.

## Citation

M. Dondi, *Rb 5S→6S two-photon spectroscopy and its digital twin*, version 5.2.0 (2026),
https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.

## Author

**Michelangelo Dondi.** Cooling, control and spectroscopy of atomic clouds through light-shift distributions. PhD candidate in AMO physics at the University of Bologna (project [CRYST³](https://www.cryst3.com)). Incoming research fellow at the University of Florence (project [TICTOCGRAV](https://cordis.europa.eu/project/id/772126)).

michelangelo.dondi@unibo.it · [ORCID 0009-0006-9050-2881](https://orcid.org/0009-0006-9050-2881) · [Teaching materials](https://github.com/MichelangeloDondi/Geometria_dal_piano_allo_spazio) · [Research profile](https://github.com/MichelangeloDondi)

I proposed, built and ran the experiment during a six-month visit to the unit of Professor Síle Nic Chormaic at OIST in 2025. This repository was developed with the assistance of Claude Code and ChatGPT for coding, documentation and workflow support. The experiment, the data analysis and the scientific decisions are my own.
