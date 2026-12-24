# 7. Background

**Question.** What do two photons from the same beam do?

**Answer.** They make a background that is <!--v:width of the background-->942 MHz<!--/v--> wide and only <!--v:height of the background-->0.4%<!--/v--> as high as the line. Its area is half of that of the line, and every mismatch of the two beams makes it larger. The background therefore measures how well the beams match. The few atoms that hardly move along the beam are in a standing wave. They change the line by only one part in a thousand, but an analysis of the shape that ignores them is wrong by <!--v:slow, shape-->+22.7%<!--/v-->.

**Adds.** The Doppler background of the four components, the standing wave, and the polarization of the light.

**Leaves out.** Noise, detector and sweep (chapter 8).

<p align="center">
  <img src="images/background.png" width="100%" alt="The four components with their background, shift over coupling against the excess of the background, atoms in the standing wave, and their change of the line">
</p>

**Fig. 7.1. Background and standing wave.** *(a) The four components at 130 °C on a logarithmic scale. (b) Light shift over coupling against the excess R of the background, for beams that differ in place, size or polarization. (c) Intensity of the standing wave, with the paths of two atoms during their time in the beam. (d) Change of the line by the slow atoms at 225 mW, in thousandths of the height.*

## Pairs from one beam

The drive follows the square of the total field, $(E_1 + E_2)^2 = 2 E_1 E_2 + E_1^2 + E_2^2$. The first term takes one photon from each beam and gives the narrow line. In the other two both photons come from the same beam. Their Doppler shifts add up, so an atom with the speed $v_z$ along the beam is resonant at the distance $2 v_z / \lambda$. The thermal gas makes this a Gaussian of <!--v:width of the background-->942 MHz<!--/v-->.

The narrow term has twice the amplitude of each of the others. For a weak drive the area of the background over that of the line is

$$ \frac{\int (I_1^2 + I_2^2) dA}{4 \int I_1 I_2 \cos^2\theta dA} = \frac{1}{2} (1 + R) , $$

with $R = 0$ for equal beams and parallel polarizations.

## The background measures the mismatch

Chapter 4 showed that every mismatch raises the light shift over the coupling. The same integrals appear here, since the mean of $(S/\Omega)^2$ over the line is $1 + R/2$ times its smallest value. An excess $R$ thus means that the ratio is too large

- by $R/4$ if the beams differ in power, size or place,
- by $R/2$ if their polarizations differ, because then the coupling is weaker everywhere.

A displacement by 0.2 waists gives $R$ = <!--v:excess for 0.2 waists-->4.1%<!--/v--> and raises the ratio by 1.0%. A sweep over a few GHz shows the background and tells $R$. What it cannot show is an elliptical polarization that both beams share.

## The standing wave

The two beams form a standing wave with a period of 0.5 µm. An atom crosses many periods while it is in the light, and only their mean matters. The atoms slower than <!--v:slow speed-->1.6 m/s<!--/v--> along the beam do not complete one period. They are <!--v:share of slow atoms-->0.7%<!--/v--> of all. For them the narrow line and the background are one process. Where the wave is bright, light shift and excitation are both large, so their signal is shifted more than the mean.

The Bloch equations with the moving standing wave give the change of the line in Fig. 7.1d. For a weak drive without light shift the change vanishes.

## Polarization

| polarization of the two beams | narrow line | background |
|:--|:--|:--|
| linear, parallel | full | full |
| linear, crossed | none | full |
| circular | none | none |

The transition connects two levels without angular momentum, so the two photons must have opposite spin or the same linear polarization. Crossed beams show the background alone. Circular light is a test for every other signal.

## The polarizability

| analysis | background ignored | slow atoms ignored |
|:--|--:|--:|
| (a) usual | <!--v:background, usual-->−0.0%<!--/v--> | <!--v:slow, usual-->+1.0%<!--/v--> |
| (b) shape | <!--v:background, shape-->−0.0%<!--/v--> | <!--v:slow, shape-->+22.7%<!--/v--> |
| (c) joint | <!--v:background, joint-->−0.0%<!--/v--> | <!--v:slow, joint-->+13.0%<!--/v--> |

A straight line under every sweep takes up the background. The slow atoms are another matter. Their change of the line looks like a larger light shift, and the asymmetry of the line is itself only a few parts in a thousand. From here on every model of this repository contains them.

## How to repeat

```bash
python chapters/07_background/run.py         # figure and numbers, half a minute
python chapters/07_background/checks.py      # checks, one minute
python -m rb5s6s.background                  # the table of the slow atoms, ten minutes on six processors
```
