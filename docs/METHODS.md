# Methods

The analysis derives the self-broadening coefficient from the oscilloscope traces in three steps: a frequency axis for every sweep, a line for every condition and a joint fit of all conditions. The digital twin then processes simulated traces with the same steps. All frequencies, widths and detunings on this page refer to the two-photon transition and are twice those of the laser.

## Calibrating the frequency axis

<p align="center">
  <img src="../figures/calibration.png" width="100%" alt="A sweep with the modulator on, the deviation from a linear sweep, and the sweep rates">
</p>

**Fig. M1. Frequency calibration.** *(a) One calibration sweep with the fit of seven equidistant lines. The arrow indicates this distance for the laser frequency and for the sum of the two photon frequencies. (b) Deviation of the replicas from a linear sweep against the time since the start of the sweep, averaged over the sweeps above 70 °C with at least four replicas. Error bars: from the scatter between the calibration blocks. (c) Sweep rate of each calibration block on the transition axis.*

The modulator adds sidebands to the light at multiples of 12.5 MHz from the carrier. The two photons can originate from different sidebands, so a sweep with the modulator on contains replicas of the line (Fig. M1a). Between neighboring replicas the laser frequency changes by 6.25 MHz, half of the modulation frequency, and the sum of the two photon frequencies by 12.5 MHz ([explanation](wiki/modulation-sidebands.md)). The time between two replicas yields the sweep rate. The 105 calibration sweeps were recorded before and after the power series of each component, and at each temperature of the temperature series.

Between 0.2 and 0.9 s after its start the sweep is linear within 20 kHz (Fig. M1b). In the first 0.2 s it deviates by −0.13 MHz, which changes the sweep rate of a calibration block by at most 0.15%. The rate varies by 0.34% from sweep to sweep and changes by 0.8% (rms) during a power series (Fig. M1c). Both variations exceed the statistical uncertainty. The rate of a calibration block is therefore known to 0.5 to 0.8%, and this uncertainty enters the fits as described below.

## Modeling the noise

<p align="center">
  <img src="../figures/noise_and_signal.png" width="100%" alt="Variance of the noise against the signal, height of the line against the power, and the mean residual of all fits">
</p>

**Fig. M2. Noise, signal and residuals.** *(a) Variance of the noise above that of the baseline, for the 32 conditions. Line: median of the fitted slopes, b = 0.87 mV. (b) Height of the lines at 130 °C against the drive power. The straight lines are square laws through the last point. (c) Mean residual of the 159 fitted profiles in bins of 0.5 MHz, in units of its standard error. Gray: one standard error.*

The second differences of neighboring samples contain the noise and are insensitive to the line. Their variance increases in proportion to the signal, with the same coefficient in all conditions (Fig. M2a). This contribution is the shot noise of the detected light. Every sample is weighted with the inverse of its variance in the noise model, σ² = a² + bV, where a² is the variance at the baseline. The strongest lines have a higher noise on their slopes, which originates from fast frequency noise of the laser. The corresponding third term of the noise model ([chapter 8](../chapters/08_recording/README.md)) changes the self-broadening coefficient by less than 0.1 kHz per 10¹² cm⁻³.

The height of the lines increases by two orders of magnitude with the drive power (Fig. M2b). It deviates by up to 30% from the square law of a weak two-photon transition, for a reason not yet known ([chapter 16](../chapters/16_data_2025/README.md)). The mean residual of all fits is consistent with zero (χ² = 82 for 72 bins), which tests the line model beyond the noise of a single sweep.

## Line model

An atom crosses the beam on a straight trajectory at the distance $r$ from the axis, at the axial position $z$ and with the transverse speed $v$. The two-photon excitation follows the intensity along the trajectory, $u(t)$ in units of the intensity at the center, and so does the light shift $S_0 u(t)$. In the weak-field limit the spectrum of this atom is the squared Fourier transform

$$ |a(\nu)|^2 = \left| \int u(t) \exp\left[ 2\pi i \left( S_0 \int^t u(t') dt' - \nu t \right) \right] dt \right|^2 . $$

The line of the vapor is the integral over the flux of atoms through the detected length,

$$ L(\nu) \propto \iiint v^2 e^{-v^2 / 2 s^2} |a(\nu)|^2 \quad dv \quad dr \quad dz , \qquad s = \sqrt{k_B T / m} . $$

The natural width of 3.49 MHz and the collisional width are the same for every atom and enter as one Lorentzian. The frequency noise of the laser enters as a Gaussian. Its full width at half maximum is called the laser linewidth here. The chapters state its rms value, which is smaller by a factor of 2.355. The [code](../rb5s6s/line.py) evaluates the integral by quadrature. A Monte Carlo calculation with randomly sampled atoms yields the same width within its statistical uncertainty of 0.003 MHz. For a thin slice of a Gaussian beam the width agrees with the formula of Biraben et al. (1979).

The [beam](../rb5s6s/beam.py) is clipped by the 3 mm aperture of the modulator and focused by a lens of 150 mm. Its field near the focus follows from the Fresnel integral. A clipped beam diverges less along the axis than a Gaussian beam with the same waist, which is relevant over the detected length of 6.8 mm. For an input beam of 2.5 mm radius the calculated waist is about 42 µm. The profile at the focus was not measured, and the fits assume 43 ± 1 µm.

### Distribution of the light shift

<p align="center">
  <img src="../figures/light_shift.png" width="100%" alt="Distribution of the light shift over the beam, the line for three light shifts, and the third central moment">
</p>

**Fig. M3. Effect of the light shift on the line.** *(a) Distribution of the light shift, weighted with the signal. (b) Line at 130 °C for three light shifts at the center of the focus. (c) Third central moment of the line before the natural, collisional and laser broadening. Points: model. Orange line: formula below. Dashed: the same without the correlation between transit and light shift.*

For a thin slice of a Gaussian beam the density of the light shifts increases linearly up to the maximum shift $S_0$ (Fig. M3a). The central moments of the line are then

$$ \mu_1 = \frac{2}{3} S_0 , \qquad \mu_2 = \sigma_t^2 + \frac{S_0^2}{18} , \qquad \mu_3 = \frac{2}{9} S_0 \sigma_t^2 - \frac{S_0^3}{135} , $$

where $\sigma_t^2$ is the variance of the transit-time broadening. The light shift displaces the line and makes it asymmetric (Fig. M3b and c). The first term of $\mu_3$ results from the common trajectory of excitation and light shift. A model with independent transit broadening and light shift contains only the second term, so it predicts a weaker asymmetry of the opposite sign. Over the detected length of the clipped beam the third moment is about half as large as in the thin slice. The third moment is therefore a signature of the atomic trajectories. Its use requires the direction of the frequency sweep, which was not recorded in 2025. The fits of these data therefore fix the light shift at zero.

## Fitting all conditions jointly

The sweeps of one condition share a collisional width and a laser linewidth. Each sweep has its own height, center and linear background. Its frequency axis may be stretched within the calibration uncertainty, with one part common to the calibration block and one individual part. The [fit](../rb5s6s/fit.py) minimizes χ² over all these parameters. The parameters of single sweeps are eliminated analytically, so a fit of all 159 profiles takes several seconds.

In the fit of the campaign the collisional width is the same function of the density $n$ in all conditions,

$$ \Gamma_{\text{coll}} = \beta n + \Gamma_0 . $$

The width at zero density $\Gamma_0$ represents every Lorentzian broadening that is independent of the density. It absorbs the error of the assumed waist, and also a broadening by helium that may have permeated into the cell. The laser linewidth is free in each condition. Its fitted values lie between 0 and 1.5 MHz. This spread exceeds the uncertainties, so the laser was not equally stable in all conditions. With one linewidth for all of them χ² increases by 268, while the coefficient changes by only 0.1. A single condition can yield a negative collisional width, because the parameter has no lower bound and its statistical scatter averages out in the joint fit.

## Self-broadening coefficient

The vapor density follows from the temperature of the cell and the vapor pressure of Alcock et al. (1984). It increases by a factor of 48 from 70 to 130 °C, while the transit width changes by 8%. The joint fit yields β = 5.8 kHz per 10¹² cm⁻³ and a width at zero density of 22 ± 18 kHz.

<p align="center">
  <img src="../figures/robustness.png" width="100%" alt="The coefficient for other choices of the analysis, and the contributions to its uncertainty">
</p>

**Fig. M4. Dependence of the coefficient on the analysis, and its uncertainty.** *(a) Result for other choices of the analysis, with the uncertainty of the fit. (b) Contributions to the uncertainty.*

The result changes by less than its uncertainty if one temperature or the lower powers are omitted, or if another beam profile is assumed (Fig. M4a). The coefficients of the two isotopes, fitted separately, differ by two standard uncertainties. The variant with the calculated light shift assumes that all sweeps run toward higher frequency, which is not known, and its χ² is higher by 90 than that of the reference.

The uncertainty of the density (Fig. M4b) originates from the 2 °C tolerance of the thermocouples and from the 5% accuracy of the vapor-pressure law. The older law of Nesmeyanov (1963) yields a density that is 17% lower and a coefficient of 7.0. A nonlinear detector could explain the missing power broadening of the lines, and the coefficient would then be <!--n:16:beta, detector-->8.2 ± 0.7<!--/n--> ([chapter 16](../chapters/16_data_2025/README.md)).

The [theory](../rb5s6s/collisions.py) starts from the measured self-broadening of the 5S → 7S line (Zameroski et al. 2014). The van der Waals interaction broadens a line in proportion to the 2/5 power of the difference of the C₆ coefficients of the two states. The coefficients are calculated from sums over dipole matrix elements, for 7S with those of Safronova et al. (2004). Their ratio scales the measured rate to 5S → 6S. The result is 3.50 ± 0.37 kHz per 10¹² cm⁻³ at 130 °C. Most of the uncertainty is that of the measured rate, 10%. The impact formula alone, without the measured rate, gives 3.49.

## Testing the analysis with the digital twin

The [twin](../rb5s6s/twin.py) generates the sweeps of a campaign with the measured heights and noise of the 32 conditions and with the uncertainties of the frequency axis. The simulated sweeps are processed with the same noise estimate and joint fit as the data. In 240 simulated campaigns with four values of β the mean deviation from the injected value is +0.14 ± 0.05 kHz per 10¹² cm⁻³. This bias is significant but amounts to only a fifth of the standard uncertainty of one campaign. The scatter agrees with the uncertainties reported by the fit. A scan of the waist recovers the simulated focus of 43 µm with a standard deviation of 0.25 µm, close to the reported uncertainty of 0.3 µm. The twin and the fit share the line model, so this test cannot reveal an error of the model itself. The residuals of the measured profiles test the model (Fig. M2c).

## Polarizabilities

The [polarizabilities](../rb5s6s/polarizability.py) are sums over the transitions to the P levels. The 5S dipole matrix elements are from Volz and Schmoranzer (1996), Herold et al. (2012) and Leonard et al. (2015). The 6S matrix elements up to 8P are from Safronova and Safronova (2011). The matrix elements from 9P to 40P are calculated in a [Coulomb approximation](../rb5s6s/matrix_elements.py) that is scaled to the known 6S-8P matrix elements, and the continuum with a model potential (Marinescu et al. 1994).

The calculation yields a static polarizability of 5S of 318.3 atomic units, compared with the measured 318.8 ± 1.4 (Holmgren et al. 2010). Its tune-out wavelength of 790.034 nm lies 2 pm above the measured one (Leonard et al. 2015). The 6S matrix elements yield a lifetime of 45.4 ns, compared with the measured 45.57 ± 0.17 ns (Gomez et al. 2005).

### Sign of the light shift

A level of polarizability α shifts by −αE²/2 in light of rms field E. The transition therefore shifts by −[α(6S) − α(5S)]E²/2h. The frequency of the drive is lower than that of the D lines, so α(5S) = +832 atomic units is positive like the static value. The transitions from 6S to 6P, 7P and 8P have lower frequencies than the drive and make α(6S) = −299 negative. The difference is −1132 atomic units, and the light increases the transition frequency.

Orson et al. (2021) define the shift as ½[α(5S) − α(6S)]E², which is the same expression. They print α(5S) − α(6S) = −1093 atomic units and obtain −0.66 MHz at 0.8 W and a waist of 63 µm. A later paper of the same group also states a shift of this sign (Ayachitula et al. 2024). The value calculated here is +1132 atomic units, which gives +0.68 MHz. The published sign would require α(6S) = +1925 atomic units at 993 nm. The positive terms of the sum add up to only +649.

The published sign corresponds to Equation (2) of Martin et al. (2019), which has a minus sign in front of the usual definition of the polarizability. Orson et al. cite this work for their method and do not print their own definition. The 5S → 5D line at 778.1 nm provides a test, because its light shift has been measured. It is negative, −2.5(2) × 10⁻¹³ of the frequency per mW/mm² (Martin et al. 2019). The definition used here gives −2.4 × 10⁻¹³ from the ground state alone, which dominates at this wavelength. The spectra of 5S → 6S that Gokhroo et al. (2022) measured near a nanofiber are described considerably better with the sign used here than with the opposite one ([chapter 18](../chapters/18_other_lines/README.md)). They do not determine the magnitude of the light shift, because the power at the nanofiber is unknown. A measurement at several powers against a stable reference would resolve the discrepancy directly.

## Limits of the model

- The excitation is treated in the weak-field limit. Saturation and the depletion of the ground state are neglected. The complete model of [chapter 16](../chapters/16_data_2025/README.md) contains both effects and radiation trapping. Radiation trapping broadens the lines in the same way as collisions. With the calculated magnitudes of these effects the coefficient is therefore smaller, <!--n:16:beta-->3.7 ± 0.7<!--/n--> kHz per 10¹² cm⁻³. If saturation and radiation trapping each have a magnitude between zero and the calculated one, it is <!--n:16:one coefficient-->6 ± 2<!--/n-->.
- The retroreflected beam is assumed to overlap the forward beam with the same focus.
- The collisional width is assumed to be the same for all speeds and all temperatures at a given density. The impact theory predicts an increase with the 0.3 power of the temperature, by 5% between 70 and 130 °C.
- The temperature of the vapor is that of the thermocouples on the copper block. A colder point in the cell would reduce the density and increase the coefficient.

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
