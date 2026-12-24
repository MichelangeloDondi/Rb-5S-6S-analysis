# 15. What the experiment calibrates itself

**Question.** Which quantities follow from the sweeps themselves, and which must come from outside?

**Answer.** One day with five series fixes all quantities of the table below. It gives the intensity at the atoms to <!--v:intensity-->0.4%<!--/v-->, the waist to <!--v:waist-->0.2%<!--/v-->, the temperature of the atoms to <!--v:temperature of the atoms-->1.8 K<!--/v-->, the loss of the detector to <!--v:loss of the detector-->0.1%<!--/v--> and the polarizability to <!--v:polarizability-->0.5%<!--/v-->. Without the other temperatures the collisions are lost. Without the wide sweep the match of the two beams is lost, and with it the polarizability.

**Adds.** Calibrations whose reference lies in the data, so that a drift outside cannot spoil them.

**Leaves out.** The profile of the beam, which a camera must measure.

<p align="center">
  <img src="images/self_calibration.png" width="100%" alt="Table of the errors of sixteen quantities for a whole day of recording and without each of its parts, and width of the line by helium and neon against the age of the cell">
</p>

**Fig. 15.1. A day that calibrates itself.** *(a) Statistical error of each quantity after one day, and after a day of the same length without one of its parts. All quantities are fitted together. (b) Width of the line by helium and neon that enter the cell through the glass, against its age, for assumed broadenings of 10 MHz per torr.*

## The day

| series | hours | what it adds |
|:--|--:|:--|
| two lower powers | 1 | light shift against saturation |
| five modulation depths at 225 mW | 1 | intensity, frequency scale |
| the same with a gray filter | 1 | detector against saturation |
| 70, 90 and 125 °C, with modulation | 2 | collisions against all constant widths |
| wide sweep over the background | 0.5 | temperature of the atoms, match of the beams |

The waist is 25 µm, and the vapor has 110 °C otherwise. The laser is stable to 0.1 MHz from sweep to sweep. Alternating settings lower its drift to 3 kHz.

## What shows each quantity

- **Frequency scale and bend.** The copies of the line lie at exact multiples of the modulation frequency. Every modulated sweep carries its own ruler.
- **Detector.** A gray filter that passes 30% of the light changes only the signal. Saturation and trapped light stay, but the loss of the detector shrinks. Without the filter the loss is known to <!--v:loss of the detector, no gray filter-->0.4%<!--/v-->, and the light held in the vapor to <!--v:light held in the vapor, no gray filter-->26%<!--/v--> of its effect in place of <!--v:light held in the vapor-->12%<!--/v-->.
- **Temperature of the atoms.** The Doppler background is 918 MHz wide at 110 °C, and its width follows the root of the temperature.
- **Waist.** The transit width gives only the ratio of speed and waist. With the speed from the background it gives the waist.
- **Match of the beams.** Any mismatch raises the area of the background over that of the line ([chapter 7](../07_background/README.md)). The light shift over the coupling rises by a quarter of this excess.
- **Collisions.** Only their width follows the density. What remains at low temperature is foreign gas and fast laser noise.
- **Intensity.** The modulator lowers its error from <!--v:intensity, no modulator-->0.6%<!--/v-->, although the coupling of every copy is free. That of the polarizability stays.

## What a log of months adds

Helium and neon of the air pass slowly through hot glass. Helium saturates within a year. Neon needs years, and its share of the width grows as

$$ \gamma(t) = \gamma_\infty \left( 1 - e^{-t/\tau} \right) . $$

If every week gives one width with an error of 30 kHz, the growth of a cell that is three years old is known to <!--v:slope, 1-->83%<!--/v--> after one year and to <!--v:slope, 3-->16%<!--/v--> after three. The time constant needs ten years, which give it to <!--v:time constant, 10-->29%<!--/v-->.

## What must come from outside

- The **two-photon coupling**, calculated from published dipole elements to 0.2%. It turns the saturation into an intensity.
- The **natural width** and the decay of 6S.
- The **profile of the beam** and its polarization.
- The **density** of the vapor. Its absolute value enters the self-broadening coefficient and the light held in the vapor.

The **magnetic field** cannot be measured with this line. The linear Zeeman shifts of the two levels are equal and cancel. In the field of the Earth the distance between the two lines of ⁸⁵Rb changes by only <!--v:distance in 0.5 G-->0.7 kHz<!--/v-->.

## How to repeat

```bash
python chapters/15_self_calibration/run.py      # figure and tables, ten seconds
python chapters/15_self_calibration/checks.py   # checks
```
