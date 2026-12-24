# 12. The joint fit

**Question.** What do centers and shapes give together in one fit?

**Answer.** They give the polarizability without a measurement of the intensity, if the two-photon coupling is calculated and the laser is stable to 0.1 MHz from sweep to sweep. In <!--v:experiments-->400<!--/v--> simulated experiments with 500 sweeps at five powers the joint fit finds the true value with a scatter of <!--v:scatter, joint-->3.5%<!--/v-->, and the intensity at the atoms with <!--v:scatter, intensity-->2.3%<!--/v-->. Five numbers for each line do nearly the same. The usual analysis in an average laboratory scatters by <!--v:usual, average-->4.7%<!--/v-->. After an hour the joint fit reaches <!--v:one hour, joint-->1.0%<!--/v-->.

**Adds.** Case (c) of the three analyses, and the statistics of a large fit.

**Leaves out.** Faults of the apparatus (chapter 13), and series of the modulation depth (14).

<p align="center">
  <img src="images/joint_fit.png" width="100%" alt="Results of simulated experiments for four analyses, polarizability against intensity, and errors against the known intensity and the recording time">
</p>

**Fig. 12.1. Four analyses of the same sweeps.** *(a) Polarizability from simulated experiments, with mean and scatter: usual analysis with an intensity known to 3.6%, shape alone, center and four moments of each line, and joint fit of every sample. (b) Polarizability and intensity from the joint fit. (c) Error of the polarizability against that of an intensity known from outside, for 500 sweeps (solid) and for one hour (dashed). Blue: joint fit. Gray: usual analysis. (d) The same against the recording time. The usual analysis knows the intensity to 3.6% (solid) or 1.7% (dashed), as in [chapter 10](../10_usual_analysis/README.md). The joint fit does not know it.*

## One model for all sweeps

The joint fit compares every sample with the model of chapters 1 to 8. Its parameters have three levels.

- **The experiment.** Polarizability, intensity, waist, detected length, both widths and the frequency without light are the same for all sweeps. Only the detected length is known beforehand, to 10%.
- **The setting.** Power and temperature are known up to common factors.
- **The sweep.** Height, background and center belong to one sweep. The center is the common line position plus an offset of the laser with a known scatter.

The parameters of single sweeps are eliminated first, so the time of a fit grows only with their number.

## Six rules of the statistics

1. **Weights.** Every sample counts with the inverse of its variance from the noise law of chapter 8.
2. **Centers and shapes.** The center is one observable among others. Without a stable laser it drops out by itself.
3. **One sweep counts once.** The moments of chapter 11 come from the same samples as the fit. They replace the samples or test the fit, and are never added to it.
4. **Pooling.** Only settings whose single fits agree enter a common fit.
5. **Error bars.** They follow from the curvature of $\chi^2$ with all parameters free. In simulated experiments they must hold the true value in 68% of the cases.
6. **What $\chi^2$ does not show.** A missing term that looks like a change of the parameters moves the result and leaves $\chi^2$ as it is. Chapter 13 deals with it.

## Test with hidden values

| quantity | scatter of the results | inside one error bar |
|:--|--:|--:|
| polarizability, joint fit | <!--v:scatter, joint-->3.5%<!--/v--> | <!--v:inside, joint-->68%<!--/v--> |
| polarizability, five numbers | <!--v:scatter, five-->3.7%<!--/v--> | <!--v:inside, five-->64%<!--/v--> |
| polarizability, shape alone | <!--v:scatter, shape-->5.3%<!--/v--> | <!--v:inside, shape-->68%<!--/v--> |
| intensity, joint fit | <!--v:scatter, intensity-->2.3%<!--/v--> | <!--v:inside, intensity-->70%<!--/v--> |
| waist, joint fit | <!--v:scatter, waist-->0.9%<!--/v--> | |

The five numbers are the center and the four moments of [chapter 11](../11_shape/README.md). They find the intensity with a scatter of <!--v:scatter, five, intensity-->2.4%<!--/v-->, and turn a day of records into a short table.

## Where each analysis is better

The shape alone needs neither a stable laser nor a known intensity.

The usual analysis divides a slope by an intensity. More sweeps reduce its noise, but not the errors of this intensity and of the detected length. An hour gives <!--v:one hour, average-->4.0%<!--/v--> in an average laboratory and <!--v:one hour, very good-->2.5%<!--/v--> in a very good one. The joint fit takes the intensity from the saturation of the same lines and improves with every sweep. The price is a complete model, with the profile of the beam and every term of the line.

## How to repeat

```bash
python chapters/12_joint_fit/run.py                # figure and numbers, seconds
python chapters/12_joint_fit/checks.py             # checks
python chapters/12_joint_fit/run.py experiments    # simulated experiments, five minutes on five processors
```
