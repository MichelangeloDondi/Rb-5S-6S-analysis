# 4. Beams

**Question.** Which properties of real beams change the line, and how much?

**Answer.** The shape of the line depends on the profile of the beam much more than its center does. In 2025 an aperture cut the edge of the beam. An analysis of the shape that takes this beam as Gaussian finds a polarizability that is <!--v:clipped, shape, whole-->47%<!--/v--> too low. The usual analysis is <!--v:clipped, usual, whole-->6%<!--/v--> too low. The length of the beam that the detector sees matters as well, with <!--v:length, shape, whole-->16%<!--/v--> and <!--v:length, usual, whole-->9%<!--/v-->.

**Adds.** A returning beam that differs from the forward one, a beam cut by an aperture, and the length of the beam that the detector sees.

**Leaves out.** Collisions and laser noise (chapter 5), the modulator (6), the background of the line (7).

<p align="center">
  <img src="images/beams.png" width="100%" alt="Shift over coupling for unequal beams, profile of a clipped beam, intensity along the axis, and errors of the polarizability">
</p>

**Fig. 4.1. Real beams.** *(a) Light shift over coupling above its smallest value, against the angle between the polarizations, the distance of the axes, the difference of the widths and that of the powers. (b) Focus of a beam cut by the 3 mm bore of the modulator (blue) and of a Gaussian beam with the same radius (gray). (c) The same along the axis. Shaded: length that the detector sees. (d) Error of the polarizability if the analysis ignores one property of the beams, as in the table below.*

## The returning beam

The light shift at a point follows the sum of the two intensities. The coupling needs one photon from each beam, so it follows the product of their fields. With the angle $\theta$ between the two polarizations the ratio at every point is

$$ \frac{S}{\Omega} = \frac{|\Delta\alpha|}{2 T} \frac{I_1 + I_2}{2 \sqrt{I_1 I_2} \cos\theta} . $$

It is smallest where the two intensities are equal and the polarizations parallel. Every difference between the beams raises it, and a small difference enters only with its square. For Gaussian beams, with every place weighted by its signal, an axis displaced by 0.2 waists adds <!--v:offset 0.2-->+1.0%<!--/v--> ([appendix](APPENDIX.md)). A beam that is 10% wider adds <!--v:width 10%-->+0.23%<!--/v-->, and a polarization turned by 5° adds <!--v:angle 5°-->+0.38%<!--/v-->. The 6% lower power assumed for 2025 adds only <!--v:power 0.94-->+0.05%<!--/v-->.

If the returning beam is tilted, the two Doppler shifts no longer cancel. A tilt of 1 mrad adds a symmetric width of 0.47 MHz.

## The aperture

The beam passes a modulator with a bore of 3 mm. Its edge is cut off, and the focus becomes a diffraction pattern with weak rings (Fig. 4.1b). For the same power and the same radius at 1/e² its center is less bright. It has <!--v:clipped peak-->91%<!--/v--> of the intensity of a Gaussian beam if the radius before the bore is 2 mm, and 86% for 4 mm. A wide beam cannot be focused below 41 µm in this setup. The next campaign cleans the beam with a fiber, and a camera measures its profile.

## The length

A Gaussian beam with a waist of 43 µm keeps its focus over a Rayleigh length of 5.8 mm. The detector sees 3.4 mm on each side of the focus. At the ends of this length the light shift is 25% lower. The mean over the length must be part of the model. A beam of the quality M² opens M² times faster, which acts like a longer detected length.

## The polarizability

The table shows what each property does if an analysis takes the beams as equal, Gaussian and seen only at the focus. A returning beam 10% wider also has a lower intensity, which every analysis takes for a smaller polarizability.

| ignored property | (a) usual | (b) shape | (c) joint |
|:--|--:|--:|--:|
| length of 3.4 mm on each side | <!--v:length, usual-->−8.7%<!--/v--> | <!--v:length, shape-->−16.2%<!--/v--> | <!--v:length, joint-->−12.6%<!--/v--> |
| aperture of the modulator | <!--v:clipped, usual-->−6.0%<!--/v--> | <!--v:clipped, shape-->−47.3%<!--/v--> | <!--v:clipped, joint-->−25.9%<!--/v--> |
| return displaced by 0.2 waists | <!--v:offset, usual-->−1.3%<!--/v--> | <!--v:offset, shape-->−4.8%<!--/v--> | <!--v:offset, joint-->−3.1%<!--/v--> |
| return 10% wider | <!--v:wider, usual-->−8.5%<!--/v--> | <!--v:wider, shape-->−21.3%<!--/v--> | <!--v:wider, joint-->−15.3%<!--/v--> |
| nothing, statistical error | <!--v:error, usual-->3.1%<!--/v--> | <!--v:error, shape-->2.9%<!--/v--> | <!--v:error, joint-->2.1%<!--/v--> |

An error of 10% in the length still costs <!--v:shorter, usual-->−1.5%<!--/v-->, <!--v:shorter, shape-->−2.0%<!--/v--> and <!--v:shorter, joint-->−1.7%<!--/v-->. An analysis of the shape therefore begins with a clean beam and a measured profile. The usual analysis depends less on both.

## How to repeat

```bash
python chapters/04_beams/run.py          # figure and numbers, half a minute
python chapters/04_beams/checks.py       # checks, seconds
python chapters/04_beams/run.py lines    # the lines of the imperfect beams, ten minutes on five processors
```
