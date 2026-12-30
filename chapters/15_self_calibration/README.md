# 15. Calibrating the experiment with its own spectra

This chapter simulates a measurement that has not been performed yet. One day of recording with five series would determine most parameters of the experiment from the spectra themselves. The calculated statistical uncertainties are <!--v:intensity-->0.3%<!--/v--> for the intensity at the atoms, <!--v:waist-->0.2%<!--/v--> for the waist, <!--v:temperature of the atoms-->1.8 K<!--/v--> for the atomic temperature and <!--v:polarizability-->0.4%<!--/v--> for the polarizability. The detector compression is determined to <!--v:loss of the detector-->0.2%<!--/v--> of the signal. The beam profile has to be measured with a camera.

The reference of these calibrations is contained in the data, either a property of the atom or the frequency of the modulator. A drift of another instrument cannot affect them.

<p align="center">
  <img src="images/self_calibration.png" width="100%" alt="Increase of the uncertainties of sixteen parameters if one series of the day is omitted, and collisional width by helium that permeates into the cell">
</p>

**Fig. 15.1. Self-calibration in one day of recording.** *(a) Calculated increase of the statistical uncertainty of each parameter if one series is omitted and its time is distributed over the others. The labels state the uncertainty for the complete schedule. Small points: changes by less than 15%. Gray area: the parameter is undetermined. All parameters are fitted together. (b) Collisional width by atmospheric helium that permeates into a new cell through borosilicate glass of 1 to 2 mm, for two measured permeation constants.*

## Schedule of the measurement

The schedule comprises 5.5 hours of recording. One hour is assigned to two lower powers, one to five modulation depths at 225 mW, and one to the same modulation depths with a neutral density filter before the detector. Two hours are assigned to 70, 90 and 125 °C with modulation, and half an hour to a wide sweep over the Doppler background.

The waist is 25 µm, and the vapor temperature is 110 °C in all other series. The laser frequency is stable to 0.1 MHz from sweep to sweep. Alternating settings reduce its drift to 3 kHz. With a free center in every sweep the polarizability is still determined to <!--v:free laser-->0.5%<!--/v-->.

## Determining each parameter

The replicas of the line lie at exact multiples of the modulation frequency, which determines the frequency scale and the curvature of the sweep. A neutral density filter with a transmission of 30% changes only the signal. Without this filter the detector compression is determined to <!--v:loss of the detector, no gray filter-->0.3%<!--/v--> (Fig. 15.1a). The relative uncertainty of the radiation trapping is then <!--v:light held in the vapor, no gray filter-->3.5%<!--/v-->, compared with <!--v:light held in the vapor-->2.8%<!--/v--> for the complete schedule.

The Doppler background has a width of 918 MHz at 110 °C and scales with the square root of the atomic temperature. The transit width determines only the ratio of speed and waist. With the speed from the background it yields the waist of the assumed profile. If the temperatures along and perpendicular to the beam differ by 5 K, this waist has an error of 0.7% that the spectra do not reveal.

Any mismatch of the two beams increases the area of the background relative to that of the line ([chapter 7](../07_background/README.md)). Without the wide sweep the mismatch is undetermined, and with it the polarizability. Only the collisional width by rubidium is proportional to the density. The width that remains in a cold cell contains foreign gas, fast laser noise and the uncertainty of the natural width, 13 kHz.

## Helium permeation through the cell walls

Atmospheric helium permeates through the glass. Its collisional width increases as

$$ \gamma(t) = \gamma_\infty \left( 1 - e^{-t/\tau} \right) . $$

Two measurements in borosilicate glass ([Dellis et al. 2016](https://doi.org/10.1364/OL.41.002775), [Carlé et al. 2023](https://doi.org/10.1063/5.0151899)) give $\tau$ = <!--v:filling, 130 °C-->0.6 to 5 years<!--/v--> at 130 °C and <!--v:filling, 25 °C-->12 to 90 years<!--/v--> at 25 °C. For neon the time constant is centuries. With the coefficient of 5S → 5D, $\gamma_\infty$ is 0.2 MHz, and the lines of 2025 allow less than half of this value. For $\tau$ = 1 year, weekly measurements of the width with an uncertainty of 30 kHz determine $\tau$ to <!--v:time constant, 2 years-->25%<!--/v--> after two years.

## Measuring the magnetic field with a coil

<p align="center">
  <img src="images/field.png" width="100%" alt="Quadratic shift of the sublevels against the magnetic field, the line without a field and at 50 G, and the uncertainty of the unknown field against the field of the coil">
</p>

**Fig. 15.2. Magnetometry with the two-photon line.** *(a) Shift of the sublevels m of ⁸⁵Rb F = 3, for positive m (solid) and negative m (dashed). (b) Line without a field and at 50 G. (c) Uncertainty of the unknown field after one hour, calculated (line) and from fits of simulated hours (circles).*

The linear Zeeman shifts of 5S and 6S are equal and cancel. The quadratic shift remains. For ⁸⁵Rb F = 3 it is 2.09 kHz in a field of 1 G for the sublevel m = 0 and zero for m = ±3 (Fig. 15.2a). The magnetic field of the Earth changes the separation of the two lines of ⁸⁵Rb by only <!--v:distance in 0.5 G-->0.7 kHz<!--/v-->, so the line alone does not resolve it.

A coil makes a small field measurable. The field $b$ of the coil adds to the unknown field $B$ along its axis, and the quadratic shift contains the product $2bB$. This term changes its sign when the current is reversed. The sublevels m = ±3 are not shifted and provide a reference within the same line, so the measurement is insensitive to a drift of the laser.

One hour of sweeps with the spectrometer of 2025 determines the unknown field to <!--v:field, 20 G-->18 mG<!--/v--> with a coil of 20 G and to <!--v:field, 50 G-->1.6 mG<!--/v--> with 50 G. The recording time is divided equally between the two current directions and zero current. In <!--v:simulated hours-->160<!--/v--> simulated hours with hidden fields up to 0.5 G the fit recovers these fields, with deviations of <!--v:scatter of the field-->0.92 ± 0.05<!--/v--> times the reported uncertainty. The same fit yields the field of the coil per ampere. The current must have the same magnitude in both directions. A relative difference of 10⁻⁴ is equivalent to a field of <!--v:current, 50 G-->2.5 mG<!--/v--> at 50 G.

## Quantities from external measurements

The two-photon matrix element is calculated from published dipole matrix elements to 0.2%. The natural width and the decay of 6S are known from other measurements. The beam profile and the polarization have to be measured. The absolute vapor density enters the self-broadening coefficient and the effect of radiation trapping.

## Reproducing the results

```bash
python chapters/15_self_calibration/run.py      # figure and tables, half a minute
python chapters/15_self_calibration/field.py    # magnetic field with a coil, two minutes
python chapters/15_self_calibration/checks.py   # checks
```
