# Hyperfine components

The transition appears as four lines. The nucleus splits both levels in two, and natural rubidium contains two isotopes. The distances between the lines are known, which makes them a ruler for the frequency axis.

<p align="center">
  <img src="../../figures/wiki_hyperfine.png" width="100%" alt="Hyperfine levels of both isotopes with the four two-photon transitions, and the calculated spectrum">
</p>

**Fig. 1. Four lines from two isotopes.** *(a) Hyperfine levels of 5S and 6S. The distances within a level are not to scale with those between 5S and 6S. Each arrow is one photon of 993 nm. (b) Calculated spectrum at 130 °C on a logarithmic scale. The broad backgrounds come from atoms that absorb both photons from the same beam.*

## Why the levels split

The electron and the nucleus are small magnets. The energy of the atom depends on their relative direction, which the quantum number F describes. For ⁸⁵Rb F is 2 or 3, and for ⁸⁷Rb it is 1 or 2. The splitting is largest in 5S, where the electron is closest to the nucleus. In 6S it is about four times smaller.

Two photons of the same frequency and the same linear polarization leave F unchanged. Each isotope therefore gives two lines. Their distance is the splitting of 5S minus that of 6S, 2.32 GHz for ⁸⁵Rb and 5.22 GHz for ⁸⁷Rb.

## Heights of the lines

The height follows the number of atoms that start in the lower level. ⁸⁵Rb makes up 72 percent of natural rubidium. Within an isotope the atoms are spread evenly over all magnetic sublevels, 2F + 1 of them for each F. This gives 1 : 0.71 : 0.41 : 0.25 for the four lines. The heights measured at 130 °C and 225 mW agree with it within 11 percent.

## Use in this repository

- The four lines are recorded one at a time. Files and tables call them by the last digits of their wavelength, so 4192 is the F = 3 → 3 line of ⁸⁵Rb at 993.4192 nm.
- The theory gives the same broadening by collisions for all four lines. The joint fit therefore uses one coefficient.
- The [proposed campaign](../CAMPAIGN.md) sweeps over all four lines. Their known distances then test the frequency scale of the [sidebands](modulation-sidebands.md).

## Example

The distances between the two lines of each isotope, from the magnetic constants of 5S and 6S in MHz:

```python
constants = {"85Rb": (1011.911, 239.065, 3), "87Rb": (3417.341, 807.355, 2)}
for isotope, (ground, excited, factor) in constants.items():
    print(f"{isotope}: {factor * (ground - excited) / 1000:.3f} GHz")
```

## Further reading

- D. A. Steck, [Rubidium 85 and 87 D Line Data](https://steck.us/alkalidata/), on the levels of 5S.
