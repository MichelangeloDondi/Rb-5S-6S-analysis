# Noise of the laser frequency

No laser has a constant frequency. How its noise changes the line depends on how fast the frequency moves.

<p align="center">
  <img src="../../figures/wiki_laser_noise.png" width="100%" alt="Laser frequency against time with a slow and a fast part, and the line for three sizes of the slow noise">
</p>

**Fig. 1. A wandering laser.** *(a) Simulated laser frequency (red) with its slow part (black). (b) The line without collisions for three sizes of the slow noise.*

## Slow, fast and very slow

- **Slow noise.** The frequency hardly moves during the life of an excited atom, which is 46 ns. Each atom then sees a laser with a constant but slightly wrong frequency. The recorded line is the average over these frequencies, a sum of shifted copies of the line. For a Gaussian distribution this adds a Gaussian width.
- **Fast noise.** The frequency changes many times during the life of the atom. The atom feels only the average of the phase, and the line gets an additional Lorentzian width. This looks exactly like a broadening by [collisions](self-broadening-and-vapor-density.md).
- **Drift.** Over seconds the whole line moves. A steady drift during one sweep stretches or compresses the line. A random one makes the line lean to one side, as in the sweeps of 2025 ([chapter 8](../../chapters/08_recording/README.md)). A drift between two sweeps moves its center.

The slow noise of the 2025 measurement is about 0.37 MHz (rms) on the axis of the transition. It has little effect on the width of the line, 5.3 MHz, but a large one on what its shape seems to say ([chapter 5](../../chapters/05_collisions_laser/README.md)).

## What helps

The two kinds of noise have different shapes, so a fit can tell them apart in part. A change of the density moves the collisions and not the laser. Two different sweep speeds show the drift. A lock to a stable cavity removes the slow part, and a reference line recorded at the same time removes the drift.

## Example

The full width at half maximum for three sizes of the slow noise:

```python
import numpy as np
from rb5s6s.model import Line, Setting

line, nu = Line(Setting()), np.linspace(-10, 10, 20001)
for sigma in (0.0, 0.37, 1.5):
    signal = line.evaluate(nu, ["line"], sigma2=sigma**2)["line"]
    inside = nu[signal > 0.5 * signal.max()]
    print(f"{sigma} MHz: {inside[-1] - inside[0]:.2f} MHz")
```
