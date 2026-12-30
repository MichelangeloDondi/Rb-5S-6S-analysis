# Saturation and optical pumping

In the weak-field limit the excitation rate of a two-photon transition is proportional to the square of the intensity. At higher intensity a significant fraction of the atoms is excited or optically pumped, and the excitation rate increases more slowly. The height of the line then deviates from the square law, and the line becomes broader.

<p align="center">
  <img src="../../figures/wiki_saturation.png" width="100%" alt="Excitation of an atom at rest for three Rabi frequencies, and height and width of the line of the vapor against the power">
</p>

**Fig. 1. Transition from weak to strong excitation.** *(a) Fraction of the time that an atom at rest spends in 6S, for three values of the two-photon Rabi frequency. It cannot exceed one half. (b) Height of the line of the vapor against the power, relative to its value at 500 mW without saturation. (c) Width of the line. Shaded: powers of 2025.*

## Steady state of an atom at rest

Two photons excite the atom from 5S to 6S, and the same light also causes stimulated emission. The two-photon Rabi frequency Ω quantifies the strength of the excitation and is proportional to the intensity. The atom also decays with the natural width Γ. In the steady state the fraction of the time spent in 6S (Fig. 1a) is

$$ n_e = \frac{1}{2} \frac{s}{1 + s + (2\nu/\Gamma)^2} , \qquad s = 2 \left( \frac{\Omega}{\Gamma} \right)^2 $$

The saturation parameter s increases with the square of the intensity, and at fixed power with the fourth power of 1/w₀. At 225 mW and 43 µm it is 0.16 at the center of the focus.

## Optical pumping during the transit

An atom of the vapor interacts with the light for 0.3 µs, about seven lifetimes of 6S. It can be excited several times. After each excitation it decays through 5P, and one quarter of these decays ends in the other hyperfine level of the ground state. The light is not resonant with that level, so the atom no longer contributes to the line. This process is called optical pumping. It is strongest for slow atoms, which have the longest interaction time.

A dense vapor reabsorbs the fluorescence of the decay, which is called radiation trapping. Atoms around the beam absorb it and are then excited or optically pumped as well. The infrared fluorescence of the first decay causes stimulated emission from other excited atoms. At 130 °C both effects together reduce the height of the line by 4.5%, nearly as much as the saturation ([chapter 5](../../chapters/05_collisions_laser/README.md#radiation-trapping)).

## Consequences for the measurement

- At 225 mW the line is 6% lower than predicted by the square law, and 0.14 MHz broader than without saturation (Fig. 1b and c).
- The light shift also broadens the line with increasing power. A model without saturation attributes one effect to the other ([chapter 3](../../chapters/03_strong_drive/README.md#bias-of-the-polarizability)).
- Light shift and Rabi frequency are proportional to the same intensity. Their ratio is a property of the atom, 0.80 for this transition. The saturation therefore determines the intensity at the atoms.

## Example

```python
from rb5s6s.model import Setting, curves

for power in (0.05, 0.225, 0.5):
    strong = curves(Setting(power=power))["line"].max()
    weak = curves(Setting(power=power, strong=False))["line"].max()
    print(f"{1e3 * power:.0f} mW: height {100 * strong / weak:.0f}% of the square law")
```
