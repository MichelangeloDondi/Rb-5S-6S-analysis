# 10. Line-center analysis

The line-center analysis is the conventional method. It fits a symmetric profile to every line and performs a linear regression of the centers against the power. For the experiment of 2025 it would yield <!--v:factor at 225 mW-->0.87<!--/v--> of the true polarizability, mainly because the detected length includes atoms far from the focus. A model of the line corrects this error. The analysis also requires an independent measurement of the intensity at the atoms, whose uncertainty propagates fully into the result.

This is the first of the three analyses compared in the following chapters. Chapters 11 and 12 use the line shape.

<p align="center">
  <img src="images/usual_analysis.png" width="100%" alt="Line centers against the power, their deviation from a linear regression, the result of the line-center analysis relative to the true value, and the center of a symmetric fit relative to the mean of the line">
</p>

**Fig. 10.1. Line center against the power.** *(a) Centers of a symmetric profile fitted to calculated lines, for two power series. (b) Deviation from the linear regressions. (c) Polarizability from the line-center analysis relative to the true one, against the highest power of the series, for atoms in a thin slice at the focus and within 3.4 mm on each side. (d) Center of the symmetric profile relative to the mean of the line, in the weak-field limit and for four waists.*

## Procedure

1. A symmetric profile with a Lorentzian and a Gaussian width is fitted to every line, which yields the line center.
2. A linear regression of the centers against the power $P$ yields the slope and the unperturbed transition frequency.
3. The slope is divided by the light shift that a polarizability of one atomic unit would cause at the calculated intensity. Most analyses identify the center with the mean of the line, which is $\frac{2}{3} S_0$.

## Systematic errors

Atoms at a distance from the focus have a smaller light shift. For a detected length of 3.4 mm on each side of a focus of 43 µm the mean shift is 9% smaller (chapter 4). This is the largest systematic error, and a model corrects it if the length is known.

A symmetric profile does not reproduce the mean of the line, because the asymmetry displaces the mean from the maximum. The fitted center lies between the two, at <!--v:low power-->0.973<!--/v--> of the mean for a waist of 43 µm and low power. The ratio does not approach one at zero power, because light shift and asymmetry vanish together (Fig. 10.1d). It depends on the weights of the samples by about 1%.

Saturation makes the power dependence nonlinear. Saturation and optical pumping are strongest near the beam axis, where the light shift is largest. The centers therefore fall below the linear dependence at high power (Fig. 10.1b). The slope is underestimated, and the unperturbed frequency is overestimated by <!--v:zero at 225 mW-->1 kHz<!--/v--> for a series up to 225 mW and by <!--v:zero at 500 mW-->10 kHz<!--/v--> up to 500 mW.

In combination these errors yield <!--v:factor at 225 mW-->0.87<!--/v--> of the true polarizability for a series up to 225 mW, and <!--v:factor at 500 mW-->0.84<!--/v--> up to 500 mW. For a thin slice the factor would be <!--v:thin slice at 225 mW-->0.99<!--/v-->. The model of chapters 1 to 7 calculates these factors for any beam and power, which allows a correction.

## Uncertainty of the intensity

The slope yields only the product of polarizability and intensity. The intensity follows from the power of both beams and from the waist, whose relative uncertainty enters twice. A typical calibration determines the power to 3% and the waist to 1%, which results in 3.6% for the intensity. A precise calibration with 1% and 0.7% reaches 1.7%. The detected length is known to 10% from the lens and the slit, which adds <!--v:length-->1.6%<!--/v-->. For 500 sweeps and a laser frequency stable to 0.1 MHz the statistical uncertainty is <!--v:statistical error-->3.3%<!--/v-->. The total uncertainty is then <!--v:error, average laboratory-->5.2%<!--/v--> with the typical calibration and <!--v:error, good laboratory-->4.1%<!--/v--> with the precise one.

More sweeps reduce only the statistical contribution. The joint fit of chapter 12 derives the intensity from the atoms and is not subject to this limit.

## Reproducing the results

```bash
python chapters/10_usual_analysis/run.py      # figure and numbers, ten seconds
python chapters/10_usual_analysis/checks.py   # checks
```
