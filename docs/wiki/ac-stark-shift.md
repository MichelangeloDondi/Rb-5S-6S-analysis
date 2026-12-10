# The AC Stark shift

This page answers what an oscillating field does to the two levels of a transition and how this repository computes the
coefficient for the 5S to 6S line. It also answers what the same calculation offers to traps that must hold two states
alike.

## Definition

An oscillating electric field shifts atomic energy levels. Far from resonance the shift of a level is proportional to
the intensity $I$ and to the level's dynamic polarizability $\alpha(\omega)$, $\Delta E = -\alpha(\omega) I/(2\epsilon_0 c)$
(Grimm et al. 2000). A spectroscopist measures the differential shift between the two levels of the transition, so the
line moves in proportion to the intensity, with a coefficient set by $\Delta\alpha = \alpha(6S) - \alpha(5S)$ at the
drive wavelength.

In a real experiment the intensity is not one number. A focused beam has an intensity profile, so atoms at different
places see different shifts, and the line is blurred by a distribution of shifts instead of moved by one. That
distribution is generally asymmetric, and the asymmetry is useful: two symmetric broadenings trade against each other in
a fitted width, but a skew is a distinct signature. A process whose rate goes as $I^n$ weights the bright regions by
$I^n$, so the shape depends on $n$. A one-photon process gives a uniform distribution of shifts across a Gaussian focus,
and the two-photon signal gives a linear ramp toward the peak shift. The derivation is on
[the light-shift distribution](the-light-shift-distribution.md).

## The problem it addresses

Read one way, it is a systematic: the drive shifts the very transition it probes, so a measured line center depends on
power. Read the other way, it is an observable: the distribution's shape, set by the geometry and by $n$, carries
information about the light field the atoms experienced. And for trapped atoms the same coefficient decides whether the
trap moves the transition at all. At a magic wavelength it does not.

## The differential polarizability at 993 nm

The polarizabilities come from a sum over states ([methods](../METHODS.md#the-differential-polarizability)). At the
drive, $\alpha(5S)$ is positive, 832.4 a.u., because 993 nm lies to the red of the D lines
([`results/polarizability.csv`](../../results/polarizability.csv)). $\alpha(6S)$ is negative: the transitions from 6S
to 6P, 7P and 8P lie below the drive frequency, so each of them lowers it. The 6S to 6P term alone, at −847 a.u.,
outweighs the downward 6S to 5P term of +624 a.u. The result is

$$\Delta\alpha = -1131.8 \pm 5.9 \text{ a.u.}$$

at 993 nm ([`results/polarizability_deep.csv`](../../results/polarizability_deep.csv)), which puts the shifted line on
its high-frequency side. The magic wavelengths below come from
[`results/polarizability.csv`](../../results/polarizability.csv), which carries the states above 10P as a flat tail.
That file gives $\alpha(6S) = -302.2$ a.u. at the drive, 2.8 a.u. from the full sum's −299.4 a.u. and inside the
uncertainty.

The 5S dipole elements are those of Volz and Schmoranzer (1996), Herold et al. (2012) and Leonard et al. (2015), and the
6S elements up to 8P are those of the Safronova group. From 9P to 40P the radial integrals come from a Coulomb
approximation calibrated on the 6S to 8P elements. The calibration factor is 0.949, with the step from the 6S to 7P
pair, 0.041, as its spread ([`coulomb_approx.py`](../../rb5s6s/coulomb_approx.py)). Above 40P a remainder carries the
discrete series, and the continuum comes from a model potential with energy-normalized continuum waves
([`model_potential.py`](../../rb5s6s/model_potential.py)). At the drive the group from 9P upward contributes
15.0 ± 1.3 a.u. and the continuum 1.21 ± 0.52 a.u. The quadrupole and magnetic-dipole channels are bounded at about 10⁻⁴
and 6 × 10⁻⁶ of the dipole shift.

The calculation is checked where measurements exist. It gives a static 5S polarizability of 318.28 a.u. against the
measured 318.79(1.42), and a 5S tune-out wavelength of 790.0339 nm against the measured 790.032326(32) nm
([`results/polarizability.csv`](../../results/polarizability.csv)). The same 6S elements give a 6S lifetime of 45.4 ns
against the measured 45.57(17) ns ([methods](../METHODS.md#the-sign-of-the-differential-polarizability)).

One published calculation, Orson et al. (2021), finds the same magnitude within 4 percent and the opposite sign. The
methods give the two arguments for the sign used here, and a measurement of the light shift would settle it.

## One coefficient for the four components

For an S to S line, the four hyperfine components share one coefficient to a very good approximation. The scalar shift
moves every magnetic sublevel of a level together. The dependence on the hyperfine level enters only through the
hyperfine constant over the optical detuning, a small ratio. The four components are driven at wavelengths so close that
the dispersion of $\Delta\alpha$ between them is negligible. The splittings between the components are therefore free of
the light shift to that order, which makes the internal geometry of the spectrum a null channel at full power. No magic
wavelength falls between the components either: the zeros of $\Delta\alpha$ lie hundreds of nanometers away.

## Magic wavelengths, and what carries over to traps

At a magic wavelength $\alpha(5S) = \alpha(6S)$, so a trap at that wavelength shifts both states equally and the
transition frequency does not depend on where the atom sits in the trap. The scalar polarizabilities cross at 1203.69,
1287.88 and 1339.57 nm, where $\alpha$ is 547, 501 and 480 a.u. ([README](../../README.md#results),
[`results/polarizability.csv`](../../results/polarizability.csv)). All three are positive, so a trap there attracts both
states.

![The 5S and 6S polarizabilities between 1050 and 1420 nm and the three wavelengths where they cross](../../figures/fig17_magic_wavelengths.png)

**Fig. 1.** The dynamic polarizabilities of 5S and 6S between 1050 and 1420 nm, which cross at the three magic
wavelengths.

These are scalar crossings. Near the 6S to 5P lines the vector shift needs its own treatment before a trap is designed.
The module [`hyperpolarizability.py`](../../rb5s6s/hyperpolarizability.py) computes the corrections at the crossings:
the fourth-order (hyperpolarizability) differential shift, the vector shift under imperfect polarization, and the
scattering of trap photons.

Two parts of this calculation carry over beyond this line.

- **Tweezers and arrays.** In an array of optical tweezers each atom sits at its own trap depth and moves inside its
  trap. Outside a magic condition the transition frequency then varies across the array and with each atom's motion,
  which is the same inhomogeneous distribution of shifts as in the focused beam here. The magic condition removes it at
  first order, and the residual is set by the corrections listed above.
- **Highly excited states.** The 6S sum needs what a Rydberg polarizability needs: its tail runs up the nP series, with
  a remainder and a continuum. Its ingredients are the ones a polarizability of a more highly excited state needs where
  tabulated elements run out. They are radial integrals from a Coulomb approximation calibrated on held elements, a
  remainder for the discrete series, and continuum waves from a model potential, each checked against a published
  residual.

## Failure modes

- **Treating the shift as a single number.** For a focused beam "the light shift" can mean the peak shift on the axis,
  the mean over the illuminated atoms, or the mean weighted by the signal. Not saying which leaves an ambiguity of order
  one in every derived quantity.
- **Ignoring the collection geometry.** The distribution depends on which atoms are collected as well as illuminated, so
  the collection optics enter the line shape. A wider collection window can reverse the sign of the skew
  ([`results/waist_ladder.csv`](../../results/waist_ladder.csv)). A distribution carried from one bench to another
  without recomputing the geometry is likely wrong in a way no fit reveals.
- **Fitting one power.** The shift distribution broadens as well as shifts, so at fixed power it trades with the other
  widths. Separating it needs a power ladder, not a better fit at one power.
- **Asking a weak signal for a skew.** A skew is a third-moment quantity and needs far more signal-to-noise than a width,
  so data that determine a width well may only bound the skew.
- **Truncating the sum.** At the drive the states above 8P and the continuum together contribute more than the quoted
  uncertainty of $\Delta\alpha$, so a sum that stops at the last tabulated state is biased.
- **Designing a trap from scalar crossings alone.** The vector shift and the hyperpolarizability move the crossing for a
  real trap with imperfect polarization.

## Try it

The magic wavelengths of the pair and the 5S tune-out wavelength, from the package's own polarizabilities.

```python
from rb5s6s.polarizability import magic_wavelengths, tuneout_5s

for lam, alpha in magic_wavelengths():
    print(f"magic wavelength {lam:.2f} nm, alpha(5S) = alpha(6S) = {alpha:.0f} a.u.")
print(f"5S tune-out wavelength {tuneout_5s():.4f} nm")
```

`python scripts/run_polarizability_deep.py` writes the full budget of $\Delta\alpha$ again, element by element.

## Further reading

- R. Grimm, M. Weidemüller and Y. B. Ovchinnikov, "Optical dipole traps for neutral atoms", Adv. At. Mol. Opt. Phys.
  42, 95 (2000).
- S. T. Orson, C. D. McLaughlin, M. D. Lindsay and R. J. Knize,
  [J. Phys. B 54, 175001](https://doi.org/10.1088/1361-6455/ac2812) (2021), the published calculation of the opposite
  sign.
- R. H. Leonard et al., [Phys. Rev. A 92, 052501](https://doi.org/10.1103/PhysRevA.92.052501) (2015), the measured 5S
  tune-out wavelength.
- [The light-shift distribution](the-light-shift-distribution.md), for the shape the shift takes in a focused beam.
