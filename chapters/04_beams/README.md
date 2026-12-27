# 4. Beams

The shape of the line depends on the profile of the beam much more than its center does. An aperture cut the beam of 2025. An analysis of the shape that takes this beam as Gaussian finds a polarizability that is <!--v:clipped, shape, whole-->47%<!--/v--> too low, and the usual analysis one that is <!--v:clipped, usual, whole-->6%<!--/v--> too low.

This chapter treats three properties of real beams: a returning beam that differs from the forward one, a beam cut by an aperture, and the length of the beam that the detector sees.

<p align="center">
  <img src="images/beams.png" width="100%" alt="Shift over coupling for unequal beams, profile of a clipped beam, intensity along the axis, and errors of the polarizability">
</p>

**Fig. 4.1. Real beams.** *(a) Light shift over coupling above its smallest value, against differences of the beams. (b) Focus of a beam cut by the 3 mm bore of the modulator (blue) and of a Gaussian beam with the same radius (gray). (c) The same along the axis. Shaded: detected length. (d) Error of the polarizability if the analysis ignores one property.*

## The returning beam

The light shift at a point follows the sum of the two intensities. The coupling needs one photon from each beam, so it follows the product of their fields. With the angle $\theta$ between the two polarizations the ratio is

$$ \frac{S}{\Omega} = \frac{|\Delta\alpha|}{2 T} \frac{I_1 + I_2}{2 \sqrt{I_1 I_2} \cos\theta} . $$

It is smallest for equal intensities and parallel polarizations. A polarization turned by 5° adds <!--v:angle 5°-->+0.38%<!--/v-->, and the 6% lower power assumed for 2025 only <!--v:power 0.94-->+0.05%<!--/v-->.

<p align="center">
  <img src="images/returning_beam.png" width="100%" alt="Two beams that differ in distance, angle, width and place of the focus, and the change of the line by each of them">
</p>

**Fig. 4.2. Four ways to miss the forward beam.** *Above: forward beam (blue) and returning beam (orange) near the focus, with large differences. Below: change of the line at 225 mW if 1% of the light is lost by each. Line: the model. Points: path by path, from the fields of both beams.*

A distance between the axes or different widths give the two beams different intensities. This raises the light shift over the coupling, by <!--v:ratio, 1% lost-->+0.25%<!--/v--> in the figure. An angle or a displaced focus gives the coupling a phase that changes across the beam. A flying atom sees it as a detuning, and the line becomes broader.

Every effect goes with the square of the difference. If the beam comes from a fiber, the same squares give the share of the light that does not return into it ([appendix](APPENDIX.md#four-ways-to-miss-the-forward-beam)). One measurement limits all four. For 43 µm it is 1% for axes <!--v:distance-->4.3 µm<!--/v--> apart, an angle of <!--v:angle-->0.7 mrad<!--/v-->, widths that differ by 10% or foci <!--v:focus-->1.2 mm<!--/v--> apart.

## The aperture

The 3 mm bore of the modulator cuts off the edge of the beam. The focus becomes a diffraction pattern with weak rings (Fig. 4.1b). Its center has <!--v:clipped peak-->91%<!--/v--> of the intensity of a Gaussian beam with the same power and radius, for a radius of 2 mm before the bore. The next campaign cleans the beam with a fiber, whose beam is not exactly Gaussian either. It contains <!--v:ring of a fiber-->6%<!--/v--> of a [ring mode](APPENDIX.md#the-beam-of-a-fiber).

## The length

A Gaussian beam with a waist of 43 µm keeps its focus over a Rayleigh length of 5.8 mm. The detector sees 3.4 mm on each side of the focus, where the light shift has fallen by up to 25%. The mean over the length must be part of the model. A beam of the quality M² opens M² times faster, which acts like a longer detected length.

## Effect on the polarizability

An analysis that takes the beams as equal, Gaussian and seen only at the focus finds a polarizability that is too small (Fig. 4.1d). For the shape the aperture matters most, and for the center the detected length. The returning beam changes the result by at most 4% if each mismatch loses 1% of its light. An error of 10% in the length still changes the result by up to 2%. An analysis of the shape therefore needs a clean beam and a measured profile.

## How to repeat

```bash
python chapters/04_beams/run.py          # figure and numbers, half a minute
python chapters/04_beams/checks.py       # checks, seconds
python chapters/04_beams/run.py lines    # the lines of imperfect beams path by path, five minutes on five processors
```
