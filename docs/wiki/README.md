# Wiki

Each page explains one concept of the analysis with a figure and a short example. The pages are written for readers who are new to two-photon spectroscopy or to this repository, and each page can be read independently.

<p align="center">
  <img src="../../figures/wiki_twin.png" width="90%" alt="The experiment and its digital twin yield sweeps that are processed by the same analysis">
</p>

## Two-photon transition

- [Doppler-free two-photon spectroscopy](doppler-free-two-photon.md): cancellation of the first-order Doppler shift in a thermal vapor
- [Hyperfine components](hyperfine-components.md): origin and strengths of the four lines
- [Modulation sidebands and the frequency axis](modulation-sidebands.md): conversion of the time axis of a sweep into a frequency axis
- [AC Stark shift](ac-stark-shift.md): light shift of the line and magic wavelengths

## Line shape

- [Transit-time broadening](transit-time-broadening.md): width of the line due to the finite interaction time
- [Focus of a clipped beam](beam-waist-and-clipping.md): intensity profile of the beam in the cell
- [Distribution of light shifts](the-light-shift-distribution.md): asymmetry of the line in a focused beam
- [Saturation and optical pumping](saturation.md): line shape beyond the weak-field limit
- [Self-broadening and vapor density](self-broadening-and-vapor-density.md): collisional width of the line
- [Noise of the laser frequency](laser-noise.md): slow noise, fast noise and drift

## Analyzing the sweeps

- [Noise, weights and uncertainties](noise-and-error-bars.md): weight of a sample and uncertainty of a parameter
- [Moments and windows](moments-and-windows.md): description of a line shape by a small set of values
- [Joint fit](joint-fit.md): simultaneous fit of all sweeps
- [Identifiability](identifiability.md): parameters that the spectra can separate
- [Injection-recovery test](injection-recovery.md): test of an analysis on data with known parameters
- [Digital twin](the-digital-twin.md): simulated campaign for tests and for the design of the next one
- [Designing an acquisition](designing-an-acquisition.md): sweep speed, range and order of the settings

## Atoms in guided light

- [Atoms in hollow-core fibers and near nanofibers](guided-atoms-and-nanofibers.md): the same line in guided modes

The examples run in a Python session after the [installation](../../README.md#installing-and-using-the-package). The [chapters](../../chapters/README.md) develop these concepts successively, and the [methods](../METHODS.md) describe the analysis of the 2025 data.
