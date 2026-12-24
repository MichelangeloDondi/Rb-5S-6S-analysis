# Wiki

One page for each idea behind the analysis, with a figure and a short example. The pages are written for a reader who is new to two-photon spectroscopy or to this repository. Each page can be read alone.

<p align="center">
  <img src="../../figures/wiki_twin.png" width="90%" alt="The experiment and its digital twin give sweeps that go through the same analysis">
</p>

## The transition

- [Doppler-free two-photon spectroscopy](doppler-free-two-photon.md): a narrow line in a hot vapor
- [Hyperfine components](hyperfine-components.md): why the transition has four lines
- [Modulation sidebands and the frequency axis](modulation-sidebands.md): how the time of a sweep becomes a frequency
- [AC Stark shift](ac-stark-shift.md): shift of the line by the light, and the magic wavelengths

## The shape of the line

- [Transit-time broadening](transit-time-broadening.md): the width that comes from the size of the beam
- [Focus of a clipped beam](beam-waist-and-clipping.md): the beam that the atoms cross
- [Distribution of light shifts](the-light-shift-distribution.md): the asymmetry of the line in a focused beam
- [Saturation and optical pumping](saturation.md): what changes when the light is strong
- [Self-broadening and vapor density](self-broadening-and-vapor-density.md): collisions between the atoms
- [Noise of the laser frequency](laser-noise.md): slow noise, fast noise and drift

## From the sweeps to a number

- [Noise, weights and error bars](noise-and-error-bars.md): how much a sample and a result can be trusted
- [Moments and windows](moments-and-windows.md): the shape of a line in a few numbers
- [Joint fit](joint-fit.md): one fit for all sweeps
- [Identifiability](identifiability.md): which parameters the spectra can separate
- [Injection-recovery test](injection-recovery.md): how to test an analysis on data with a known answer
- [Digital twin](the-digital-twin.md): a simulated campaign for tests and for the design of the next one
- [Designing an acquisition](designing-an-acquisition.md): sweep speed, range and order of the settings

## Other geometries

- [Atoms in hollow-core fibers and near nanofibers](guided-atoms-and-nanofibers.md): the same line in guided light

The examples run in a Python session after the [installation](../../README.md#installation-and-use). The [chapters](../../chapters/README.md) use these ideas one after the other, and the [methods](../METHODS.md) describe the analysis of the 2025 data.
