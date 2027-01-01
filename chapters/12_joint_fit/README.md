# 12. Joint fit of centers and shapes

A joint fit of line centers and line shapes determines the polarizability without a measurement of the intensity, provided that the saturation follows from the calculated two-photon matrix element and that the laser frequency is stable to 0.1 MHz from sweep to sweep. In <!--v:experiments-->400<!--/v--> simulated experiments with 500 sweeps at five powers it recovers the true value with a standard deviation of <!--v:scatter, joint-->3.6%<!--/v-->, and the intensity at the atoms with <!--v:scatter, intensity-->2.1%<!--/v-->. The center and four moments of each line yield nearly the same precision. The line-center analysis with a typical intensity calibration has an uncertainty of <!--v:usual, average-->5.2%<!--/v-->. After one hour the statistical uncertainty of the joint fit is <!--v:one hour, joint-->1.1%<!--/v-->.

Instrumental imperfections follow in chapter 13, and series of the modulation depth in chapter 14.

<p align="center">
  <img src="images/joint_fit.png" width="100%" alt="Results of simulated experiments for four analyses, polarizability against intensity, and uncertainties against the uncertainty of the intensity and the recording time">
</p>

**Fig. 12.1. Four analyses of the same simulated sweeps.** *(a) Polarizability from simulated experiments, with mean and standard deviation: line-center analysis with an intensity known to 3.6%, line shape alone, center and four moments of each line, and joint fit of every sample. (b) Polarizability and intensity from the joint fit. Cross: true values. (c) Uncertainty of the polarizability against that of an external intensity measurement, for 500 sweeps (solid) and for one hour (dashed). Blue: joint fit. Gray: line-center analysis. (d) The same against the recording time. Gray: line-center analysis with an intensity known to 3.6% (solid) or 1.7% (dashed), as in [chapter 10](../10_usual_analysis/README.md). The joint fit requires no known intensity.*

## Parameters of the joint fit

The joint fit compares every sample with the model of chapters 1 to 8. All sweeps share the polarizability, the intensity, the waist, the detected length, both widths and the unperturbed transition frequency. Only the detected length has a prior uncertainty, of 10%. Power and temperature of a setting are known up to common factors. Height, background and center are individual parameters of each sweep. The center is the common line position plus an offset of the laser frequency with a known standard deviation.

The parameters of single sweeps are eliminated first, so the computation time increases only linearly with their number.

## Statistics of the fit

Every sample is weighted with the inverse of its variance from the noise model of chapter 8. The center is one observable among others, and without a stable laser frequency its weight vanishes. The moments of chapter 11 are derived from the same samples as the fit. They therefore replace the samples or test the fit, and they are never added to it. Only settings whose individual fits are consistent enter a joint fit.

The uncertainties follow from the curvature of $\chi^2$ with all parameters free. In simulated experiments the intervals must contain the true value in 68% of the cases. A missing model term that resembles a change of the parameters biases the result and leaves $\chi^2$ unchanged. Chapter 13 treats such terms.

## Testing on simulated experiments

In the joint fits the true polarizability lies within one standard uncertainty in <!--v:inside, joint-->68%<!--/v--> of the experiments and the true intensity in <!--v:inside, intensity-->69%<!--/v-->, as expected. The center and the four moments of [chapter 11](../11_shape/README.md) recover the polarizability with a standard deviation of <!--v:scatter, five-->3.8%<!--/v--> and the intensity with <!--v:scatter, five, intensity-->2.2%<!--/v--> (Fig. 12.1a). They compress one day of recordings into a short table. The line-shape analysis alone has a standard deviation of <!--v:scatter, shape-->5.9%<!--/v-->. The joint fit also determines the waist, with a standard deviation of <!--v:scatter, waist-->0.8%<!--/v-->.

## Comparison with the line-center analysis

The line-shape analysis alone requires neither a stable laser frequency nor a known intensity.

The line-center analysis divides a slope by an intensity. More sweeps reduce its statistical uncertainty, whereas the contributions of the intensity and of the detected length remain. After one hour it reaches <!--v:one hour, average-->4.1%<!--/v--> with a typical intensity calibration and <!--v:one hour, very good-->2.6%<!--/v--> with a precise one (Fig. 12.1d). The joint fit derives the intensity from the saturation of the same lines and improves with every sweep. It requires a complete model, with the beam profile and every term of the line.

## Reproducing the results

```bash
python chapters/12_joint_fit/run.py                # figure and numbers, seconds
python chapters/12_joint_fit/checks.py             # checks
python chapters/12_joint_fit/run.py experiments    # simulated experiments, five minutes on five processors
```
