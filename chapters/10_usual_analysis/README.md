# 10. The usual analysis

**Question.** How well does the center of the line against the power measure the polarizability?

**Answer.** The usual analysis fits a symmetric profile to every line and draws a straight line through the centers. For the experiment of 2025 it would find <!--v:factor at 225 mW-->0.90<!--/v--> of the true value, mainly because the detector sees the beam far from its focus as well. A model of the line corrects this. The analysis also needs the intensity at the atoms from outside, and its error is added in full.

**Adds.** Case (a) of the three analyses.

**Leaves out.** The information in the shape of the line (chapters 11 and 12).

<p align="center">
  <img src="images/usual_analysis.png" width="100%" alt="Centers of the line against the power, their deviation from a straight line, the result of the usual analysis over the true value, and the center of a symmetric fit against the mean of the line">
</p>

**Fig. 10.1. Center of the line against the power.** *(a) Centers of a symmetric profile fitted to calculated lines, for two power series. (b) Deviation from the straight lines. (c) Polarizability from the usual analysis over the true one, against the highest power of the series, for atoms in a thin slice at the focus and on 3.4 mm to each side. (d) Center of the symmetric profile over the mean of the line, for a weak drive and four waists.*

## Three steps

1. A symmetric profile with a Lorentzian and a Gaussian width is fitted to every line. Its center is the result of the line.
2. A straight line through the centers against the power $P$ gives the slope and the frequency without light.
3. The slope is compared with the light shift that a polarizability of one atomic unit would cause at the calculated intensity. Most analyses take the center as the mean of the line, which is $\frac{2}{3} S_0$.

## Three errors of the method

**The focus is not everywhere.** Atoms at a distance from the focus have a smaller light shift. For 3.4 mm on each side of a focus of 43 µm the mean shift is 9% smaller (chapter 4). This is the largest error, and a model corrects it if the length is known.

**A symmetric profile does not find the mean.** The asymmetry of the line pulls its mean away from the highest point. The fitted center lies between the two, at <!--v:low power-->0.973<!--/v--> of the mean for a waist of 43 µm and low power. The ratio does not go to one at zero power, because light shift and asymmetry vanish together (Fig. 10.1d). It depends on the weights of the samples by about 1%.

**Saturation bends the series.** Near the center of the beam more atoms are lost, and there the shift is largest. The centers fall below the straight line at high power (Fig. 10.1b). The slope becomes too small, and the frequency without light is too high by <!--v:zero at 225 mW-->1 kHz<!--/v--> for a series up to 225 mW and by <!--v:zero at 500 mW-->9 kHz<!--/v--> up to 500 mW.

Together these give <!--v:factor at 225 mW-->0.90<!--/v--> of the true polarizability for a series up to 225 mW, and <!--v:factor at 500 mW-->0.88<!--/v--> up to 500 mW. In a thin slice it would be <!--v:thin slice at 225 mW-->0.99<!--/v-->. The model of chapters 1 to 7 calculates these factors for any beam and power, so they can be divided out.

## The intensity is needed

The slope gives only the product of polarizability and intensity. The intensity follows from the power of both beams and from the waist, whose error counts twice. An average laboratory knows the power to 3% and the waist to 1%, which makes 3.6% for the intensity. A very good one reaches 1.7%, with 1% and 0.7%. The detected length is known to 10% from the lens and the slit, which adds <!--v:length-->1.5%<!--/v-->. With 500 sweeps and a laser stable to 0.1 MHz the statistical error is <!--v:statistical error-->3.2%<!--/v-->. The total error is then

- <!--v:error, average laboratory-->5.0%<!--/v--> in the average laboratory,
- <!--v:error, good laboratory-->3.9%<!--/v--> in the very good one.

More sweeps reduce only the statistical part. The joint fit of chapter 12 starts where this ends, since it takes the intensity from the atoms.

## How to repeat

```bash
python chapters/10_usual_analysis/run.py      # figure and numbers, ten seconds
python chapters/10_usual_analysis/checks.py   # checks
```
