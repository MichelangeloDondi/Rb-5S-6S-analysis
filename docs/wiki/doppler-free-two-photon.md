# Doppler-free two-photon spectroscopy

This page answers what makes a two-photon transition immune to the first-order Doppler shift, and what that immunity
costs.

## Definition

In a warm vapor the atoms move, and a moving atom sees a shifted laser frequency. Since the velocities span a thermal
distribution, an ordinary absorption line is smeared over hundreds of megahertz by the Doppler effect, which buries every
narrower feature in it.

Two-photon spectroscopy removes the smearing by geometry, without cooling. Send the beam through the vapor and
retro-reflect it, so that every atom sees two counter-propagating beams of the same frequency $\nu$. An atom moving with
velocity component $v$ along the beam sees the photon it meets head-on shifted up to $\nu(1+v/c)$ and the one it runs
from shifted down to $\nu(1-v/c)$. If it absorbs one from each, the two-photon resonance condition is

$$\nu\left(1+\frac{v}{c}\right) + \nu\left(1-\frac{v}{c}\right) = 2\nu,$$

and the velocity term cancels exactly to first order, for every atom. The cancellation covers the whole ensemble, not one
selected velocity class, so every atom contributes to one narrow line. A second-order term proportional to $(v/c)^2$
survives. At 130 °C it is 0.39 kHz, 7 × 10⁻⁵ of the observed width, and a shift of the center that a free center per trace
absorbs ([`model_registry.py`](../../rb5s6s/model_registry.py)).

Three consequences follow.

- **Two frequency axes.** The transition is driven at half its own frequency, so the transition axis is twice the laser
  axis, and every frequency must say which axis it is on. The package quotes its widths on the transition axis
  ([`api.py`](../../rb5s6s/api.py)). The modulator at 12.5 MHz, for instance, makes a comb of copies of the line spaced by
  6.25 MHz on the laser axis ([methods](../METHODS.md#the-measurement)).
- **A pedestal.** Atoms that take both photons from the same direction are not Doppler-free and produce a broad pedestal
  under the narrow line.
- **Twice the laser noise.** Because the detuning sums both photons, laser frequency jitter enters twice. It is one
  source retro-reflected onto itself, so the same fluctuation reaches both photons and adds where the Doppler shift
  cancels. A two-photon line is twice as sensitive to the laser's frequency noise as a one-photon line driven by the
  same laser.

## The problem it addresses

It makes megahertz structure visible in a heated vapor cell, without a trap, an atomic beam or any cooling. The linewidth
is set by the atom and the apparatus, not by the temperature, which is why two-photon transitions serve as optical
frequency references, this one included (Nieddu et al. 2019).

## Application in this repository

It is the measurement. The 5S₁/₂ → 6S₁/₂ transition of rubidium is driven by two 993 nm photons in a retro-reflected
beam through a heated cell. The excited atoms are detected on their cascade through 5P₁/₂, as 795 nm fluorescence
([methods](../METHODS.md#the-measurement)). Four hyperfine components are recorded: ⁸⁷Rb F = 2 → 2 and 1 → 1, and ⁸⁵Rb
F = 3 → 3 and 2 → 2.

![One of the four hyperfine-resolved 5S-6S lines at 130 C and 225 mW, with the fitted line and its residuals](../../figures/fig0_spectrum.png)

**Fig. 1.** A Doppler-free line of the 2025 data, a few megahertz wide although the vapor is hot. It is the ⁸⁵Rb
F = 3 → F′ = 3 component at 130 °C and 225 mW, shown with the fitted line and its residuals in units of the noise law.

Two of the consequences above carry weight here. A frequency on the wrong axis is a factor-of-two error in a width. And
the doubled sensitivity to laser noise puts a laser width into every fitted line, which no independent diagnostic of
that laser's jitter measured in 2025.

## No crossover resonances in this geometry

A crossover resonance is the spurious extra line of saturated-absorption spectroscopy. Take a pump beam and a
counter-propagating probe through a warm vapor, and two transitions that share a level, at frequencies $\nu_1$ and
$\nu_2$. An atom moving at velocity $v$ sees the two beams shifted in opposite directions. At one speed,
$v = (\nu_2-\nu_1)\lambda/2$, the pump is in resonance with one transition while the probe is in resonance with the
other, so that velocity class is addressed by both beams at once. The pump burns a population hole in it, the probe
reads the hole, and a signal appears at the midpoint $(\nu_1+\nu_2)/2$, where no transition exists. Crossovers are often
taller than the lines they sit between, because two velocity classes, moving at plus and minus that speed, feed one
feature, where the ordinary dip has only the class at rest.

The mechanism needs two ingredients, and this geometry supplies neither.

- **A shared level**, so that a hole burned by one transition is visible to the other. The components here differ in both
  their ground and their excited level, so they share no state in which a hole could be burned.
- **Velocity selection**, so that one velocity class can link two different frequencies. In Doppler-free two-photon
  spectroscopy every velocity class contributes at the same summed frequency, which is the point of the
  counter-propagating geometry, so no class is singled out.

The absence is structural. It is not that the crossovers are weak or unresolved, and a line found at the midpoint of two
of these would need a different explanation. Every peak in the spectra fitted here is a real transition, which is why
the assignment of the four lines needs no disentangling step.

With a modulated drive, photon pairs that mix different sidebands might seem to make extra lines between the comb teeth.
They do not, and the reason is interference, not absence. Every pathway with the same frequency sum lands on the same
tooth, so the tooth weights are Bessel functions of the total modulation depth and not sums over pairs.

## Failure modes

**A crossing angle.** The cancellation is exact only if the two beams truly counter-propagate. A small crossing angle
leaves a residual Doppler width proportional to the angle, which broadens the line in a way that mimics a physical
mechanism ([`fullmodel.residual_doppler_fwhm_mhz`](../../rb5s6s/fullmodel.py)). Imperfect retro-reflection also changes
the balance between the Doppler-free line and its pedestal.

**Ignoring the pedestal.** Its size is computable before a scan is designed. With a returning beam of $\rho$ times the
forward intensity, the Doppler-free line is driven by the cross term between the two beams, $|2E_fE_b|^2 = 4\rho I^2$,
while the pedestal is driven by the same-beam terms, $(1+\rho^2) I^2$. Their areas therefore stand as $4\rho$ to
$1+\rho^2$, and dividing each by its own width gives the heights. The pedestal's width is the full two-photon Doppler
width on the transition axis ([`fullmodel.doppler_pedestal_fwhm_mhz`](../../rb5s6s/fullmodel.py)), so its height is a
small fraction of the line's. It is far too flat to mimic a narrow feature, and seeing it at all takes a span wide enough
to show its curvature. Across a narrow scan it looks flat, so a free baseline absorbs it entirely, and it can be neither
measured nor excluded. An analysis that quotes a small excess in the wings of such a line should ask whether the
pedestal, not the atom, is what the baseline is standing in for.

**Fitting a laser width that nothing else knows.** A laser whose linewidth is not independently known contributes a
width that must be fitted, and that width trades with every other broadening of the line. That is the subject of
[identifiability](identifiability.md).

## Try it

The width the line would have without the cancellation, against the one it has.

```python
from rb5s6s.constants import transit_fwhm_from_w0
from rb5s6s.fullmodel import doppler_pedestal_fwhm_mhz, residual_doppler_fwhm_mhz

print(f"same-beam pedestal at 130 C: {doppler_pedestal_fwhm_mhz(130.0):.0f} MHz, transition axis")
print(f"residual Doppler width at a 1 mrad crossing angle: {residual_doppler_fwhm_mhz(1e-3, 130.0):.3f} MHz")
print(f"transit width at 43 um and 130 C: {transit_fwhm_from_w0(43e-6, 130.0):.3f} MHz")
```

## Further reading

- F. Biraben, M. Bassini and B. Cagnac, "Line-shapes in Doppler-free two-photon spectroscopy. The effect of finite
  transit time", J. Phys. (Paris) 40, 445 (1979).
- T. Nieddu, T. Ray, K. S. Rajasree, R. Roy and S. Nic Chormaic,
  [Opt. Express 27, 6528](https://doi.org/10.1364/OE.27.006528) (2019), this transition as a 993 nm frequency reference.
- [Transit-time broadening](transit-time-broadening.md), for what sets the width once the Doppler width is gone.
