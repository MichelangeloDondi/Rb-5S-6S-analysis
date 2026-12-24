# 8. Recording

**Question.** What happens between the light of the atoms and the numbers in the file?

**Answer.** The detector and the oscilloscope add noise, and the noise follows one law in all 32 conditions of 2025. Simulated and measured sweeps look alike. Worse are small errors that repeat in every sweep. A loss of 0.3% in the detector or a ripple of 1 kHz in the sweep moves the result of the shape by more than half of the noise of 500 sweeps.

**Adds.** Noise, detector, and the frequency axis. With them the twin is complete. From here on the simulated experiments have a vapor of 110 °C, because a hotter one disturbs the line with its own light (chapter 5).

**Leaves out.** Effects that are too small to matter, listed in the [table of all terms](../TERMS.md).

<p align="center">
  <img src="images/recording.png" width="100%" alt="A measured and a simulated sweep with their residuals, the noise of 2025 against the law, and errors of the polarizability by three faults of the recording">
</p>

**Fig. 8.1. Measured and simulated.** *(a) One sweep of 2025 at 130 °C and 225 mW with the best line. Below: rest over the noise. The light shift is left out of this fit, because the direction of the sweeps was not recorded. (b) The same for a simulated sweep. (c) Noise of all conditions, in groups of samples with similar signal, against the law of the text. (d) Error of the polarizability if a loss of 0.3% in the detector, a bend of the sweep by 20 kHz or a ripple of 1 kHz is ignored.*

## Noise

The difference of neighboring samples shows the noise without a model of the line. Its variance at the signal $V$ is

$$ \sigma^2 = a^2 + b V + d \left( \frac{dV}{d\nu} \right)^2 , \qquad a^2 = f_0 + f_1 h + f_2 h^2 . $$

- $a$ is the noise of the background. It grows with the height $h$ of the line, because the range of the oscilloscope was set to the signal. For the strongest line it is <!--v:noise at the background-->18 mV<!--/v-->.
- $b V$ is the shot noise of the detected light.
- The last term is fast noise of the laser frequency, which the slope of the line turns into noise of the signal.

At the strongest line it is <!--v:noise at the top-->63 mV<!--/v--> for a signal of 4.4 V. The same five numbers describe all conditions with a scatter of <!--v:scatter of the conditions-->4%<!--/v-->, and <!--v:conditions within 10%-->31<!--/v--> of 32 within 10%. The last one has <!--v:largest deviation-->15%<!--/v--> more noise.

## Repeated sweeps

The five sweeps of a condition differ by more than their noise, in two ways.

- **Widths.** They scatter <!--v:scatter of repeated widths-->1.7<!--/v--> times more than the noise allows. A rate that changes by <!--v:rate from sweep to sweep-->0.75 ± 0.12%<!--/v--> from one sweep to the next would explain it, but the calibration sweeps show 0.34%.
- **Asymmetry.** The lines lean to one side or the other at random, as if the laser had wandered by <!--v:wander-->55 kHz<!--/v--> in the 60 ms of a crossing: <!--v:wander at 125 mW-->71 kHz<!--/v--> at 125 mW, <!--v:wander at 225 mW-->34 kHz<!--/v--> at 225 mW and none at 75 mW.

## Detector

The detector and its amplifier follow the light with a delay. This looks like a frequency error, with opposite signs for sweeps up and down. The signal may also be slightly too small for strong light. Such a loss flattens the top of the line, as the saturation does.

## Frequency axis

The time of a sweep becomes a frequency through the copies of chapter 6. On average the sweeps of 2025 were straight within 20 kHz ([calibration](../../analysis/README.md)). A bend stretches one side of the line and compresses the other, which makes it asymmetric. A ripple does the same if its period is close to the width of the line.

## The polarizability

| ignored error of the recording | (a) usual | (b) shape | (c) joint |
|:--|--:|--:|--:|
| detector loses 0.3% at the highest signal | <!--v:compression, usual-->+0.0%<!--/v--> | <!--v:compression, shape-->+2.3%<!--/v--> | <!--v:compression, joint-->+1.0%<!--/v--> |
| sweep bends by 20 kHz at its ends | <!--v:bend, usual-->−0.0%<!--/v--> | <!--v:bend, shape-->−2.9%<!--/v--> | <!--v:bend, joint-->−1.3%<!--/v--> |
| sweep ripples by 1 kHz every 9 MHz | <!--v:ripple, usual-->+0.0%<!--/v--> | <!--v:ripple, shape-->+2.0%<!--/v--> | <!--v:ripple, joint-->+0.9%<!--/v--> |
| nothing, statistical error | <!--v:error, usual-->3.2%<!--/v--> | <!--v:error, shape-->3.5%<!--/v--> | <!--v:error, joint-->2.3%<!--/v--> |

The center does not depend on them. For the shape they must be measured. Sweeps in both directions show the delay and the ripple, the copies show the bend, and two heights of one line show the loss of the detector (chapter 15).

## How to repeat

```bash
python chapters/08_recording/checks.py   # checks, without the raw traces
python chapters/08_recording/run.py      # figure and numbers, needs one raw trace
python chapters/08_recording/data.py     # noise and widths of 2025, needs all raw traces
```
