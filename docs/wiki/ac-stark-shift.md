# AC Stark shift

Light shifts the energy levels of an atom even when it is far from every resonance. A transition moves when its two states shift by different amounts. It stays in place when they shift equally.

<p align="center">
  <img src="../../figures/fig7_polarizability.png" width="100%" alt="Polarizabilities of 5S and 6S against wavelength, and the terms of their difference at 993 nm">
</p>

**Fig. 1. Calculated polarizabilities of 5S and 6S.** *(a) Dependence on the wavelength of the light. Circles mark the magic wavelengths. (b) Contributions to the difference at 993 nm.*

## Shift of a level and shift of a line

A state with the polarizability α shifts by

$$ \Delta E = -\frac{1}{2} \alpha(\omega) E^2 , $$

where E is the rms field of the light and E² is proportional to the intensity. A positive polarizability lowers the state. The transition moves by the difference of the two shifts, so what matters is α(6S) − α(5S).

At 993 nm the polarizability of 5S is positive, because the drive lies below the D lines in frequency. That of 6S is negative, because the transitions from 6S to 6P, 7P and 8P lie below the drive. The light lowers 5S and raises 6S, and the line moves to higher frequency.

The [calculation](../../rb5s6s/polarizability.py) is a sum over the transitions to the P levels. The [methods](../METHODS.md#polarizabilities) give its sources and compare it with measurements.

## Magic wavelengths

At a magic wavelength the polarizabilities of the two states are equal. A trap at this wavelength holds the atom without a shift of the transition, wherever the atom is in the trap. For this line the calculation gives three magic wavelengths between 1200 and 1340 nm. They hold for linearly polarized light. With circular polarization a vector shift adds to the scalar one.

## In a focused beam

The shift follows the intensity, which changes from place to place in a focused beam. An ensemble of atoms therefore shows a [distribution of light shifts](the-light-shift-distribution.md) and has no single value.

## Example

```python
from rb5s6s.polarizability import alpha, magic_wavelengths

print(f"at 993.4 nm: alpha(5S) = {alpha('5S', 993.4):.0f}, alpha(6S) = {alpha('6S', 993.4):.0f} a.u.")
print("magic wavelengths (nm):", [round(w, 2) for w in magic_wavelengths()])
```

## Further reading

- R. Grimm, M. Weidemüller and Y. B. Ovchinnikov, Adv. At. Mol. Opt. Phys. 42, 95 (2000), on light shifts and optical traps.
