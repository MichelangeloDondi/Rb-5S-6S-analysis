# 12. The joint fit

A joint fit of centers and shapes gives the polarizability without a measurement of the intensity, if the two-photon coupling is calculated and the laser is stable to 0.1 MHz from sweep to sweep. In <!--v:experiments-->400<!--/v--> simulated experiments with 500 sweeps at five powers it finds the true value with a scatter of <!--v:scatter, joint-->3.6%<!--/v-->, and the intensity at the atoms with <!--v:scatter, intensity-->2.1%<!--/v-->. The center and four moments of each line do nearly the same. The usual analysis in an average laboratory has an error of <!--v:usual, average-->5.2%<!--/v-->. After an hour the statistical error of the joint fit is <!--v:one hour, joint-->1.1%<!--/v-->.

Faults of the apparatus follow in chapter 13, and series of the modulation depth in chapter 14.

<p align="center">
  <img src="images/joint_fit.png" width="100%" alt="Results of simulated experiments for four analyses, polarizability against intensity, and errors against the known intensity and the recording time">
</p>

**Fig. 12.1. Four analyses of the same sweeps.** *(a) Polarizability from simulated experiments, with mean and scatter: usual analysis with an intensity known to 3.6%, shape alone, center and four moments of each line, and joint fit of every sample. (b) Polarizability and intensity from the joint fit. (c) Error of the polarizability against that of an intensity known from outside, for 500 sweeps (solid) and for one hour (dashed). Blue: joint fit. Gray: usual analysis. (d) The same against the recording time. Gray: usual analysis with an intensity known to 3.6% (solid) or 1.7% (dashed), as in [chapter 10](../10_usual_analysis/README.md). The joint fit needs no known intensity.*

## One model for all sweeps

The joint fit compares every sample with the model of chapters 1 to 8. The polarizability and the intensity, the waist and the detected length are the same for all sweeps. So are both widths and the frequency without light. Only the detected length is known beforehand, to 10%. Power and temperature of a setting are known up to common factors. Height, background and center belong to one sweep. The center is the common line position plus an offset of the laser with a known scatter.

The parameters of single sweeps are eliminated first, so the time of a fit grows only with their number.

## Statistics

Every sample counts with the inverse of its variance from the noise law of chapter 8. The center is one observable among others, and without a stable laser it drops out by itself. The moments of chapter 11 come from the same samples as the fit, so they replace the samples or test the fit and are never added to it. Only settings whose single fits agree enter a common fit.

The error bars follow from the curvature of $\chi^2$ with all parameters free. In simulated experiments they must hold the true value in 68% of the cases. A missing term that looks like a change of the parameters moves the result and leaves $\chi^2$ as it is. Chapter 13 deals with such terms.

## Test on simulated experiments

In the joint fits the true polarizability lies inside one error bar in <!--v:inside, joint-->68%<!--/v--> of the experiments and the true intensity in <!--v:inside, intensity-->69%<!--/v-->, as expected. The center and the four moments of [chapter 11](../11_shape/README.md) find the polarizability with a scatter of <!--v:scatter, five-->3.8%<!--/v--> and the intensity with <!--v:scatter, five, intensity-->2.2%<!--/v--> (Fig. 12.1a). They turn a day of records into a short table. The shape alone scatters by <!--v:scatter, shape-->5.9%<!--/v-->. The joint fit also finds the waist, with a scatter of <!--v:scatter, waist-->0.8%<!--/v-->.

## Comparison of the analyses

The shape alone needs neither a stable laser nor a known intensity.

The usual analysis divides a slope by an intensity. More sweeps reduce its noise, but not the errors of this intensity and of the detected length. An hour gives <!--v:one hour, average-->4.1%<!--/v--> in an average laboratory and <!--v:one hour, very good-->2.6%<!--/v--> in a very good one. The joint fit takes the intensity from the saturation of the same lines and improves with every sweep. It needs a complete model, with the profile of the beam and every term of the line.

## How to repeat

```bash
python chapters/12_joint_fit/run.py                # figure and numbers, seconds
python chapters/12_joint_fit/checks.py             # checks
python chapters/12_joint_fit/run.py experiments    # simulated experiments, five minutes on five processors
```
