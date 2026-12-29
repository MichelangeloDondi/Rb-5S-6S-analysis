# Focus of a clipped beam

The waist of the beam sets the transit broadening, the light shift and the size of the signal. In this experiment the aperture of the modulator cuts off the edge of the beam. The focus is then a diffraction pattern and differs from that of a Gaussian beam.

<p align="center">
  <img src="../../figures/wiki_focus.png" width="100%" alt="Intensity of a clipped and a Gaussian beam across and along the axis, and the waist against the size of the input beam">
</p>

**Fig. 1. Clipped beam and Gaussian beam.** *(a) Intensity in the focal plane for the same radius at 1/e² of the center. (b) Intensity along the axis. The detector sees the shaded length. (c) Waist at the focus against the radius of the beam at the modulator. The band is the assumed 43 ± 1 µm.*

## Focus with and without an aperture

A lens of focal length f focuses a wide Gaussian beam of radius w to the waist w₀ = λf/(πw). A wider beam gives a smaller focus.

An aperture of radius a changes this. The field near the focus is the sum of the waves from all points of the aperture. In the focal plane it is

$$ E(r) \propto \int_0^a e^{-\rho^2/w^2} J_0\left(\frac{2\pi r \rho}{\lambda f}\right) \rho \quad d\rho . $$

Three properties follow for the 3 mm aperture and the 150 mm lens of the experiment.

- The waist hardly depends on the input beam. It lies between 41 and 43 µm for input radii from 2 to 4 mm, which is why the calculation fixes it to about 1 µm.
- Rings surround the focus. The first one has 1 percent of the central intensity.
- The intensity changes slowly along the axis. At the ends of the detected length it is still about 90 percent of that at the center, against 75 percent for a Gaussian beam with the same waist.

## In this repository

The [beam](../../rb5s6s/beam.py) of the line model is this diffraction pattern. The profile at the focus was not measured in 2025, and the fits assume 43 ± 1 µm.

The lines also give a waist if it is free in the fit. All 159 sweeps with a model for weak light give 43.4 ± 0.3 µm ([table](../../results/waist_from_the_line.csv)). The waist was also fitted with the complete model of [chapter 16](../../chapters/16_data_2025/README.md), to the sweeps at 130 °C alone. This gives 43.7 ± 0.4 µm at the calculated intensity and 42.7 ± 0.4 µm at the intensity that describes these lines best. The values differ because the models and the sweeps differ. All of them lie within 1 µm of the assumed waist.

In the [next campaign](../CAMPAIGN.md) a single-mode fiber gives a clean beam, and a camera measures its focus. The beam of a fiber is close to a Gaussian beam, but [not equal to it](../../chapters/04_beams/APPENDIX.md#the-beam-of-a-fiber).

## Example

```python
from rb5s6s.beam import ClippedBeam

for radius in (2.0e-3, 2.5e-3, 4.0e-3):
    print(f"input radius {1e3 * radius:.1f} mm: waist {1e6 * ClippedBeam(radius).waist:.1f} µm")
```
