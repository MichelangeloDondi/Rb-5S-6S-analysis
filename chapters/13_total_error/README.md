# 13. The total error

**Question.** How well do the three analyses find the polarizability when the apparatus is not perfect?

**Answer.** After one hour with five powers the noise leaves an error of <!--v:noise-->1.0%<!--/v-->. The imperfections of a careful laboratory raise it to <!--v:ignored-->3.7%<!--/v--> if the joint fit does not know them, and to <!--v:fitted-->3.1%<!--/v--> if it fits them. The usual analysis of the same sweeps ends at <!--v:average, usual-->4.1%<!--/v--> in an average laboratory and at <!--v:very good, usual-->2.6%<!--/v--> in a very good one. The detector is the weakest point: calibrated to 0.05%, it lets the joint fit reach <!--v:with a calibrated detector-->1.9%<!--/v-->. Five numbers for each line reach nearly the same as every sample, <!--v:five numbers-->3.2%<!--/v-->. A second program, written separately from the equations alone, made lines with hidden values. The joint fit found them within <!--v:blind, difference-->0.053%<!--/v-->.

**Adds.** Every imperfection as a parameter with its expected size, and a blind test.

**Leaves out.** Series that measure the imperfections (chapters 14 and 15).

<p align="center">
  <img src="images/total_error.png" width="100%" alt="Error of the polarizability by ten imperfections, total error against the recording time, total errors of three analyses in two laboratories, and hidden values against the values found">
</p>

**Fig. 13.1. All errors together.** *(a) Error of the polarizability in the joint fit by each imperfection with its size, ignored or fitted. (b) Total error against the recording time: joint fit (blue, solid), its noise alone (dotted), and usual analysis in an average laboratory (gray, solid) and in a very good one (dashed). (c) Total error after one hour: usual analysis (gray), joint fit without any known intensity (blue), and joint fit with the intensity of the laboratory (red). (d) Values found in the hidden lines, for polarizability (blue) and intensity (orange).*

## Two ways to treat an imperfection

A fault of the apparatus is the same in every sweep. An analysis has two choices.

- **Ignore it.** The result moves by a fixed amount.
- **Fit it.** The size of the fault becomes a parameter. Its expected size enters like a measurement of zero with this error. The sweeps then reduce it as far as they can.

The second way works only for faults that somebody has thought of.

## The faults

Figure 13.1a shows ten faults with the sizes of a careful laboratory. If the analysis ignores them, 1% of the polarizability is lost with a detector that loses 0.1%, a bend of 24 kHz, ripples of 1 kHz, or a drift of 4 kHz between two powers. The ratios of the powers must be right to 1%.

The detector matters most. It flattens the top of the line as the saturation does, and the joint fit takes the intensity from the saturation. The light that stays in the vapor does the same. The model contains it with an error of 20%. Without it the result would be wrong by <!--v:trapped light, left out-->5.8%<!--/v-->. 

The beams matter less, since the fit finds intensity and waist itself. For 1% a halo may hold 3% of the power, the two beams may be 0.2 waists apart, their widths may differ by 10%, or the focus may be oval by 25%. The aperture of 2025 is worse. Its beam, taken as Gaussian, costs <!--v:cut beam-->13%<!--/v-->.

## When the joint fit is better

With five powers it is better than the usual analysis if the intensity is known to no better than about <!--v:limit of the intensity-->2%<!--/v-->. A very good laboratory gains after <!--v:hours to pass a very good laboratory-->4<!--/v--> hours. Both together give <!--v:average, both-->2.7%<!--/v--> and <!--v:very good, both-->2.3%<!--/v--> after an hour.

A day with a gray filter in front of the detector finds its loss to 0.14% ([chapter 15](../15_self_calibration/README.md)). The hour of this page would then end at <!--v:with the loss from one day-->2.3%<!--/v-->.

## Blind test

The [second program](blind/README.md) solves the same equations in another way and was written without access to this repository. It drew four sets of hidden values and wrote their lines. The lines of both programs agree within 5 × 10⁻⁶ of their height, and within 4 × 10⁻⁵ with the slow atoms of chapter 7. The second program does not contain the light of the vapor, which has a [test of its own](../05_collisions_laser/APPENDIX.md#checks). This tests the code. The physics is tested by measured lines ([chapter 16](../16_data_2025/README.md)) and published ones ([chapter 18](../18_other_lines/README.md)). With noise, <!--v:blind, inside-->70%<!--/v--> of the results of <!--v:blind, experiments-->400<!--/v--> simulated experiments lie within one error bar of the hidden value.

## How to repeat

```bash
python chapters/13_total_error/run.py          # figure and numbers, a minute
python chapters/13_total_error/checks.py       # checks
python chapters/13_total_error/run.py blind    # fits of the hidden lines, five minutes on five processors
python chapters/13_total_error/run.py beams    # lines of four other beams, five minutes on five processors
```
