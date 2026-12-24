# 1. Transit

**Question.** How wide is the line of atoms that fly through a focused beam?

**Answer.** An atom of the vapor at 130 °C crosses a beam with a waist of 43 µm in <!--v:time to cross two radii-->0.3 µs<!--/v-->. This short time alone makes a line <!--v:width without decay-->1.44 MHz<!--/v--> wide with the shape exp(−|ν|/b). Together with the decay of the upper level the line is <!--v:width with decay-->5.08 MHz<!--/v--> wide.

**Adds.** Thermal atoms on straight paths through a Gaussian beam, and the decay of the upper level.

**Leaves out.** The light shift (chapter 2), a strong drive (3), the real beams (4), collisions and laser noise (5).

<p align="center">
  <img src="images/transit.png" width="100%" alt="Paths of three atoms through the beam, their spectra, the line of all atoms, and its width against the waist">
</p>

**Fig. 1.1. From the atoms to the line.** *(a) Three atoms cross the focus. The dashed circle has the radius of the waist. (b) Their spectra without decay. Atom 2 is fast, atom 3 is slow. (c) The line of all atoms, scaled to the same height. (d) Full width at half maximum. Circles: calculation atom by atom. Lines: closed formula.*

## One atom

Two photons of the same frequency, one from each beam, lift the atom from 5S to 6S. The atom sees one of them shifted up and the other shifted down by the Doppler effect. Their sum does not depend on the speed. What remains is the time that the atom spends in the light.

An atom with the speed $v$ on a path at the distance $r$ from the axis sees the intensity

$$ u(t) = \exp\left( - 2 \frac{r^2 + v^2 t^2}{w_0^2} \right) $$

relative to the center of the focus. The two-photon excitation follows this intensity. For a weak drive the spectrum of the atom is the squared Fourier transform of $u(t)$:

$$ P(\nu) \propto \frac{1}{v^2} \exp\left( - \frac{4 r^2}{w_0^2} \right) \exp\left( - \frac{\pi^2 w_0^2 \nu^2}{v^2} \right) . $$

A slow atom has a narrow and high spectrum, a fast atom a wide and low one (Fig. 1.1b). Here $\nu$ is the detuning of the sum of the two photons, as in all chapters.

## All atoms

The number of atoms that cross the beam with the speed $v$ is proportional to $v^2 \exp(-v^2/v_p^2)$. The most probable speed is $v_p = \sqrt{2 k_B T / m}$, which is <!--v:most probable speed-->281 m/s<!--/v--> for ⁸⁵Rb at 130 °C. Slow atoms have the highest spectra but cross the beam rarely. The two factors cancel, and the sum has a closed form ([appendix](APPENDIX.md), [Biraben et al. 1979](https://doi.org/10.1051/jphys:01979004005044500)):

$$ L(\nu) \propto \exp\left( - \frac{|\nu|}{b} \right) , \qquad b = \frac{v_p}{2 \pi w_0} . $$

For 43 µm and 130 °C the transit rate $b$ is <!--v:b-->1.04 MHz<!--/v-->.

## The decay of the upper level

The level 6S lives for <!--v:lifetime of 6S-->45.6 ns<!--/v-->, which gives the natural width Γ of <!--v:natural width-->3.49 MHz<!--/v-->. Most atoms decay while they are still in the beam, so the calculation follows every atom together with its decay. For a weak drive the result is also known in closed form. The Fourier transform of the line is

$$ \tilde L(t) = \frac{\exp(-\pi \Gamma |t|)}{1 + (2 \pi b t)^2} . $$

The width of the line depends on the waist and on the temperature only through $b$. At 70 °C it is <!--v:width at 70 °C-->4.93 MHz<!--/v-->, and with a waist of 22 µm it is <!--v:width at 22 µm-->6.9 MHz<!--/v--> (Fig. 1.1d). The line therefore measures the ratio of speed and waist, once the other broadenings are known (chapter 15).

## How it is calculated

In a Gaussian beam every path is a weaker copy of the path through the center. One table of [one atom on the axis](../../rb5s6s/atom.py) therefore gives the line for every waist, temperature and power. The [line of the vapor](../../rb5s6s/vapor.py) is a sum over this table.

| check | result |
|:--|--:|
| largest difference from the closed line, over its height | 9 × 10⁻⁷ |
| area of the line against its closed value | 3 × 10⁻⁷ |

With a speed that is wrong by √2 the first difference would be 8%.

## How to repeat

```bash
python chapters/01_transit/run.py      # figure and numbers
python chapters/01_transit/checks.py   # checks
```

Both take a few seconds. The first run on a computer calculates the table, which takes about two minutes on five processors.
