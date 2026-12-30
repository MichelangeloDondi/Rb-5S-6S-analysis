# Atoms in hollow-core fibers and near nanofibers

An optical fiber can guide light to atoms and maintain a high intensity over centimeters. In a hollow-core fiber the atoms are inside the guided mode. Near a nanofiber they interact with the evanescent field outside the silica. The spectrum of a two-photon line then depends on the distribution of the atoms over the intensity profile.

<p align="center">
  <img src="../../figures/wiki_guided.png" width="100%" alt="Intensity in a focused beam, in a hollow-core fiber and around a nanofiber, and the light shifts of the atoms in each">
</p>

**Fig. 1. Light shifts in three geometries.** *(a to c) Intensity at the focus of a beam with a waist of 43 µm, in a hollow core with a diameter of 49 µm, and around a silica nanofiber with a diameter of 400 nm at 993 nm. (d to f) Distribution of the light shifts, weighted with the two-photon signal, for atoms that fill the space uniformly. Dashed: focused beam.*

## Distribution of the light shifts

The [linear distribution](the-light-shift-distribution.md) in the focused beam is a property of the Gaussian profile. In the hollow core the profile is that of a Bessel function, and large shifts have a slightly higher weight (Fig. 1e). Around the nanofiber the field decreases slowly with the distance, and more atoms have small shifts. The distribution is almost flat (Fig. 1f), and the mean shift is 0.56 of the largest one, compared with 0.67 in the beam.

Cold atoms do not fill the space uniformly. A trap confines them to one part of the light field, which narrows the distribution. The temperature of the atoms and the shape of the trap then affect the line.

## Interaction length, transit time and surface forces

- A focused beam has a high intensity over about one Rayleigh length. A guided mode maintains its size along the entire fiber, so the interaction length can be chosen.
- In a hollow core with cold atoms the transit takes much longer than in a thermal vapor, and the transit-time broadening becomes small. Near a nanofiber the light extends over several hundred nanometers, and even cold atoms cross it quickly.
- At distances of several hundred nanometers the van der Waals interaction with the silica attracts the atoms and shifts their levels. A nanofiber experiment has to separate this shift from the light shift. In [measured spectra](../../chapters/18_other_lines/README.md) of rubidium the two have opposite signs.

## Relation to other experiments

The spectrometer of this repository also served as the frequency reference of an experiment with an [optical nanofiber](../../README.md). A [separate study](https://github.com/MichelangeloDondi/Rb87-D1-clock-EIT-infiber-cooling) treats the effect of the guided intensity profile on the cooling of atoms in a hollow core.

## Further reading

- F. Le Kien, J. Q. Liang, K. Hakuta and V. I. Balykin, "Field intensity distributions and polarization orientations in a vacuum-clad subwavelength-diameter optical fiber", [Opt. Commun. 242, 445](https://doi.org/10.1016/j.optcom.2004.08.044) (2004).
