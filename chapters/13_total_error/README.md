# 13. Uncertainty with instrumental imperfections

After one hour with five powers the statistical uncertainty of the joint fit is <!--v:noise-->1.1%<!--/v-->. The imperfections of a carefully aligned experiment increase it to <!--v:ignored-->4.4%<!--/v--> if the joint fit neglects them, and to <!--v:fitted-->3.3%<!--/v--> if they are parameters of the fit. The line-center analysis of the same sweeps reaches <!--v:average, usual-->4.2%<!--/v--> with a typical intensity calibration and <!--v:very good, usual-->2.7%<!--/v--> with a precise one. The detector has the largest influence on the joint fit. With a detector calibrated to 0.05% the uncertainty of the joint fit decreases to <!--v:with a calibrated detector-->2.3%<!--/v-->. The center and four moments of each line reach <!--v:five numbers-->3.4%<!--/v-->.

Every imperfection is a parameter with an expected magnitude. The last section describes a blind test with lines of a second program, whose undisclosed parameters the fit recovered within <!--v:blind, difference-->0.053%<!--/v-->. Series that measure the imperfections follow in chapters 14 and 15.

<p align="center">
  <img src="images/total_error.png" width="100%" alt="Uncertainty of the polarizability by eleven imperfections, total uncertainty against the recording time, total uncertainties of three analyses for two intensity calibrations, and true parameters against the fitted ones">
</p>

**Fig. 13.1. Uncertainty with instrumental imperfections.** *(a) Change of the polarizability in the joint fit by each imperfection with its expected magnitude, neglected or fitted. (b) Total uncertainty against the recording time: joint fit (blue, solid), its statistical contribution (dotted), and line-center analysis with a typical (gray, solid) and a precise intensity calibration (dashed). (c) Total uncertainty after one hour: line-center analysis (gray), joint fit without a known intensity (blue), and joint fit with the measured intensity (red). (d) Fitted parameters of the lines of the second program, for polarizability (blue) and intensity (orange).*

## Treatment of instrumental imperfections

An instrumental imperfection is the same in every sweep. If the analysis neglects it, the result has a constant bias. If the analysis includes it, its magnitude becomes a parameter of the fit. The expected magnitude enters as the standard deviation of a prior with zero mean, and the sweeps reduce this uncertainty as far as they contain information on the parameter. This treatment requires that the imperfection is known. The [appendix](APPENDIX.md) shows how the result changes if the model lacks an effect of the atoms, and which tests detect the omission.

## Sensitivity to individual imperfections

Figure 13.1a shows the imperfections of a carefully aligned experiment. If the analysis neglects them, a detector compression of 0.12% or a sweep curvature of 28 kHz changes the polarizability by 1%. Sweep ripples of 1.4 kHz or a drift of 3 kHz between two powers have the same effect. The ratios of the powers must be accurate to 1%.

The detector has the largest influence. Its compression flattens the maximum of the line in the same way as the saturation, from which the joint fit derives the intensity. Radiation trapping has a similar effect. The model contains it with an uncertainty of 20%. Without it the result would have a bias of <!--v:trapped light, left out-->15.1%<!--/v-->.

The beams have a smaller influence, since the fit itself determines intensity and waist. A retroreflected beam with all types of misalignment, each with a loss of 1%, changes the result by <!--v:returning beam-->0.8%<!--/v--> ([chapter 4](../04_beams/README.md)). The change is <!--v:ring of a fiber-->0.9%<!--/v--> if the higher-order component of a fiber mode is neglected, and <!--v:cut beam-->13%<!--/v--> if the aperture of 2025 is neglected.

## Comparison with the line-center analysis

With five powers the joint fit is more precise than the line-center analysis if the uncertainty of the intensity exceeds about <!--v:limit of the intensity-->3%<!--/v-->. Compared with a precise intensity calibration it becomes more precise after <!--v:hours to pass a very good laboratory-->6<!--/v--> hours (Fig. 13.1b). A joint fit that includes the measured intensity reaches <!--v:average, both-->2.8%<!--/v--> with the typical and <!--v:very good, both-->2.5%<!--/v--> with the precise calibration after one hour.

One day of recording with a neutral density filter in front of the detector determines the detector compression to 0.16% ([chapter 15](../15_self_calibration/README.md)). The uncertainty after one hour would then be <!--v:with the loss from one day-->2.6%<!--/v-->.

## Testing with undisclosed parameters

The [second program](blind/README.md) solves the same equations with a different method and was written without access to this repository. It drew four sets of undisclosed parameters and calculated their lines. The joint fit recovered these parameters (Fig. 13.1d). The lines of both programs agree within 5 × 10⁻⁶ of their height, and within 4 × 10⁻⁵ with the atoms of low axial velocity (chapter 7). The second program does not contain radiation trapping, which has a [separate test](../05_collisions_laser/APPENDIX.md#verifying-the-calculation). This comparison tests the code. The physics is tested with measured lines ([chapter 16](../16_data_2025/README.md)) and with published ones ([chapter 18](../18_other_lines/README.md)). With noise, <!--v:blind, inside-->70%<!--/v--> of the results of <!--v:blind, experiments-->400<!--/v--> simulated experiments lie within one standard uncertainty of the true value.

## Reproducing the results

```bash
python chapters/13_total_error/run.py          # figure and numbers, one minute
python chapters/13_total_error/checks.py       # checks
python chapters/13_total_error/run.py blind    # fits of the lines with undisclosed parameters, five minutes on five processors
python chapters/13_total_error/run.py cut      # lines of the beam of 2025, two minutes on five processors
```
