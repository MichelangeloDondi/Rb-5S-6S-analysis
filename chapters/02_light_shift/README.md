# 2. Light shift and line asymmetry

The light shift displaces the line by two thirds of the shift S₀ at the center of the focus, and it makes the line asymmetric. At 225 mW S₀ is <!--v:light shift at 225 mW-->0.80 MHz<!--/v--> and the displacement is <!--v:mean-->0.53 MHz<!--/v-->. Broadening mechanisms that act equally on all atoms are symmetric, so the asymmetry originates from the light shift alone.

In this chapter every atom experiences the light shift along its own trajectory. Strong excitation, imperfect beams, collisions and laser noise follow in chapters 3 to 5.

<p align="center">
  <img src="images/light_shift.png" width="100%" alt="Line with and without light shift, third moment against the light shift, modulus and phase of the Fourier transform">
</p>

**Fig. 2.1. Displacement and asymmetry of the line by the light shift.** *(a) Line without and with a light shift of 3 MHz. Below: residual of the best symmetric profile at 225 mW, in thousandths of the height. (b) Third moment. Circles: calculation. Solid: formula of this page. Dashed: light shift independent of the trajectory. (c, d) Modulus and phase of the Fourier transform without light shift (gray), with 3 MHz (red), and with a collisional width of 1 MHz (blue). A phase proportional to the time corresponds to a displacement of the line and is subtracted.*

## Magnitude of the light shift

The light of both beams shifts the two levels by different amounts. At the center of the focus the transition frequency changes by

$$ S_0 = - \frac{\Delta\alpha}{2 \varepsilon_0 c h} (1 + \rho) \frac{2 P}{\pi w_0^2} . $$

Here $\Delta\alpha$ is the polarizability of 6S minus that of 5S. The [calculated](../../rb5s6s/polarizability.py) value is −1132 atomic units at 993 nm, so the line shifts to higher frequency. $P$ is the power of the forward beam and $\rho$ = 0.94 the assumed ratio of the power of the retroreflected beam to that of the forward beam.

## Frequency chirp of a single atom

<p align="center">
  <img src="images/single_atom.png" width="80%" alt="Light shift against time for two trajectories through the focus, and the spectra of the two atoms with their mirror images">
</p>

**Fig. 2.2. Origin of the asymmetry in the spectrum of a single atom.** *(a) Light shift along two trajectories, for an atom with the most probable speed and a light shift of 3 MHz at the center of the focus. (b) Calculated spectra of the two atoms without decay (solid) and their mirror images about the mean frequency (dashed).*

The intensity $u(t)$ of chapter 1 excites the atom and simultaneously shifts the transition by $S_0 u(t)$. In the weak-field limit the spectrum of the atom is

$$ P(\nu) \propto \left| \int u(t) \exp\left( 2 \pi i S_0 \int^t u dt' - 2 \pi i \nu t \right) dt \right|^2 . $$

The transition frequency rises and falls while the atom crosses the beam (Fig. 2.2a). This chirp makes the spectrum of each atom asymmetric (Fig. 2.2b). Atoms far from the axis experience a lower intensity, which results in a smaller shift and a weaker signal.

## Moments of the line

The average over all atoms has simple moments. Without decay, its mean, variance and third central moment are ([appendix](APPENDIX.md))

$$ \mu_1 = \tfrac{2}{3} S_0 , \qquad \mu_2 = 2 b^2 + \tfrac{1}{18} S_0^2 , \qquad \mu_3 = \tfrac{4}{9} S_0 b^2 - \tfrac{1}{135} S_0^3 . $$

The first term of $\mu_3$ results from the chirp. The second results from the variation of the light shift between the trajectories. The first term is larger as long as $S_0$ is below $\sqrt{60} b$ = <!--v:change of sign-->8.1 MHz<!--/v-->, which corresponds to a power of <!--v:power of the change of sign-->2.3 W<!--/v-->. If the light shift were an independent broadening, only the second term would exist and the asymmetry would have the opposite sign (Fig. 2.1b).

For a small light shift the waist cancels in the ratio $\mu_1^2 / \mu_3 = S_0 / b^2$, because $S_0$ and $b^2$ are both proportional to $1/w_0^2$. The ratio yields the polarizability from the power and the temperature, without a measurement of the focus. This relation holds for atoms close to the focus.

The asymmetry is small. At 225 mW the third moment is <!--v:third moment-->0.38 MHz³<!--/v-->. The best symmetric profile deviates from the line by at most <!--v:rest-->3.2‰<!--/v--> of the height.

## Phase of the Fourier transform

The decay and the collisions are symmetric and identical for all atoms. In the Fourier transform of the line they change the modulus and leave the phase unchanged. The light shift adds the phase

$$ \varphi(t) = 2 \pi \mu_1 t - \tfrac{1}{6} (2 \pi)^3 \mu_3 t^3 + \dots $$

An error of the laser frequency also adds a phase, but only the term proportional to $t$. The curvature of the phase originates from the light shift alone. The line shape can therefore determine the polarizability even if the absolute position of the line is unknown.

## Precision of the polarizability

For 500 sweeps at the powers and the noise of 2025, and for a laser frequency stable to 0.1 MHz from sweep to sweep, the line center determines the polarizability with a statistical uncertainty of <!--v:error, usual-->2.8%<!--/v-->. The line shape alone yields <!--v:error, shape-->2.8%<!--/v--> and a joint fit of centers and shapes <!--v:error, joint-->2.0%<!--/v-->. Chapters 10 to 12 describe the three analyses.

## Reproducing the results

```bash
python chapters/02_light_shift/run.py      # figure and numbers
python chapters/02_light_shift/checks.py   # checks of the three moments, better than 0.02%
```
