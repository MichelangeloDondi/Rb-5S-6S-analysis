# Identifiability

A fit always returns a number for each parameter. Identifiability asks whether the data determine this number. A parameter is identifiable if no combination of the others can imitate its effect on the line.

<p align="center">
  <img src="../../figures/fig4_identifiability.png" width="100%" alt="Change of the line with four parameters, and chi-squared of the joint fit against the beam waist">
</p>

**Fig. 1. What the spectra constrain.** *(a) Change of the line with four parameters, after the height, the center and the background have been fitted again. (b) χ² of the joint fit against the waist of the beam.*

## Two kinds of degeneracy

Some parameters enter a model only through their sum. Two Lorentzian widths of a line, such as those of two kinds of collisions, add up to a third Lorentzian. No fit of a single line can separate them, however small the noise.

Other parameters change the line in similar ways but not in the same way. The four curves of Fig. 1a have nearly the same shape. In one condition with an exact frequency axis, the fitted collisional width and the squared laser linewidth have a correlation of −0.90. A larger value of one can then be traded for a smaller value of the other.

## How to separate two parameters

More sweeps reduce the errors of both parameters and leave their correlation as it is. Two other ways are more effective.

- Change a condition that acts on only one of them. The collisions grow with the vapor density and the laser linewidth does not, so a series in temperature separates them. The light shift grows with the power, and the transit width changes with the waist.
- Measure one of them independently. If two parameters have the correlation ρ, an exact value of the first reduces the error of the second by the factor √(1 − ρ²). For ρ = −0.90 this is a factor of 0.43.

## In this repository

The beam waist was not measured. A wrong waist gives a wrong transit width at every density, which a free width at zero density absorbs (Fig. 5b of the [README](../../README.md#how-much-do-collisions-broaden-the-line)). The self-broadening coefficient then depends little on the assumed waist. The price is a larger statistical error.

## Example

The correlation of the two widths in one condition, from a fit to a simulated line without noise:

```python
from rb5s6s.campaign import fit_campaign
from rb5s6s.twin import Truth, settings_2025, simulate

key = ("4192", 130, 225)  # component, temperature in °C, power in mW
truth = Truth()
campaign = simulate([s for s in settings_2025() if s.key == key], truth, None)
fit = fit_campaign(campaign, truth.lines, exact_axis=True)
print(round(fit.correlation(("collisional", key), ("laser2", key)), 2))
```
