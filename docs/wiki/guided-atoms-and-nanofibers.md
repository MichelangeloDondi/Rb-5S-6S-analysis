# Guided atoms in hollow cores and nanofibers

In a hollow-core fiber, atoms sample the field inside the core. Around a nanofiber, they sample the evanescent field outside the glass. These geometries produce different distributions of intensities and light shifts.

It is theory. The 2025 measurement used a heated vapor cell, and the guided platforms here are models in the package,
used to study a design before any hardware is committed to it. A reader with no interest in fibers can skip this page:
nothing on the main path of the analysis depends on it. The analysis imports and runs with the fiber layer deleted
([`tests/test_fiber_free_clone.py`](../../tests/test_fiber_free_clone.py)).

## Hollow-core and nanofiber geometries

A hollow-core fiber puts the atoms inside the light. The guided mode runs down a hollow channel and the atoms sit in it,
so the interaction length becomes a design choice, centimeters or more where a free-space focus gives millimeters.

A nanofiber puts the atoms outside the light. The glass is drawn below the wavelength, so much of the mode travels as an
evanescent field in the vacuum around it. In nanofiber experiments the atoms are held there, a few hundred nanometers
from the surface.

| | hollow core | nanofiber |
|---|---|---|
| where the atom sits | inside the mode | outside the glass, in the evanescent field |
| interaction length | centimeters or more, by design | the length of the taper waist |
| what limits coherence | collisions with the wall, light shifts of the guided mode | the surface, through the van der Waals interaction and its thermal field |
| what it is good at | long interrogation of a guided sample | strong coupling of a few atoms to a single mode |

## Numerical mode solution

[`fiber.py`](../../rb5s6s/fiber.py) solves the fundamental HE₁₁ mode of a nanofiber from its diameter and the
wavelength, and builds the fields from the solution. The fields are checked against their own boundary conditions before
anything is integrated: $E_z$ and $H_\phi$ must be continuous across the glass surface
([`tests/test_fiber_mode.py`](../../tests/test_fiber_mode.py)). Three facts follow from the solution, and each changes
a design estimate.

- The intensity near the surface is not one exponential. The evanescent field is a combination of modified Bessel
  functions, and where the atoms sit it differs from the exponential with the same decay length by a factor of a few.
- Two decay lengths differ by exactly two. The amplitude decays over twice the length the intensity does, so a decay
  length quoted without its convention is ambiguous by a factor of two.
- The mode area has a convention. The effective area is the power over an intensity, so an area taken at the peak of
  the azimuthal pattern is smaller than one taken at its mean. An area is not quotable without saying which.

## Guided-mode intensity distributions

A guided mode has no Rayleigh range. A focused beam concentrates the two-photon rate within about one Rayleigh range
of its waist, so its useful length is short and a tighter focus shortens it further. A guided mode keeps its size along
the whole fiber. The interaction length therefore turns from a property of the beam into a choice of hardware
([`platforms.py`](../../rb5s6s/platforms.py), whose tests check that a guided length is never capped at the Rayleigh
range).

The observable changes with the geometry. The cell is read in fluorescence, counting 795 nm photons from the cascade
through 5P₁/₂ against a dark background ([methods](../METHODS.md#doppler-free-spectroscopy)). A fiber is read in transmission or by fluorescence into the guided mode. In
transmission what is measured is a small dip in a large transmitted power, and the noise is the shot noise of the whole beam. Fluorescence and transmission scale differently, and in transmission the size of the dip decides whether a guided
measurement is feasible and how quiet the laser must be. The platform layer keeps the two observables apart.

And the power budget changes scale. The evanescent mode of a nanofiber is so tight that a small power reaches a
large intensity. The light shift is not what limits the power, in the cell or near a fiber: its distribution is a term of
the line and is read as a signal. What bounds the power near a nanofiber is saturation of the transition and the surface the
atoms sit close to, so the design question becomes which power the signal needs inside those two limits.

## Geometric constraints on the fit

At one temperature the widths of the cell's line trade against each other through the waist
([identifiability](identifiability.md)). The transit width is set by how long an atom stays in the light. In the cell
that time is set by a thermal velocity crossing the waist, which cannot be turned off. In a guide it is set by a
geometry and an atom temperature that can be stepped. A guide therefore turns the transit width into an
experimental parameter. It can be varied by a trap turned on and off, by the color ratio of the trap scanning the distance to the
surface, or by a molasses temperature stepped through a series of values. Each moves a different term of the width budget.

This parameter needs care, because a narrow broadening does not add to a wide line as a width adds. For cold atoms each atom's
transit through the guided mode gives its own line a width of tens of kilohertz, against a line several megahertz wide.
The observed width of the sum over atoms therefore grows by an amount of second order in that transit width, as its
square. Over molasses temperatures from 10 to 170 µK the added width then grows with a log-log slope of 0.972 to 0.978
in the temperature. That slope is close to one and far from the one half that the transit width itself follows
([`results/transit_additivity.csv`](../../results/transit_additivity.csv)). A design that fits a $\sqrt{T}$ column to
such a series recovers an amplitude that is not the transit width.

## Additional systematic effects

The surface. At a few hundred nanometers the van der Waals interaction with the glass shifts and broadens the line,
and the thermal field of the glass adds to it. Removing the transit width while adding a surface shift is no improvement
until that term is measured.

The trap's own light shift. A two-color trap imposes its own distribution of light shifts, the same class of
problem as [the light-shift distribution](the-light-shift-distribution.md) in the cell. The atoms see a spread of
shifts, and a measurement that assumes one number inherits the spread as a systematic. Trapping at a magic wavelength,
where both states shift alike, removes the first-order part ([the AC Stark shift](ac-stark-shift.md)).

The radiation temperature. In the heated cell the atoms sit inside the radiating body, so the blackbody shift is
evaluated at the cell temperature. Near a nanofiber, microkelvin atoms sit in a room-temperature laboratory, and the
radiation field is the room's. The twin fixes it at 300 K whatever the atom temperature, which sets only the transit
time ([`twin.py`](../../rb5s6s/twin.py)). Evaluating the shift at the atom temperature would return essentially zero,
wrong by the whole size of the term.

A guided measurement is conditioned differently from the cell, and its value lies in combining the two: each breaks a
degeneracy that the other leaves.

## Further reading

- [Transit-time broadening](transit-time-broadening.md), the term a guide turns into a design choice.
- [Identifiability](identifiability.md), the degeneracy a second platform can break.
- [Digital twin of the measurement](the-digital-twin.md), how a design is scored before it is built.
