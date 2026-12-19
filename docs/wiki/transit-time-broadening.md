# Transit-time broadening

Atoms interact with the laser for a finite time as they cross the beam. The transit-time contribution to the spectrum depends on the beam waist and atomic velocity distribution.

## Definition

An atom crossing a laser beam is illuminated only while it is inside. If the beam has waist $w_0$ and the atom's
transverse speed is $v$, the interaction lasts

$$\tau_t \sim \frac{w_0}{v},$$

and a finite interaction time broadens the response by $\Delta\nu_t \sim 1/(2\pi\tau_t) \sim v/(2\pi w_0)$. Nothing
about the atom is disturbed. The line broadens because the measurement was cut short, for the same reason that a short
pulse has a wide spectrum.

For one speed the atom sees a roughly Gaussian intensity envelope while crossing, which gives a roughly Gaussian response
of width proportional to $v/w_0$. A thermal vapor presents every speed at once, and since the mean speed scales as
$\sqrt{T/m}$, the width scales as

$$\Delta\nu_\mathrm{transit} \propto \frac{\sqrt{T}}{w_0}.$$

The shape matters as much as the width, because an average of Gaussians whose widths span the whole thermal range has a non-Gaussian shape. Slow atoms pile sharp and narrow responses at line center and produce a cusp at zero detuning. Fast atoms contribute broad tails that fall off exponentially, much heavier than the tails of a Gaussian. For Doppler-free two-photon
spectroscopy Biraben, Bassini and Cagnac (1979) derived the finite-transit line, and its transit part has the form

$$K_\mathrm{transit}(\nu) \propto e^{-|\nu|/b}, \qquad \mathrm{FWHM} = 2b\ln 2$$

([`lineshape.two_sided_exponential`](../../rb5s6s/lineshape.py)). Its tails are those of a two-sided exponential, the
quantitative form of "more cusped than a Gaussian".

On the transition axis, for a Gaussian beam, the package takes the width as $\ln 2 \cdot v_\mathrm{th}/(\pi w_0)$ with
$v_\mathrm{th} = \sqrt{2k_BT/m}$ ([`constants.transit_fwhm_from_w0`](../../rb5s6s/constants.py)). At the assumed waist of 43 µm and 130 °C that is 1.425 MHz ([`results/waist_scaling.csv`](../../results/waist_scaling.csv)).

Where the shift and the transit share a path. The derivation holds for an atom whose light shift is negligible.
Where the light shift and the transit come from the same path through the beam, as on this bench at the campaign's
powers, the line is a sum over the atoms' crossings. It is not this kernel applied to a shifted line
([methods](../METHODS.md#trajectory-resolved-line-shape)).

A thin-slice result. The derivation assumes that the atoms are observed over a length small against the Rayleigh
range, so that the beam is one waist crossed in a plane. [`constants.collection_z_ratio`](../../rb5s6s/constants.py)
returns half the imaged length in Rayleigh ranges. It is 0.577 at the assumed waist and 9.23 at the smallest waist of the scan in `waist_scaling.csv`, where the collected length exceeds the Rayleigh range several times over
([`results/waist_scaling.csv`](../../results/waist_scaling.csv)). The trajectory-resolved line samples straight paths
through the diverging beam, with its radius $w(z)$, so it does not rest on that condition
([`volume_line.py`](../../rb5s6s/volume_line.py)).

## Motivation

It sets the floor on how narrow a line can be made in a beam of finite size, and so converts an optical geometry into a
spectroscopic width. The relation also runs in reverse: a line whose width is limited by the transit, at a known
temperature, reports the waist that produced it.

## Application in this repository

The transit width enters every line of the model together with the natural width of 6S, the collisional width and the laser width. [`transit_mc.py`](../../rb5s6s/transit_mc.py) computes the transit line by Monte Carlo over trajectories,
because the analytic forms idealize twice. First, a real atom moves in three dimensions through a beam of varying
radius. Second, the two-photon signal weights each atom by the square of the intensity while the collection optics see
only part of the beam.

The width depends on the beam waist, which was calculated. For the beam clipped by the modulator's 3 mm
aperture the calculated waist is about 42 µm, and the fits adopt 43 ± 1 µm
([methods](../METHODS.md#trajectory-resolved-line-shape)). At one temperature, a wider transit width and a narrower laser width give
nearly the same line, so the transit and laser widths trade through the waist
([methods](../METHODS.md#self-broadening-of-the-5s-6s-line)). The cusp is a prediction the 2025 data were not designed to
test. On each of the four lines the comparison of a Gaussian transit form with the cusped one is a null result
([`results/modelform.csv`](../../results/modelform.csv)).

## Failure modes

Modeling the transit as a Gaussian. The cusp is a derived feature, and a Gaussian stand-in passes the difference to
whichever other width the fit can move, typically the laser width.

Forgetting that the width is only as known as the waist. The width goes as $1/w_0$, so every transit-derived number
is conditional on the waist, and the waist band is stated for that reason.

Weighting the speeds wrongly. Averaging over speeds needs the weighting for the flux of atoms crossing the beam. An
unweighted average over trajectories gives a spurious divergence at zero speed, an infinitely sharp cusp that looks
physical. The choice matters. In the guided geometry of [the fiber page](guided-atoms-and-nanofibers.md) the
kernel factors for a single speed, a flux-weighted ensemble and a speed-weighted ensemble are 0.6436, 0.4387 and 0.2422
([`results/transit_additivity.csv`](../../results/transit_additivity.csv)).

## Numerical example

The transit width follows the beam waist inversely, so the waist and the laser width trade.

```python
from rb5s6s import transit_fwhm_from_w0

for w0_um in (32, 42, 90):
    t = transit_fwhm_from_w0(w0_um * 1e-6, 130.0)
    print(f"w0 = {w0_um:3d} um -> transit FWHM {t:.3f} MHz")
```

## Further reading

- F. Biraben, M. Bassini and B. Cagnac, "Line-shapes in Doppler-free two-photon spectroscopy. The effect of finite
  transit time", J. Phys. (Paris) 40, 445 (1979).
- [Doppler-free two-photon spectroscopy](doppler-free-two-photon.md), the technique that leaves this width behind.
- [Identifiability](identifiability.md), for the trade between the transit width and the laser width through the waist.
