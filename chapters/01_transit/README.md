# 1. Transit-time broadening

An atom of the vapor at 130 °C crosses a beam with a waist of 43 µm in <!--v:time to cross two radii-->0.3 µs<!--/v-->. This finite interaction time alone results in a line with a width of <!--v:width without decay-->1.44 MHz<!--/v--> and the shape exp(−|ν|/b). Together with the decay of the upper level the linewidth is <!--v:width with decay-->5.08 MHz<!--/v-->.

This chapter considers thermal atoms on straight trajectories through a Gaussian beam. The next four chapters add the light shift, saturation and optical pumping, imperfect beams, and finally collisions and laser noise.

<p align="center">
  <img src="images/transit.png" width="100%" alt="Trajectories of three atoms through the beam, their spectra, the line of the vapor, and its width against the waist">
</p>

**Fig. 1.1. Line shape from atomic trajectories.** *(a) Three atoms cross the focus. The dashed circle has the radius of the waist. (b) Their spectra without decay. Atom 2 is fast, atom 3 is slow. (c) Line of the thermal vapor, normalized to the same height. (d) Full width at half maximum. Circles: numerical sum over the atoms. Lines: closed-form expression.*

## Excitation spectrum of a single atom

Two photons of the same frequency, one from each beam, excite the atom from 5S to 6S. The Doppler effect shifts one photon to higher and the other to lower frequency by the same amount. Their sum is therefore independent of the velocity, and the remaining broadening results from the finite time that the atom spends in the beam.

An atom with the speed $v$ on a trajectory at the distance $r$ from the axis experiences the intensity

$$ u(t) = \exp\left( - 2 \frac{r^2 + v^2 t^2}{w_0^2} \right) $$

relative to the center of the focus. The amplitude of the two-photon excitation follows this intensity. In the weak-field limit the spectrum of the atom is the squared Fourier transform of $u(t)$:

$$ P(\nu) \propto \frac{1}{v^2} \exp\left( - \frac{4 r^2}{w_0^2} \right) \exp\left( - \frac{\pi^2 w_0^2 \nu^2}{v^2} \right) . $$

A slow atom has a narrow and high spectrum, a fast atom a broad and low one (Fig. 1.1b). In all chapters the detuning $\nu$ refers to the sum of the two photon frequencies.

## Average over the thermal vapor

The number of atoms that cross the beam with the speed $v$ is proportional to $v^2 \exp(-v^2/v_p^2)$. The most probable speed is $v_p = \sqrt{2 k_B T / m}$, which is <!--v:most probable speed-->281 m/s<!--/v--> for ⁸⁵Rb at 130 °C. Slow atoms have the highest spectra but cross the beam less frequently. The two dependences on the speed cancel, and the average has a closed form ([appendix](APPENDIX.md), [Biraben et al. 1979](https://doi.org/10.1051/jphys:01979004005044500)):

$$ L(\nu) \propto \exp\left( - \frac{|\nu|}{b} \right) , \qquad b = \frac{v_p}{2 \pi w_0} . $$

For 43 µm and 130 °C the transit rate $b$ is <!--v:b-->1.04 MHz<!--/v-->.

## Natural width of the 6S level

The lifetime of 6S is <!--v:lifetime of 6S-->45.6 ns<!--/v-->, which corresponds to a natural width Γ of <!--v:natural width-->3.49 MHz<!--/v-->. Most atoms decay while they are still in the beam, so the calculation includes the decay on every trajectory. In the weak-field limit the result is also known in closed form. The Fourier transform of the line is

$$ \tilde L(t) = \frac{\exp(-\pi \Gamma |t|)}{1 + (2 \pi b t)^2} . $$

The linewidth depends on the waist and on the temperature only through $b$. At 70 °C it is <!--v:width at 70 °C-->4.93 MHz<!--/v-->, and with a waist of 22 µm it is <!--v:width at 22 µm-->6.9 MHz<!--/v--> (Fig. 1.1d). The line therefore determines the ratio of thermal speed and waist, once the other broadening mechanisms are known (chapter 15).

## Calculating the line from a single-atom table

In a Gaussian beam the intensity on every trajectory is proportional to that on the trajectory through the center. A single table of [one atom on the axis](../../rb5s6s/atom.py) therefore yields the line for every waist, temperature and power. The [line of the vapor](../../rb5s6s/vapor.py) is a weighted sum over this table.

The result agrees with the closed-form line within 9 × 10⁻⁷ of its height, and its area with the closed-form value within 3 × 10⁻⁷. A thermal speed with an error of a factor √2 would cause a deviation of 8%.

## Reproducing the results

```bash
python chapters/01_transit/run.py      # figure and numbers
python chapters/01_transit/checks.py   # checks
```

Both commands take several seconds. The first run on a computer calculates the table, which takes about two minutes on five processors.
