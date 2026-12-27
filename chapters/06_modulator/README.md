# 6. Modulator

A phase modulator adds copies of the line at exactly known distances. Every copy has its own coupling, while the light shift is that of the full power for all of them. One sweep then contains several strengths of the drive at the same light shift. The copies also shift each other, by <!--v:shift at 12.5 MHz-->8.0 kHz<!--/v--> at the modulation of 12.5 MHz used in 2025.

This chapter calculates the copies, their heights and these shifts. The background of the line (chapter 7) and the detector (chapter 8) are still missing.

<p align="center">
  <img src="images/modulator.png" width="100%" alt="Spectra for three modulation depths, heights of the copies, height against coupling, and shift of a copy against the modulation frequency">
</p>

**Fig. 6.1. Copies of the line.** *(a) Calculated spectra for a modulation at 12.5 MHz and three values of the index of the pair of photons. (b) Heights of the copies for a weak drive. The central copy vanishes at the dashed line. (c) Height of a copy over that for a weak drive, against its coupling. The coupling is one without modulation. Circles: copies of the middle spectrum in (a). (d) Shift of the first copy by the others at 225 mW. Line: closed formula. Circles: solution with the modulated light itself.*

## Copies and their heights

The modulator changes the phase of the light by $\beta \sin(2 \pi f t)$. The atom absorbs one photon from each beam, so the two phases add. The drive then has the phase $2 \beta \sin(2 \pi f t)$, which is a sum of oscillations with the distances $k f$. The line appears at each of them, with the coupling

$$ \Omega_k = \Omega_0 J_k(2 \beta) . $$

For a weak drive the height of the copy $k$ is $J_k(2\beta)^2$, and all heights add up to one. At $2\beta$ = 1.43 the three central copies are equally high, each with <!--v:height of three copies-->30%<!--/v--> of the line without modulation. At $2\beta$ = 2.405 the central copy vanishes. A transition with one photon would need twice this modulation, because the index of the light itself is $\beta$.

The returning beam passed the modulator a little earlier than the forward beam that it meets. A delay $\tau$ lowers the index to $2 \beta \cos(\pi f \tau)$. For a mirror 0.3 m behind the atoms the index is lower by <!--v:index with delay, 12.5 MHz-->0.3%<!--/v--> at 12.5 MHz and by <!--v:index with delay, 40 MHz-->3.1%<!--/v--> at 40 MHz.

## The same light shift for all copies

A change of the phase does not change the intensity. The light shift of every copy is therefore that of the full power. The saturation follows the coupling of the copy (Fig. 6.1c). One spectrum contains a series of couplings at constant light shift. Chapter 14 uses it to measure the intensity at the atoms.

## Shifts between the copies

When the atom is resonant with one copy, the light of another one is the distance $d$ away from resonance. It moves the transition by $-\Omega_j^2 / 2d$ at the center of the focus. The shift of the copy $k$ is

$$ D_k = \sum_{j \neq k} \frac{\Omega_j^2}{2 (j - k) f} , $$

and it follows the square of the intensity on the path. Neighbors come closer together. At 225 mW and 12.5 MHz the first copy has $D$ = <!--v:push at the center-->17 kHz<!--/v-->, and its place in the spectrum changes by <!--v:shift at 12.5 MHz-->8.0 kHz<!--/v-->. At 40 MHz the change is <!--v:shift at 40 MHz-->2.5 kHz<!--/v-->.

The Bloch equations with the modulated light itself confirm this within 2%. Calculated one by one, the copies miss 1.4 × 10⁻⁵ of the height at 40 MHz, and ten times as much at 12.5 MHz.

## A real modulator

A part of the light can pass the crystal in the other polarization and stay unmodulated. In 2025 this was intended. A half-wave plate before the modulator was turned, so that only a part of the light was modulated. The two parts interfere in the excitation, and the sidebands stand high at a weak modulation. The heights then differ from the Bessel functions, while the distances stay exact. The fits therefore leave the coupling of every copy free.

## Effect on the polarizability

With a modulation at 40 MHz and $2\beta$ = 1.43 the shifts between the copies change the polarizability by less than 0.1%. A central copy that is 1% stronger than calculated changes it by at most 0.2% if the fit does not leave its coupling free. With a known intensity the modulation lowers the precision, since the light is spread over the copies. The joint fit then has an error of <!--v:error, joint-->4.8%<!--/v-->. The modulation is useful when the intensity is not known (chapter 14).

## How to repeat

```bash
python chapters/06_modulator/run.py      # figure and numbers, three minutes
python chapters/06_modulator/checks.py   # checks, half a minute
```
