# AC Stark shift

Light shifts the energy levels of an atom even if it is far detuned from every resonance. The frequency of a transition changes if its two states shift by different amounts, and it is unchanged if they shift equally.

<p align="center">
  <img src="../../figures/polarizability.png" width="100%" alt="Polarizabilities of 5S and 6S against wavelength, and the terms of their difference at 993 nm">
</p>

**Fig. 1. Calculated polarizabilities of 5S and 6S.** *(a) Dependence on the wavelength of the light. Circles mark the magic wavelengths. (b) Contributions to the difference at 993 nm.*

## Shift of a level and of a transition

A state with the polarizability α shifts by

$$ \Delta E = -\frac{1}{2} \alpha(\omega) E^2 , $$

where E is the rms field of the light and E² is proportional to the intensity. A positive polarizability lowers the energy of the state. The transition frequency changes by the difference of the two level shifts, which is proportional to the differential polarizability α(6S) − α(5S).

At 993 nm the polarizability of 5S is positive (Fig. 1a), because the frequency of the drive is lower than that of the D lines. The polarizability of 6S is negative (Fig. 1b), because the transitions from 6S to 6P, 7P and 8P have lower frequencies than the drive. The light lowers 5S and raises 6S, which shifts the line to higher frequency.

The [calculation](../../rb5s6s/polarizability.py) is a sum over the transitions to the P levels. The [methods](../METHODS.md#polarizabilities) state its sources and compare it with measurements.

## Magic wavelengths

At a magic wavelength the polarizabilities of the two states are equal. A trap at this wavelength confines the atom without a shift of the transition at any position in the trap. Optical lattice clocks use such a trap ([Katori et al. 2003](https://doi.org/10.1103/PhysRevLett.91.173005)), and the principle applies to other measurements with trapped atoms ([Ye, Kimble and Katori 2008](https://doi.org/10.1126/science.1148259)). For this line the calculation yields three magic wavelengths between 1200 and 1340 nm. They apply to linearly polarized light. With circular polarization a vector shift adds to the scalar one.

## Dependence on the position in a focused beam

The shift is proportional to the intensity, which varies with the position in a focused beam. An ensemble of atoms therefore has a [distribution of light shifts](the-light-shift-distribution.md) and no single value.

## Example

```python
from rb5s6s.polarizability import alpha, magic_wavelengths

print(f"at 993.4 nm: alpha(5S) = {alpha('5S', 993.4):.0f}, alpha(6S) = {alpha('6S', 993.4):.0f} a.u.")
print("magic wavelengths (nm):", [round(w, 2) for w in magic_wavelengths()])
```

## Further reading

- R. Grimm, M. Weidemüller and Y. B. Ovchinnikov, Adv. At. Mol. Opt. Phys. 42, 95 (2000), on light shifts and optical traps.
- H. Katori, M. Takamoto, V. G. Pal'chikov and V. D. Ovsiannikov, Phys. Rev. Lett. 91, 173005 (2003), on the magic wavelength of an optical clock.
- J. Ye, H. J. Kimble and H. Katori, Science 320, 1734 (2008), on traps that do not shift a transition.
