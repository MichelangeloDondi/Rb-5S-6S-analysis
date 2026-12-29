# Appendix of chapter 13

## A model that lacks an effect

No model is complete. This page shows what the joint fit of [chapter 12](../12_joint_fit/README.md) returns if its model lacks one effect, and whether the sweeps reveal it. The intensity, the waist and the widths are free in the fit.

<p align="center">
  <img src="images/missing.png" width="100%" alt="Change of the polarizability if the model lacks one of eight effects, with free and with measured intensity, and probability that three tests detect the missing effect">
</p>

**Fig. A13.1. Missing effects.** *(a) Change of the polarizability over its error from 500 sweeps. Full: free intensity, with the change in percent. Open: intensity at the atoms measured to 1.7%. Gray area: below a third of the error. (b) Probability of detection at 5% of false alarms (dotted). Blue: chi squared of all samples. Orange: chi squared of the center and the four moments. Gray: the missing effect enters the fit with a free size.*

## Change of the polarizability

Without the strong drive the model has neither saturation nor loss of atoms nor trapped light. The sweeps then contain only the product of polarizability and intensity, and the polarizability is not determined. Without the collisions it changes by <!--v:without collisions-->−21%<!--/v-->, without the trapped light by <!--v:without trapped light-->−16%<!--/v--> and without the loss into the other F by <!--v:without loss into the other F-->−11%<!--/v-->. This is three to six times the error of <!--v:error-->3.5%<!--/v-->. The slow atoms, the detected length and its soft ends change it by 4 to 6%. Only the laser noise is negligible.

## Detection in the sweeps

The $\chi^2$ of all samples has more than a thousand terms, and their scatter hides a small misfit. The center and the four moments of [chapter 11](../11_shape/README.md) have only 25. They detect the missing slow atoms with a probability of <!--v:slow atoms, moments, detected-->80%<!--/v--> in place of <!--v:slow atoms, samples, detected-->23%<!--/v-->, and the missing detected length with <!--v:detected length, moments, detected-->32%<!--/v--> in place of <!--v:detected length, samples, detected-->9%<!--/v-->. They contain no more information than the samples. Their advantage is the small number of terms.

These probabilities follow from sweeps without noise and the noncentral distribution of $\chi^2$. They were also counted in <!--v:experiments-->200<!--/v--> simulated experiments with noise. There the moments detect the missing slow atoms in <!--v:counted slow atoms, moments-->82 ± 6%<!--/v--> and all samples in <!--v:counted slow atoms, samples-->26 ± 5%<!--/v-->.

The most sensitive test gives the missing effect a free size in the fit (gray). It needs an idea of what is missing.

## Effects that hide

The three tests detect the missing loss into the other F with less than 10%, because a higher intensity gives nearly the same lines. The trapped light hides from the first two tests, which detect it with <!--v:trapped light, samples, detected-->7%<!--/v--> and <!--v:trapped light, moments, detected-->25%<!--/v-->. The intensity of the fit is then wrong by <!--v:intensity without loss into the other F-->+12%<!--/v--> and <!--v:intensity without trapped light-->+20%<!--/v-->, which a measurement at the atoms to 1.7% shows. If this measurement enters the fit, the polarizability changes only by <!--v:without loss into the other F, measured intensity-->−3%<!--/v--> without the loss and by <!--v:without trapped light, measured intensity-->−5%<!--/v--> without the trapped light, and a fit with a free size of the loss detects it with <!--v:loss into the other F, one size, measured intensity-->99%<!--/v-->.

A good $\chi^2$ does not prove that a model is complete, and a bad one does not say how wrong the polarizability is. All tests detect the missing laser noise, which changes the polarizability by only <!--v:without laser noise-->−1%<!--/v-->.

## Size of the strong drive

The joint fit takes the intensity from the calculated saturation. If saturation, loss of atoms and trapped light were all 10% weaker, the polarizability would change by <!--v:weaker drive-->+6%<!--/v--> and $\chi^2$ by only <!--v:weaker drive, chi2-->0.03<!--/v-->. The sweeps alone cannot give the size of these effects as well, since the error of the polarizability then grows to <!--v:free size-->29%<!--/v-->. With an intensity measured to 1.7% the size can be free. The fit then gives the polarizability to <!--v:free size, measured intensity-->3.0%<!--/v--> and the size to <!--v:error of the size-->5%<!--/v-->, so the sweeps test the calculated saturation.

A measurement with a series of powers alone therefore needs the power and the waist at the atoms. The copies of the line behind a modulator separate the intensity from the size of these effects ([chapter 17](../17_new_campaign/README.md)).

```bash
python chapters/13_total_error/missing.py         # figure and numbers, seconds
python chapters/13_total_error/missing.py fits    # the fits without noise, three minutes on five processors
python chapters/13_total_error/missing.py size    # another size of the strong drive, seconds
python chapters/13_total_error/missing.py count   # 200 experiments with noise, ten minutes on five processors
```
