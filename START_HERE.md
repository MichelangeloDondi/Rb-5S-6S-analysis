# Start here

This page is for a student who takes over the experiment or the analysis, and for every reader who wants more than the [README](README.md). It needs a basic course in atomic physics and some Python.

## The experiment in six sentences

A titanium-sapphire laser at 993 nm is focused into a glass cell with hot rubidium vapor, and a mirror sends the beam back. An atom absorbs one photon from each direction and goes from 5S to 6S. The Doppler shifts of the two photons cancel, so all atoms contribute to one narrow line. The atom decays through 5P, and a detector records the emitted light at 795 nm. The laser is swept slowly over the line, which gives a signal against time. A modulator adds copies of the line at known distances, which turns the time into a frequency.

<p align="center">
  <img src="figures/fig1_experiment.png" width="85%" alt="Energy levels of the 5S-6S transition, optical layout and photograph of the apparatus">
</p>

## First run, five minutes

Python 3.12 or later is needed.

```bash
git clone https://github.com/MichelangeloDondi/Rb-5S-6S-analysis.git
cd Rb-5S-6S-analysis
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

The tests take a minute or two. The following lines then simulate the five sweeps of the strongest line, with the noise of the real detector, and fit them.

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

The value that was put in comes out within its error. This is the idea of the whole repository: an analysis has to pass this test before it reads a measured sweep. The [tutorial](examples/tutorial.ipynb) continues from here, with figures.

## Where to read next

- **The ideas, one at a time.** The [wiki](docs/wiki/README.md). A good order is [two-photon spectroscopy](docs/wiki/doppler-free-two-photon.md), [transit time](docs/wiki/transit-time-broadening.md), [light shifts](docs/wiki/the-light-shift-distribution.md), [collisions](docs/wiki/self-broadening-and-vapor-density.md), [joint fit](docs/wiki/joint-fit.md), [identifiability](docs/wiki/identifiability.md) and [digital twin](docs/wiki/the-digital-twin.md).
- **The hardware.** The [apparatus](docs/APPARATUS.md), with photographs and the name of every part.
- **The equations and the errors.** The [methods](docs/METHODS.md).
- **The analysis of the 2025 data.** [Seven steps](analysis/README.md), each a script that writes one table.
- **The next measurement.** The [proposal](docs/CAMPAIGN.md) for a new campaign.

## From the raw traces to the result

1. **Frequency axis.** The copies of the line in the 105 calibration sweeps are 12.5 MHz apart. Their distance in time gives the rate of the sweep, 85 MHz per second ([step 1](analysis/1_frequency_calibration.py)).
2. **One condition.** Its five sweeps share a collisional width and a laser linewidth. Every sweep has its own height, center and background ([step 2](analysis/2_line_fits.py)).
3. **All conditions.** The collisional width is proportional to the density of the vapor, plus an offset that is common to all. The fit of all 159 sweeps gives the coefficient of 5.8 ± 1.1 kHz per 10¹² cm⁻³ ([step 3](analysis/3_self_broadening.py)).

The two widths have different shapes, which separates them only in part. The series in temperature separates them better, because the density of the vapor changes by a factor of 48 and the laser does not notice it. Steps 1 to 3 need the raw traces. Their tables are in [`results/`](results), so the later steps and the figures run without them.

## How the code is organized

The library [`rb5s6s/`](rb5s6s) contains the physics and the fits. The scripts in [`analysis/`](analysis) use it and write [`results/`](results), and those in [`figures/`](figures) draw the figures from the results.

- the beam: [`beam.py`](rb5s6s/beam.py)
- the line of the vapor: [`line.py`](rb5s6s/line.py)
- the noise and the fit: [`noise.py`](rb5s6s/noise.py), [`fit.py`](rb5s6s/fit.py) and [`campaign.py`](rb5s6s/campaign.py)
- the conditions of a simulated campaign: [`twin.py`](rb5s6s/twin.py)
- atomic data and constants: [`constants.py`](rb5s6s/constants.py) and [`matrix_elements.py`](rb5s6s/matrix_elements.py)

Three conventions hold everywhere:

- Frequencies, widths and detunings are those of the two-photon transition. The laser moves by half as much.
- The four lines carry the last digits of their wavelength as names. 4192 stands for 993.4192 nm and is the F = 3 → 3 line of ⁸⁵Rb.
- A condition is one line at one temperature and one power. It has several sweeps.

After a change run `pytest` and `ruff check .`, and draw the figures again that use the changed table.

## Another transition

The line model needs the mass of the atom, the wavelength, the natural width and the beam. These are in `constants.py` and `beam.py`. The polarizability needs the matrix elements of the new states in `matrix_elements.py`. The fit and the noise model do not depend on the atom.

## What is still open

- **The direction of the sweeps** was not recorded in 2025. Without it the asymmetry of the line has no sign, and the light shift cannot be read from the shape.
- **The focus was not measured.** The analysis calculates it from the aperture and the lens as 43 ± 1 µm.
- **The vapor density** follows from the temperature of the copper block. A colder point in the cell would change it.
- **The lines become narrower with the power**, by 0.12 ± 0.05 MHz between 75 and 225 mW. The fits put this into the laser linewidth of each condition. Its cause is not known, since the power went from high to low in the course of a series.
- **The sign of the light shift** at 993 nm. Two calculations disagree, and no measurement exists.

The [proposal](docs/CAMPAIGN.md) for a new campaign is designed to answer them. Three things can be done on the first day in the laboratory: record the ramp of the laser on a second channel, image the focus with a camera, and repeat one power series in mixed order.

## Words used here

- **Waist:** radius of the beam at the focus, where the intensity has fallen to 1/e² of the center.
- **Transit broadening:** width of the line that comes from the short time an atom spends in the beam.
- **Light shift:** change of the transition frequency caused by the light itself, also called AC Stark shift.
- **Self-broadening:** width that comes from collisions between rubidium atoms.
- **Digital twin:** simulation of the complete measurement, whose sweeps go through the same analysis as the real ones.
- **Joint fit:** one fit of many sweeps that share some of their parameters.
