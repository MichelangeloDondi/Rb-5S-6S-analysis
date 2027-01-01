# 8. Noise, detector response and frequency axis

One noise model describes all 32 conditions of 2025, and simulated sweeps closely resemble the measured ones (Fig. 8.1). Small systematic errors that repeat in every sweep affect the result more than the noise. A detector compression of 0.3% or a sweep ripple of 1 kHz changes the polarizability from the line shape by more than half of the statistical uncertainty of 500 sweeps.

This chapter adds the noise, the detector response and the frequency axis, which completes the digital twin. From here on the simulated experiments have a vapor temperature of 110 °C, because radiation trapping perturbs the line at higher temperatures (chapter 5). Negligible effects are listed with the [terms of the model](../TERMS.md).

<p align="center">
  <img src="images/recording.png" width="100%" alt="A measured and a simulated sweep with their residuals, the noise of 2025 against the noise model, and bias of the polarizability by three errors of the recording">
</p>

**Fig. 8.1. Measured and simulated sweeps.** *(a) One sweep of 2025 at 130 °C and 225 mW with the fitted line. Below: residuals divided by the noise. The light shift is omitted from this fit, because the direction of the sweeps was not recorded. (b) The same for a simulated sweep. (c) Noise of all conditions, in groups of samples with similar signal, against the noise model. (d) Bias of the polarizability if a detector compression of 0.3%, a sweep curvature of 20 kHz or a sweep ripple of 1 kHz is neglected.*

## Noise model

The difference of neighboring samples contains the noise independently of the line. Its variance at the signal $V$ is

$$ \sigma^2 = a^2 + b V + d \left( \frac{dV}{d\nu} \right)^2 , \qquad a^2 = f_0 + f_1 h + f_2 h^2 . $$

Here $a$ is the noise of the background. It increases with the height $h$ of the line, because the range of the oscilloscope was adapted to the signal. For the strongest line it is <!--v:noise at the background-->17 mV<!--/v-->. The term $b V$ is the shot noise of the detected light. The last term is fast frequency noise of the laser, which the slope of the line converts into signal noise.

At the maximum of the strongest line, with a signal of 4.4 V, the noise is <!--v:noise at the top-->60 mV<!--/v-->. The same five parameters describe all conditions with a standard deviation of <!--v:scatter of the conditions-->4%<!--/v-->, and <!--v:conditions within 10%-->31<!--/v--> of 32 conditions within 10%. The remaining condition has <!--v:largest deviation-->15%<!--/v--> more noise.

## Variations between repeated sweeps

The five sweeps of a condition differ by more than their noise. The scatter of their widths is <!--v:scatter of repeated widths-->1.7<!--/v--> times that expected from the noise. A variation of the sweep rate by <!--v:rate from sweep to sweep-->0.75 ± 0.12%<!--/v--> from one sweep to the next would explain this scatter, but the calibration sweeps show a variation of 0.34%.

The lines also have asymmetries of random sign, consistent with a random walk of the laser frequency by <!--v:wander-->55 kHz<!--/v--> during the 60 ms of a crossing. The value is <!--v:wander at 125 mW-->71 kHz<!--/v--> at 125 mW and <!--v:wander at 225 mW-->34 kHz<!--/v--> at 225 mW. At 75 mW no such effect is observed.

## Detector response

The detector and its amplifier follow the light with a delay. This delay is equivalent to a frequency offset of opposite sign for upward and downward sweeps. The signal may also be slightly compressed at high light power. Such a compression flattens the maximum of the line in the same way as the saturation.

## Frequency axis

The replicas of chapter 6 convert the time axis of a sweep into a frequency axis. Between 0.2 and 0.9 s after their start the sweeps of 2025 were on average linear within 20 kHz ([calibration](../../docs/METHODS.md#calibrating-the-frequency-axis)). A curvature of the sweep stretches one side of the line and compresses the other, which causes an asymmetry and a bias of the polarizability (Fig. 8.1d). A ripple has the same effect if its period is close to the linewidth.

## Bias of the polarizability

The line center is insensitive to these errors (Fig. 8.1d). Each of the three errors in the figure biases the line-shape analysis by about 2% and the joint fit by about 1%, so all of them have to be measured. Sweeps in both directions determine the delay and the ripple, the replicas determine the curvature, and two heights of one line determine the detector compression (chapter 15).

## Reproducing the results

```bash
python chapters/08_recording/checks.py   # checks, without the raw traces
python chapters/08_recording/run.py      # figure and numbers, requires one raw trace
python chapters/08_recording/data.py     # noise and widths of 2025, requires all raw traces
```
