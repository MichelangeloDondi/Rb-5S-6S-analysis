# Methods

## The measurement

A 993 nm beam from a Ti:sapphire laser passes an electro-optic modulator and is focused by a 150 mm lens into a heated
rubidium vapor cell. A second, identical lens and a flat mirror send it back along its own path. Absorbing one photon
from each direction cancels the first-order Doppler shift, so the 5S₁/₂ → 6S₁/₂ line is a few megahertz wide although
the vapor is hot. The excited atoms are detected on their cascade through 5P₁/₂, as 795 nm fluorescence on a
photomultiplier behind narrow-band filters. Four hyperfine components are recorded, ⁸⁷Rb F = 2 → 2 and 1 → 1 and ⁸⁵Rb
F = 3 → 3 and 2 → 2, while the laser frequency is swept slowly. The same line serves as a 993 nm frequency reference
(Nieddu et al. 2019). The bench is described in [APPARATUS.md](APPARATUS.md).

**The frequency axis.** The modulator, driven at 12.5 MHz, puts sidebands on the light, and their pairs form a comb of
copies of the line spaced by 6.25 MHz on the laser axis. Fitting the comb on dedicated ruler traces gives the sweep
rate. The sweep is linear to better than 0.3 percent over its central part, with deviations of up to about 2 percent
at its edges.

**The design.** The 24-hour campaign of 17 and 18 July 2025 varied one thing at a time. The power ran from 25 to
225 mW at 130 °C, and the temperature from 70 to 130 °C at 225 mW. Across the temperature arm the vapor density rises
about 48-fold while the transit width changes by about 8 percent, which gives collisions a lever of their own.

## The line model

Each atom crosses the focus on a straight path with a thermal velocity. Along that path its two-photon Rabi frequency
and its light shift (Grimm et al. 2000) both follow the local intensity. One path therefore sets both how long the
atom interacts, its transit width (Biraben et al. 1979), and which shifts it sees. The model computes each atom's line from
its excitation along the path, in the weak-field limit, and sums these lines (`rb5s6s/volume_line.py`). The natural
width of 6S (3.49 MHz), a collisional width proportional to the density and the laser's frequency noise are the same
for every atom and are applied to the sum.

For a single slice of a Gaussian beam, weighting each point by its two-photon rate gives a distribution of shifts. It
rises linearly from zero to the shift on the axis, on the high-frequency side for the sign of Δα used here. The
collected length mixes such slices. The distribution shapes the line and can in principle be read from its higher
moments. The 2025 data do not measure the light shift.

The focus is that of a beam clipped by the modulator's 3 mm aperture. For a Gaussian input of 2.5 mm radius with
M² = 1, clipped by that aperture and focused by the lens, the calculated waist is 42.4 µm. No beam profile was measured
at the focus, and the current fits adopt 43 ± 1 µm.

## The digital twin

The twin draws synthetic traces from the atom-by-atom line, or from the earlier
[separable](wiki/the-light-shift-distribution.md#each-atom-carries-its-own-line) one. It adds noise following the law
σ(V) measured per condition on the 2025 traces, with the correlation time of the fit residuals. It can quantize them
as the digitizer did (`rb5s6s/forecast.py`, `rb5s6s/noise.py`). Fitting such traces with the estimator used on
data tests it on a known truth, so a bias or a too-small error bar shows up before any real trace is read. The same
twin forecasts the precision of a configuration that has not been measured. The short example draws repeats of one condition from the line built atom by atom, with
independent noise that follows the bench's noise law, and recovers both widths ([example](../examples/synthetic_recovery.py)).

## The self-broadening of the 5S-6S line

The 2025 data do not yet determine it. Fits one peak at a time give 4.9 to 8.0 kHz per 10¹² cm⁻³
([table](../results/beta_self.csv)). A joint fit of 2025 line traces (the 159 of the campaign and 72 from two other July
sessions), with the light-shift coefficient profiled out, gives 4.30 (95 percent: 4.12 to 4.55) at a waist of
42.4 µm ([table](../results/global_dataset_fit.csv)). That joint fit used the
[separable](wiki/the-light-shift-distribution.md#each-atom-carries-its-own-line) line model and left the laser width
free at each temperature. The fitted laser width rose from 0.06 to 0.98 MHz between 70 and 130 °C. The laser does not
depend on the cell, so this rise is a sign that the free laser width trades against the other widths. The collisional
width is then set mainly by the line's Lorentzian shape. The waist is the largest uncertainty: between 41
and 45 µm the estimate runs from 2.5 to 7.3 ([table](../results/beta_self_waist_scan.csv)). The joint fit's table was
made at the calculated focus, 42.38 µm, and its script keeps that waist. The other tables use the adopted 43 µm.

The theoretical expectation starts from the measured self-broadening of the 5S → 7S line (Zameroski et al. 2014).
Impact theory scales it to 5S → 6S by the 2/5 power of the ratio of the van der Waals coefficient differences, with a
small exchange correction. This gives 3.50 ± 0.37 kHz per 10¹² cm⁻³ at 130 °C ([table](../results/beta_self_theory.csv)).

## The differential polarizability

Δα = α(6S) − α(5S) at 993 nm comes from a sum over states. The 5S dipole elements are from Volz and Schmoranzer (1996),
Herold et al. (2012) and Leonard et al. (2015). The 6S elements up to 8P are those of the Safronova group (Safronova and
Safronova 2011), with the core of Safronova et al. (2004). The 6S elements from 9P to 40P come from a Coulomb
approximation calibrated on the 6S-8P elements, followed by a remainder and the continuum. The 6S-5P elements agree with those of
Arora and Sahoo (2012) to within 0.7 percent. The result is −1131.8 ± 5.9 a.u.
([table](../results/polarizability_deep.csv)). The scalar polarizabilities cross at 1203.69 (+0.82, −0.86),
1287.88 ± 0.16 and 1339.57 ± 0.06 nm ([table](../results/polarizability.csv)): at these magic wavelengths a linearly polarized trap shifts
5S and 6S equally. Light shifts of the related 5S-5D two-photon line were measured by Martin et al. (2019).

### The sign of the differential polarizability

Orson et al. (2021) computed α(5S) − α(6S) = −1093 a.u., that is Δα = +1093 a.u.: the same magnitude as here within
4 percent and the opposite sign. Two arguments support the negative sign used here. The transitions from 6S to 6P, 7P and 8P
lie below the drive frequency, so each of them lowers α(6S) at 993 nm. Even without them, with the other elements as
used here, Δα would stay below −180 a.u. And these elements give a 6S lifetime of 45.4 ns, close to the measured
45.57(17) ns (Gomez et al. 2005). Elements able to give the published sign would imply about 10 ns
([test](../tests/test_polarizability.py#L207)). An
independent calculation or a measurement of the light shift would settle the question.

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
- S. T. Orson, C. D. McLaughlin, M. D. Lindsay and R. J. Knize,
  [J. Phys. B 54, 175001](https://doi.org/10.1088/1361-6455/ac2812) (2021).
