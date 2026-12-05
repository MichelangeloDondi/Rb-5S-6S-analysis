# Methods

## The measurement

A 993 nm beam from a Ti:sapphire laser passes an electro-optic modulator and is focused by a 150 mm lens into a heated
rubidium vapor cell. A second, identical lens and a flat mirror send it back along its own path. Absorbing one photon
from each direction cancels the first-order Doppler shift, so the 5S₁/₂ → 6S₁/₂ line is a few megahertz wide although
the vapor is hot. The excited atoms are detected on their cascade through 5P₁/₂, as 795 nm fluorescence on a
photomultiplier behind narrow-band filters. Four hyperfine components are recorded, ⁸⁷Rb F = 2 → 2 and 1 → 1 and ⁸⁵Rb
F = 3 → 3 and 2 → 2, while the laser frequency is swept slowly. The bench is described in [APPARATUS.md](APPARATUS.md).

**The frequency axis.** The modulator, driven at 12.5 MHz, puts sidebands on the light, and their pairs form a comb of
copies of the line spaced by 6.25 MHz on the laser axis. Fitting the comb on dedicated ruler traces gives the sweep
rate; the sweep is linear across the window to better than 0.3 %.

**The design.** The 24-hour campaign of 17 and 18 July 2025 varied one thing at a time: the power at 130 °C from 25 to
225 mW, and the temperature at 225 mW from 70 to 130 °C. Across the temperature arm the vapor density rises about
48-fold while the transit width changes by about 8 %, which is what separates collisions from the other widths.

## The line model

Each atom crosses the focus on a straight path with a thermal velocity. Along that path it is excited at a rate
proportional to the square of the local intensity, and its transition is shifted in proportion to that intensity.
The same path therefore sets both how long the atom spends in the beam, its transit width, and which light shifts it
sees. The model sums the lines of the atoms one by one rather than combining independent broadenings
(`rb5s6s/volume_line.py`). Collisions add a Lorentzian width proportional to the density. The laser's frequency
noise, common to every atom, adds its own width.

For a single slice of a Gaussian beam, weighting each point by its two-photon rate gives a distribution of shifts that
rises linearly from zero to the shift on the axis, on the high-frequency side for the sign of Δα used here. The
collected length mixes such slices. The distribution leaves its mark in the shape of the line, which the analysis reads
through the moments of the line as well as its width and center.

The focus is that of a beam clipped by the modulator's 3 mm aperture. Its waist, calculated from that aperture, the lens
and the wavelength, is 42.4 µm. No beam profile was measured at the focus: the current fits adopt 43 ± 1 µm around
this value, and the self-broadening estimate below was made at 42.4 µm.

## The digital twin

The twin draws synthetic traces from the same model, adds noise following a law measured on the 2025 residuals, which
grows with the signal, and samples the trace as the oscilloscope did (`rb5s6s/forecast.py`, `rb5s6s/noise.py`). Fitting
these traces with the estimator used on data tests it on a known truth: a bias or a too-small error bar shows up before
any real trace is read. The same twin forecasts the precision of a configuration that has not been measured
(`examples/campaign_twin.py`).

## The self-broadening of 6S

A joint fit of the 2025 line traces, with the light-shift coefficient profiled out, gives 4.30 kHz per 10¹² cm⁻³
(95 %: 4.12 to 4.55) at the calculated waist ([table](../results/global_dataset_fit.csv)). This fit used the line model
before it was built atom by atom, with the broadenings treated as independent. The waist is the largest uncertainty:
between 41 and 45 µm the estimate runs from 2.5 to 7.3 ([table](../results/beta_self_waist_scan.csv)).

The theoretical expectation comes from the measured self-broadening of the 5S–7S two-photon line (Zameroski et al.
2014), carried to 6S with the ratio of the van der Waals difference potentials of the two upper states:
3.50 ± 0.37 kHz per 10¹² cm⁻³ ([table](../results/beta_self_theory.csv)).

## The differential polarizability

Δα = α(6S) − α(5S) at 993 nm, from a sum over states with the tail summed to 12P and beyond, is −1131.8 ± 5.9 a.u.
([table](../results/polarizability_deep.csv)). The same polarizabilities cross near 1203.7, 1287.9 and 1339.6 nm
([table](../results/polarizability.csv)): at these magic wavelengths a trap shifts 5S and 6S equally.

### The sign of the differential polarizability

Orson et al. (2021) computed α(5S) − α(6S) = −1093 a.u., that is Δα = +1093 a.u.: the same magnitude as here within
4 % and the opposite sign. Two arguments support the negative sign used here. The transitions from 6S to 6P, 7P and 8P
lie below the drive frequency, so each of them can only lower α(6S) at 993 nm, and Δα would remain below −180 a.u.
even without them. And the dipole elements used here reproduce the measured 45.57 ns lifetime of 6S (Gomez et al.
2005), while elements able to give the published sign would imply a lifetime near 9.9 ns. An independent calculation
or a measurement of the light shift would settle the question.

## References

- F. Biraben, M. Bassini and B. Cagnac, "Line-shapes in Doppler-free two-photon spectroscopy. The effect of finite
  transit time", J. Phys. (Paris) 40, 445 (1979).
- R. Grimm, M. Weidemüller and Y. B. Ovchinnikov, "Optical dipole traps for neutral atoms", Adv. At. Mol. Opt. Phys.
  42, 95 (2000).
- M. S. Safronova, C. J. Williams and C. W. Clark, [Phys. Rev. A 69, 022509](https://doi.org/10.1103/PhysRevA.69.022509)
  (2004).
- E. Gomez, F. Baumer, A. D. Lange, G. D. Sprouse and L. A. Orozco,
  [Phys. Rev. A 72, 012502](https://doi.org/10.1103/PhysRevA.72.012502) (2005).
- C. D. Herold et al., [Phys. Rev. Lett. 109, 243003](https://doi.org/10.1103/PhysRevLett.109.243003) (2012).
- B. Arora and B. K. Sahoo, [Phys. Rev. A 86, 033416](https://doi.org/10.1103/PhysRevA.86.033416) (2012).
- N. D. Zameroski, G. D. Hager, C. J. Erickson and J. H. Burke,
  [J. Phys. B 47, 225205](https://doi.org/10.1088/0953-4075/47/22/225205) (2014).
- T. Nieddu, T. Ray, K. S. Rajasree, R. Roy and S. Nic Chormaic,
  [Opt. Express 27, 6528](https://doi.org/10.1364/OE.27.006528) (2019).
- K. W. Martin et al., [Phys. Rev. A 100, 023417](https://doi.org/10.1103/PhysRevA.100.023417) (2019).
- S. T. Orson, C. D. McLaughlin, M. D. Lindsay and R. J. Knize,
  [J. Phys. B 54, 175001](https://doi.org/10.1088/1361-6455/ac2812) (2021).
