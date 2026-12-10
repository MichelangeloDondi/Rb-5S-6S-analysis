# Rb 5S→6S two-photon spectroscopy and its digital twin

[![tests](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/actions/workflows/tests.yml) [![release](https://img.shields.io/github/v/release/MichelangeloDondi/Rb-5S-6S-analysis)](https://github.com/MichelangeloDondi/Rb-5S-6S-analysis/releases) [![python](https://img.shields.io/badge/python-3.12%20%7C%203.14-3776AB?logo=python&logoColor=white)](pyproject.toml) [![ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![cite](https://img.shields.io/badge/cite-CITATION.cff-blue)](CITATION.cff) [![ORCID](https://img.shields.io/badge/ORCID-0009--0006--9050--2881-A6CE39?logo=orcid&logoColor=white)](https://orcid.org/0009-0006-9050-2881)

In 2025 I proposed, built and ran a Doppler-free two-photon experiment on the rubidium 5S → 6S line at 993 nm at OIST.
This repository is its analysis: a line model built atom by atom, a digital twin of the measurement, and the settings
that let one experiment separate effects that look alike.

**Status:** version 5.0.1, tests passing on Python 3.12 and 3.14. The code and the fitted tables are public, the raw
oscilloscope traces are not.

<p align="center">
  <img src="figures/fig0_spectrum.png" width="720" alt="One of the four hyperfine-resolved 5S-6S lines at 130 C and 225 mW, with the fitted line and its residuals">
</p>

**Fig. 1. A recorded line and the line built atom by atom.** *The ⁸⁵Rb F = 3 → F′ = 3 component at 130 °C and
225 mW, one of five repeats fitted jointly. The fitted line sums each atom's excitation along its path through the
focused beam, with the natural, collisional and laser widths. The total width is 5.310 ± 0.021 MHz at a reduced χ² of
1.04. The collisional width, 0.226 ± 0.013 MHz at the adopted 43 µm waist, moves with the unmeasured waist by several
times this error. The residuals are in units of the noise law measured on the bench.*

## Results

| quantity | value | kind | table |
|---|---|---|---|
| Δα = α(6S) − α(5S) at 993 nm, sum over states | −1131.8 ± 5.9 a.u. | calculated | [polarizability_deep](results/polarizability_deep.csv) |
| magic wavelengths of the 5S and 6S pair | 1203.69 (+0.82, −0.86), 1287.88 ± 0.16 and 1339.57 ± 0.06 nm | calculated | [polarizability](results/polarizability.csv) |
| self-broadening of the 5S → 6S line, theory, at 130 °C | 3.50 ± 0.37 kHz per 10¹² cm⁻³ | calculated | [beta_self_theory](results/beta_self_theory.csv) |
| self-broadening of the 5S → 6S line, 2025 data, 70 to 130 °C | below 26 kHz per 10¹² cm⁻³ at 95 percent | measured | [beta_self_probe](results/beta_self_probe.csv) |

The measured bound is the slope of the total width against the atomic density over the temperature arm, pooled over the
four lines, with the uncertainty of the density scale included. Its central slope, 10 kHz per 10¹² cm⁻³, includes
every width that changes with temperature, such as the transit width, so it is quoted only as a bound. The 2025 data do
not yet determine the self-broadening itself. Fits of the collisional width give between about 4 and 8 kHz per
10¹² cm⁻³, depending on the line model and on how the fit is built. The unmeasured beam waist alone moves one of them
from 2.5 to 7.3 between 41 and 45 µm ([methods](docs/METHODS.md#the-self-broadening-of-the-5s-6s-line)). Orson et al.
(2021) computed a differential polarizability of the same magnitude within 4 percent and of the opposite sign. [The methods](docs/METHODS.md#the-sign-of-the-differential-polarizability)
give the reasons for the sign used here.

## What is here

- **A line model built atom by atom.** Each atom crosses the focused beam on its own path, and both its two-photon
  excitation and its light shift follow the intensity along that path. The natural, collisional and laser widths, the
  same for every atom, are then applied to the sum ([methods](docs/METHODS.md)).
- **A digital twin.** Synthetic traces from the line model, with noise following the law measured on the bench, to test
  an estimator on a known truth before it meets data and to forecast new measurements. A short example draws five
  repeats of the condition of Fig. 1 and recovers both widths ([the example](examples/synthetic_recovery.py),
  Fig. 2).
- **An atomic-structure calculation.** The differential polarizability of the transition at 993 nm from a sum over
  states, and the magic wavelengths of the pair.
- **Concept pages.** Short pages on the ideas the analysis rests on, from the digital twin to identifiability
  ([the pages](docs/wiki/README.md)).

<p align="center">
  <img src="figures/twin_recovery.png" width="640" alt="A synthetic repeat of the line built atom by atom, its fit and its residuals in units of the bench noise law">
</p>

**Fig. 2. The digital twin recovers what it was given.** *One of five synthetic repeats of the condition of Fig. 1,
drawn from the line built atom by atom with independent noise that follows the bench's noise law, and the same line
fitted. Over twelve sets the fitted collisional and laser widths scatter about the truth as their standard errors
predict (rms pulls 0.90 and 1.06), at a mean reduced χ² of 1.03.*

## What carries over

- Reading a distribution of light shifts from a line's higher moments, with each estimator tested on the twin before it
  meets data ([moments](rb5s6s/moments.py), [identifiability](rb5s6s/identifiability.py)).
- A sum-over-states polarizability, explicit up to 40P with the Rydberg remainder and the continuum, its radial
  integrals from a calibrated Coulomb approximation, and magic wavelengths for trapping two states alike.
- The twin's method, as a general package for any fitted model: [twinfit](https://github.com/MichelangeloDondi/twinfit)
  ([doi:10.5281/zenodo.24731495](https://doi.org/10.5281/zenodo.24731495)), which locates what a model is missing.
- Concept pages that reach beyond the vapor cell: [light shifts in traps and in highly excited states](docs/wiki/ac-stark-shift.md#magic-wavelengths-and-what-carries-over-to-traps),
  [atoms guided by hollow cores and nanofibers](docs/wiki/guided-atoms-and-nanofibers.md), and
  [moments as observables](docs/wiki/identifiability.md#moments-as-observables) that break a degeneracy.

<p align="center">
  <img src="figures/fig_identifiability.png" width="720" alt="A matrix of four quantities of the line against the 2025 data and four added measurements, each cell the status the quantity reaches">
</p>

**Fig. 3. What each added measurement would identify.** *Columns are four quantities of the line, rows the 2025 data
and four configurations, each adding one measurement to the 2025 data. The fill is the status a quantity reaches and
the hatch marks a status that needs new data. Only the first row is a result: the others are the full study's
assessment of what each configuration would reach under the line model. None of them has been run.*

<p align="center">
  <img src="figures/fig17_magic_wavelengths.png" width="720" alt="The 5S and 6S polarizabilities between 1050 and 1420 nm and the three wavelengths where they cross">
</p>

**Fig. 4. The magic wavelengths of the pair.** *The dynamic polarizabilities of 5S and 6S between 1050 and 1420 nm,
which cross at the three wavelengths of the results table.*

## What the 2025 data leave open

- **The waist.** At one temperature, a wider transit width and a narrower laser width give nearly the same line, so the
  absolute widths depend on a waist that was not measured. A beam profile at the focus would fix it.
- **The light shift.** Each trace's frequency origin was arbitrary, because the oscilloscope was not triggered by the
  scan, so the line centers cannot measure it. A scan-triggered acquisition with a held lock would measure it.

## Running it

Python 3.12 or later:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

```bash
pytest -q
```

The tests take about 15 minutes. Tests that need the raw traces skip.

```bash
python examples/synthetic_recovery.py
```

About 30 seconds. It ends with `VERDICT: PASS` and `--figure figures/twin_recovery.png` draws Fig. 2.

```bash
python scripts/run_polarizability_deep.py
```

About 40 seconds. It writes `results/polarizability_deep.csv` again, and its printed row `delta_alpha` at `at_drive`
reads `-1131.8 +- 5.9 a.u.`

```bash
python scripts/run_polarizability.py
```

About 1 second. It writes `results/polarizability.csv` again and prints the three magic wavelengths, the first
`MAGIC 5S-6S:  1203.69 nm (alpha +547 au)`.

## Layout

| folder | contents |
|---|---|
| [rb5s6s/](rb5s6s/README.md) | the library: atomic data, line model, noise, fits, digital twin |
| [scripts/](scripts/README.md) | the scripts behind the main tables and Figures 1 and 3 |
| [results/](results/README.md) | the tables |
| [docs/](docs/METHODS.md) | the methods, and the [apparatus](docs/APPARATUS.md) with photographs |
| [tests/](tests/README.md) | the tests |

This repository carries the central part of the analysis. Some comments and table notes name scripts or pages of the
full study that are not included here.

The data are 297 oscilloscope files from the 2025 campaign: 159 line traces on four hyperfine components, 105
frequency-ruler traces and 33 files excluded before fitting ([manifest](data_raw/MANIFEST.csv)). The line traces form
a power arm at 130 °C from 25 to 225 mW and a temperature arm at 225 mW from 70 to 130 °C. The raw traces are not
included. The fitted tables are.

## The bench

<p align="center">
  <img src="figures/bench_2025.jpg" width="560" alt="Five panels of the 2025 bench: the vapor cell in its oven, its thermocouples, the modulator's drive, the sideband ruler, and the optical path">
</p>

**Fig. 5. The 2025 bench at OIST.** *(a) The table and (b) the vapor cell in its oven with two of its thermocouples.
(c) The 12.5 MHz drive of the modulator, (d) the sidebands that serve as a frequency ruler, and (e) the optical path.
The [apparatus page](docs/APPARATUS.md) describes each part.*

## Related work

Two other public works by the same author:

- [twinfit](https://github.com/MichelangeloDondi/twinfit): a Python package that compares a joint fit's residuals with
  those of its digital twin to locate what the model is missing, with a study of a Rydberg probe atom.
- [Rb87-D1-clock-EIT-infiber-cooling](https://github.com/MichelangeloDondi/Rb87-D1-clock-EIT-infiber-cooling): a
  design study of EIT ground-state cooling of ⁸⁷Rb atoms in a hollow-core fiber lattice, refined one physical effect
  at a time.

## How to cite

M. Dondi, *Rb 5S→6S two-photon spectroscopy and its digital twin*, version 5.0.1 (2026),
https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.

## Author

Michelangelo Dondi, PhD candidate in experimental cold-atom physics at the University of Bologna (EU project CRYST³),
working on transporting and cooling cold ⁸⁷Rb atoms in hollow-core fibers. The data were taken during a six-month
visit to the unit of Prof. Síle Nic Chormaic at OIST in 2025. This repository was developed with the assistance of
Claude Code for coding, documentation and workflow support. The experiment, the data analysis and the scientific
decisions are the author's own.

michelangelo.dondi@unibo.it · [ORCID 0009-0006-9050-2881](https://orcid.org/0009-0006-9050-2881)
