# Appendix of chapter 5

## The path of a photon

An atom that decays from 6S goes through 5P<sub>1/2</sub> or 5P<sub>3/2</sub> and emits a photon at 795 or 780 nm. At 130 °C the vapor holds 1.5 × 10¹³ atoms of ⁸⁵Rb in F = 3 per cm³. With the Doppler width of 0.6 GHz the shortest mean path of a photon is 24 µm, less than the waist of the beam. At 100 °C it is 0.14 mm, and at 70 °C 1.1 mm. In the calculation a photon from the beam is absorbed and emitted many times before it has moved 1.5 mm away.

## What it does to the atoms

Every absorption gives an atom a new chance to choose its ground level. Three quarters of the photons from the beam belong to F = 3 and meet atoms in F = 3 first. Near the beam more atoms leave this level than come back. Farther away the light has lost its preference, and gains and losses are equal.

The function `follow` of [`trapped.py`](../../rb5s6s/trapped.py) sends photons from the beam through the vapor. It takes into account

- both D lines with their hyperfine structure, the Doppler effect and the natural width,
- both isotopes in all four ground levels with their thermal populations,
- the shift of the frequency at every absorption and emission,
- the motion of the atoms during 46 ns in 6S and 27 ns in 5P.

The polarization of the light and collisions of the excited atoms are left out. Figure A5.1a shows the result.

<p align="center">
  <img src="images/trapped_light.png" width="100%" alt="Atoms lost against the distance from the axis for three temperatures, change of the line, height lost and infrared gain against the temperature">
</p>

**Fig. A5.1. A vapor that absorbs its own light.** *(a) Net loss of the driven level over the density of the excitations on the axis, for a waist of 43 µm. Points: photons followed one by one. Lines: sum of five Gaussians. Dashed: excitations by the beam, not to scale. (b) Change of the line at 225 mW. (c) Height lost at 225 mW against the temperature. (d) Exponent of the gain at 1367 nm along the focus. The dashed line is the limit used here.*

## What it does to the line

An atom at the distance $r$ leaves the driven level at the rate

$$ \Lambda(r, \nu) = v_p w L(\nu) G(r) , $$

with the most probable speed $v_p$ and the waist $w$. The line $L(\nu)$ is counted here in the unit of the program: a vapor of $n$ atoms in each volume makes $n L v_p w$ excitations per second in each length of the beam. $G(r)$ is the net loss of Fig. A5.1a for each excitation and area. This loss enters the equations of chapter 3. It is small, so the program uses the first order. The relative loss is largest at the top of the line, as for the saturation.

At 130 °C and 225 mW the line loses 1.1% of its height. This is a fifth of the loss by the saturation. Both grow with the square of the power. The trapped light also follows the density, which the saturation does not.

## Checks

- A [second program](second_program/README.md), written from a description of the problem alone, gives the same loss within 2%, the statistical error of this comparison.
- The equations of chapter 3 with the loss on every path agree with the table within 1% at 225 mW and within 5% at 75 mW, where the effect is seven times smaller.
- The calculated effect is trusted to 20%. This covers the density of the vapor, the polarization of the light and the first order.

## The infrared gain

6S lives for 46 ns and 5P for 27 ns. On average more atoms stand in 6S than in each level of 5P<sub>3/2</sub>, and light at 1367 nm is amplified. On the axis the gain for each length is

$$ g = \frac{\lambda^2}{8 \pi} A \left( n_{6S} - \frac{g_{6S}}{g_{5P}} n_{5P} \right) \phi(\nu) , $$

with the rate $A$ of the decay to 5P<sub>3/2</sub> and the Doppler profile $\phi$. At 130 °C and 225 mW 3.5% of the driven atoms are in 6S on the axis. The gain is then 12 for each cm, and its integral along the focus is 13.

The excited atoms form a thin pencil. A plane wave along its axis would grow by $e^{13}$. But the pencil has a radius of only 40 µm, and light of 1367 nm spreads out of it within a few millimeters. The field $E$ of the light follows

$$ \frac{\partial E}{\partial z} = \frac{i}{2k} \nabla_\perp^2 E + \frac{g(r, z)}{2} E . $$

With this equation the best beam grows only by a factor of 320. The spontaneous light that enters this beam then causes at most 0.2% of the decays of 6S. For a focus of 25 µm the exponent is 22, the factor $4 \times 10^5$, and the stimulated decays are three times as many as the spontaneous ones. Continuous infrared emission of this kind has been [seen](https://doi.org/10.1063/1.92681) in optically pumped vapors of rubidium and cesium (Sharma et al. 1981). The program of the line does not contain it. An experiment should stay below an exponent of 8, where the effect is a thousandth or two at most.
