# Focus of a clipped beam

The waist of the beam determines the transit-time broadening, the light shift and the magnitude of the signal. In this experiment the aperture of the modulator clips the beam. The focus is then a diffraction pattern and differs from that of a Gaussian beam.

<p align="center">
  <img src="../../figures/wiki_focus.png" width="100%" alt="Intensity of a clipped and a Gaussian beam across and along the axis, and the waist against the size of the input beam">
</p>

**Fig. 1. Clipped beam and Gaussian beam.** *(a) Intensity in the focal plane for the same 1/e² radius. (b) Intensity along the axis. Shaded: detected length. (c) Waist at the focus against the radius of the beam at the modulator. The band is the assumed 43 ± 1 µm.*

## Diffraction at an aperture

A lens of focal length f focuses a wide Gaussian beam of radius w to the waist w₀ = λf/(πw). A wider beam results in a smaller focus.

An aperture of radius a changes this relation. The field near the focus is the sum of the waves from all points of the aperture. In the focal plane it is

$$ E(r) \propto \int_0^a e^{-\rho^2/w^2} J_0\left(\frac{2\pi r \rho}{\lambda f}\right) \rho \quad d\rho . $$

Three properties follow for the 3 mm aperture and the 150 mm lens of the experiment.

- The waist depends only weakly on the input beam (Fig. 1c). It lies between 41 and 43 µm for input radii from 2 to 4 mm, which determines it to about 1 µm without a measurement.
- Rings surround the focus. The first one has 1% of the central intensity.
- The intensity varies slowly along the axis. At the ends of the detected length it is still about 90% of that at the center, compared with 75% for a Gaussian beam with the same waist.

## Waist of the 2025 experiment

The [beam](../../rb5s6s/beam.py) of the line model is this diffraction pattern (Fig. 1a and b). The profile at the focus was not measured in 2025, and the fits assume 43 ± 1 µm.

The lines also yield a waist if it is a free parameter of the fit. All 159 sweeps with a model in the weak-field limit yield 43.4 ± 0.3 µm ([table](../../results/waist_from_the_line.csv)). The waist was also fitted with the complete model of [chapter 16](../../chapters/16_data_2025/README.md), to the sweeps at 130 °C alone. This fit yields 43.7 ± 0.4 µm at the calculated intensity and 42.7 ± 0.4 µm at the intensity that describes these lines best. The values differ because the models and the selected sweeps differ. All of them lie within 1 µm of the assumed waist.

In the [next campaign](../CAMPAIGN.md) a single-mode fiber provides a clean beam, and a camera measures its focus. The beam of a fiber is close to a Gaussian beam, with [small deviations](../../chapters/04_beams/APPENDIX.md#mode-of-a-single-mode-fiber).

## Example

```python
from rb5s6s.beam import ClippedBeam

for radius in (2.0e-3, 2.5e-3, 4.0e-3):
    print(f"input radius {1e3 * radius:.1f} mm: waist {1e6 * ClippedBeam(radius).waist:.1f} µm")
```
