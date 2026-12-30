# 3. Saturation and optical pumping

The light that shifts the transition also drives it. For two equal beams the light shift is <!--v:light shift over coupling-->0.80<!--/v--> times the two-photon Rabi frequency at every power and waist. At 225 mW saturation and optical pumping reduce the height of the line by <!--v:height at 225 mW-->6%<!--/v--> and increase its width by <!--v:width at 225 mW-->0.14 MHz<!--/v-->.

This chapter solves the optical Bloch equations on every trajectory, with saturation, the decay 6S → 5P → 5S and optical pumping into the other hyperfine ground level. The beams are ideal until chapter 4, and collisions and laser noise are added in chapter 5.

<p align="center">
  <img src="images/strong_drive.png" width="100%" alt="Levels, populations of an atom that crosses the beam, ratio of the line to its weak-field limit, and published lines of hydrogen">
</p>

**Fig. 3.1. Strong two-photon excitation of an atom.** *(a) Levels of ⁸⁵Rb. One quarter of the decays from 6S ends in F = 2, and these atoms no longer contribute to the line. (b) Populations of an atom with the most probable speed that crosses the center of the beam at 500 mW, on resonance. Red: intensity. (c) Line divided by its weak-field limit. (d) Lines of hydrogen 1S-2S at 10 mK. Circles: calculation of Gustafson and Robicheaux. Lines: this program.*

## Optical Bloch equations

Let $c$ be the coherence between 5S and 6S. The populations are $n_g$ in the driven ground level, $n_e$ in 6S and $n_p$ in 5P. With the relative intensity $u(t)$ along the trajectory and all frequencies in MHz they obey

$$ \dot c = 2 \pi \left[ i (\nu - S_0 u) - \tfrac{1}{2} \Gamma \right] c + i \pi \Omega_0 u (n_g - n_e) , $$

$$ \dot n_e = 2 \pi \Omega_0 u \mathrm{Im}(c) - 2 \pi \Gamma n_e , \qquad \dot n_p = 2 \pi \Gamma n_e - \frac{n_p}{\tau} , \qquad \dot n_g = - 2 \pi \Omega_0 u \mathrm{Im}(c) + \frac{q n_p}{\tau} . $$

The mean lifetime of 5P is 27 ns. The atom returns to the driven level with the probability $q$, which is <!--v:share that returns-->75%<!--/v--> for F = 3 of ⁸⁵Rb. The signal is proportional to the number of decays from 6S.

## Ratio of light shift to Rabi frequency

The two-photon Rabi frequency at the center of the focus is

$$ \Omega_0 = \frac{T}{\varepsilon_0 c h} 2 \sqrt{\rho} \frac{2 P}{\pi w_0^2} , $$

with the calculated two-photon matrix element $T$ of 708 atomic units. At 225 mW it is <!--v:coupling at 225 mW-->1.00 MHz<!--/v-->. The light shift of chapter 2 contains the same intensity, so power and waist cancel in the ratio ([Lehmann 2021](https://doi.org/10.1063/5.0040868)):

$$ \frac{S_0}{\Omega_0} = \frac{|\Delta\alpha|}{2 T} \frac{1 + \rho}{2 \sqrt{\rho}} = 0.80 . $$

A large light shift is therefore always accompanied by strong excitation. The saturation of the line also determines the intensity at the atoms (chapter 14).

## Changes of height, width and center

The excitation probability is highest at the center of the line, where saturation and optical pumping reduce the signal first (Fig. 3.1c). The line becomes lower and broader, and the displacement of its maximum decreases by <!--v:center at 225 mW-->2%<!--/v-->. Slow atoms interact longer with the light and are pumped first. The mean speed of the atoms that contribute to the signal increases from <!--v:mean speed, weak drive-->249 m/s<!--/v--> to <!--v:mean speed, 500 mW-->258 m/s<!--/v--> at 500 mW.

## Comparing the line with published calculations

[Gustafson and Robicheaux (2021)](https://doi.org/10.1088/1361-6455/ac2c8a) calculated the 1S-2S line of trapped antihydrogen with an independent program. The same equations are solved here with their constants and without any adjusted parameter. All eight published lines agree within 0.6% (Fig. 3.1d).

The [other checks](checks.py) compare one atom with a general-purpose solver (6 × 10⁻⁵) and the table with a direct sum at 20 random settings (1.2 × 10⁻⁶ of the height).

## Bias of the polarizability

A line-shape analysis without saturation yields more than twice the true polarizability, and the result of the joint fit changes by <!--v:without, joint-->+55.1%<!--/v-->. Saturation broadens the line with increasing power. In a model without saturation only the light shift has this effect, so the fit overestimates the light shift. The line center is almost unaffected. The [overview](../README.md) compares all effects.

## Reproducing the results

```bash
python chapters/03_strong_drive/run.py      # figure and numbers, one minute
python chapters/03_strong_drive/checks.py   # checks, one minute
```
