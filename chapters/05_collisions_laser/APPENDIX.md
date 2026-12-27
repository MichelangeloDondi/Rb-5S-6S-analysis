# Appendix of chapter 5

## The path of a photon

An atom that decays from 6S goes through 5P<sub>1/2</sub> or 5P<sub>3/2</sub>. It emits an infrared photon at 1324 or 1367 nm and then one at 795 or 780 nm. At 130 °C the vapor holds 1.5 × 10¹³ atoms of ⁸⁵Rb in F = 3 per cm³. With the Doppler width of 0.6 GHz the shortest mean path of the second photon is 24 µm, less than the waist of the beam. At 100 °C it is 0.14 mm, and at 70 °C 1.1 mm.

The function `follow` of [`trapped.py`](../../rb5s6s/trapped.py) sends photons from the beam through the vapor. It takes into account

- both D lines with their hyperfine structure, the Doppler effect and the natural width,
- both isotopes in all four ground levels with their thermal populations,
- the shift of the frequency at every absorption and emission,
- the motion of the atoms during 46 ns in 6S and 27 ns in 5P.

The polarization of the light and collisions of the excited atoms are left out.

## What it does to the atoms

An atom of the driven level F = 3 that absorbs such a photon is stored in 5P for 27 ns. Four of five of these atoms return to F = 3. The others end in F = 2 and are lost for the rest of the crossing.

Atoms of F = 2 absorb photons as well, and some of them are gained for F = 3. Close to the beam fewer atoms are gained than lost (Fig. A5.1a).

<p align="center">
  <img src="images/trapped_light.png" width="100%" alt="Atoms stored, lost and gained against the distance from the axis, change of the line at three temperatures, and height lost against the temperature">
</p>

**Fig. A5.1. A vapor that absorbs its own light.** *(a) Atoms that the trapped light stores, takes and gives at 130 °C, over the density of the excitations on the axis, for a waist of 43 µm. Points: photons followed one by one. Lines: sums of five Gaussians. Dashed: excitations by the beam, not to scale. (b) Change of the line at 225 mW. (c) Height lost at 225 mW against the temperature.*

## The infrared light

The infrared photon finds no atoms in the ground level that could absorb it. But it meets the other excited atoms, and more of them stand in 6S than in every level of 5P. It is therefore copied more often than it is absorbed (stimulated emission), and 6S decays faster. At the distance $r$ from the axis the rate for one atom is

$$ W(r) = \frac{\lambda^2}{8 \pi} A^2 \int \phi(\nu)^2 d\nu \int \frac{n_{6S}(r')}{4 | r - r' |} d^2 r' , $$

with the rate $A$ of the decay on this line and its Doppler profile $\phi$. The second integral runs over the cross section of the beam and holds for light from all directions. On the axis the stimulated decays are <!--v:infrared, 43 µm-->3.0%<!--/v--> of the spontaneous ones at 130 °C and 43 µm, and <!--v:infrared, 25 µm-->2.7%<!--/v--> at 110 °C and 25 µm.

## What it does to the line

All these rates grow with the signal itself. An atom at the distance $r$ is stored, for example, at the rate

$$ \Lambda(r, \nu) = v_p w L(\nu) G(r) , $$

with the most probable speed $v_p$ and the waist $w$. The line $L(\nu)$ is counted here in the unit of the program: a vapor of $n$ atoms in each volume makes $n L v_p w$ excitations per second in each length of the beam. $G(r)$ is the number of Fig. A5.1a for each excitation and area. The rates enter the equations of chapter 3.

At 130 °C and 225 mW the line loses <!--v:height lost at 130 °C-->4.5%<!--/v--> of its height, nearly as much as by the saturation. Almost half of this comes from the atoms that are only stored, and a quarter from the infrared light. For a focus of 25 µm the loss is <!--v:height lost, 25 µm-->2.7%<!--/v--> at 110 °C and <!--v:height lost, 25 µm, 95 °C-->1.1%<!--/v--> at 95 °C. The effect grows with the square of the power, as the saturation does. It also follows the density, which the saturation does not. A series of temperatures therefore separates the two.

## The gain along the beam

Light along the beam stays in the thin pencil of excited atoms for a long way. On the axis its gain for each length is

$$ g = \frac{\lambda^2}{8 \pi} A \left( n_{6S} - \frac{g_{6S}}{g_{5P}} n_{5P} \right) \phi(\nu) . $$

At 130 °C and 225 mW 3.5% of the driven atoms are in 6S on the axis. The gain is then 12 for each cm, and its integral along the focus is 13. A plane wave along the axis would grow by $e^{13}$. But the pencil has a radius of only 40 µm, and light of 1367 nm spreads out of it within a few millimeters. The field $E$ of the light follows

$$ \frac{\partial E}{\partial z} = \frac{i}{2k} \nabla_\perp^2 E + \frac{g(r, z)}{2} E . $$

With this equation the best beam grows only by a factor of 320. The spontaneous light that enters this beam then causes at most 0.2% of the decays of 6S. For a focus of 25 µm the exponent is 22, the factor $4 \times 10^5$, and these decays are three times as many as the spontaneous ones. Continuous infrared emission of this kind has been [seen](https://doi.org/10.1063/1.92681) in optically pumped vapors of rubidium and cesium (Sharma et al. 1981). The program of the line does not contain this amplification. An experiment should stay below an exponent of 8, where its effect is a thousandth or two at most.

## What the detector sees

The detector counts photons at 795 nm. In the experiment of 2025 the beam runs 2 mm below the wall of the cell. At 110 °C a photon is absorbed 50 times on average before it leaves the cell on this side. The function `leave` of [`window.py`](../../rb5s6s/window.py) follows it. The lens sees the place of the last emission, which lies further along the beam (Fig. A5.2b). The detector therefore misses some light from the middle and sees some from beyond the ends (Fig. A5.2c). Between 90 and 130 °C this hardly depends on the temperature. The infrared light has no such problem, since the vapor does not absorb it.

<p align="center">
  <img src="images/detected.png" width="100%" alt="Exponent of the infrared gain against the temperature, distance along the beam from which photons seem to come, and share of the light that the detector sees">
</p>

**Fig. A5.2. Along the beam.** *(a) Exponent of the gain at 1367 nm at 225 mW. The dashed line is the limit used here. (b) Share of the detected photons whose last emission lies closer than a distance along the beam. (c) Share of the light of each place that the detector sees. Gray: a vapor that does not scatter.*

## Checks

- A [second program](second_program/README.md) was written from a description of the problem alone. It gives the same net loss of atoms within 2%, the statistical error of this comparison.
- The equations of chapter 3 with all rates on every path agree with the tables within 0.3% at 225 mW.
- The calculated effect is trusted to 20%. This covers the density of the vapor and the polarization of the light. It also covers the first order and the collisions that hand the excitation of 5P to another atom.
