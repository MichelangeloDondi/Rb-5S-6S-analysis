# 6. Modulator

**Question.** What does a phase modulator add to the line?

**Answer.** It adds copies of the line at exactly known distances. Every copy has its own coupling but the light shift of the full power. One sweep then shows several strengths of the drive at the same light shift. The copies also pull on each other, by <!--v:shift at 12.5 MHz-->8.0 kHz<!--/v--> at the modulation of 12.5 MHz used in 2025.

**Adds.** The copies, their heights, and the shift that each gets from the others.

**Leaves out.** The background of the line (chapter 7), noise and detector (8).

<p align="center">
  <img src="images/modulator.png" width="100%" alt="Spectra for three modulation depths, heights of the copies, height against coupling, and shift of a copy against the modulation frequency">
</p>

**Fig. 6.1. Copies of the line.** *(a) Calculated spectra for a modulation at 12.5 MHz and three values of the index of the pair of photons. (b) Heights of the copies for a weak drive. The central copy vanishes at the dashed line. (c) Height of a copy over that for a weak drive, against its coupling. The coupling is one without modulation. Circles: copies of the middle spectrum in (a). (d) Shift of the first copy by the others at 225 mW. Line: closed formula. Circles: solution with the modulated light itself.*

## Copies and their heights

The modulator changes the phase of the light by $\beta \sin(2 \pi f t)$. The atom absorbs one photon from each beam, so the two phases add. The drive then has the phase $2 \beta \sin(2 \pi f t)$, which is a sum of oscillations with the distances $k f$. The line appears at each of them, with the coupling

$$ \Omega_k = \Omega_0 J_k(2 \beta) . $$

For a weak drive the height of the copy $k$ is $J_k(2\beta)^2$, and all heights add up to one. At $2\beta$ = 1.43 the three central copies are equally high, each with <!--v:height of three copies-->30%<!--/v--> of the line without modulation. At $2\beta$ = 2.405 the central copy vanishes. One photon alone would need twice this modulation, because its light has the index $\beta$ and not $2\beta$.

The returning beam passed the modulator a little earlier than the forward beam that it meets. A delay $\tau$ lowers the index to $2 \beta \cos(\pi f \tau)$. For a mirror 0.3 m behind the atoms the index is lower by <!--v:index with delay, 12.5 MHz-->0.3%<!--/v--> at 12.5 MHz and by <!--v:index with delay, 40 MHz-->3.1%<!--/v--> at 40 MHz.

## The same light shift for all copies

A change of the phase does not change the intensity. The light shift of every copy is therefore that of the full power. The saturation follows the coupling of the copy (Fig. 6.1c). One spectrum contains a series of couplings at constant light shift. Chapter 14 uses it to measure the intensity at the atoms.

## The copies pull on each other

When the atom is resonant with one copy, the light of another one is the distance $d$ away from resonance. It moves the transition by $-\Omega_j^2 / 2d$ at the center of the focus. The shift of the copy $k$ is

$$ D_k = \sum_{j \neq k} \frac{\Omega_j^2}{2 (j - k) f} , $$

and it follows the square of the intensity on the path. Neighbors come closer together. At 225 mW and 12.5 MHz the first copy has $D$ = <!--v:push at the center-->17 kHz<!--/v-->, and its place in the spectrum changes by <!--v:shift at 12.5 MHz-->8.0 kHz<!--/v-->. At 40 MHz the change is <!--v:shift at 40 MHz-->2.5 kHz<!--/v-->.

The Bloch equations with the modulated light itself confirm this within 2%. Calculated one by one, the copies miss 1.4 × 10⁻⁵ of the height at 40 MHz, and ten times as much at 12.5 MHz.

## A real modulator

Some light may pass the crystal in the wrong polarization and stay unmodulated. In 2025 the heights deviated from the Bessel functions. The fits therefore leave the coupling of every copy free. The third column below holds the error if they do not, for a central copy that is 1% stronger.

## The polarizability

The experiment has the light and the time of the earlier chapters, with a modulation at 40 MHz and $2\beta$ = 1.43.

| analysis | pull of the copies ignored | wrong height ignored | error |
|:--|--:|--:|--:|
| (a) usual | <!--v:push, usual-->−0.0%<!--/v--> | <!--v:bessel, usual-->−0.0%<!--/v--> | <!--v:error, usual-->7.1%<!--/v--> |
| (b) shape | <!--v:push, shape-->−0.0%<!--/v--> | <!--v:bessel, shape-->−0.2%<!--/v--> | <!--v:error, shape-->6.4%<!--/v--> |
| (c) joint | <!--v:push, joint-->−0.0%<!--/v--> | <!--v:bessel, joint-->−0.1%<!--/v--> | <!--v:error, joint-->4.8%<!--/v--> |

With a known intensity the modulation only costs signal, since the light is spread over the copies. Its value appears when the intensity is not known (chapter 14).

## How to repeat

```bash
python chapters/06_modulator/run.py      # figure and numbers, three minutes
python chapters/06_modulator/checks.py   # checks, half a minute
```
