# 7. Background

Two photons from the same beam make a background that is <!--v:width of the background-->942 MHz<!--/v--> wide and only <!--v:height of the background-->0.4%<!--/v--> as high as the line. Its area is half of that of the line, and every mismatch of the two beams makes it larger. The background therefore measures how well the beams match.

The few atoms that hardly move along the beam are in a standing wave. They change the line by only one part in a thousand, but an analysis of the shape that ignores them is wrong by <!--v:slow, shape-->+22.7%<!--/v-->.

<p align="center">
  <img src="images/background.png" width="100%" alt="The four components with their background, shift over coupling against the excess of the background, atoms in the standing wave, and their change of the line">
</p>

**Fig. 7.1. Background and standing wave.** *(a) The four components at 130 °C on a logarithmic scale. (b) Light shift over coupling against the excess R of the background, for beams that differ in place, size or polarization. (c) Standing wave, with the paths of two atoms during their time in the beam. (d) Change of the line by the slow atoms at 225 mW, in thousandths of the height.*

## Pairs from one beam

The drive follows the square of the total field, $(E_1 + E_2)^2 = 2 E_1 E_2 + E_1^2 + E_2^2$. The first term takes one photon from each beam and gives the narrow line. In the other two both photons come from the same beam. Their Doppler shifts add up, so an atom with the speed $v_z$ along the beam is resonant at the distance $2 v_z / \lambda$. The thermal gas makes this a Gaussian of <!--v:width of the background-->942 MHz<!--/v-->.

The narrow term has twice the amplitude of each of the others. For a weak drive the area of the background over that of the line is

$$ \frac{\int (I_1^2 + I_2^2) dA}{4 \int I_1 I_2 \cos^2\theta dA} = \frac{1}{2} (1 + R) , $$

with $R = 0$ for equal beams and parallel polarizations.

## The background measures the mismatch

Chapter 4 showed that every mismatch raises the light shift over the coupling. The same integrals appear here, since the mean of $(S/\Omega)^2$ over the line is $1 + R/2$ times its smallest value. An excess $R$ thus means that the ratio is too large by $R/4$ if the beams differ in power, size or place. If their polarizations differ, the coupling is weaker everywhere and the ratio is too large by $R/2$.

A displacement by 0.2 waists gives $R$ = <!--v:excess for 0.2 waists-->4.1%<!--/v--> and raises the ratio by 1.0%. A sweep over a few GHz shows the background and gives $R$. It cannot show an elliptical polarization that both beams share, and an angle or a focus out of place only in part.

## The standing wave

The two beams form a standing wave with a period of 0.5 µm. An atom crosses many periods while it is in the light, and only their mean matters. The atoms slower than <!--v:slow speed-->1.6 m/s<!--/v--> along the beam do not complete one period. They are <!--v:share of slow atoms-->0.7%<!--/v--> of all. Where the wave is bright, light shift and excitation are both large, so their signal is shifted more than the mean.

The Bloch equations with the moving standing wave give the change of the line in Fig. 7.1d.

Behind the [modulator](../06_modulator/README.md) the light of one beam drives an atom with $2 v_z / \lambda$ close to a multiple of the modulator frequency in a neighboring copy. Such an atom meets two copies at once and saturates earlier. All copies lose <!--v:two copies, 43 µm-->0.03%<!--/v--> of their height at 225 mW, and <!--v:two copies, 25 µm-->0.13%<!--/v--> for a focus of 25 µm.

## Polarization

The transition connects two levels without angular momentum, so the two photons must have opposite spin or the same linear polarization. Beams with parallel linear polarizations give the line and the background. With crossed linear polarizations the line vanishes and the background stays. Two beams with the same circular polarization give no signal at all, which is a test for every other source of light.

## Effect on the polarizability

A straight line under every sweep takes up the background, which then does not change the result. The change of the line by the slow atoms looks like a larger light shift. An analysis that ignores them is wrong by <!--v:slow, shape-->+22.7%<!--/v--> for the shape, by <!--v:slow, joint-->+13.0%<!--/v--> for the joint fit and by <!--v:slow, usual-->+1.0%<!--/v--> for the center.

## How to repeat

```bash
python chapters/07_background/run.py         # figure and numbers, half a minute
python chapters/07_background/checks.py      # checks, one minute
python -m rb5s6s.background                  # the table of the slow atoms, a quarter of an hour on five processors
```
