# Atoms in hollow-core fibers and near nanofibers

An optical fiber can guide the light to the atoms and keep it at a high intensity over centimeters. In a hollow-core fiber the atoms are inside the light. Near a nanofiber they are in the evanescent field outside the glass. The spectrum of a two-photon line then depends on how the intensity is distributed over the atoms.

<p align="center">
  <img src="../../figures/wiki_guided.png" width="100%" alt="Intensity in a focused beam, in a hollow-core fiber and around a nanofiber, and the light shifts of the atoms in each">
</p>

**Fig. 1. Light shifts in three geometries.** *(a to c) Intensity at the focus of a beam with a waist of 43 µm, in a hollow core with a diameter of 49 µm, and around a silica nanofiber with a diameter of 400 nm at 993 nm. (d to f) Distribution of the light shifts, weighted with the two-photon signal, for atoms that fill the space uniformly. Dashed: focused beam.*

## Distribution of the light shifts

The [ramp](the-light-shift-distribution.md) of the focused beam is a property of the Gaussian profile. In the hollow core the profile is that of a Bessel function, and the distribution leans a little more to the largest shift. Around the nanofiber the field falls slowly with the distance, and more atoms are at small shifts. The distribution is almost flat, and the mean shift is 0.56 of the largest one, against 0.67 in the beam.

Cold atoms do not fill the space uniformly. A trap holds them in one part of the light, and the distribution narrows. The temperature of the atoms and the shape of the trap then enter the line.

## Other differences

- A focused beam is intense over about one Rayleigh length. A guided mode keeps its size along the whole fiber, so the length is a choice.
- In a hollow core with cold atoms the crossing takes much longer than in a hot vapor, and the transit broadening becomes small. Near a nanofiber the light extends over a few hundred nanometers, and even cold atoms cross it quickly.
- At distances of a few hundred nanometers the glass attracts the atoms and shifts their levels. A nanofiber experiment has to separate this shift from that of the light. In [measured lines](../../chapters/18_other_lines/README.md) of rubidium the two lie on opposite sides.

## Connection with other work

The spectrometer of this repository was built as a frequency reference for an experiment with an [optical nanofiber](../../README.md). The effect of the guided intensity profile on the cooling of atoms in a hollow core is the subject of a [separate study](https://github.com/MichelangeloDondi/Rb87-D1-clock-EIT-infiber-cooling).

## Further reading

- F. Le Kien, J. Q. Liang, K. Hakuta and V. I. Balykin, "Field intensity distributions and polarization orientations in a vacuum-clad subwavelength-diameter optical fiber", [Opt. Commun. 242, 445](https://doi.org/10.1016/j.optcom.2004.08.044) (2004).
