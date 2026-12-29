# Methods

The analysis goes from the oscilloscope traces to the self-broadening coefficient in three steps: a frequency axis for every sweep, a line for every condition and a joint fit of all conditions. The digital twin then sends simulated traces through the same steps. All frequencies, widths and detunings on this page are those of the two-photon transition, which are twice those of the laser.

## Frequency axis

The modulator adds sidebands to the light at multiples of 12.5 MHz from the carrier. The two photons can come from different sidebands, so a sweep with the modulator on shows copies of the line (Fig. M1a). From one copy to the next the laser moves by 6.25 MHz, half the modulation frequency, and the sum of the two photons by 12.5 MHz ([explanation](wiki/modulation-sidebands.md)). The time between two copies gives the sweep rate. The 105 calibration sweeps were recorded before and after the power series of each component, and at each temperature of the temperature series.

<p align="center">
  <img src="../figures/calibration.png" width="100%" alt="A sweep with the modulator on, the deviation from a linear sweep, and the sweep rates">
</p>

**Fig. M1. Frequency calibration.** *(a) One calibration sweep with the fit of seven lines at equal distances. The arrow gives this distance for the laser and for the sum of the two photons. (b) Position of the lines after a linear fit, averaged over the sweeps above 70 °C with at least four lines. (c) Sweep rate of each calibration block on the transition axis.*

The sweep is linear within 25 kHz over the recorded second. Its rate scatters by 0.34 percent from sweep to sweep and changes by 0.8 percent (rms) during a power series. Both changes exceed the statistical error. The rate of a calibration block is therefore known to 0.5 to 0.8 percent, and this error enters the fits as described below.

## Noise

The second differences of neighboring samples contain the noise and not the line. Their variance grows in proportion to the signal, with the same coefficient in all conditions (Fig. M2a). This is the shot noise of the detected light. Every sample is weighted with the noise that this law gives, σ² = a² + bV, where a² is the variance at the baseline. The strongest lines have more noise on their slopes, which comes from fast noise of the laser frequency. This third term, shown in [chapter 8](../chapters/08_recording/README.md), changes the coefficient below by less than 0.1.

<p align="center">
  <img src="../figures/noise_and_signal.png" width="100%" alt="Variance of the noise against the signal, height of the line against the power, and the mean residual of all fits">
</p>

**Fig. M2. Noise, signal and residuals.** *(a) Variance of the noise above that of the baseline, for the 32 conditions. (b) Height of the lines at 130 °C against the drive power. The lines are square laws through the last point. (c) Mean residual of the 159 fitted profiles in bins of 0.5 MHz, in units of its standard error.*

The height of the lines grows by two orders of magnitude with the drive power. It deviates by up to 30 percent from the square law of a weak two-photon transition, for a reason not yet known ([chapter 16](../chapters/16_data_2025/README.md)). The mean residual of all fits is consistent with zero (χ² = 82 for 72 bins), which tests the line model beyond the noise of a single sweep.

## Line model

An atom crosses the beam on a straight path at the distance $b$ from the axis, at the position $z$ along it and with the transverse speed $v$. The two-photon excitation follows the intensity along the path, $u(t)$ in units of the intensity at the center, and so does the light shift $S_0 u(t)$. In the weak-field limit the spectrum of this atom is the squared Fourier transform

$$ |a(\nu)|^2 = \left| \int u(t) \exp\left[ 2\pi i \left( S_0 \int^t u(t') dt' - \nu t \right) \right] dt \right|^2 . $$

The line of the vapor is the sum over the flux of atoms through the collected length,

$$ L(\nu) \propto \iiint v^2 e^{-v^2 / 2 s^2} |a(\nu)|^2 \quad dv \quad db \quad dz , \qquad s = \sqrt{k_B T / m} . $$

The natural width of 3.49 MHz and the collisional width are the same for every atom and enter as one Lorentzian. The laser linewidth enters as a Gaussian. The [code](../rb5s6s/line.py) computes the sum by quadrature. A second calculation with atoms drawn at random gives the same width within its statistical error of 0.003 MHz. For a thin slice of a Gaussian beam the width agrees with the formula of Biraben et al. (1979).

The [beam](../rb5s6s/beam.py) is clipped by the 3 mm aperture of the modulator and focused by a lens of 150 mm. Its field near the focus follows from the Fresnel integral. A clipped beam spreads less along the axis than a Gaussian beam with the same waist, which matters over the 6.8 mm that the detector sees. For an input beam of 2.5 mm radius the calculated waist is about 42 µm. The profile at the focus was not measured, and the fits assume 43 ± 1 µm.

### Light-shift distribution

<p align="center">
  <img src="../figures/light_shift.png" width="100%" alt="Distribution of the light shift over the beam, the line for three light shifts, and the third central moment">
</p>

**Fig. M3. The light shift in the line.** *(a) Distribution of the light shift, weighted with the signal. (b) The line at 130 °C for three light shifts at the center of the focus. (c) Third central moment of the line before the natural, collisional and laser broadening. Points: model. Orange line: formula below. Dashed: the same without the correlation between transit and light shift.*

For a thin slice of a Gaussian beam the density of light shifts rises linearly up to the largest shift $S_0$. The central moments of the line are then

$$ \mu_1 = \frac{2}{3} S_0 , \qquad \mu_2 = \sigma^2 + \frac{S_0^2}{18} , \qquad \mu_3 = \frac{2}{9} S_0 \sigma^2 - \frac{S_0^3}{135} , $$

where $\sigma^2$ is the variance of the transit broadening. The first term of $\mu_3$ exists because the excitation and the light shift follow the same path. A model that treats transit and light shift as independent has only the second term, so it predicts a weaker asymmetry of the opposite sign. Over the collected length of the clipped beam the third moment is about half as large as in the thin slice. The third moment is therefore a signature of the atomic paths. Its use requires the direction of the frequency sweep, which was not recorded in 2025. The fits of these data therefore hold the light shift at zero.

## Joint fit

The sweeps of one condition share a collisional width and a laser linewidth. Each sweep has its own height, center and linear background. Its frequency axis may stretch within the calibration errors, with one part common to the calibration block and one part of its own. The [fit](../rb5s6s/fit.py) minimizes χ² over all these parameters. The parameters of single sweeps are eliminated analytically, so a fit of all 159 profiles takes a few seconds.

In the fit of the campaign the collisional width is the same function of the density $n$ in all conditions,

$$ \Gamma_{\text{coll}} = \beta n + \Gamma_0 . $$

The offset $\Gamma_0$ stands for every Lorentzian broadening that does not depend on the density. It takes up the error of the assumed waist, and also a broadening by helium that may have entered the cell. The laser linewidth stays free in each condition. Its fitted values lie between 0 and 1.6 MHz. This spread is larger than the errors, so the laser was not equally stable in all conditions. With one linewidth for all of them χ² grows by 268, while the coefficient changes by only 0.1. A single condition can give a negative collisional width, because the parameter has no lower bound and its noise averages out in the joint fit.

## Self-broadening

The vapor density follows from the temperature of the cell and the vapor pressure of Alcock et al. (1984). It grows by a factor of 48 from 70 to 130 °C, while the transit width changes by 8 percent. The joint fit gives β = 5.8 kHz per 10¹² cm⁻³ and an offset of 22 ± 18 kHz.

<p align="center">
  <img src="../figures/robustness.png" width="100%" alt="The coefficient for other choices of the analysis, and the contributions to its uncertainty">
</p>

**Fig. M4. Robustness and uncertainty of the coefficient.** *(a) Result for other choices of the analysis, with the error of the fit. (b) Contributions to the uncertainty.*

The result does not depend on the part of the data that is used, within the errors, nor on the shape assumed for the beam. The two isotopes differ by two standard errors. The variant with the calculated light shift assumes that all sweeps run toward higher frequency, which is not known, and its χ² is higher by 90 than that of the reference. The uncertainty of the density comes from the 2 °C tolerance of the thermocouples and from the 5 percent accuracy of the vapor-pressure law. The older law of Nesmeyanov (1963) gives a density 17 percent lower and a coefficient of 7.0. A detector that is not linear could explain the missing saturation of the lines, and with it the coefficient would be <!--n:16:beta, detector-->8.2 ± 0.7<!--/n--> ([chapter 16](../chapters/16_data_2025/README.md)).

The [theory](../rb5s6s/collisions.py) starts from the measured self-broadening of the 5S → 7S line (Zameroski et al. 2014). The van der Waals interaction broadens a line in proportion to the 2/5 power of the difference of the C₆ coefficients of the two states. The coefficients are calculated from sums over dipole matrix elements, for 7S with those of Safronova et al. (2004). Their ratio scales the measured rate to 5S → 6S. The result is 3.50 ± 0.37 kHz per 10¹² cm⁻³ at 130 °C. Most of the uncertainty is that of the measured rate, 10 percent. The impact formula alone, without the measured rate, gives 3.49.

## Digital twin

The [twin](../rb5s6s/twin.py) draws the sweeps of a campaign with the measured heights and noise of the 32 conditions and with the errors of the frequency axis. The simulated sweeps go through the noise estimate and the joint fit as the data do. In 240 simulated campaigns with four values of β the mean deviation from the injected value is +0.14 ± 0.05 kHz per 10¹² cm⁻³. This bias is significant but only a fifth of the standard error of one campaign. The scatter agrees with the errors that the fit reports. A scan of the waist finds the simulated focus of 43 µm with a scatter of 0.25 µm, close to the error of 0.3 µm that it reports. The twin and the fit share the line model, so this test cannot reveal an error of the model itself. The residuals of the measured profiles test the model (Fig. M2c).

## Polarizabilities

The [polarizabilities](../rb5s6s/polarizability.py) are sums over the transitions to the P levels. The 5S dipole elements are from Volz and Schmoranzer (1996), Herold et al. (2012) and Leonard et al. (2015). The 6S elements up to 8P are from Safronova and Safronova (2011). The elements from 9P to 40P come from a [Coulomb approximation](../rb5s6s/matrix_elements.py) that is scaled to the known 6S-8P elements, and the continuum from a model potential (Marinescu et al. 1994).

The calculation gives a static polarizability of 5S of 318.3 atomic units, against the measured 318.8 ± 1.4 (Holmgren et al. 2010). Its tune-out wavelength of 790.034 nm lies 2 pm above the measured one (Leonard et al. 2015). The 6S elements give a lifetime of 45.4 ns, against the measured 45.57 ± 0.17 ns (Gomez et al. 2005).

### Sign of the light shift

A level of polarizability α shifts by −αE²/2 in light of rms field E. The transition therefore shifts by −[α(6S) − α(5S)]E²/2h. The drive lies below the D lines in frequency, so α(5S) = +832 atomic units is positive like the static value. The transitions from 6S to 6P, 7P and 8P lie below the drive and make α(6S) = −299 negative. The difference is −1132 atomic units, and the light raises the transition frequency.

Orson et al. (2021) give the shift as ½[α(5S) − α(6S)]E², which is the same expression. They print α(5S) − α(6S) = −1093 atomic units and obtain −0.66 MHz at 0.8 W and a waist of 63 µm. The same group gives a shift of this sign also in a later paper (Ayachitula et al. 2024). The value calculated here is +1132 atomic units, which gives +0.68 MHz. The published sign would need α(6S) = +1925 atomic units at 993 nm. The positive terms of the sum add up to only +649.

The published sign is the one that Equation (2) of Martin et al. (2019) gives, which has a minus sign in front of the usual definition of the polarizability. Orson et al. cite this work for their method and do not print their own definition. The 5S → 5D line at 778.1 nm offers a test, because its light shift has been measured. It is negative, −2.5(2) × 10⁻¹³ of the frequency per mW/mm² (Martin et al. 2019). The definition used here gives −2.4 × 10⁻¹³ from the ground state alone, which dominates at this wavelength. Lines of 5S → 6S that Gokhroo et al. (2022) measured near a nanofiber are described much better with the sign used here than with the opposite one ([chapter 18](../chapters/18_other_lines/README.md)). They do not measure the light shift, because the power at the nanofiber is not known. A measurement at several powers against a stable reference would decide the question directly.

## Limits of the model

- The excitation is treated as weak. Saturation and the depletion of the ground state are left out, in line with the square law of Fig. M2b. The complete model of [chapter 16](../chapters/16_data_2025/README.md) contains both, and also the light that a dense vapor traps. This light broadens the lines as collisions do, so the coefficient is smaller. It is <!--n:16:beta-->3.7 ± 0.7<!--/n--> kHz per 10¹² cm⁻³ with the error of the fit, or <!--n:16:beta, both limits-->1.5 ± 0.4<!--/n--> if the width at zero density has to be positive.
- The returning beam is assumed to overlap the forward beam with the same focus.
- The collisional width is taken as the same for all speeds and all temperatures at a given density. The impact theory expects it to grow with the 0.3 power of the temperature, by 5 percent between 70 and 130 °C.
- The temperature of the vapor is that of the thermocouples on the copper block. A colder point in the cell would lower the density and raise the coefficient.

## References

- C. B. Alcock, V. P. Itkin and M. K. Horrigan, Can. Metall. Q. 23, 309 (1984).
- R. Ayachitula et al., [Phys. Rev. A 110, 022803](https://doi.org/10.1103/PhysRevA.110.022803) (2024).
- F. Biraben, M. Bassini and B. Cagnac, "Line-shapes in Doppler-free two-photon spectroscopy. The effect of finite transit time", J. Phys. (Paris) 40, 445 (1979).
- V. Gokhroo, F. Le Kien and S. Nic Chormaic, [J. Phys. B 55, 125301](https://doi.org/10.1088/1361-6455/ac6bd4) (2022).
- E. Gomez, F. Baumer, A. D. Lange, G. D. Sprouse and L. A. Orozco, [Phys. Rev. A 72, 012502](https://doi.org/10.1103/PhysRevA.72.012502) (2005).
- C. D. Herold et al., [Phys. Rev. Lett. 109, 243003](https://doi.org/10.1103/PhysRevLett.109.243003) (2012).
- W. F. Holmgren, M. C. Revelle, V. P. A. Lonij and A. D. Cronin, [Phys. Rev. A 81, 053607](https://doi.org/10.1103/PhysRevA.81.053607) (2010).
- R. H. Leonard et al., [Phys. Rev. A 92, 052501](https://doi.org/10.1103/PhysRevA.92.052501) (2015).
- M. Marinescu, H. R. Sadeghpour and A. Dalgarno, [Phys. Rev. A 49, 982](https://doi.org/10.1103/PhysRevA.49.982) (1994).
- K. W. Martin et al., [Phys. Rev. A 100, 023417](https://doi.org/10.1103/PhysRevA.100.023417) (2019).
- A. N. Nesmeyanov, *Vapor Pressure of the Chemical Elements* (Elsevier, 1963).
- S. T. Orson, C. D. McLaughlin, M. D. Lindsay and R. J. Knize, [J. Phys. B 54, 175001](https://doi.org/10.1088/1361-6455/ac2812) (2021).
- M. S. Safronova, C. J. Williams and C. W. Clark, [Phys. Rev. A 69, 022509](https://doi.org/10.1103/PhysRevA.69.022509) (2004).
- M. S. Safronova and U. I. Safronova, [Phys. Rev. A 83, 052508](https://doi.org/10.1103/PhysRevA.83.052508) (2011).
- U. Volz and H. Schmoranzer, Phys. Scr. T65, 48 (1996).
- N. D. Zameroski, G. D. Hager, C. J. Erickson and J. H. Burke, [J. Phys. B 47, 225205](https://doi.org/10.1088/0953-4075/47/22/225205) (2014).
