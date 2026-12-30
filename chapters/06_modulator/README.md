# 6. Phase modulation

A phase modulator generates replicas of the line at exactly known frequency intervals. Every replica has its own two-photon Rabi frequency, whereas all replicas have the light shift of the total power. A single sweep therefore contains several excitation strengths at the same light shift. The replicas also shift each other, by <!--v:shift at 12.5 MHz-->8.0 kHz<!--/v--> at the modulation frequency of 12.5 MHz used in 2025.

This chapter calculates the replicas, their heights and these shifts. The Doppler background (chapter 7) and the detector (chapter 8) are not yet included.

<p align="center">
  <img src="images/modulator.png" width="100%" alt="Spectra for three modulation depths, heights of the replicas, height against Rabi frequency, and shift of a replica against the modulation frequency">
</p>

**Fig. 6.1. Replicas of the line behind a phase modulator.** *(a) Calculated spectra for a modulation at 12.5 MHz and three values of the two-photon modulation index. (b) Heights of the replicas in the weak-field limit. The central replica vanishes at the dashed line. (c) Height of a replica relative to its weak-field limit, against its Rabi frequency. The Rabi frequency without modulation is set to one. Circles: replicas of the middle spectrum in (a). (d) Shift of the first replica by the others at 225 mW. Line: closed-form expression. Circles: solution with the modulated field.*

## Rabi frequencies of the replicas

The modulator changes the phase of the light by $\beta \sin(2 \pi f t)$. The atom absorbs one photon from each beam, so the two phases add. The two-photon excitation then has the phase $2 \beta \sin(2 \pi f t)$, which corresponds to a sum of components at the frequency intervals $k f$. The line appears at each of them, with the Rabi frequency

$$ \Omega_k = \Omega_0 J_k(2 \beta) . $$

In the weak-field limit the height of the replica $k$ is $J_k(2\beta)^2$, and all heights add up to one. At $2\beta$ = 1.43 the three central replicas have equal heights, each with <!--v:height of three copies-->30%<!--/v--> of the line without modulation. At $2\beta$ = 2.405 the central replica vanishes. A one-photon transition would require twice this modulation, because the modulation index of the light itself is $\beta$.

The retroreflected light passed the modulator slightly earlier than the forward light with which it coincides at the atoms. A delay $\tau$ reduces the index to $2 \beta \cos(\pi f \tau)$. For a mirror 0.3 m behind the atoms the reduction is <!--v:index with delay, 12.5 MHz-->0.3%<!--/v--> at 12.5 MHz and <!--v:index with delay, 40 MHz-->3.1%<!--/v--> at 40 MHz.

## Light shift of the replicas

Phase modulation does not change the intensity. The light shift of every replica is therefore that of the total power, whereas the saturation depends on the Rabi frequency of the replica (Fig. 6.1c). One spectrum contains a series of Rabi frequencies at constant light shift. Chapter 14 uses this series to determine the intensity at the atoms.

## Shifts by off-resonant replicas

If the atom is resonant with one replica, the excitation by another replica is detuned by the interval $d$. It shifts the transition by $-\Omega_j^2 / 2d$ at the center of the focus. The shift of the replica $k$ is

$$ D_k = \sum_{j \neq k} \frac{\Omega_j^2}{2 (j - k) f} , $$

and it is proportional to the square of the intensity along the trajectory. Neighboring replicas move closer together. At 225 mW and 12.5 MHz the first replica has $D$ = <!--v:push at the center-->17 kHz<!--/v-->, and its position in the spectrum changes by <!--v:shift at 12.5 MHz-->8.0 kHz<!--/v-->. At 40 MHz the change is <!--v:shift at 40 MHz-->2.5 kHz<!--/v-->.

The Bloch equations with the modulated field confirm this result within 2%. The separate calculation of the replicas deviates from this solution by 1.4 × 10⁻⁵ of the height at 40 MHz, and by ten times as much at 12.5 MHz.

## Deviations from ideal phase modulation

A part of the light can pass the crystal in the orthogonal polarization and remain unmodulated. In 2025 this was intended. A half-wave plate before the modulator was rotated so that only a part of the light was modulated. The two parts interfere in the excitation, which results in high sidebands at a weak modulation. The heights then deviate from the Bessel functions (Fig. 6.1b), whereas the frequency intervals remain exact. The Rabi frequency of every replica is therefore a free parameter of the fits.

## Bias of the polarizability

With a modulation at 40 MHz and $2\beta$ = 1.43 the mutual shifts of the replicas (Fig. 6.1d) change the polarizability by less than 0.1%. A central replica that is 1% stronger than calculated changes it by at most 0.2% if its Rabi frequency is fixed in the fit. For a known intensity the modulation reduces the precision, since the light is distributed over the replicas. The uncertainty of the joint fit is then <!--v:error, joint-->4.8%<!--/v-->. The modulation is advantageous if the intensity is unknown (chapter 14).

## Reproducing the results

```bash
python chapters/06_modulator/run.py      # figure and numbers, three minutes
python chapters/06_modulator/checks.py   # checks, half a minute
```
