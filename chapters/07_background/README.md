# 7. Doppler background and standing wave

The absorption of two photons from the same beam causes a background with a width of <!--v:width of the background-->942 MHz<!--/v--> and a height of only <!--v:height of the background-->0.4%<!--/v--> of the line. Its area is half of that of the line, and every mismatch of the two beams increases it. The background therefore quantifies the overlap of the beams.

Atoms with low axial velocity do not average over the standing wave. They change the line by only one part in a thousand, but a line-shape analysis without them has a bias of <!--v:slow, shape-->+22.7%<!--/v-->.

<p align="center">
  <img src="images/background.png" width="100%" alt="The four components with their Doppler background, ratio of light shift to Rabi frequency against the excess of the background, atoms in the standing wave, and their change of the line">
</p>

**Fig. 7.1. Doppler background and standing wave.** *(a) The four components at 130 °C on a logarithmic scale. (b) Ratio of light shift to Rabi frequency against the excess R of the background, for beams that differ in position, size or polarization. (c) Standing wave, with the trajectories of two atoms during their transit. (d) Change of the line by the atoms with low axial velocity at 225 mW, in thousandths of the height.*

## Absorption of two photons from one beam

The excitation is proportional to the square of the total field, $(E_1 + E_2)^2 = 2 E_1 E_2 + E_1^2 + E_2^2$. The first term corresponds to one photon from each beam and causes the narrow line. In the other two terms both photons originate from the same beam. Their Doppler shifts add, so an atom with the axial velocity $v_z$ is resonant at the detuning $2 v_z / \lambda$. In the thermal gas this results in a Gaussian with a width of <!--v:width of the background-->942 MHz<!--/v-->.

The amplitude of the first term is twice that of each of the others. In the weak-field limit the ratio of the areas of background and line is

$$ \frac{\int (I_1^2 + I_2^2) dA}{4 \int I_1 I_2 \cos^2\theta dA} = \frac{1}{2} (1 + R) , $$

with $R = 0$ for equal beams and parallel polarizations.

## Relation between background area and beam mismatch

Chapter 4 showed that every mismatch increases the ratio of light shift to Rabi frequency. The same integrals determine the background, since the mean of $(S/\Omega)^2$ over the line is $1 + R/2$ times its minimum. An excess $R$ therefore corresponds to an increase of the ratio by $R/4$ if the beams differ in power, size or position (Fig. 7.1b). If their polarizations differ, the Rabi frequency is reduced everywhere and the ratio increases by $R/2$.

A displacement by 0.2 waists gives $R$ = <!--v:excess for 0.2 waists-->4.1%<!--/v--> and increases the ratio by 1.0%. A sweep over several GHz records the background and determines $R$. It is insensitive to an elliptical polarization common to both beams, and it is only partially sensitive to a tilt or an axial displacement of the focus.

## Atoms with low axial velocity

The two beams form a standing wave with a period of 0.5 µm. An atom crosses many periods during its transit, so only the spatial average is relevant. Atoms with an axial velocity below <!--v:slow speed-->1.6 m/s<!--/v--> do not complete one period. They constitute <!--v:share of slow atoms-->0.7%<!--/v--> of all atoms. At the antinodes the light shift and the excitation rate are both high, so the signal of these atoms is shifted more than the average.

The Bloch equations with the standing wave in the rest frame of the atom yield the change of the line in Fig. 7.1d.

Behind the [modulator](../06_modulator/README.md) an atom with $2 v_z / \lambda$ close to a multiple of the modulation frequency is also resonant with two photons from one beam in a neighboring replica. Such an atom is excited in two replicas simultaneously and saturates earlier. All replicas lose <!--v:two copies, 43 µm-->0.03%<!--/v--> of their height at 225 mW, and <!--v:two copies, 25 µm-->0.13%<!--/v--> for a waist of 25 µm.

## Polarization selection rules

The transition connects two S states, so the two photons must transfer zero angular momentum. They have either opposite angular momentum projections or the same linear polarization. Beams with parallel linear polarizations produce the line and the background. With crossed linear polarizations the line vanishes and the background remains. Two beams with the same circular polarization produce no signal, which provides a test for all other sources of light.

## Bias of the polarizability

A linear baseline in every sweep absorbs the background, which then does not affect the result. The change of the line by the atoms with low axial velocity resembles a larger light shift. Without these atoms in the model the bias is <!--v:slow, shape-->+22.7%<!--/v--> for the line shape, <!--v:slow, joint-->+13.0%<!--/v--> for the joint fit and <!--v:slow, usual-->+1.0%<!--/v--> for the line center.

## Reproducing the results

```bash
python chapters/07_background/run.py         # figure and numbers, half a minute
python chapters/07_background/checks.py      # checks, one minute
python -m rb5s6s.background                  # table of the atoms with low axial velocity, a quarter of an hour on five processors
```
