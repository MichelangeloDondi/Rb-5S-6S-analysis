# Methods

[Experimental design for the next campaign](CAMPAIGN.md)

## Doppler-free spectroscopy

A 993 nm beam from a Ti:sapphire laser passes an electro-optic modulator and is focused by a 150 mm lens into a heated
rubidium vapor cell. A second, identical lens and a flat mirror send it back along the same path. Absorbing one photon
from each direction cancels the first-order Doppler shift, so the 5S₁/₂ → 6S₁/₂ line is a few megahertz wide although
the vapor is hot. The excited atoms are detected on their cascade through 5P₁/₂, as 795 nm fluorescence on a
photomultiplier behind narrow-band filters. Four hyperfine components are recorded, ⁸⁷Rb F = 2 → 2 and 1 → 1 and ⁸⁵Rb
F = 3 → 3 and 2 → 2, while the laser frequency is swept slowly. The same line serves as a 993 nm frequency reference
(Nieddu et al. 2019). The bench is described in [APPARATUS.md](APPARATUS.md).

### Frequency calibration

The modulator, driven at 12.5 MHz, puts sidebands on the light. Their pairs form a comb of
copies of the line spaced by 6.25 MHz on the laser axis. Fitting the comb on dedicated calibration traces gives the sweep
rate. The sweep is linear to better than 0.3 percent over its central part, with deviations of up to about 2 percent
at its edges.

### Power and temperature scans

The 24-hour campaign of 17 and 18 July 2025 varied one parameter at a time. The power ran from 25 to
225 mW at 130 °C, and the temperature from 70 to 130 °C at 225 mW. The vapor density increases by a factor of about 48 across the temperature series, whereas the transit width changes by about 8 percent. Collisional broadening therefore varies strongly relative to the transit width.

## Trajectory-resolved line shape

Each atom crosses the focus on a straight path with a thermal velocity. Along that path its two-photon Rabi frequency
and its light shift (Grimm et al. 2000) both follow the local intensity. One path therefore sets both how long the
atom interacts, its transit width (Biraben et al. 1979), and which shifts it sees. The model computes each atom's line from
its excitation along the path, in the weak-field limit, and sums these lines (`rb5s6s/volume_line.py`). The natural
width of 6S (3.49 MHz), a collisional width proportional to the density and the laser's frequency noise are the same
for every atom and are applied to the sum.

For a single slice of a Gaussian beam, weighting each point by its two-photon rate gives a distribution of shifts. It
rises linearly from zero to the shift on the axis, on the high-frequency side for the sign of Δα used here. The
collected length mixes such slices. The distribution shapes the line and can in principle be read from its higher
moments. The 2025 traces do not fix the light shift, since the frequency origin of each trace is arbitrary.

The focus is that of a beam clipped by the modulator's 3 mm aperture. For a Gaussian input of 2.5 mm radius with
M² = 1, clipped by that aperture and focused by the lens, the calculated waist is about 42 µm. No beam profile was measured at the focus. The fits assume a waist of 43 ± 1 µm.

## Digital twin of the measurement

The twin draws synthetic traces from the trajectory-resolved line, or from the earlier
[separable](wiki/the-light-shift-distribution.md#single-atom-spectral-response) one. It adds noise following the noise model
σ(V) measured per condition on the 2025 traces, with the correlation time of the fit residuals. It can quantize them
as the digitizer did (`rb5s6s/forecast.py`, `rb5s6s/noise.py`). Fitting such traces with the estimator used on
data tests it on a known truth, so a bias or a too-small error bar shows up before any real trace is read. The same
twin forecasts the precision of a configuration that has not been measured. The short example draws repeats of one condition from the trajectory-resolved line, with
independent noise that follows the noise model measured on the bench, and recovers both widths ([example](../examples/synthetic_recovery.py)).

## Self-broadening of the 5S-6S line

Fits of one peak at a time give 4.9 to 8.0 kHz per 10¹² cm⁻³ ([table](../results/beta_self.csv)). A joint fit of the 2025
line traces (159 traces of the campaign and 72 from two other July sessions) profiles out the light-shift coefficient.
At the assumed waist of 43 µm it gives a preliminary estimate of 5.06 kHz per 10¹² cm⁻³, with a conditional 95 percent
interval from 4.85 to 5.29 ([table](../results/global_dataset_fit.csv)). The joint fit uses the
[separable](wiki/the-light-shift-distribution.md#single-atom-spectral-response) line model and a free laser width at each
temperature. The fitted laser width increases from 0.22 to 1.00 MHz between 70 and 130 °C. Since the laser does not
depend on the cell, this increase indicates a trade-off between the laser width and the other widths. The collisional width is then determined mainly by the Lorentzian shape of the line. The beam waist is the largest
uncertainty: between 41 and 45 µm the fitted coefficient varies from 2.5 to 7.3 kHz per 10¹² cm⁻³
([table](../results/beta_self_waist_scan.csv)).

The theoretical expectation starts from the measured self-broadening of the 5S → 7S line (Zameroski et al. 2014).
Impact theory scales it to 5S → 6S by the 2/5 power of the ratio of the van der Waals coefficient differences, with a
small exchange correction. This gives 3.50 ± 0.37 kHz per 10¹² cm⁻³ at 130 °C ([table](../results/beta_self_theory.csv)).
The uncertainty combines that of the measured rate, 10.1 percent, with the change of the result when each input of the scaling is displaced by its uncertainty.
The scaling assumes that the scale error of the impact recipe, 0.2 percent on the 5S → 7S line, is the same for
5S → 6S. A departure from this assumption is not included in the uncertainty.

### Systematic uncertainties of the linewidth slope

The model-independent estimate uses the half-maximum width of each trace after a boxcar smoothing of 21 samples
(0.89 MHz). The widths of the repeats of a condition are averaged. A straight-line fit of the total width as a function of the atomic density gives 10.2 ± 3.5 kHz per 10¹² cm⁻³ ([table](../results/beta_self_probe.csv)). The uncertainty is the standard error from the scatter of the widths about the line, about three times the error propagated from the uncertainties of the widths. It pools the four hyperfine lines and takes the 130 °C condition of the power series as its highest temperature. With two degrees of freedom the 95 percent interval is −5 to 25 kHz per 10¹² cm⁻³. The sixteen condition widths are tabulated in
[beta_self_pooled_inputs.csv](../results/beta_self_pooled_inputs.csv), and the slope, its standard error and its
one-sided upper value follow from them ([test](../tests/test_beta_self_width_stress.py)). Table 1 gives the response of
the slope to the analysis choices.

**Table 1.** Sensitivity of the slope to the analysis choices, in kHz per 10¹² cm⁻³
([beta_self_width_stress.csv](../results/beta_self_width_stress.csv)).

| Test | Condition | Slope |
|---|---|---|
| Reference | boxcar of 21 samples | 10.2 ± 3.5 |
| Smoothing window | 15 / 31 samples | 11.9 / 9.4 |
| Smoothing window | 7 / 101 samples | 18 / 6.0 |
| Omitted condition | 130 °C / 70 °C | 24 ± 11 (one degree of freedom) / 7.4 ± 2.5 |
| Offset of the 130 °C widths | +0.1 / −0.1 MHz | 13.2 / 7.2 |
| Vapor-pressure law | Nesmeyanov / Stull-Sinke | 12.3 / 10.2 |
| Transit broadening only | laser width 0.53 / 0.98 MHz, noiseless | 3.6 / 3.5 |
| Constant line shape with noise | 15 / 21 / 31 samples | 4.0 / 2.3 / 1.1 |
| Constant line shape without noise | 15 / 21 / 31 samples | 0.01 / 0.65 / 0.00 |

The 130 °C condition has a leverage of 0.94 in the straight-line fit, and its widths were recorded in the session of the power
series with a separate sweep calibration. A change of the collisional width changes the half-maximum width by 0.89 (laser width 0.53 MHz) or 0.87 (0.98 MHz) of itself. Wider boxcars lower this response, from 0.86 at 21 samples to 0.71 at 101 samples (laser width 0.53 MHz), so the smoothing scan combines two effects. In a noisy smoothed trace the maximum lies above the true peak, and the
region above half of it ends at the first dip, which narrows the width where the signal is weak. The simulation of a
constant line shape (400 noise draws per window) uses the line shape of the 4192 component at 130 °C and 225 mW. Each trace keeps its recorded height, baseline, time axis and sweep rate. The noise model is that of its condition. At
21 samples it lowers the mean width by 0.12 MHz at 70 °C and by 0.02 MHz at 130 °C. Without noise the same line gives slopes of at most 0.65 kHz per 10¹² cm⁻³. They arise because the boxcar spans a fixed number of samples and the sweep rate differs between the conditions. The simulated noise is independent between samples and the recorded noise is correlated, so the simulation probably underestimates the effect of noise. The transit calculation varies the line shape with temperature and
the noise simulation holds it fixed, so their contributions need not add linearly. The simulations therefore do not
provide a corrected coefficient or its uncertainty.

The one-sided upper value is the slope plus 2.92 standard errors, 20.5 kHz per 10¹² cm⁻³. A factor of 1.24 for the
spread of the vapor-pressure laws gives 25.5 kHz per 10¹² cm⁻³. Its coverage as a limit on the collisional coefficient
has not been tested by injection and recovery. The collisional coefficient of the joint fit is 2.5 to 7.3 kHz per
10¹² cm⁻³ for waists of 41 to 45 µm, which includes the theoretical value of 3.50 ± 0.37 kHz per 10¹² cm⁻³.
Measurements with the beam waist determined, temperature and power interleaved in time, and the frequency calibration recorded
with each trace would test the slope directly.

## Differential polarizability

Δα = α(6S) − α(5S) at 993 nm comes from a sum over states. The 5S dipole elements are from Volz and Schmoranzer (1996),
Herold et al. (2012) and Leonard et al. (2015). The 6S elements up to 8P are those of the Safronova group (Safronova and
Safronova 2011), with the core of Safronova et al. (2004). The 6S elements from 9P to 40P come from a Coulomb
approximation calibrated on the 6S-8P elements, followed by a remainder and the continuum. The 6S-5P elements agree with those of
Arora and Sahoo (2012) to within 0.7 percent. The result is −1131.8 ± 5.9 a.u.
([table](../results/polarizability_deep.csv)). The scalar polarizabilities cross at 1203.69 (+0.82, −0.86),
1287.88 ± 0.16 and 1339.57 ± 0.06 nm ([table](../results/polarizability.csv)): at these magic wavelengths a linearly polarized trap shifts
5S and 6S equally. Light shifts of the related 5S-5D two-photon line were measured by Martin et al. (2019).

### Sign of the differential polarizability

A level of scalar polarizability α shifts by −½αE² in a field of rms amplitude E, so the transition frequency shifts by
−ΔαE²/(2h). The calculated Δα is negative, and the 993 nm drive shifts the line to higher frequency. The two states
contribute α(5S) = +832.4 a.u. and α(6S) = −299.4 a.u. The drive lies below the D lines in frequency, so α(5S) has the
sign of the measured static value, 318.79(1.42) a.u. (Holmgren et al. 2010). The transitions from 6S to 6P, 7P and 8P
lie below the drive frequency, so each of them lowers α(6S).

Orson et al. (2021) print α(5S) − α(6S) = −1093 a.u. at the same wavelength. They give the energy shift of the
transition as ½[α(5S) − α(6S)]E², which is −0.66 MHz at their 0.8 W and 63 µm waist. This expression is the one that
follows from the definition used here. Under that definition the value calculated here is α(5S) − α(6S) = +1131.8 a.u.,
which gives +0.68 MHz at the same conditions ([table](../results/polarizability_deep.csv)). The magnitudes differ by
3.6 percent, and the signs are opposite.

In that expression the published sign requires α(6S) = +1925 a.u. at 993 nm. Without the transitions to 6P, 7P and 8P
the other elements as used here would still give Δα below −180 a.u. These elements also give a 6S lifetime of 45.4 ns,
close to the measured 45.57(17) ns (Gomez et al. 2005). Scaling the 6S-5P elements up until the sum reaches the
published value, with every other element as used here, would imply about 10 ns
([test](../tests/test_polarizability.py)).

The published value of α(5S) − α(6S) has the sign that Equation (2) of Martin et al. (2019) gives. Orson et al.
state that their calculation is similar to that of Martin et al., and they do not print their definition of the
polarizability. Equation (2) has a leading minus sign relative to the definition used here. With that sign the
elements used here give α(5S) − α(6S) = −1131.8 a.u., and the expression of Orson et al. then gives −0.68 MHz. Both
numbers are within 3.6 percent of the published ones and have the same signs. A polarizability of that sign belongs
with a difference taken as excited minus ground, as in Equation (19) of Martin et al. That pair is equivalent to the
definition used here and gives a shift to higher frequency.

The 5S → 5D line at 778.1 nm tests the convention, because its light shift has been measured. The shift is to lower
frequency: −2.5(2) × 10⁻¹³ per mW/mm² in Martin et al. and a negative shift in Hilico et al. (1998). Under the
definition used here α(5S) is −3.95 × 10⁴ a.u. at 778.1 nm. The ground-state term dominates at this wavelength and
gives −185 Hz per mW/mm², or −2.40 × 10⁻¹³ of the transition frequency
([test](../tests/test_polarizability_sign_divergence.py)). The calculated values printed by Martin et al. are
positive, namely Δα in Figure 1 and 178.5 Hz per mW/mm² in Table IV. Inserted in their Equation (1), they have the
sign opposite to that of the measured shift.

The other signed quantities of Orson et al. that were checked have the usual signs. Their isotope shift, +94(12) MHz
for ⁸⁷Rb minus ⁸⁵Rb, agrees with the later −99.189(3) MHz for ⁸⁵Rb minus ⁸⁷Rb of Ayachitula et al. (2024). The
pressure shift that they quote for the 5S → 5D line is negative, as in its source (Zameroski et al. 2014). The
reversed sign is therefore specific to the light shift. Ayachitula et al., from the same group, give a calculated
light shift of −0.2 kHz. Their laser power of 160 mW is divided between two unfocused beams of 2.5 mm full width at
half maximum. For these beams the value calculated here gives +0.12 kHz at the center.

The 2025 data do not measure the light shift. A measurement of the shift of the 5S → 6S line as a function of power
would test its direction.

## References

- F. Biraben, M. Bassini and B. Cagnac, "Line-shapes in Doppler-free two-photon spectroscopy. The effect of finite
  transit time", J. Phys. (Paris) 40, 445 (1979).
- R. Grimm, M. Weidemüller and Y. B. Ovchinnikov, "Optical dipole traps for neutral atoms", Adv. At. Mol. Opt. Phys.
  42, 95 (2000).
- M. S. Safronova, C. J. Williams and C. W. Clark, [Phys. Rev. A 69, 022509](https://doi.org/10.1103/PhysRevA.69.022509)
  (2004).
- M. S. Safronova and U. I. Safronova, [Phys. Rev. A 83, 052508](https://doi.org/10.1103/PhysRevA.83.052508) (2011).
- U. Volz and H. Schmoranzer, Phys. Scr. T65, 48 (1996).
- R. H. Leonard et al., [Phys. Rev. A 92, 052501](https://doi.org/10.1103/PhysRevA.92.052501) (2015).
- C. D. Herold et al., [Phys. Rev. Lett. 109, 243003](https://doi.org/10.1103/PhysRevLett.109.243003) (2012).
- B. Arora and B. K. Sahoo, [Phys. Rev. A 86, 033416](https://doi.org/10.1103/PhysRevA.86.033416) (2012).
- E. Gomez, F. Baumer, A. D. Lange, G. D. Sprouse and L. A. Orozco,
  [Phys. Rev. A 72, 012502](https://doi.org/10.1103/PhysRevA.72.012502) (2005).
- N. D. Zameroski, G. D. Hager, C. J. Erickson and J. H. Burke,
  [J. Phys. B 47, 225205](https://doi.org/10.1088/0953-4075/47/22/225205) (2014).
- T. Nieddu, T. Ray, K. S. Rajasree, R. Roy and S. Nic Chormaic,
  [Opt. Express 27, 6528](https://doi.org/10.1364/OE.27.006528) (2019).
- K. W. Martin et al., [Phys. Rev. A 100, 023417](https://doi.org/10.1103/PhysRevA.100.023417) (2019).
- L. Hilico, R. Felder, D. Touahri, O. Acef, A. Clairon and F. Biraben,
  [Eur. Phys. J. AP 4, 219](https://doi.org/10.1051/epjap:1998263) (1998).
- W. F. Holmgren, M. C. Revelle, V. P. A. Lonij and A. D. Cronin,
  [Phys. Rev. A 81, 053607](https://doi.org/10.1103/PhysRevA.81.053607) (2010).
- S. T. Orson, C. D. McLaughlin, M. D. Lindsay and R. J. Knize,
  [J. Phys. B 54, 175001](https://doi.org/10.1088/1361-6455/ac2812) (2021).
- R. Ayachitula et al., [Phys. Rev. A 110, 022803](https://doi.org/10.1103/PhysRevA.110.022803) (2024).
