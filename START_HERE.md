# Start here

This page is for a student who takes over the experiment or the analysis, and for every reader who wants more than the [README](README.md). It needs a basic course in atomic physics and some Python.

## The experiment

A titanium-sapphire laser at 993 nm is focused into a glass cell with hot rubidium vapor, and a mirror sends the beam back. An atom absorbs one photon from each direction and goes from 5S to 6S. The Doppler shifts of the two photons cancel, so all atoms contribute to one narrow line. The atom decays through 5P, and a detector records the emitted light at 795 nm. The laser is swept slowly over the line, which gives a signal against time. A modulator adds copies of the line at known distances, which turns the time into a frequency.

<p align="center">
  <img src="figures/experiment.png" width="85%" alt="Optical setup, energy levels of the 5S-6S transition, and photographs of the setup and of the vapor cell">
</p>

## First run

Python 3.12 or later is needed.

```bash
git clone https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.git
cd Rb-5S-6S-analysis
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

The tests take a few minutes. The following lines then simulate the five sweeps of the strongest line, with the noise of the real detector, and fit them.

```python
import numpy as np
from rb5s6s.campaign import fit_campaign
from rb5s6s.density import density
from rb5s6s.twin import Truth, settings_2025, simulate

key = ("4192", 130, 225)  # component, temperature in °C, power in mW
settings = [s for s in settings_2025() if s.key == key]
truth = Truth(beta=0.0058)  # broadening by collisions, MHz for 1e12 atoms per cm^3
sweeps = simulate(settings, truth, np.random.default_rng(1))
fit = fit_campaign(sweeps, truth.lines)
print(f"put in:    {truth.beta * density(130):.3f} MHz")
print(f"came out:  {fit['collisional', key]:.3f} ± {fit.error(('collisional', key)):.3f} MHz")
```

The value that was put in comes out within its error. This is the idea of the whole repository: an analysis has to pass this test before it is used on a measured sweep. The [tutorial](examples/tutorial.ipynb) continues from here, with figures.

The next example needs only three lines. It calculates how wrong the polarizability of the atom becomes if an analysis leaves out one effect, here the few atoms that hardly move along the beam.

```python
from rb5s6s.model import COMPLETE
from rb5s6s.reference import three_ways

print(three_ways(COMPLETE, COMPLETE.with_(wave=False)))
```

For each analysis the function prints two numbers: the error made by leaving the effect out, and the statistical error of 500 sweeps. The first is one percent for the usual analysis, which follows the center of the line. It is more than twenty percent for an analysis of the shape alone. The [chapters](chapters/README.md) do this for every effect.

The third example shows the main result. The center and four [moments](chapters/11_shape/README.md) of each line give the polarizability and the intensity of the light together. Here the atoms get a polarizability that is 10% larger than calculated and light that is 5% weaker, and the analysis finds both.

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

The sweeps have no noise here, so the values that were put in come out exactly. The errors are those of the noise of 2025. `alpha` and `gain` are the polarizability and the intensity over the calculated ones, `waist` and `length` the waist and the detected length. `lorentz` is the width by collisions, `sigma2` the variance of the laser noise and `zero` the frequency without light.

## Where to read next

- The [wiki](docs/wiki/README.md) explains one idea on each page. A good order begins with [two-photon spectroscopy](docs/wiki/doppler-free-two-photon.md), [transit time](docs/wiki/transit-time-broadening.md) and [light shifts](docs/wiki/the-light-shift-distribution.md). It continues with [collisions](docs/wiki/self-broadening-and-vapor-density.md) and the [joint fit](docs/wiki/joint-fit.md), and ends with [identifiability](docs/wiki/identifiability.md) and the [digital twin](docs/wiki/the-digital-twin.md).
- The eighteen [chapters](chapters/README.md) lead from one atom to a new measurement. Each has a check by hand and the program that repeats it. The shortest way through the method is that of chapters 1 to 3 and 9 to 12, followed by chapter 17.
- The [apparatus](docs/APPARATUS.md) has photographs and the name of every part.
- The [methods](docs/METHODS.md) hold the equations and the errors.
- The [analysis of the 2025 data](analysis/README.md) has seven steps, each a script that writes one table.
- The [proposal](chapters/17_new_campaign/README.md) for a new campaign is tested on simulated recordings. Its four program files show how a whole experiment is simulated and analyzed.

## From the raw traces to the result

1. The copies of the line in the 105 calibration sweeps are 12.5 MHz apart. Their distance in time gives the rate of the sweep, 85 MHz per second ([step 1](analysis/1_frequency_calibration.py)).
2. The five sweeps of a condition share a collisional width and a laser linewidth. Every sweep has its own height, center and background ([step 2](analysis/2_line_fits.py)).
3. The collisional width is proportional to the density of the vapor, plus an offset that is common to all. The fit of all 159 sweeps gives the coefficient of 5.8 ± 1.1 kHz per 10¹² cm⁻³ ([step 3](analysis/3_self_broadening.py)).

The shapes of the two widths are different, which separates them only in part. The series in temperature separates them better, because the density of the vapor changes by a factor of 48 and the noise of the laser does not depend on it. Steps 1 to 3 need the raw traces. Their tables are in [`results/`](results), so the later steps and the figures run without them.

## How the code is organized

The library [`rb5s6s/`](rb5s6s) contains the physics and the fits. The scripts in [`analysis/`](analysis) use it and write [`results/`](results), and those in [`figures/`](figures) draw the figures from the results.

- one atom in the light, the line of the vapor, and the settings of an experiment: [`atom.py`](rb5s6s/atom.py), [`vapor.py`](rb5s6s/vapor.py) and [`model.py`](rb5s6s/model.py), used by the [`chapters/`](chapters/README.md)
- beams that are not equal and not Gaussian: [`two_beams.py`](rb5s6s/two_beams.py), and point by point [`beams.py`](rb5s6s/beams.py)
- the joint fit of many sweeps, the three analyses and the forecast of an experiment: [`joint.py`](rb5s6s/joint.py), [`three_ways.py`](rb5s6s/three_ways.py) and [`design.py`](rb5s6s/design.py)
- the beam and the line of the 2025 analysis, for a weak drive: [`beam.py`](rb5s6s/beam.py) and [`line.py`](rb5s6s/line.py)
- the noise and the fit: [`noise.py`](rb5s6s/noise.py), [`fit.py`](rb5s6s/fit.py) and [`campaign.py`](rb5s6s/campaign.py)
- the conditions of a simulated campaign: [`twin.py`](rb5s6s/twin.py)
- atomic data and constants: [`constants.py`](rb5s6s/constants.py) and [`matrix_elements.py`](rb5s6s/matrix_elements.py)

These conventions hold everywhere:

- Frequencies, widths and detunings are those of the two-photon transition. The laser moves by half as much.
- The four lines carry the last digits of their wavelength as names. 4192 stands for 993.4192 nm and is the F = 3 → 3 line of ⁸⁵Rb.
- A condition is one line at one temperature and one power. It has several sweeps.

After a change run `pytest` and `ruff check .`, and draw the figures again that use the changed table.

## Another transition

The model needs the mass of the atom, the wavelength and the natural width. It also needs the share of the decays that return, the polarizabilities and the two-photon matrix element. [`hydrogen.py`](rb5s6s/hydrogen.py) shows this for the 1S-2S line in thirty lines of code, and [`positronium.py`](rb5s6s/positronium.py) adds the ionization. The table of `vapor.py` belongs to rubidium. For another atom `direct_line` calculates a line in some seconds, and `calculate` makes a new table in an hour. The fit and the noise model do not depend on the atom.

## Open questions

The lines of 2025 should become wider with the power, but they do not. In the complete model their width beyond the natural one falls from <!--n:16:width at 75 mW-->0.30 ± 0.04 MHz<!--/n--> at 75 mW to <!--n:16:width at 225 mW-->0.05 ± 0.04 MHz<!--/n--> at 225 mW. The light at the atoms may have been weaker than calculated, or the detector may not have been linear. The laser noise may also have changed, or the model may have an error. These sweeps cannot decide it, because several conditions of the experiment were not controlled ([chapter 16](chapters/16_data_2025/README.md)). The self-broadening coefficient of the complete model is <!--n:16:beta-->3.7 ± 0.7<!--/n--> kHz per 10¹² cm⁻³ if the width at zero density may be negative, and <!--n:16:beta, both limits-->1.5 ± 0.4<!--/n--> if it has to be positive. It is <!--n:16:beta, detector-->8.2 ± 0.7<!--/n--> if the detector is the reason.

The direction of the sweeps was not recorded. Without it the asymmetry of the line has no sign, and the light shift cannot be read from the shape. The light shift at 993 nm has not been measured. Two calculations disagree about its sign. Lines that another group measured near a nanofiber agree better with the sign used here ([chapter 18](chapters/18_other_lines/README.md)).

The focus was not measured. The analysis calculates it from the aperture and the lens as 43 ± 1 µm. The vapor density follows from the temperature of the copper block, and a colder point in the cell would change it.

The [proposal](chapters/17_new_campaign/README.md) for a new campaign is designed to answer these questions. On the first day in the laboratory the ramp of the laser can be recorded on a second channel and the focus imaged with a camera. One power series in mixed order, with and without a neutral density filter before the detector, then tests the detector and the drift of the laser.

## Words used here

- Waist: radius of the beam at the focus, where the intensity has fallen to 1/e² of the center.
- Transit broadening: width of the line that comes from the short time an atom spends in the beam.
- Light shift: change of the transition frequency caused by the light itself, also called AC Stark shift.
- Polarizability: here always the difference α(6S) − α(5S) at 993 nm. Times the intensity it gives the light shift. Errors in percent refer to this difference.
- Coupling: strength of the two-photon excitation, given as a frequency. Its square sets the rate at which a weak beam excites the atoms.
- Saturation: loss of signal in strong light, because an excited atom cannot be excited again and may end in the other ground level.
- Self-broadening: width that comes from collisions between rubidium atoms.
- Generalized moment: mean of a function of the detuning inside a window around the line, weighted with the signal. Powers give the usual moments, cosines and sines those of [chapter 11](chapters/11_shape/README.md).
- Digital twin: simulation of the complete measurement, whose sweeps go through the same analysis as the real ones.
- Joint fit: one fit of many sweeps that share some of their parameters.
