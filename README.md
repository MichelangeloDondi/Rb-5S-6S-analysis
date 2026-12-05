# Rb 5S→6S two-photon spectroscopy and its digital twin

[![tests](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Doppler-free two-photon spectroscopy of the rubidium 5S₁/₂ → 6S₁/₂ line at 993 nm in a hot vapor cell, an experiment I
proposed, built, ran and analyzed at OIST in 2025. This repository holds its analysis: the line model, the fits, a
digital twin of the measurement and the tables the results are read from.

<p align="center">
  <img src="figures/bench_2025.jpg" width="720" alt="Five panels of the 2025 bench: the vapor cell in its oven, its thermocouples, the modulator's drive, the sideband ruler, and the optical path">
</p>

*The 2025 bench at OIST.*

## What is here

- **A line model built atom by atom.** Each atom crosses the focused beam on its own path, is excited at a rate that
  grows as the square of the local intensity, and sees a light shift that follows the intensity along that path.
  Collisions add a width that grows with the vapor density, and the laser adds its own ([methods](docs/METHODS.md)).
- **A digital twin.** Synthetic traces drawn from the same model, with the noise measured on the bench and the
  oscilloscope's sampling, to test an estimator on a known truth before it meets data and to forecast new measurements
  ([an injection and recovery](examples/synthetic_recovery.py), [a forecast](examples/campaign_twin.py)).
- **An atomic-structure calculation.** The differential polarizability of the transition at 993 nm from a sum over
  states, and the magic wavelengths of the pair.

<p align="center">
  <img src="figures/fig0_spectrum.png" width="720" alt="One of the four hyperfine-resolved 5S-6S lines at 130 C and 225 mW, with the fitted line and its residuals">
</p>

## Results

| quantity | value | table |
|---|---|---|
| Δα = α(6S) − α(5S) at 993 nm, sum over states | −1131.8 ± 5.9 a.u. | [polarizability_deep](results/polarizability_deep.csv) |
| magic wavelengths of the 5S–6S pair | 1203.7, 1287.9 and 1339.6 nm | [polarizability](results/polarizability.csv) |
| self-broadening of 6S, theory | 3.50 ± 0.37 kHz per 10¹² cm⁻³ | [beta_self_theory](results/beta_self_theory.csv) |
| self-broadening of 6S, from the 2025 lines at the calculated 42.4 µm waist | 4.30 kHz per 10¹² cm⁻³ (95 %: 4.12 to 4.55) | [global_dataset_fit](results/global_dataset_fit.csv) |

The beam waist was not measured, and it dominates the estimate from the 2025 lines: between 41 and 45 µm it runs from
2.5 to 7.3 kHz per 10¹² cm⁻³ ([beta_self_waist_scan](results/beta_self_waist_scan.csv)). That fit also used an earlier
line model that treats the broadenings as independent, so the theoretical value is the better number today. Orson et
al. (2021) computed a differential polarizability of the same magnitude within 4 % and of the opposite sign;
[the methods](docs/METHODS.md#the-sign-of-the-differential-polarizability) give the reasons for the sign used here.

<p align="center">
  <img src="figures/fig17_magic_wavelengths.png" width="720" alt="The 5S and 6S polarizabilities between 1050 and 1420 nm and the three wavelengths where they cross">
</p>

## What the 2025 data leave open

- **The waist.** At one temperature, a wider transit width and a narrower laser width give nearly the same line, so the
  absolute widths depend on a waist that was not measured. A beam profile at the focus would fix it.
- **The light shift.** Each trace's frequency origin was arbitrary, because the oscilloscope was not triggered by the
  scan, so the line centers carry no power trend. A scan-triggered acquisition with a held lock would measure it.

## Running it

```bash
pip install -e ".[dev]"
```

```bash
pytest -q
```

```bash
python examples/synthetic_recovery.py
```

## Layout

| folder | contents |
|---|---|
| [rb5s6s/](rb5s6s/README.md) | the library: atomic data, line model, noise, fits, digital twin |
| [scripts/](scripts/README.md) | the scripts behind the main tables and figure 1 |
| [results/](results/README.md) | the tables |
| [docs/](docs/METHODS.md) | the methods, and the [apparatus](docs/APPARATUS.md) with photographs |
| [tests/](tests/README.md) | the tests |

This repository carries the central part of the analysis. Some comments and table notes name scripts or pages of the
full study that are not included here.

The data are 297 oscilloscope files from the 2025 campaign: 159 line traces on four hyperfine components (a power arm
at 130 °C from 25 to 225 mW and a temperature arm at 225 mW from 70 to 130 °C), 105 frequency-ruler traces and 33 files
excluded before fitting ([manifest](data_raw/MANIFEST.csv)). The raw traces are not included; the fitted tables are.

## Author

Michelangelo Dondi, PhD candidate in experimental cold-atom physics at the University of Bologna (EU project CRYST³),
working on transporting and cooling cold ⁸⁷Rb atoms in hollow-core fibers. The data were taken during a six-month
visit to OIST in 2025.

This repository was developed with the assistance of Claude Code for coding, documentation and workflow support. The
experiment, the data analysis and the scientific decisions are the author's own.

michelangelo.dondi@unibo.it · [ORCID 0009-0006-9050-2881](https://orcid.org/0009-0006-9050-2881)
