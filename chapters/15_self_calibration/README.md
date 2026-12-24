# 15. What the experiment calibrates itself

**Question.** Which quantities follow from the sweeps themselves, and which must come from outside?

**Answer.** One day with five series fixes all quantities of the table below. Its statistical errors are <!--v:intensity-->0.4%<!--/v--> for the intensity at the atoms, <!--v:waist-->0.2%<!--/v--> for the waist, <!--v:temperature of the atoms-->1.8 K<!--/v--> for their temperature, <!--v:loss of the detector-->0.1%<!--/v--> for the loss of the detector and <!--v:polarizability-->0.5%<!--/v--> for the polarizability. Without the other temperatures the collisions are lost. Without the wide sweep the match of the two beams is lost, and with it the polarizability.

**Adds.** Calibrations whose reference lies in the data, so that a drift outside cannot spoil them.

**Leaves out.** The profile of the beam, which a camera must measure.

<p align="center">
  <img src="images/self_calibration.png" width="100%" alt="Table of the errors of sixteen quantities for a whole day of recording and without each of its parts, and width of the line by helium that enters the cell">
</p>

**Fig. 15.1. A day that calibrates itself.** *(a) Statistical error of each quantity after one day, and after a day of the same length without one of its parts. All quantities are fitted together. (b) Width by helium of the air that enters a new cell through borosilicate glass of 1 to 2 mm, for two measured permeation constants.*

## The day

| series | hours | what it adds |
|:--|--:|:--|
| two lower powers | 1 | light shift against saturation |
| five modulation depths at 225 mW | 1 | intensity, frequency scale |
| the same with a gray filter | 1 | detector against saturation |
| 70, 90 and 125 °C, with modulation | 2 | collisions against all constant widths |
| wide sweep over the background | 0.5 | temperature of the atoms, match of the beams |

The waist is 25 µm, and the vapor has 110 °C otherwise. The laser is stable to 0.1 MHz from sweep to sweep. Alternating settings lower its drift to 3 kHz. With a free center in every sweep the polarizability is still known to <!--v:free laser-->0.5%<!--/v-->.

## What shows each quantity

- **Frequency scale and bend.** The copies of the line lie at exact multiples of the modulation frequency.
- **Detector.** A gray filter that passes 30% of the light changes only the signal. Without the filter the loss is known to <!--v:loss of the detector, no gray filter-->0.4%<!--/v-->, and the light held in the vapor to <!--v:light held in the vapor, no gray filter-->26%<!--/v--> of its effect in place of <!--v:light held in the vapor-->12%<!--/v-->.
- **Temperature of the atoms.** The Doppler background is 918 MHz wide at 110 °C and follows the root of the temperature.
- **Waist.** The transit width gives only the ratio of speed and waist. With the speed from the background it gives the waist of the assumed profile. If the temperatures along and across the beam differ by 5 K, it is wrong by 0.7%, and nothing shows it.
- **Match of the beams.** Any mismatch raises the area of the background over that of the line ([chapter 7](../07_background/README.md)).
- **Collisions.** Only their width follows the density. What remains in a cold cell is foreign gas, fast laser noise and the error of the natural width, 13 kHz.
- **Intensity.** The modulator lowers its error from <!--v:intensity, no modulator-->0.6%<!--/v-->, although the coupling of every copy is free.

## What a log of months adds

Helium of the air passes through the glass. Its width grows as

$$ \gamma(t) = \gamma_\infty \left( 1 - e^{-t/\tau} \right) . $$

Two measurements in borosilicate glass ([Dellis et al. 2016](https://doi.org/10.1364/OL.41.002775), [Carlé et al. 2023](https://doi.org/10.1063/5.0151899)) give $\tau$ = <!--v:filling, 130 °C-->0.6 to 5 years<!--/v--> at 130 °C and <!--v:filling, 25 °C-->12 to 90 years<!--/v--> at 25 °C. Neon needs centuries. With the coefficient of 5S → 5D, $\gamma_\infty$ is 0.2 MHz, and the lines of 2025 allow less than half of it. For $\tau$ = 1 year, one width a week with an error of 30 kHz gives $\tau$ to <!--v:time constant, 2 years-->25%<!--/v--> after two years.

## What must come from outside

- The **two-photon coupling**, calculated from published dipole elements to 0.2%.
- The **natural width** and the decay of 6S.
- The **profile of the beam** and its polarization.
- The **density** of the vapor. Its absolute value enters the self-broadening coefficient and the light held in the vapor.

The **magnetic field** hardly moves this line, since the linear Zeeman shifts cancel. That of the Earth changes the distance between the two lines of ⁸⁵Rb by only <!--v:distance in 0.5 G-->0.7 kHz<!--/v-->.

## How to repeat

```bash
python chapters/15_self_calibration/run.py      # figure and tables, half a minute
python chapters/15_self_calibration/checks.py   # checks
```
