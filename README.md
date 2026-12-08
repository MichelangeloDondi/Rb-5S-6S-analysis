# Rb 5S→6S two-photon spectroscopy and its digital twin

[![tests](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

I am a PhD candidate in experimental cold-atom physics, working on rubidium in hollow-core fibers. In 2025 I
proposed, built and ran a Doppler-free two-photon experiment on the rubidium 5S → 6S line at 993 nm at OIST. This
repository is its analysis: a line model built atom by atom, a digital twin of the measurement, and the settings that
let one experiment separate effects that look alike.

<p align="center">
  <img src="figures/bench_2025.jpg" width="560" alt="Five panels of the 2025 bench: the vapor cell in its oven, its thermocouples, the modulator's drive, the sideband ruler, and the optical path">
</p>

*The 2025 bench at OIST.*

## What is here

- **A line model built atom by atom.** Each atom crosses the focused beam on its own path, and both its two-photon
  excitation and its light shift follow the intensity along that path. The natural, collisional and laser widths, the
  same for every atom, are then applied to the sum ([methods](docs/METHODS.md)).
- **A digital twin.** Synthetic traces from the line model, with noise following the law measured on the bench, to test
  an estimator on a known truth before it meets data and to forecast new measurements. A short example on the simpler
  separable line: [an injection and recovery](examples/synthetic_recovery.py).
- **An atomic-structure calculation.** The differential polarizability of the transition at 993 nm from a sum over
  states, and the magic wavelengths of the pair.

<p align="center">
  <img src="figures/fig0_spectrum.png" width="720" alt="One of the four hyperfine-resolved 5S-6S lines at 130 C and 225 mW, with the fitted line and its residuals">
</p>

## Results

| quantity | value | table |
|---|---|---|
| Δα = α(6S) − α(5S) at 993 nm, sum over states | −1131.8 ± 5.9 a.u. | [polarizability_deep](results/polarizability_deep.csv) |
| magic wavelengths of the 5S–6S pair | 1203.7 ± 0.8, 1287.9 ± 0.2 and 1339.57 ± 0.06 nm | [polarizability](results/polarizability.csv) |
| self-broadening of the 5S–6S line, theory, at 130 °C | 3.50 ± 0.37 kHz per 10¹² cm⁻³ | [beta_self_theory](results/beta_self_theory.csv) |

The 2025 data do not yet determine the self-broadening: fits give between about 4 and 8 kHz per 10¹² cm⁻³, depending
on the line model and on how the fit is built, and the unmeasured beam waist alone moves one of them from 2.5 to 7.3
([methods](docs/METHODS.md#the-self-broadening-of-the-5s6s-line)). Orson et al. (2021) computed a differential
polarizability of the same magnitude within 4 % and of the opposite sign; [the methods](docs/METHODS.md#the-sign-of-the-differential-polarizability) give the reasons for the sign used here.

<p align="center">
  <img src="figures/fig17_magic_wavelengths.png" width="720" alt="The 5S and 6S polarizabilities between 1050 and 1420 nm and the three wavelengths where they cross">
</p>

## What the 2025 data leave open

- **The waist.** At one temperature, a wider transit width and a narrower laser width give nearly the same line, so the
  absolute widths depend on a waist that was not measured. A beam profile at the focus would fix it.
- **The light shift.** Each trace's frequency origin was arbitrary, because the oscilloscope was not triggered by the
  scan, so the line centers cannot measure it. A scan-triggered acquisition with a held lock would measure it.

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
visit to the unit of Prof. Síle Nic Chormaic at OIST in 2025.

This repository was developed with the assistance of Claude Code for coding, documentation and workflow support. The
experiment, the data analysis and the scientific decisions are the author's own.

michelangelo.dondi@unibo.it · [ORCID 0009-0006-9050-2881](https://orcid.org/0009-0006-9050-2881)
