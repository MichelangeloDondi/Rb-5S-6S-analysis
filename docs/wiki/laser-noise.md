# Noise of the laser frequency

The effect of laser frequency noise on the line depends on the time scale of the fluctuations relative to the lifetime of the excited state and to the duration of a sweep.

<p align="center">
  <img src="../../figures/wiki_laser_noise.png" width="100%" alt="Laser frequency against time with a slow and a fast part, and the line for three magnitudes of the slow noise">
</p>

**Fig. 1. Slow and fast noise of the laser frequency.** *(a) Simulated laser frequency (red) with its slow part (black). (b) Line without collisions for three magnitudes of the slow noise.*

## Slow noise, fast noise and drift

- Slow noise changes the frequency only negligibly during the lifetime of an excited atom, which is 46 ns. Each atom then interacts with light of a constant frequency that deviates slightly from the nominal one. The recorded line is the average over these frequencies. For a Gaussian distribution of the deviations this adds a Gaussian width (Fig. 1b).
- Fast noise changes the frequency many times during the lifetime of the atom. The atom responds only to the average of the phase, and the line acquires an additional Lorentzian width. This broadening is indistinguishable from a [collisional broadening](self-broadening-and-vapor-density.md).
- A drift over seconds displaces the entire line. A steady drift during one sweep stretches or compresses the line. A random drift causes an asymmetry, as in the sweeps of 2025 ([chapter 8](../../chapters/08_recording/README.md)). A drift between two sweeps displaces the center.

The slow noise of the 2025 measurement is about 0.37 MHz (rms) on the transition axis. It has a small effect on the linewidth of 5.3 MHz, but a large effect on parameters derived from the line shape ([chapter 5](../../chapters/05_collisions_laser/README.md)).

## Separating and reducing the noise

The two types of noise have different line shapes, so a fit separates them partially. A change of the density affects the collisional width alone. Two different sweep speeds reveal the drift. A lock to a stable cavity suppresses the slow noise, and a reference line recorded simultaneously removes the drift.

## Example

The following program calculates the full width at half maximum for three magnitudes of the slow noise:

```python
import numpy as np
from rb5s6s.model import Line, Setting

line, nu = Line(Setting()), np.linspace(-10, 10, 20001)
for sigma in (0.0, 0.37, 1.5):
    signal = line.evaluate(nu, ["line"], sigma2=sigma**2)["line"]
    inside = nu[signal > 0.5 * signal.max()]
    print(f"{sigma} MHz: {inside[-1] - inside[0]:.2f} MHz")
```
