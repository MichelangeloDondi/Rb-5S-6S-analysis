# The light-shift distribution

This page answers why the light shift of atoms in a focused beam is a distribution and not a number, and what a line can
read of that distribution.

## Definition

The light shift of an atom follows the local intensity (Grimm et al. 2000). In a focused beam the intensity depends on
where the atom is, so an ensemble has no single shift but a distribution of shifts. Its mean moves the line, its
variance broadens it and its third central moment makes it asymmetric.

The scale of the distribution is the peak shift $S_0$ on the axis at the focus,

$$S_0 \propto \frac{|\Delta\alpha|(1+\rho)P}{w_0^2},$$

with $\Delta\alpha$ the differential polarizability of 6S and 5S, $P$ the drive power, $\rho$ the retro-reflected power
ratio and $w_0$ the waist ([`lineshape.stark_shift_S0_mhz`](../../rb5s6s/lineshape.py)). For the sign of $\Delta\alpha$
used here the shifts lie on the high-frequency side of the unshifted line ([methods](../METHODS.md#the-line-model)).

## Which atoms the line reports

A two-photon signal scales as the square of the intensity, so the bright center of the beam is over-represented.
Consider the focal slice of a Gaussian beam, where the shift at radius $r$ is $s = S_0 e^{-2r^2/w_0^2}$. The area
between $r$ and $r + dr$ is proportional to $d(r^2)$, and so to $ds/s$. Weighting each point by the $n$-th power of the
intensity gives a density proportional to $s^{n-1}$ between zero and $S_0$. The density is uniform for a one-photon
signal and rises linearly from zero to $S_0$ for a two-photon signal
([`lineshape.local_ramp_density`](../../rb5s6s/lineshape.py)). The two-photon distribution has

$$\langle s\rangle = \frac{2}{3}S_0, \qquad \mathrm{Var}(s) = \frac{S_0^2}{18}, \qquad \mu_3 = -\frac{S_0^3}{135},$$

so its mean sits two thirds of the way to the peak shift and its tail points toward small shifts.

## The collected length mixes slices

Away from the focus the beam is wider, and the local peak shift falls as $S_0/(1+z^2/z_R^2)$, with
$z_R = \pi w_0^2/(M^2\lambda)$ the Rayleigh range. The detection collects a finite length along the beam, so the line
sees a mixture of slices, each with the density above scaled to its own peak shift
([`lineshape.ramp_mixture`](../../rb5s6s/lineshape.py)). The collection window therefore changes the moments. Slices far
from the focus add weight at small shifts, and once the window extends past about one Rayleigh range the third central
moment of the collected distribution changes sign ([`results/waist_ladder.csv`](../../results/waist_ladder.csv)).

The 2025 beam was clipped by the modulator's 3 mm aperture, which changes the intensity profile and so the distribution.
[`beam_field.py`](../../rb5s6s/beam_field.py) propagates the clipped field into the focal region. The calculated waist
of that beam is 42.4 µm, and the fits adopt 43 ± 1 µm because no beam profile was measured at the focus
([methods](../METHODS.md#the-line-model)).

A retro-reflected drive adds a standing wave. Whether an atom averages over its fringes during the crossing depends on
its speed along the beam, so the slow tail of the thermal distribution keeps part of the fringe structure
([`fringe_tail.py`](../../rb5s6s/fringe_tail.py)).

## Each atom carries its own line

On the line built atom by atom, one path sets both an atom's shift and the width of its own line, through the time it
spends in the beam ([methods](../METHODS.md#the-line-model)). The two are correlated across the atoms, and the
correlation adds to the asymmetry. For a mixture of symmetric kernels, displaced by $c_i$ and of variance $V_i$, the third
central moment of the line is

$$\mu_3 = \mu_3(c) + 3\mathrm{Cov}(c, V),$$

where $\mu_3(c)$ is the third central moment of the displacements alone. The identity holds for kernels whose variance
exists ([`tests/test_covariance_identity.py`](../../tests/test_covariance_identity.py)). A model that applies one shift
distribution to one fixed line, the separable line, sets the second term to zero by construction.

## What a line can read

The mean shift moves the line center. In the 2025 traces each frequency origin was arbitrary, because the oscilloscope
was not triggered by the scan. A free center per trace therefore absorbs the mean, and the centers cannot measure the
shift ([README](../../README.md#what-the-2025-data-leave-open)). What survives a free center is the shape of the line:
its width and its asymmetry, read from the windowed central moments. The moments are taken in a window about the line
center, because the Lorentzian natural and collisional widths leave the line with no finite higher moments
([`moments.py`](../../rb5s6s/moments.py)). The 2025 data do not measure the light shift.

## Failure modes

- **Quoting the peak shift as the shift.** $S_0$ is the scale of the distribution. The line center moves by a weighted
  mean that is smaller, by a factor that depends on the weighting, the collection window and the beam.
- **Weighting atoms by the intensity alone.** The two-photon line weights them by its square, and the difference moves every
  moment.
- **Assuming the fringes wash out.** They do for atoms that cross many fringes while excited. Slow atoms sample the
  standing wave.
- **Treating the distribution as fixed while the waist varies.** $S_0$ goes as $w_0^{-2}$, and so does the collection
  window in units of the Rayleigh range ([`results/waist_ladder.csv`](../../results/waist_ladder.csv)). An uncertain
  waist is an uncertain distribution, not one uncertain number.

## Try it

The moments of one slice under one-photon and two-photon weighting, from the package's own density.

```python
import numpy as np
from rb5s6s._compat import trapezoid
from rb5s6s.lineshape import local_ramp_density

x = np.linspace(0.0, 1.0, 200001)          # the shift in units of the peak shift
for n, name in ((1, "one-photon"), (2, "two-photon")):
    p = local_ramp_density(x, n_photon=n)
    p = p / trapezoid(p, x)
    m = trapezoid(x * p, x)
    var = trapezoid((x - m) ** 2 * p, x)
    mu3 = trapezoid((x - m) ** 3 * p, x)
    print(f"{name}: mean {m:.4f}, variance {var:.5f}, third central moment {mu3:+.6f}")
```

## Further reading

- R. Grimm, M. Weidemüller and Y. B. Ovchinnikov, "Optical dipole traps for neutral atoms", Adv. At. Mol. Opt. Phys.
  42, 95 (2000).
- [The methods](../METHODS.md#the-line-model), for the line model this distribution enters.
- [Identifiability](identifiability.md), for why the waist sets the scale of every absolute statement.
