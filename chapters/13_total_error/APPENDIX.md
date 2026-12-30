# Appendix 13. Bias from missing model terms

## Omission of single effects

No model is complete. This page quantifies the result of the joint fit of [chapter 12](../12_joint_fit/README.md) if its model lacks one effect, and the probability that the sweeps reveal the omission. The intensity, the waist and the widths are free in the fit.

<p align="center">
  <img src="images/missing.png" width="100%" alt="Change of the polarizability if the model lacks one of eight effects, with free and with measured intensity, and probability that three tests detect the omission">
</p>

**Fig. A13.1. Omission of single effects.** *(a) Change of the polarizability divided by its uncertainty from 500 sweeps. Full symbols: free intensity, with the change in percent. Open symbols: intensity at the atoms measured to 1.7%. Gray area: below a third of the uncertainty. (b) Detection probability at a false-alarm rate of 5% (dotted). Blue: χ² of all samples. Orange: χ² of the center and the four moments. Gray: free magnitude of the missing effect in the fit.*

## Bias of the polarizability

A model without strong excitation contains neither saturation nor optical pumping nor radiation trapping. The sweeps then depend only on the product of polarizability and intensity, and the polarizability is undetermined. The bias (Fig. A13.1a) is <!--v:without collisions-->−21%<!--/v--> without the collisions, <!--v:without trapped light-->−16%<!--/v--> without radiation trapping and <!--v:without loss into the other F-->−11%<!--/v--> without optical pumping into the other hyperfine level. This is three to six times the uncertainty of <!--v:error-->3.5%<!--/v-->. The atoms of low axial velocity, the detected length and the scattering of the detected fluorescence change the polarizability by 4 to 6%. Only the laser noise is negligible.

## Detection probability

The $\chi^2$ of all samples has more than a thousand terms, whose statistical scatter masks a small misfit. The center and the four moments of [chapter 11](../11_shape/README.md) contribute only 25 terms. They detect the omission of the atoms with low axial velocity with a probability of <!--v:slow atoms, moments, detected-->80%<!--/v-->, compared with <!--v:slow atoms, samples, detected-->23%<!--/v--> for all samples (Fig. A13.1b). For a model without the finite detected length the probabilities are <!--v:detected length, moments, detected-->32%<!--/v--> and <!--v:detected length, samples, detected-->9%<!--/v-->. The moments contain no more information than the samples. Their advantage is the small number of terms.

These probabilities follow from sweeps without noise and the noncentral distribution of $\chi^2$. They were also counted in <!--v:experiments-->200<!--/v--> simulated experiments with noise. The moments detect the omission of the atoms with low axial velocity in <!--v:counted slow atoms, moments-->82 ± 6%<!--/v--> of these experiments, and all samples in <!--v:counted slow atoms, samples-->26 ± 5%<!--/v-->.

The most sensitive test includes the missing effect with a free magnitude in the fit (gray). It requires a hypothesis about the missing effect.

## Effects degenerate with the intensity

The three tests detect the omission of optical pumping with a probability of less than 10%, because a higher intensity yields nearly the same lines. The first two tests detect the omission of radiation trapping with only <!--v:trapped light, samples, detected-->7%<!--/v--> and <!--v:trapped light, moments, detected-->25%<!--/v-->. The intensity of the fit then deviates by <!--v:intensity without loss into the other F-->+12%<!--/v--> and <!--v:intensity without trapped light-->+20%<!--/v-->, which a measurement at the atoms to 1.7% reveals. If this measurement is included in the fit, the bias of the polarizability is only <!--v:without loss into the other F, measured intensity-->−3%<!--/v--> without optical pumping and <!--v:without trapped light, measured intensity-->−5%<!--/v--> without radiation trapping. A fit with a free magnitude of the optical pumping then detects the omission with <!--v:loss into the other F, one size, measured intensity-->99%<!--/v-->.

An acceptable $\chi^2$ does not prove that a model is complete, and a large one does not quantify the bias of the polarizability. All tests detect the omission of the laser noise, which changes the polarizability by only <!--v:without laser noise-->−1%<!--/v-->.

## Scale factor of saturation, optical pumping and radiation trapping

The joint fit derives the intensity from the calculated saturation. If saturation, optical pumping and radiation trapping were all 10% weaker, the polarizability would change by <!--v:weaker drive-->+6%<!--/v--> and $\chi^2$ by only <!--v:weaker drive, chi2-->0.03<!--/v-->. The sweeps alone cannot determine an additional common scale factor of these effects, since the uncertainty of the polarizability then increases to <!--v:free size-->29%<!--/v-->. With an intensity measured to 1.7% the scale factor can be a free parameter. The fit then determines the polarizability to <!--v:free size, measured intensity-->3.0%<!--/v--> and the scale factor to <!--v:error of the size-->5%<!--/v-->, so the sweeps test the calculated saturation.

A measurement with a power series alone therefore requires the power and the waist at the atoms. The replicas of the line behind a modulator separate the intensity from the scale factor ([chapter 17](../17_new_campaign/README.md)).

```bash
python chapters/13_total_error/missing.py         # figure and numbers, seconds
python chapters/13_total_error/missing.py fits    # fits without noise, three minutes on five processors
python chapters/13_total_error/missing.py size    # scale factor of the strong excitation, seconds
python chapters/13_total_error/missing.py count   # 200 experiments with noise, ten minutes on five processors
```
