# Appendix of chapter 16

## Necessary and negligible effects

The self-broadening coefficient of 2025 needs only a few parts of the complete model. Figure A16.1a shows the change of the coefficient if the joint fit of all sweeps leaves out one effect. A change below a third of the uncertainty is negligible, since it would raise the uncertainty by less than 6% if both are added in quadrature.

<p align="center">
  <img src="images/effects.png" width="100%" alt="Change of the self-broadening coefficient without each of ten effects, over its uncertainty, and the coefficient of three models">
</p>

**Fig. A16.1. Effects that the coefficient needs.** *(a) Change of the coefficient over its uncertainty if the fit leaves out one effect. Full: the 159 sweeps of 2025. Open: simulated sweeps. Triangles: below 0.004. The light shift is added, for the direction of the sweeps that changes more. (b) Coefficient of three models. The simple one lacks all effects from the aperture on. Open circles: no limits, as in (a). Full circles: positive laser noise. Squares: positive laser noise and positive width at zero density. Gray: theory.*

The laser noise, the trapped light, the aperture and the width at zero density are necessary. The light shift changes the coefficient by up to <!--v:light shift-->0.4<!--/v--> of its uncertainty. A simple model with weak light in a Gaussian beam gives <!--v:beta, simple model-->3.7 ± 0.8<!--/v-->, compared with <!--v:beta, no limit-->4.1 ± 0.8<!--/v--> for the complete one.

This holds only if the width at zero density may take either sign and has its own value at each power. It then absorbs every error of the width that does not depend on the density, for example an error of the waist. If this width and the laser noise have to be positive, the complete model gives <!--v:beta, both limits-->1.5 ± 0.4<!--/v--> and the simple one <!--v:beta, simple model, both limits-->3.8 ± 0.8<!--/v-->, with a $\chi^2$ that is lower by <!--v:simple model, better by-->18<!--/v-->. The sweeps show how the width changes with the density. They do not show which effects make up the rest of the width.

The polarizability of a new measurement needs [nearly all parts](../17_new_campaign/APPENDIX.md#if-a-model-lacks-an-effect).

## Limit of the laser noise

The fitted laser noise is zero for the two strongest lines at 130 °C and for two weak lines at 70 and 90 °C. The one at 70 °C (⁸⁵Rb F = 2) is <!--v:narrowest line-->3.6<!--/v--> of its errors narrower than the joint fit. If the variance of the noise may be negative, the coefficient rises from 3.7 to 4.1 and $\chi^2$ falls by <!--v:no limit, better by-->85<!--/v--> (Fig. A16.1b). The trapped light then lowers the coefficient by <!--v:trapped light, no limit-->0.8<!--/v-->, as in simulated sweeps, and with the limit by <!--v:trapped light, limit-->2.1<!--/v-->.

```bash
python chapters/16_data_2025/run.py effects   # the fit without each effect, five minutes, needs the raw traces
```
