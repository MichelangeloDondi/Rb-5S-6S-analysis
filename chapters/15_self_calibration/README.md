# 15. What the experiment calibrates itself

One day of recording with five series determines most quantities of the experiment from the sweeps themselves. The statistical errors are <!--v:intensity-->0.3%<!--/v--> for the intensity at the atoms, <!--v:waist-->0.2%<!--/v--> for the waist, <!--v:temperature of the atoms-->1.8 K<!--/v--> for their temperature and <!--v:polarizability-->0.4%<!--/v--> for the polarizability. The loss of the detector is found to <!--v:loss of the detector-->0.2%<!--/v--> of the signal. The profile of the beam must be measured with a camera.

These calibrations have their reference in the data, in a property of the atom or in the frequency of the modulator. A drift of another instrument cannot change them.

<p align="center">
  <img src="images/self_calibration.png" width="100%" alt="Increase of the errors of sixteen quantities if one part of the day is left out, and width of the line by helium that enters the cell">
</p>

**Fig. 15.1. A day that calibrates itself.** *(a) Increase of the statistical error of each quantity if one part of the day is left out and its time is given to the others. The labels hold the error after the whole day. Small points: changes by less than 15%. Gray area: the quantity is lost. All quantities are fitted together. (b) Width by helium of the air that enters a new cell through borosilicate glass of 1 to 2 mm, for two measured permeation constants.*

## The day

The day has 5.5 hours of recording. One hour goes to two lower powers, one to five modulation depths at 225 mW, and one to the same depths with a neutral density filter before the detector. Two hours go to 70, 90 and 125 °C with modulation, and half an hour to a wide sweep over the background.

The waist is 25 µm, and the vapor has 110 °C otherwise. The laser is stable to 0.1 MHz from sweep to sweep. Alternating settings lower its drift to 3 kHz. With a free center in every sweep the polarizability is still known to <!--v:free laser-->0.5%<!--/v-->.

## How each quantity is found

The copies of the line lie at exact multiples of the modulation frequency, which gives the frequency scale and the bend of the sweep. A neutral density filter that passes 30% of the light changes only the signal. Without it the loss of the detector is known to <!--v:loss of the detector, no gray filter-->0.3%<!--/v-->, and the effect of the trapped light to <!--v:light held in the vapor, no gray filter-->3.5%<!--/v--> of its size in place of <!--v:light held in the vapor-->2.8%<!--/v-->.

The Doppler background is 918 MHz wide at 110 °C and follows the root of the temperature of the atoms. The transit width gives only the ratio of speed and waist. With the speed from the background it gives the waist of the assumed profile. If the temperatures along and across the beam differ by 5 K, this waist is wrong by 0.7%, and nothing shows it.

Any mismatch of the two beams raises the area of the background over that of the line ([chapter 7](../07_background/README.md)). Without the wide sweep the mismatch is unknown, and with it the polarizability. Only the width by collisions follows the density. The width that remains in a cold cell contains foreign gas, fast laser noise and the error of the natural width, 13 kHz.

## Helium from the air

Helium of the air passes through the glass. Its width grows as

$$ \gamma(t) = \gamma_\infty \left( 1 - e^{-t/\tau} \right) . $$

Two measurements in borosilicate glass ([Dellis et al. 2016](https://doi.org/10.1364/OL.41.002775), [Carlé et al. 2023](https://doi.org/10.1063/5.0151899)) give $\tau$ = <!--v:filling, 130 °C-->0.6 to 5 years<!--/v--> at 130 °C and <!--v:filling, 25 °C-->12 to 90 years<!--/v--> at 25 °C. Neon needs centuries. With the coefficient of 5S → 5D, $\gamma_\infty$ is 0.2 MHz, and the lines of 2025 allow less than half of it. For $\tau$ = 1 year, one width a week with an error of 30 kHz gives $\tau$ to <!--v:time constant, 2 years-->25%<!--/v--> after two years.

## The magnetic field, with a coil

The linear Zeeman shifts of 5S and 6S are equal and cancel. The quadratic shift is left. For ⁸⁵Rb F = 3 it is 2.09 kHz in a field of 1 G at the sublevel m = 0 and zero at m = ±3 (Fig. 15.2a). The field of the Earth changes the distance between the two lines of ⁸⁵Rb by only <!--v:distance in 0.5 G-->0.7 kHz<!--/v-->, so the line alone does not show it.

A coil makes a small field visible. The field $b$ of the coil adds to the unknown field $B$ along its axis, and the quadratic shift contains the product $2bB$. It changes its sign when the current is reversed. The sublevels m = ±3 stay in place and are the reference inside the same line, so a drift of the laser does no harm.

<p align="center">
  <img src="images/field.png" width="100%" alt="Quadratic shift of the sublevels against the magnetic field, the line without a field and at 50 G, and the error of the unknown field against the field of the coil">
</p>

**Fig. 15.2. The line as a magnetometer.** *(a) Shift of the sublevels m of ⁸⁵Rb F = 3, for positive m (solid) and negative m (dashed). (b) The line without a field and at 50 G. (c) Error of the unknown field after one hour, calculated (line) and from fits of simulated hours (circles).*

One hour of sweeps with the spectrometer of 2025 gives the unknown field to <!--v:field, 20 G-->18 mG<!--/v--> with a coil of 20 G and to <!--v:field, 50 G-->1.6 mG<!--/v--> with 50 G. The current flows in both directions and is switched off for a third of the time each. In <!--v:simulated hours-->160<!--/v--> simulated hours with hidden fields up to 0.5 G the fit finds these fields, with deviations of <!--v:scatter of the field-->0.92 ± 0.05<!--/v--> times the reported error. The same fit gives the field of the coil per ampere. The current must have the same size in both directions. A difference of one part in 10⁴ looks like <!--v:current, 50 G-->2.5 mG<!--/v--> at 50 G.

## What must come from outside

The two-photon coupling is calculated from published dipole elements to 0.2%. The natural width and the decay of 6S are known from other measurements. The profile of the beam and its polarization must be measured. The absolute density of the vapor enters the self-broadening coefficient and the effect of the trapped light.

## How to repeat

```bash
python chapters/15_self_calibration/run.py      # figure and tables, half a minute
python chapters/15_self_calibration/field.py    # the magnetic field with a coil, two minutes
python chapters/15_self_calibration/checks.py   # checks
```
