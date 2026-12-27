# 3. Strong drive

The light that shifts the line also drives it. For two equal beams the light shift is <!--v:light shift over coupling-->0.80<!--/v--> times the coupling at every power and waist. At 225 mW the strong drive lowers the line by <!--v:height at 225 mW-->6%<!--/v--> and makes it <!--v:width at 225 mW-->0.14 MHz<!--/v--> wider.

This chapter solves the optical Bloch equations on every path, with saturation, the decay 6S → 5P → 5S and the loss of atoms into the other ground level. The beams are still ideal (chapter 4), and collisions and laser noise are added in chapter 5.

<p align="center">
  <img src="images/strong_drive.png" width="100%" alt="Levels, populations of an atom that crosses the beam, ratio of the line to that of a weak drive, and published lines of hydrogen">
</p>

**Fig. 3.1. An atom in a strong drive.** *(a) Levels of ⁸⁵Rb. One quarter of the decays from 6S ends in F = 2, and these atoms are lost for the line. (b) An atom with the most probable speed crosses the center of the beam at 500 mW, on resonance. Red: intensity. (c) The line divided by that of a weak drive. (d) Lines of hydrogen 1S-2S at 10 mK. Circles: calculated by Gustafson and Robicheaux. Lines: this program.*

## The equations

Let $c$ be the coherence between 5S and 6S. The populations are $n_g$ in the driven ground level, $n_e$ in 6S and $n_p$ in 5P. With the relative intensity $u(t)$ on the path and all frequencies in MHz they follow

$$ \dot c = 2 \pi \left[ i (\nu - S_0 u) - \tfrac{1}{2} \Gamma \right] c + i \pi \Omega_0 u (n_g - n_e) , $$

$$ \dot n_e = 2 \pi \Omega_0 u \mathrm{Im}(c) - 2 \pi \Gamma n_e , \qquad \dot n_p = 2 \pi \Gamma n_e - \frac{n_p}{\tau} , \qquad \dot n_g = - 2 \pi \Omega_0 u \mathrm{Im}(c) + \frac{q n_p}{\tau} . $$

The atom stays in 5P for 27 ns on average. It returns to the driven level with the share $q$, which is <!--v:share that returns-->75%<!--/v--> for F = 3 of ⁸⁵Rb. The signal counts the decays of 6S.

## Light shift and coupling

The coupling at the center of the focus is

$$ \Omega_0 = \frac{T}{\varepsilon_0 c h} 2 \sqrt{\rho} \frac{2 P}{\pi w_0^2} , $$

with the calculated two-photon matrix element $T$ of 708 atomic units. At 225 mW it is <!--v:coupling at 225 mW-->1.00 MHz<!--/v-->. The light shift of chapter 2 contains the same intensity, so power and waist cancel in the ratio ([Lehmann 2021](https://doi.org/10.1063/5.0040868)):

$$ \frac{S_0}{\Omega_0} = \frac{|\Delta\alpha|}{2 T} \frac{1 + \rho}{2 \sqrt{\rho}} = 0.80 . $$

A large light shift therefore always comes with a strong drive. The saturation of the line also measures the intensity at the atoms (chapter 14).

## Effect on the line

At the center of the line more atoms are excited than in its wings, so the line loses height there first (Fig. 3.1c). It becomes lower and wider, and its highest point moves back by <!--v:center at 225 mW-->2%<!--/v--> of the shift. Slow atoms stay longer in the light and are lost first. The mean speed of the atoms that make the signal rises from <!--v:mean speed, weak drive-->249 m/s<!--/v--> to <!--v:mean speed, 500 mW-->258 m/s<!--/v--> at 500 mW.

## Tests

[Gustafson and Robicheaux (2021)](https://doi.org/10.1088/1361-6455/ac2c8a) calculated the line 1S-2S of trapped antihydrogen with a program of their own. Here the same equations run with their constants and without any adjusted parameter. All eight published lines agree within 0.6%.

The [other checks](checks.py) compare one atom with a general solver (6 × 10⁻⁵) and the table with a direct sum at 20 random settings (1.2 × 10⁻⁶ of the height).

## Effect on the polarizability

An analysis of the shape that ignores the saturation finds more than twice the true polarizability, and the result of the joint fit changes by <!--v:without, joint-->+55.1%<!--/v-->. Saturation widens the line as the power rises. In a model without it only a light shift can do this, so the fit makes the light shift too large. The center of the line hardly changes. The [figure of the overview](../README.md) compares all effects.

## How to repeat

```bash
python chapters/03_strong_drive/run.py      # figure and numbers, one minute
python chapters/03_strong_drive/checks.py   # checks, one minute
```
