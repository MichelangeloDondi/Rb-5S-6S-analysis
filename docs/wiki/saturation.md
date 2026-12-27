# Saturation and optical pumping

A weak light excites atoms in proportion to its strength. A strong light finds fewer atoms that it can still excite. The line then grows more slowly with the power, and it becomes wider.

<p align="center">
  <img src="../../figures/wiki_saturation.png" width="100%" alt="Excitation of an atom at rest for three couplings, and height and width of the line of the vapor against the power">
</p>

**Fig. 1. From a weak to a strong drive.** *(a) Share of the time that an atom at rest spends in 6S, for three values of the coupling. It cannot exceed one half. (b) Height of the line of the vapor against the power, over its value at 500 mW without saturation. (c) Width of the line. Shaded: powers of 2025.*

## An atom at rest

Two photons lift the atom from 5S to 6S, and the same light brings it back down. The strength of the drive is the two-photon Rabi frequency Ω. It grows in proportion to the intensity. The atom also decays with the natural width Γ. In the steady state it spends the share

$$ n_e = \frac{1}{2} \frac{s}{1 + s + (2\nu/\Gamma)^2} , \qquad s = 2 \left( \frac{\Omega}{\Gamma} \right)^2 $$

of its time in 6S. The saturation parameter s grows with the square of the intensity, and at fixed power with the fourth power of 1/w₀. At 225 mW and 43 µm it is 0.16 at the center of the focus.

## An atom that crosses the beam

A real atom is in the light for 0.3 µs, about seven lifetimes of 6S. It may be excited several times. After each excitation it decays through 5P, and one quarter of these decays ends in the other hyperfine level of the ground state. The light is not resonant with that level, so the atom is lost for the line. This loss is called optical pumping. It is strongest for slow atoms, which stay in the light for the longest time.

The light of the decay hardly leaves a dense vapor, which is called radiation trapping. Other atoms around the beam absorb it, and they are then excited or pumped as well. The infrared light of the first decay meets the excited atoms and lets them decay earlier. At 130 °C both together lower the line by 4.5%, nearly as much as the saturation ([chapter 5](../../chapters/05_collisions_laser/README.md#trapped-light)).

## Consequences for the measurement

- At 225 mW the line is 6% lower than the square law predicts, and 0.14 MHz wider than without saturation.
- The light shift also widens the line with the power. A model without saturation takes one effect for the other ([chapter 3](../../chapters/03_strong_drive/README.md#effect-on-the-polarizability)).
- Light shift and coupling come from the same light. Their ratio is a property of the atom, 0.80 for this transition. The saturation therefore gives the intensity at the atoms.

## Example

```python
from rb5s6s.model import Setting, curves

for power in (0.05, 0.225, 0.5):
    strong = curves(Setting(power=power))["line"].max()
    weak = curves(Setting(power=power, strong=False))["line"].max()
    print(f"{1e3 * power:.0f} mW: height {100 * strong / weak:.0f}% of the square law")
```
