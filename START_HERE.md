# Getting started

This page introduces the experiment and the analysis to students who continue the project, and to readers who require more detail than the [README](README.md) provides. A basic course in atomic physics and some experience with Python are assumed.

## Experiment

A titanium-sapphire laser at 993 nm is focused into a glass cell with hot rubidium vapor, and a mirror retroreflects the beam. An atom absorbs one photon from each direction and is excited from 5S to 6S. The first-order Doppler shifts of the two photons cancel, so atoms of all velocities contribute to one narrow line. The atom decays through 5P, and a photomultiplier detects the fluorescence at 795 nm. The laser frequency is swept slowly over the line, which yields a signal as a function of time. A modulator adds sidebands at known frequency intervals, which convert the time axis into a frequency axis.

<p align="center">
  <img src="figures/experiment.png" width="85%" alt="Optical setup, energy levels of the 5S-6S transition, and photographs of the setup and of the vapor cell">
</p>

**Fig. 1. Experiment.** *(a) Optical setup. (b) Energy levels of the two-photon transition and of the decay. (c) Setup at OIST. Red: beam path. (d) Vapor cell in its copper block. The [README](README.md) describes the figure in detail.*

## Running a first simulation

The package requires Python 3.12 or later.

```bash
git clone https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.git
cd Rb-5S-6S-analysis
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

The tests take a few minutes. The following program simulates the five sweeps of the strongest line with the measured detector noise and fits them.

```python
import numpy as np
from rb5s6s.campaign import fit_campaign
from rb5s6s.density import density
from rb5s6s.twin import Truth, settings_2025, simulate

key = ("4192", 130, 225)  # component, temperature in °C, power in mW
settings = [s for s in settings_2025() if s.key == key]
truth = Truth(beta=0.0058)  # self-broadening coefficient, MHz per 1e12 atoms per cm^3
sweeps = simulate(settings, truth, np.random.default_rng(1))
fit = fit_campaign(sweeps, truth.lines)
print(f"injected:   {truth.beta * density(130):.3f} MHz")
print(f"recovered:  {fit['collisional', key]:.3f} ± {fit.error(('collisional', key)):.3f} MHz")
```

The fit recovers the injected value within its uncertainty. The whole repository is based on this principle: an analysis has to pass such a test before it is applied to a measured sweep. The [tutorial](examples/tutorial.ipynb) continues from here, with figures.

The next program calculates the bias of the polarizability if an analysis neglects one effect. The example concerns the atoms with low axial velocity, which do not average over the standing wave.

```python
from rb5s6s.model import COMPLETE
from rb5s6s.reference import three_ways

print(three_ways(COMPLETE, COMPLETE.with_(wave=False)))
```

For each analysis the function prints two numbers: the bias caused by the neglected effect, and the statistical uncertainty of 500 sweeps. The bias is one percent for the line-center analysis, which follows the center of the line against the power. It exceeds twenty percent for an analysis of the line shape alone. The [chapters](chapters/README.md) present this calculation for every effect.

The third program demonstrates the main result. The center and four [moments](chapters/11_shape/README.md) of each line determine the polarizability and the light intensity simultaneously. The simulated atoms have a polarizability that is 10% larger than calculated, and the simulated intensity is 5% lower. The analysis recovers both deviations.

```python
from rb5s6s.model import COMPLETE
from rb5s6s.reference import series
from rb5s6s.three_ways import by_moments

sweeps = series(COMPLETE, COMPLETE, alpha=1.10, gain=0.95)  # five powers with 100 sweeps each
first = {"alpha": 1.0, "gain": 1.0, "waist": 1.0, "length": 1.0, "lorentz": 0.1, "sigma2": 0.1}
found = by_moments(sweeps, reference=0.01, start=first, known={"length": (1.0, 0.1)})
for name, (value, error) in found.items():
    print(f"{name:8s} {value:.3f} ± {error:.3f}")
```

The simulated sweeps contain no noise, so the fit reproduces the injected values exactly. The uncertainties correspond to the noise of 2025. `alpha` and `gain` are the polarizability and the intensity relative to the calculated values, `waist` and `length` the relative waist and detected length. `lorentz` is the collisional width, `sigma2` the variance of the laser frequency noise and `zero` the unperturbed transition frequency.

## Reading guide

- The [wiki](docs/wiki/README.md) explains one concept on each page. A suitable order begins with [two-photon spectroscopy](docs/wiki/doppler-free-two-photon.md), [transit-time broadening](docs/wiki/transit-time-broadening.md) and [light shifts](docs/wiki/the-light-shift-distribution.md). It continues with [self-broadening](docs/wiki/self-broadening-and-vapor-density.md) and the [joint fit](docs/wiki/joint-fit.md), and ends with [identifiability](docs/wiki/identifiability.md) and the [digital twin](docs/wiki/the-digital-twin.md).
- The eighteen [chapters](chapters/README.md) develop the model, the analysis and the proposed measurement. Each contains verifiable calculations and the program that reproduces them. Chapters 1 to 3 and 9 to 12, followed by chapter 17, contain the essential parts of the method.
- The [apparatus](docs/APPARATUS.md) is documented with photographs and with the type of every component.
- The [methods](docs/METHODS.md) contain the equations and the uncertainties.
- The [analysis of the 2025 data](analysis/README.md) consists of seven steps, each a script that writes one table.
- The [proposed campaign](chapters/17_new_campaign/README.md) is tested on simulated recordings. Its four program files show the simulation and the analysis of a complete experiment.

## Analyzing the raw traces

1. The replicas of the line in the 105 calibration sweeps are separated by 12.5 MHz. Their separation in time yields the sweep rate of 85 MHz per second ([step 1](analysis/1_frequency_calibration.py)).
2. The five sweeps of a condition share a collisional width and a laser linewidth. Every sweep has its own height, center and background ([step 2](analysis/2_line_fits.py)).
3. The Lorentzian width beyond the natural width is the collisional width, proportional to the vapor density, plus a width at zero density that is common to all conditions. In the weak-field limit the joint fit of all 159 sweeps yields a coefficient of 5.8 ± 1.1 kHz per 10¹² cm⁻³ ([step 3](analysis/3_self_broadening.py)).

The collisional and the laser contributions have different line shapes, which separates them only partially. The temperature series separates them more effectively, because the vapor density changes by a factor of 48 while the laser noise is independent of the temperature. Steps 1 to 3 require the raw traces. Their tables are stored in [`results/`](results), so the later steps and the figures run without the traces.

## Structure of the code

The library [`rb5s6s/`](rb5s6s) contains the physics and the fits. The scripts in [`analysis/`](analysis) use it and write [`results/`](results), and the scripts in [`figures/`](figures) draw the figures from these results.

- single-atom response, line of the vapor, and settings of an experiment: [`atom.py`](rb5s6s/atom.py), [`vapor.py`](rb5s6s/vapor.py) and [`model.py`](rb5s6s/model.py), used by the [`chapters/`](chapters/README.md)
- mismatched and non-Gaussian beams: [`two_beams.py`](rb5s6s/two_beams.py), and point by point [`beams.py`](rb5s6s/beams.py)
- joint fit of many sweeps, the three analyses and the forecast of an experiment: [`joint.py`](rb5s6s/joint.py), [`three_ways.py`](rb5s6s/three_ways.py) and [`design.py`](rb5s6s/design.py)
- beam and line of the 2025 analysis in the weak-field limit: [`beam.py`](rb5s6s/beam.py) and [`line.py`](rb5s6s/line.py)
- noise model and fit: [`noise.py`](rb5s6s/noise.py), [`fit.py`](rb5s6s/fit.py) and [`campaign.py`](rb5s6s/campaign.py)
- conditions of a simulated campaign: [`twin.py`](rb5s6s/twin.py)
- atomic data and constants: [`constants.py`](rb5s6s/constants.py) and [`matrix_elements.py`](rb5s6s/matrix_elements.py)

The following conventions apply throughout:

- Frequencies, widths and detunings refer to the two-photon transition. The laser frequency changes by half as much.
- The four lines are named by the last digits of their wavelength. 4192 denotes 993.4192 nm, the F = 3 → 3 line of ⁸⁵Rb.
- A condition is one line at one temperature and one power. It comprises several sweeps.

After a change, run `pytest` and `ruff check .`, and redraw the figures that depend on the changed table.

## Adapting the model to another transition

The model requires the mass of the atom, the wavelength and the natural width. It also requires the branching ratio of the decay to the driven level, the polarizabilities and the two-photon matrix element. [`hydrogen.py`](rb5s6s/hydrogen.py) demonstrates this for the 1S-2S line in thirty lines of code, and [`positronium.py`](rb5s6s/positronium.py) adds the ionization. The table of `vapor.py` is specific to rubidium. For another atom `direct_line` calculates a line in several seconds, and `calculate` generates a new table in one hour. The fit and the noise model do not depend on the atom.

## Open questions

The model predicts power broadening for the lines of 2025, which the data do not show. In the complete model the width beyond the natural width decreases from <!--n:16:width at 75 mW-->0.30 ± 0.04 MHz<!--/n--> at 75 mW to <!--n:16:width at 225 mW-->0.05 ± 0.04 MHz<!--/n--> at 225 mW. Possible reasons are a lower intensity at the atoms than calculated, a nonlinear detector, a change of the laser noise, or an error of the model. These data cannot distinguish between them, because several experimental conditions were not controlled ([chapter 16](chapters/16_data_2025/README.md)). The self-broadening coefficient is <!--n:16:one coefficient-->6 ± 2<!--/n--> kHz per 10¹² cm⁻³ if saturation and radiation trapping each have a magnitude between zero and the calculated one. It is <!--n:16:beta, detector-->8.2 ± 0.7<!--/n--> if the detector is the reason.

The direction of the sweeps was not recorded. The sign of the asymmetry is therefore unknown, and the line shape does not determine the light shift. The light shift at 993 nm has not been measured, and two calculations disagree about its sign. Spectra that another group recorded near a nanofiber agree better with the sign used here ([chapter 18](chapters/18_other_lines/README.md)).

The focus was not measured. The aperture and the lens yield a waist of 41 to 43 µm for input radii from 2 to 4 mm, and the analysis assumes 43 ± 1 µm. The vapor density follows from the temperature of the copper block, and a colder point in the cell would change it.

The [proposed campaign](chapters/17_new_campaign/README.md) addresses these questions. On the first day in the laboratory the ramp of the laser can be recorded on a second channel and the focus can be imaged with a camera. One power series in random order, with and without a neutral density filter before the detector, then tests the detector linearity and the laser drift.

## Glossary

- Waist: 1/e² radius of the intensity profile at the focus.
- Transit-time broadening: width of the line due to the finite interaction time of an atom with the beam.
- Light shift: change of the transition frequency induced by the light field, also called AC Stark shift.
- Polarizability: on these pages the differential polarizability α(6S) − α(5S) at 993 nm. Its product with the intensity determines the light shift. Relative uncertainties refer to this difference.
- Two-photon Rabi frequency: strength of the two-photon excitation. Its square determines the excitation rate in the weak-field limit.
- Saturation: reduction of the signal in an intense light field, because an atom in 6S cannot be excited again and may decay to the other hyperfine ground level.
- Self-broadening: collisional width caused by other rubidium atoms.
- Generalized moment: signal-weighted mean of a function of the detuning within a window around the line. Powers of the detuning yield the ordinary moments, cosines and sines the moments of [chapter 11](chapters/11_shape/README.md).
- Digital twin: simulation of the complete measurement, whose sweeps are processed by the same analysis as the measured ones.
- Joint fit: simultaneous fit of many sweeps with shared parameters.
