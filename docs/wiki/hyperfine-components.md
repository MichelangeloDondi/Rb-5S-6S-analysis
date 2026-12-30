# Hyperfine components

The transition consists of four lines, since the nuclear spin splits each of the two levels into two hyperfine levels and natural rubidium contains two isotopes. The known frequency intervals between the lines provide a scale for the frequency axis.

<p align="center">
  <img src="../../figures/wiki_hyperfine.png" width="100%" alt="Hyperfine levels of both isotopes with the four two-photon transitions, and the calculated spectrum">
</p>

**Fig. 1. Four hyperfine components of two isotopes.** *(a) Hyperfine levels of 5S and 6S. The splittings are not to scale with the distance between 5S and 6S. Each arrow is one photon of 993 nm. (b) Calculated spectrum at 130 °C on a logarithmic scale. The broad backgrounds originate from atoms that absorb both photons from the same beam.*

## Origin of the hyperfine splitting

The magnetic moments of the electron and the nucleus interact. The energy of the atom depends on their relative orientation, which the quantum number F describes. For ⁸⁵Rb F is 2 or 3, and for ⁸⁷Rb it is 1 or 2 (Fig. 1a). The splitting is largest in 5S, where the electron density at the nucleus is highest. In 6S it is about four times smaller.

Two photons of the same frequency and the same linear polarization conserve F. Each isotope therefore contributes two lines. Their separation is the splitting of 5S minus that of 6S, 2.32 GHz for ⁸⁵Rb and 5.22 GHz for ⁸⁷Rb.

## Strengths of the lines

The height of a line is proportional to the number of atoms in its lower level. The natural abundance of ⁸⁵Rb is 72%. Within an isotope the atoms are distributed uniformly over all magnetic sublevels, 2F + 1 of them for each F. The resulting ratios are 1 : 0.71 : 0.41 : 0.25 for the four lines (Fig. 1b). The heights measured at 130 °C and 225 mW agree with these ratios within 11%.

## Use in this repository

- The four lines are recorded separately. Files and tables denote them by the last digits of their wavelength, so 4192 is the F = 3 → 3 line of ⁸⁵Rb at 993.4192 nm.
- The theory predicts the same collisional broadening for all four lines. The joint fit therefore uses one coefficient.
- The [proposed campaign](../CAMPAIGN.md) sweeps over all four lines. Their known intervals then test the frequency scale of the [sidebands](modulation-sidebands.md).

## Example

The following program calculates the interval between the two lines of each isotope from the magnetic hyperfine constants of 5S and 6S in MHz:

```python
constants = {"85Rb": (1011.911, 239.065, 3), "87Rb": (3417.341, 807.355, 2)}
for isotope, (ground, excited, factor) in constants.items():
    print(f"{isotope}: {factor * (ground - excited) / 1000:.3f} GHz")
```

## Further reading

- D. A. Steck, [Rubidium 85 and 87 D Line Data](https://steck.us/alkalidata/), on the levels of 5S.
