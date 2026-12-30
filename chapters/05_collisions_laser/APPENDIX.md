# Appendix 5. Radiation trapping

## Mean free path of the fluorescence photons

An atom in 6S decays through 5P<sub>1/2</sub> or 5P<sub>3/2</sub>. It emits an infrared photon at 1324 or 1367 nm, followed by a photon at 795 or 780 nm. At 130 °C the density of ⁸⁵Rb atoms in F = 3 is 1.5 × 10¹³ per cm³. With the Doppler width of 0.6 GHz the shortest mean free path of the second photon is 24 µm, less than the waist of the beam. At 100 °C it is 0.14 mm, and at 70 °C 1.1 mm.

The function `follow` of [`trapped.py`](../../rb5s6s/trapped.py) is a Monte Carlo simulation of the photons emitted from the beam into the vapor. It includes

- both D lines with their hyperfine structure, the Doppler effect and the natural width,
- both isotopes in all four ground levels with their thermal populations,
- the frequency change at every absorption and emission,
- the motion of the atoms during 46 ns in 6S and 27 ns in 5P.

The polarization of the light and the collisions of the excited atoms are neglected.

## Shelving and optical pumping by trapped radiation

An atom in the driven level F = 3 that absorbs such a photon is shelved in 5P for 27 ns. Four of five of these atoms return to F = 3. The others decay to F = 2 and do not contribute to the line for the remainder of the transit.

Atoms in F = 2 absorb photons as well, and some of them are transferred to F = 3. Close to the beam this gain is smaller than the loss (Fig. A5.1a).

<p align="center">
  <img src="images/trapped_light.png" width="100%" alt="Atoms shelved, removed and added against the distance from the axis, change of the line at three temperatures, and loss of height against the temperature">
</p>

**Fig. A5.1. Effect of radiation trapping on the line.** *(a) Atoms that the trapped radiation shelves in 5P, removes from the driven level and adds to it at 130 °C, relative to the density of the excitations on the axis, for a waist of 43 µm. Points: Monte Carlo simulation. Lines: sums of five Gaussians. Dashed: excitations by the beam, not to scale. (b) Change of the line at 225 mW. (c) Loss of height at 225 mW against the temperature.*

## Stimulated emission on the infrared transitions

The vapor contains no ground-level atoms that absorb the infrared photon. The photon interacts only with other excited atoms, and the population of 6S exceeds that of every level of 5P. Stimulated emission therefore exceeds absorption, and 6S decays faster. At the distance $r$ from the axis the rate per atom is

$$ W(r) = \frac{\lambda^2}{8 \pi} A^2 \int \phi(\nu)^2 d\nu \int \frac{n_{6S}(r')}{4 | r - r' |} d^2 r' , $$

with the spontaneous rate $A$ of this transition and its Doppler profile $\phi$. The second integral extends over the cross section of the beam and applies to isotropic radiation. On the axis the stimulated decays amount to <!--v:infrared, 43 µm-->3.0%<!--/v--> of the spontaneous ones at 130 °C and 43 µm, and to <!--v:infrared, 25 µm-->2.7%<!--/v--> at 110 °C and 25 µm.

## Change of the line

All these rates are proportional to the signal itself. An atom at the distance $r$ is shelved, for example, at the rate

$$ \Lambda(r, \nu) = v_p w L(\nu) G(r) , $$

with the most probable speed $v_p$ and the waist $w$. The line $L(\nu)$ is given here in the unit of the program: a vapor with $n$ atoms per unit volume undergoes $n L v_p w$ excitations per second and per unit length of the beam. $G(r)$ is the quantity of Fig. A5.1a per excitation and unit area. The rates enter the equations of chapter 3.

At 130 °C and 225 mW the line loses <!--v:height lost at 130 °C-->4.5%<!--/v--> of its height, nearly as much as by saturation. Almost half of this reduction is due to shelving, and one quarter to the stimulated infrared emission. For a waist of 25 µm the reduction is <!--v:height lost, 25 µm-->2.7%<!--/v--> at 110 °C and <!--v:height lost, 25 µm, 95 °C-->1.1%<!--/v--> at 95 °C. The effect increases with the square of the power, as the saturation does. In contrast to the saturation it also increases with the density. A temperature series therefore separates the two.

## Gain along the beam axis

Infrared light emitted along the beam propagates through the column of excited atoms over a long distance. On the axis its gain per unit length is

$$ g = \frac{\lambda^2}{8 \pi} A \left( n_{6S} - \frac{g_{6S}}{g_{5P}} n_{5P} \right) \phi(\nu) . $$

At 130 °C and 225 mW 3.5% of the driven atoms on the axis are in 6S. The gain is then 12 cm⁻¹, and its integral along the focus is 13. A plane wave along the axis would be amplified by $e^{13}$. However, the radius of the column is only 40 µm, and diffraction spreads light of 1367 nm out of it within several millimeters. The field $E$ of the light obeys

$$ \frac{\partial E}{\partial z} = \frac{i}{2k} \nabla_\perp^2 E + \frac{g(r, z)}{2} E . $$

According to this equation the mode with the highest gain is amplified by a factor of only 320. The spontaneous emission into this mode then causes at most 0.2% of the decays of 6S. For a waist of 25 µm the exponent is 22 and the amplification $4 \times 10^5$, and these decays are three times as frequent as the spontaneous ones. Continuous infrared emission of this kind has been [observed](https://doi.org/10.1063/1.92681) in optically pumped vapors of rubidium and cesium (Sharma et al. 1981). The line model does not contain this amplification. An experiment should remain below an exponent of 8, where its effect is at most one or two parts in a thousand.

## Scattering of the detected fluorescence

<p align="center">
  <img src="images/detected.png" width="100%" alt="Exponent of the infrared gain against the temperature, distance along the beam from which photons appear to originate, and detection efficiency along the beam">
</p>

**Fig. A5.2. Infrared gain and detection efficiency along the beam.** *(a) Exponent of the gain at 1367 nm at 225 mW. The dashed line is the limit adopted here. (b) Fraction of the detected photons whose last emission lies within a given distance along the beam. (c) Detection efficiency against the position along the beam. Gray: vapor without scattering.*

The detector counts photons at 795 nm. In the experiment of 2025 the beam passed 2 mm below the wall of the cell. At 110 °C a photon is absorbed 50 times on average before it leaves the cell on this side. The function `leave` of [`window.py`](../../rb5s6s/window.py) simulates this process. The lens images the position of the last emission, which is displaced along the beam (Fig. A5.2b). The detector therefore loses some light from the central region and receives some from beyond its ends (Fig. A5.2c). Between 90 and 130 °C this effect depends only weakly on the temperature. The infrared fluorescence is unaffected, since the vapor does not absorb it.

## Verifying the calculation

- A [second program](second_program/README.md) was written from a description of the problem alone. It yields the same net loss of atoms within 2%, the statistical uncertainty of this comparison.
- The equations of chapter 3 with all rates on every trajectory agree with the tables within 0.3% at 225 mW.
- The calculated effect is assumed to be accurate to 20%. This uncertainty covers the vapor density, the polarization of the light, the first-order approximation and the collisional transfer of the 5P excitation to other atoms.
