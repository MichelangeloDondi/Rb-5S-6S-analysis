# Identifiability

A fit always returns a value for each parameter, whether or not the data determine it. A parameter is identifiable if no combination of the other parameters reproduces its effect on the line.

<p align="center">
  <img src="../../figures/identifiability.png" width="100%" alt="Change of the line with four parameters, and chi-squared of the joint fit against the beam waist">
</p>

**Fig. 1. Constraints from the spectra.** *(a) Change of the line with four parameters, after a new fit of the height, the center and the background. (b) χ² of the joint fit against the waist of the beam.*

## Exact and approximate degeneracy

Some parameters enter a model only through their sum. Two Lorentzian widths of a line, such as those of two collision partners, add up to a third Lorentzian width. No fit of a single line can separate them, regardless of the noise level.

Other parameters change the line in similar but distinguishable ways. The four curves of Fig. 1a have nearly the same shape. In one condition with an exact frequency axis, the fitted collisional width and the squared laser linewidth have a correlation of −0.90. A larger value of one parameter can then be compensated by a smaller value of the other.

## Separating two parameters

More sweeps reduce the uncertainties of both parameters and leave their correlation unchanged. Two other methods are more effective.

- Variation of a condition that affects only one of them. The collisional width increases with the vapor density and the laser linewidth is constant, so a temperature series separates them. The light shift increases with the power, and the transit width changes with the waist.
- Independent measurement of one of them. If two parameters have the correlation ρ, an exact value of the first reduces the uncertainty of the second by the factor √(1 − ρ²). For ρ = −0.90 this factor is 0.43.

## Beam waist and self-broadening coefficient

The beam waist was not measured. An incorrect waist causes an error of the transit width that is the same at every density, and a free width at zero density absorbs it (Fig. 7b of the [README](../../README.md#self-broadening-coefficient)). The self-broadening coefficient then depends only weakly on the assumed waist, but its statistical uncertainty is larger.

## Example

The following program calculates the correlation of the two widths in one condition, from a fit to a simulated line without noise:

```python
from rb5s6s.campaign import fit_campaign
from rb5s6s.twin import Truth, settings_2025, simulate

key = ("4192", 130, 225)  # component, temperature in °C, power in mW
truth = Truth()
campaign = simulate([s for s in settings_2025() if s.key == key], truth, None)
fit = fit_campaign(campaign, truth.lines, exact_axis=True)
print(round(fit.correlation(("collisional", key), ("laser2", key)), 2))
```
