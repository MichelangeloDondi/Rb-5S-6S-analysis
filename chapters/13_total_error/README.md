# 13. The total error

After one hour with five powers the noise leaves an error of <!--v:noise-->1.1%<!--/v--> in the joint fit. The imperfections of a careful laboratory raise it to <!--v:ignored-->4.4%<!--/v--> if the joint fit does not know them, and to <!--v:fitted-->3.3%<!--/v--> if it fits them. The usual analysis of the same sweeps ends at <!--v:average, usual-->4.2%<!--/v--> in an average laboratory and at <!--v:very good, usual-->2.7%<!--/v--> in a very good one. The detector limits the joint fit most. If it is calibrated to 0.05%, the error of the joint fit falls to <!--v:with a calibrated detector-->2.3%<!--/v-->. The center and four moments of each line reach <!--v:five numbers-->3.4%<!--/v-->.

Every imperfection is a parameter with its expected size. The last section describes a blind test with lines of a second program, whose values the fit found within <!--v:blind, difference-->0.053%<!--/v-->. Series that measure the imperfections follow in chapters 14 and 15.

<p align="center">
  <img src="images/total_error.png" width="100%" alt="Error of the polarizability by eleven imperfections, total error against the recording time, total errors of three analyses in two laboratories, and hidden values against the values found">
</p>

**Fig. 13.1. Error with an imperfect apparatus.** *(a) Error of the polarizability in the joint fit by each imperfection with its size, ignored or fitted. (b) Total error against the recording time: joint fit (blue, solid), its noise alone (dotted), and usual analysis in an average laboratory (gray, solid) and in a very good one (dashed). (c) Total error after one hour: usual analysis (gray), joint fit without any known intensity (blue), and joint fit with the intensity of the laboratory (red). (d) Values found in the lines of the second program, for polarizability (blue) and intensity (orange).*

## Two ways to treat an imperfection

A fault of the apparatus is the same in every sweep. If the analysis ignores it, the result moves by a fixed amount. If the analysis fits it, the size of the fault becomes a parameter. Its expected size enters like a measurement of zero with this error, and the sweeps reduce it as far as they can. This works only for known faults. The [appendix](APPENDIX.md) shows how the result moves if the model lacks an effect of the atoms, and which tests detect it.

## The faults

Figure 13.1a shows the faults of a careful laboratory. If the analysis ignores them, a detector that loses 0.12% or a bend of 28 kHz changes the polarizability by 1%. Ripples of 1.4 kHz or a drift of 3 kHz between two powers do the same. The ratios of the powers must be right to 1%.

The detector matters most. It flattens the top of the line as the saturation does, and the joint fit takes the intensity from the saturation. The trapped light does the same. The model contains it with an error of 20%. Without it the result would be wrong by <!--v:trapped light, left out-->15.1%<!--/v-->.

The beams matter less, since the fit finds intensity and waist itself. A returning beam that misses the forward one in all ways, each with 1% of the light lost, moves it by <!--v:returning beam-->0.8%<!--/v--> ([chapter 4](../04_beams/README.md)). It moves by <!--v:ring of a fiber-->0.9%<!--/v--> if the ring mode of a fiber is left out, and by <!--v:cut beam-->13%<!--/v--> if the aperture of 2025 is left out.

## Comparison with the usual analysis

With five powers it is better than the usual analysis if the intensity is known to no better than about <!--v:limit of the intensity-->3%<!--/v-->. A very good laboratory gains after <!--v:hours to pass a very good laboratory-->6<!--/v--> hours. Both together give <!--v:average, both-->2.8%<!--/v--> and <!--v:very good, both-->2.5%<!--/v--> after an hour.

A day with a neutral density filter in front of the detector finds its loss to 0.16% ([chapter 15](../15_self_calibration/README.md)). The hour of this page would end at <!--v:with the loss from one day-->2.6%<!--/v-->.

## Blind test

The [second program](blind/README.md) solves the same equations in another way and was written without access to this repository. It drew four sets of hidden values and wrote their lines. The lines of both programs agree within 5 × 10⁻⁶ of their height, and within 4 × 10⁻⁵ with the slow atoms of chapter 7. The second program does not contain the light of the vapor, which has a [test of its own](../05_collisions_laser/APPENDIX.md#checks). This tests the code. The physics is tested by measured lines ([chapter 16](../16_data_2025/README.md)) and published ones ([chapter 18](../18_other_lines/README.md)). With noise, <!--v:blind, inside-->70%<!--/v--> of the results of <!--v:blind, experiments-->400<!--/v--> simulated experiments lie within one error bar of the hidden value.

## How to repeat

```bash
python chapters/13_total_error/run.py          # figure and numbers, a minute
python chapters/13_total_error/checks.py       # checks
python chapters/13_total_error/run.py blind    # fits of the hidden lines, five minutes on five processors
python chapters/13_total_error/run.py cut      # lines of the beam of 2025, two minutes on five processors
```
