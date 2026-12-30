# 4. Beam overlap and beam profile

The line shape is considerably more sensitive to the beam profile than the line center. In 2025 the aperture of the modulator clipped the beam. For this beam a line-shape analysis with a Gaussian profile yields a polarizability that is <!--v:clipped, shape, whole-->47%<!--/v--> too low, and the line-center analysis one that is <!--v:clipped, usual, whole-->6%<!--/v--> too low.

This chapter treats three properties of real beams: a mismatch between the retroreflected and the forward beam, diffraction at an aperture, and the finite length of the beam that is imaged on the detector.

<p align="center">
  <img src="images/beams.png" width="100%" alt="Ratio of light shift to Rabi frequency for unequal beams, profile of a clipped beam, intensity along the axis, and bias of the polarizability">
</p>

**Fig. 4.1. Imperfect beams.** *(a) Ratio of light shift to Rabi frequency relative to its minimum, against the mismatch of the beams. (b) Focus of a beam clipped by the 3 mm bore of the modulator (blue) and of a Gaussian beam with the same radius (gray). (c) Intensity along the axis. Shaded: detected length. (d) Bias of the polarizability if the analysis neglects one property.*

## Mismatch of the retroreflected beam

The light shift at a given point is proportional to the sum of the two intensities. The two-photon excitation requires one photon from each beam, so the Rabi frequency is proportional to the product of the two field amplitudes. With the angle $\theta$ between the two polarizations the ratio is

$$ \frac{S}{\Omega} = \frac{|\Delta\alpha|}{2 T} \frac{I_1 + I_2}{2 \sqrt{I_1 I_2} \cos\theta} . $$

It is smallest for equal intensities and parallel polarizations. An angle of 5° between the polarizations changes it by <!--v:angle 5°-->+0.38%<!--/v-->, and the 6% lower power assumed for 2025 by only <!--v:power 0.94-->+0.05%<!--/v-->.

<p align="center">
  <img src="images/returning_beam.png" width="100%" alt="Two beams that differ in position, direction, waist and axial focus position, and the change of the line by each difference">
</p>

**Fig. 4.2. Misalignment of the retroreflected beam.** *Above: forward beam (blue) and retroreflected beam (orange) near the focus, with exaggerated differences. Below: change of the line at 225 mW if each difference causes a loss of 1% of the retroreflected light. Line: model. Points: solution on every trajectory with the fields of both beams.*

A lateral displacement or a difference of the waists makes the two intensities unequal. This increases the ratio of light shift to Rabi frequency, by <!--v:ratio, 1% lost-->+0.25%<!--/v--> in Fig. 4.2. A tilt or an axial displacement of the focus adds a spatially varying phase to the Rabi frequency. A moving atom experiences this phase as a detuning, which broadens the line (Fig. 4.2, below).

Every effect is proportional to the square of the mismatch. If the beam is emitted by a single-mode fiber, the same squares determine the fraction of the light that is not coupled back into this fiber ([appendix](APPENDIX.md#misalignment-of-the-retroreflected-beam)). A single measurement therefore limits all four parameters. For 43 µm this fraction is 1% for a lateral displacement of <!--v:distance-->4.3 µm<!--/v-->, a tilt of <!--v:angle-->0.7 mrad<!--/v-->, a relative waist difference of 10% or an axial distance of the foci of <!--v:focus-->1.2 mm<!--/v-->.

## Diffraction at the modulator aperture

The 3 mm bore of the modulator clips the beam. The focus becomes a diffraction pattern with weak rings (Fig. 4.1b). For a radius of 2 mm before the bore its central intensity is <!--v:clipped peak-->91%<!--/v--> of that of a Gaussian beam with the same power and radius. The next campaign filters the beam with a single-mode fiber, whose fundamental mode is not exactly Gaussian either. It contains a [higher-order Laguerre-Gaussian component](APPENDIX.md#mode-of-a-single-mode-fiber) with <!--v:ring of a fiber-->6%<!--/v--> of the field amplitude.

## Detected length along the beam

The Rayleigh length of a Gaussian beam with a waist of 43 µm is 5.8 mm. The detected length extends over 3.4 mm on each side of the focus (Fig. 4.1c), where the light shift decreases by up to 25%. The model therefore has to include the average over this length. A beam with the beam quality factor M² diverges M² times faster, which is equivalent to a longer detected length.

## Bias of the polarizability

An analysis that assumes equal Gaussian beams and atoms in the focal plane only underestimates the polarizability (Fig. 4.1d). The aperture dominates the bias of the line-shape analysis, and the detected length dominates that of the line-center analysis. The retroreflected beam changes the result by at most 4% if each type of mismatch causes a loss of 1%. An error of 10% in the detected length still changes the result by up to 2%. A line-shape analysis therefore requires a spatially filtered beam and a measured beam profile.

## Reproducing the results

```bash
python chapters/04_beams/run.py          # figure and numbers, half a minute
python chapters/04_beams/checks.py       # checks, seconds
python chapters/04_beams/run.py lines    # lines of imperfect beams on every trajectory, five minutes on five processors
```
