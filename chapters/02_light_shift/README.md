# 2. Light shift

**Question.** What does the light shift do to the line?

**Answer.** It moves the line by two thirds of the shift S₀ at the center of the focus, and it makes the line asymmetric. At 225 mW S₀ is <!--v:light shift at 225 mW-->0.80 MHz<!--/v--> and the line moves by <!--v:mean-->0.53 MHz<!--/v-->. The asymmetry has one sign in all experiments of this size, and nothing that broadens the line equally for all atoms can imitate it.

**Adds.** The light shift of every atom, which follows the intensity on its own path.

**Leaves out.** A strong drive (chapter 3), the real beams (4), collisions and laser noise (5).

<p align="center">
  <img src="images/light_shift.png" width="100%" alt="Line with and without light shift, third moment against the light shift, modulus and phase of the Fourier transform">
</p>

**Fig. 2.1. A light shift changes position and symmetry.** *(a) Line without and with a light shift of 3 MHz. Below: what the best symmetric line leaves of it at 225 mW, in thousandths of the height. (b) Third moment. Circles: calculation. Solid: formula of the page. Dashed: light shift taken as independent of the path. (c, d) Modulus and phase of the Fourier transform without light shift (gray), with 3 MHz (red), and with a collision width of 1 MHz (blue). A phase proportional to the time is only a displacement and is subtracted.*

## Size of the shift

The light of both beams moves the two levels by different amounts. At the center of the focus the transition moves by

$$ S_0 = - \frac{\Delta\alpha}{2 \varepsilon_0 c h} (1 + \rho) \frac{2 P}{\pi w_0^2} . $$

Here $\Delta\alpha$ is the polarizability of 6S minus that of 5S. The [calculated](../../rb5s6s/polarizability.py) value is −1132 atomic units at 993 nm, so the line moves to higher frequency. $P$ is the power of the forward beam and $\rho$ = 0.94 the power of the returning beam relative to it.

## One path, two effects

The atom of chapter 1 sees the intensity $u(t)$. It excites the atom, and at the same time it moves the transition by $S_0 u(t)$. For a weak drive the spectrum of the atom is

$$ P(\nu) \propto \left| \int u(t) \exp\left( 2 \pi i S_0 \int^t u dt' - 2 \pi i \nu t \right) dt \right|^2 . $$

The transition frequency rises and falls while the atom crosses. This chirp makes the spectrum of each atom asymmetric. Atoms far from the axis see less light. They have a smaller shift and a weaker signal.

## Three numbers

The sum over all atoms has simple moments. Before the decay, its mean, variance and third central moment are ([appendix](APPENDIX.md))

$$ \mu_1 = \tfrac{2}{3} S_0 , \qquad \mu_2 = 2 b^2 + \tfrac{1}{18} S_0^2 , \qquad \mu_3 = \tfrac{4}{9} S_0 b^2 - \tfrac{1}{135} S_0^3 . $$

The first term of $\mu_3$ comes from the chirp. The second comes from the different shifts of the different paths. The first is larger as long as $S_0$ is below $\sqrt{60} b$ = <!--v:change of sign-->8.1 MHz<!--/v-->, which would take <!--v:power of the change of sign-->2.3 W<!--/v-->. If the shift were an independent broadening, only the second term would exist and the asymmetry would have the opposite sign (Fig. 2.1b).

**The waist cancels.** For a small shift $\mu_1^2 / \mu_3 = S_0 / b^2$. Both $S_0$ and $b^2$ follow $1/w_0^2$, so this ratio gives the polarizability from the power and the temperature alone. No measurement of the focus is needed. This holds for atoms close to the focus. Later chapters make a precise method of the idea.

The asymmetry is small. At 225 mW the third moment is <!--v:third moment-->0.38 MHz³<!--/v-->. The best symmetric line differs from the true one by at most <!--v:rest-->3.2‰<!--/v--> of the height.

## What imitates it, and what does not

The decay and the collisions are the same for all atoms and symmetric. In the Fourier transform of the line they change the modulus and leave the phase. The light shift gives the transform a phase

$$ \varphi(t) = 2 \pi \mu_1 t - \tfrac{1}{6} (2 \pi)^3 \mu_3 t^3 + \dots $$

An error of the laser frequency also gives a phase, but only the part proportional to $t$. The curvature of the phase belongs to the light shift alone. The shape of the line can therefore measure the polarizability even if its position is not known.

## The polarizability

How well can 500 sweeps measure it, with the powers and the noise of 2025 and a laser stable to 0.1 MHz from sweep to sweep? The table gives the statistical error. Chapters 10 to 12 explain the three analyses.

| analysis | error of the polarizability |
|:--|--:|
| (a) usual: center against power | <!--v:error, usual-->2.8%<!--/v--> |
| (b) shape alone | <!--v:error, shape-->2.8%<!--/v--> |
| (c) joint fit of centers and shapes | <!--v:error, joint-->2.0%<!--/v--> |

## How to repeat

```bash
python chapters/02_light_shift/run.py      # figure and numbers
python chapters/02_light_shift/checks.py   # checks of the three moments, better than 0.02%
```
