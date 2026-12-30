# Appendix 16. Relevance of the model terms

## Influence of each effect on the coefficient

The self-broadening coefficient of 2025 depends on only some of the terms of the complete model. Figure A16.1a shows the change of the coefficient if the joint fit of all sweeps omits one effect. A change below a third of the uncertainty is negligible, since it would increase the uncertainty by less than 6% if both are added in quadrature.

<p align="center">
  <img src="images/effects.png" width="100%" alt="Change of the self-broadening coefficient without each of ten effects, relative to its uncertainty, and the coefficient of three models">
</p>

**Fig. A16.1. Influence of each effect on the self-broadening coefficient.** *(a) Change of the coefficient divided by its uncertainty if the fit omits one effect. Full symbols: the 159 sweeps of 2025. Open symbols: simulated sweeps. Triangles: below 0.004. The light shift is added, for the sweep direction with the larger change. (b) Coefficient of three models. The simplified model omits all effects from the aperture on. Open circles: no constraints, as in (a). Full circles: positive laser noise. Squares: positive laser noise and positive width at zero density. Gray: theory.*

The laser noise, the radiation trapping, the aperture and the width at zero density are necessary. The light shift changes the coefficient by up to <!--v:light shift-->0.4<!--/v--> of its uncertainty. A simplified model with weak excitation in a Gaussian beam yields <!--v:beta, simple model-->3.7 ± 0.8<!--/v-->, compared with <!--v:beta, no limit-->4.1 ± 0.8<!--/v--> for the complete one.

This result requires that the width at zero density may have either sign and has an independent value at each power. It then absorbs every error of the width that is independent of the density, for example an error of the waist. If this width and the laser noise are constrained to positive values, the complete model yields <!--v:beta, both limits-->1.5 ± 0.4<!--/v--> and the simplified one <!--v:beta, simple model, both limits-->3.8 ± 0.8<!--/v-->, with a $\chi^2$ that is lower by <!--v:simple model, better by-->18<!--/v-->. The spectra determine the change of the width with the density. They do not determine which effects constitute the remaining width.

The polarizability of a new measurement requires [nearly all terms](../17_new_campaign/APPENDIX.md#bias-from-omitted-effects).

## Constraint on the laser noise

The fitted laser noise is zero for the two strongest lines at 130 °C and for two weak lines at 70 and 90 °C. The line at 70 °C (⁸⁵Rb F = 2) is narrower than the joint fit by <!--v:narrowest line-->3.6<!--/v--> times its uncertainty. If the variance of the noise may be negative, the coefficient increases from 3.7 to 4.1 and $\chi^2$ decreases by <!--v:no limit, better by-->85<!--/v--> (Fig. A16.1b). Radiation trapping then reduces the coefficient by <!--v:trapped light, no limit-->0.8<!--/v-->, as in simulated sweeps, and with the constraint by <!--v:trapped light, limit-->2.1<!--/v-->.

```bash
python chapters/16_data_2025/run.py effects   # fits that omit one effect, five minutes, requires the raw traces
```
